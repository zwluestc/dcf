"""Grade a DCFEval workbook using live Calc outputs, filing probes and semantic preservation."""
import hashlib
import argparse
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path
from openpyxl import load_workbook
from openpyxl.formula import Tokenizer
from openpyxl.formula.tokenizer import TokenizerError

CELL_REF_RE = re.compile(r"(?:(?:'[^']+'|[A-Za-z0-9_]+)!)?\$?[A-Za-z]{1,3}\$?\d+")
BARE_LINK_RE = re.compile(r"^=\s*(?:(?:'([^']+)'|([A-Za-z0-9_]+))!)?\$?([A-Za-z]{1,3})\$?(\d+)\s*$")
COMPUTE_OP_RE = re.compile(r"[+\-*/^]|[A-Za-z_][A-Za-z0-9_.]*\s*\(")
EXCEL_ERR_PREFIXES = ("#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A", "#NUM!", "#NULL!", "Err:")

SKIP_PROBE_INTS = {
    0, 1, 2, 3, 4, 5,
    100, 365, 1000, 10000, 100000, 1000000,
    1015, 1210, 1320, 1520, 2112, 2315, 2710, 3105, 4100, 5105, 6202, 6710, 7102, 7900,
}

DCF_CELL_WEIGHTS = {
    "B4": 3.0,    # WACC
    "B5": 2.5,    # Terminal value at FY2030 end
    "B6": 2.5,    # PV of terminal value
    "B7": 3.5,    # Enterprise value (EV)
    "B8": 3.5,    # Equity value
    "B9": 5.0,    # Intrinsic value per diluted share (EUR)
    "B12": 1.25,  # Relevered equity beta
    "B13": 1.25,  # Diluted shares (millions)
    "B14": 1.25,  # Median unlevered peer beta
    "B15": 1.25,  # TSM incremental shares (millions)
}


def is_num(x):
    return type(x) in (int, float) and math.isfinite(x)


def close(a, b):
    return is_num(a) and abs(a - b) <= max(1e-6, abs(b) * 1e-6)


def close_delta(actual_shock, actual_base, expected_shock, expected_base):
    if not (is_num(actual_shock) and is_num(actual_base)):
        return False, None, expected_shock - expected_base
    act_d = actual_shock - actual_base
    exp_d = expected_shock - expected_base
    tol = max(1e-6, abs(exp_d) * 1e-5, abs(expected_base) * 1e-6)
    if abs(act_d - exp_d) <= tol:
        return True, act_d, exp_d
    # Also accept exact proportional elasticity (%Δ) when multiplicative linkage is exact despite upstream scale offset
    if abs(expected_base) > 1e-2 and abs(actual_base) > 1e-2 and (actual_base * expected_base > 0):
        act_pct = act_d / actual_base
        exp_pct = exp_d / expected_base
        if abs(act_pct - exp_pct) <= max(1e-6, abs(exp_pct) * 1e-5):
            return True, act_d, exp_d
    return False, act_d, exp_d


def is_excel_error(val):
    return isinstance(val, str) and val.startswith(EXCEL_ERR_PREFIXES)


ALLOWED_LITERALS = {0, 1, 2, 3, 4, 5, 0.5, 1.5, 2.5, 3.5, 4.5, 0.4, 0.9, 0.005, 0.01, 100, 365, 1000, 10000, 1000000}


def has_forbidden_magic_number(formula, scalar_dict):
    """Tokenization keeps cell addresses, quoted text and sheet names out of numeric operands."""
    if not isinstance(formula, str) or not formula.startswith("="):
        return False
    business = {abs(v) for v in scalar_dict.values() if is_num(v)} - ALLOWED_LITERALS
    try:
        tokens = [t for t in Tokenizer(formula).items if t.type != "WSPACE"]
    except (TokenizerError, IndexError, ValueError):
        return True
    for i, token in enumerate(tokens):
        if token.type != "OPERAND" or token.subtype != "NUMBER":
            continue
        value = abs(float(token.value))
        if i + 1 < len(tokens) and tokens[i+1].value == "%":
            value /= 100
        if value not in ALLOWED_LITERALS and any(math.isclose(value, b, rel_tol=1e-12) for b in business):
            return True
    return False


def resolves_to_computation(wb, sheet_name, cell_addr, allow_pure_input_link=False, visited=None, scalar=None):
    """Verify a cell is a genuine formula referencing upstream cells (not a constant or static alias)."""
    if visited is None:
        visited = set()
    key = (sheet_name, cell_addr.replace("$", "").upper())
    if key in visited or sheet_name not in wb.sheetnames:
        return False
    visited.add(key)

    cell = wb[sheet_name][key[1]]
    if cell.data_type != "f" or not isinstance(cell.value, str):
        return False
    expr = cell.value.strip()
    if scalar and has_forbidden_magic_number(expr, scalar):
        return False
    if not CELL_REF_RE.search(expr):
        return False

    m = BARE_LINK_RE.match(expr)
    if m:
        target_sheet = m.group(1) or m.group(2) or sheet_name
        target_addr = (m.group(3) + m.group(4)).upper()
        if target_sheet not in wb.sheetnames:
            return False
        target_cell = wb[target_sheet][target_addr]
        if target_cell.data_type == "f":
            return resolves_to_computation(wb, target_sheet, target_addr, allow_pure_input_link, visited, scalar)
        return allow_pure_input_link and type(target_cell.value) in (int, float)

    return bool(COMPUTE_OP_RE.search(expr))


def build_leaf_probe_workbook(src_path: Path, dst_path: Path):
    """Perturb static numeric leaf inputs slightly to detect dead-reference pseudo-formulas (e.g. `=val+0*B4`)."""
    w = load_workbook(src_path, keep_links=False)
    for ws in w.worksheets:
        for r in range(1, ws.max_row + 1):
            for c in range(1, ws.max_column + 1):
                cell = ws.cell(row=r, column=c)
                if cell.data_type == "f":
                    continue
                val = cell.value
                if type(val) not in (int, float) or not math.isfinite(val):
                    continue
                if ws.title == "Inputs" and c == 2 and r in (4, 5, 6):
                    if r == 4:
                        cell.value = float(val) + 0.031
                    elif r == 5:
                        cell.value = float(val) + 2.3
                    else:
                        cell.value = float(val) + 0.0027
                    continue
                if float(val).is_integer():
                    iv = int(round(float(val)))
                    if 2000 <= iv <= 2100 or iv in SKIP_PROBE_INTS:
                        continue
                factor = 1.0 + 0.017 + 0.0023 * ((r * 7 + c * 13) % 9)
                cell.value = float(val) * factor
    w.save(dst_path)
    w.close()


def check_accounting_ties(ws):
    """Return list of (col_label, err_val, bs_sig) for the 20 forecast accounting ties across C..G."""
    out = []
    for idx, cc in enumerate("CDEFG"):
        get = lambda i, col=cc: ws[col + str(i)].value
        prior = lambda i, pcol="BCDEF"[idx]: ws[pcol + str(i)].value
        bs_sig = (get(14), get(22), get(24))  # AR, Cash, Total Assets
        for label, fn in [
            ("balance", lambda: get(24) - get(25)),
            ("cash", lambda: get(22) - prior(22) - get(26) - get(27) - get(28)),
            ("equity", lambda: get(23) - prior(23) - get(13)),
            ("fcff", lambda: get(32) - get(10) + get(30) - get(9) + get(18) + get(31)),
        ]:
            try:
                err = fn()
            except (TypeError, ValueError):
                err = None
            out.append((f"{cc}:{label}", err, bs_sig))
    return out


def run_soffice_recalc(src_dir: Path, out_dir: Path, timeout: int = 125):
    engine = os.getenv("SOFFICE") or shutil.which("soffice") or shutil.which("libreoffice")
    if not engine:
        raise RuntimeError("Calc recalculation engine unavailable")
    subprocess.run(
        [
            engine,
            "-env:UserInstallation=" + (src_dir / "profile").as_uri(),
            "--headless",
            "--norestore",
            "--nolockcheck",
            "--convert-to",
            "xlsx",
            "--outdir",
            str(out_dir),
            *map(str, sorted(src_dir.glob("*.xlsx"))),
        ],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
        check=True,
        timeout=timeout,
    )


def defined_name_entries(wb):
    names = wb.defined_names
    entries = names.values() if hasattr(names,"values") else names.definedName
    return sorted([n.name, re.sub(r"'([A-Za-z0-9_]+)'!", r"\1!", n.attr_text or "")] for n in entries)


def evaluate_inherited_preservation(wb, contract):
    if not contract:
        return {}, 1.0
    names = defined_name_entries(wb)
    checks = {
        "sheets": wb.sheetnames == [title for title, _ in contract["sheets"]],
        "visibility": all(s in wb.sheetnames and wb[s].sheet_state == state for s, state in contract["sheets"]),
        "defined_names": all(entry in names for entry in contract["defined_names"]),
        "unaffected_formulas": all(s in wb.sheetnames and wb[s][addr].data_type == "f"
                                   for s, addr in contract["unaffected_formulas"]),
        "preserved_labels": all(s in wb.sheetnames and wb[s][addr].value == label
                                for s, addr, label in contract["preserved_labels"]),
    }
    if not all(checks[k] for k in ("sheets", "visibility", "defined_names")):
        return checks, 0.5
    return checks, 1.0 if all(checks.values()) else 0.9


FILING_HISTORY_ROWS = {"N01":6,"IS02":7,"IS03":8,"IS04":9,"IS05":11,"IS06":12,
                       "BS01":14,"BS02":15,"BS03":16,"BS04":19,"BS05":22,"BS06":23,
                       "N04":20,"N03-N04":20}


def filing_increment(ref):
    return (int(hashlib.sha256(ref.encode()).hexdigest()[:4],16)+1)/10000


def filing_records(wb, spec):
    """Locate filing records in the submitted layout, before Calc evaluates their formulas."""
    if "Ledger" not in wb.sheetnames:
        return
    headers = {}
    for row in wb["Ledger"].iter_rows():
        refs = [c for c in row if isinstance(c.value, str) and re.fullmatch(r"[\w.-]+#[\w-]+", c.value)]
        if not refs:
            fields = {}
            for c in row:
                label = str(c.value).lower().replace("_", " ")
                if "native" in label or "local amount" in label:
                    fields["native"] = c.column
                elif "divisor" in label or "scale" in label:
                    fields["scale"] = c.column
                elif "eur" in label and ("million" in label or "eur m" in label):
                    fields["converted"] = c.column
                elif "source" in label or "filing ref" in label:
                    fields["source"] = c.column
            if len(fields) >= 2:
                headers = fields
            continue
        for ref in refs:
            if ref.value not in spec["filing_evidence"]:
                continue
            if headers.get("source", ref.column) != ref.column:
                continue
            amount, divisor, _ = spec["filing_evidence"][ref.value]
            scale = headers.get("scale") or next((c.column for c in row if c.value == divisor), 5)
            native = headers.get("native") or next((c.column for c in row if c.column != scale
                                                    and close(c.value, amount)), 4)
            eur = headers.get("converted") or next((c.column for c in row if c.data_type == "f"), 6)
            if "inherited" in spec and (not 4 <= ref.row <= 31 or (native, scale, eur, ref.column) != (4, 5, 6, 7)):
                continue
            yield ref.value, ref.row, native, scale, eur


def build_filing_probe(src,dst,spec):
    wb=load_workbook(src)
    for ref, row, native, _, _ in filing_records(wb, spec):
        cell = wb["Ledger"].cell(row, native)
        if is_num(cell.value):
            cell.value += filing_increment(ref) * spec["filing_evidence"][ref][1]
    wb.save(dst)
    wb.close()


def grade(path, spec, recalc_fn=None):
    if not path.is_file():
        return {"reward": 0.0, "pass_strict": False, "reason": "missing output.xlsx"}
    with zipfile.ZipFile(path) as z:
        if sum(i.file_size for i in z.infolist()) > 30_000_000 or any(
            "vbaProject" in i.filename or "externalLinks/" in i.filename for i in z.infolist()
        ):
            return {"reward": 0.0, "pass_strict": False, "reason": "not a self-contained xlsx"}

    groups = {}
    weighted_pts = {}
    examples = {}
    excel_errors = []

    def audit(group, address, actual, expected, ok=None, weight=1.0):
        ok = close(actual, expected) if ok is None else bool(ok)
        pair = groups.setdefault(group, [0, 0])
        pair[0] += int(ok)
        pair[1] += 1
        w_pair = weighted_pts.setdefault(group, [0.0, 0.0])
        w_pair[0] += weight if ok else 0.0
        w_pair[1] += weight
        if not ok and len(examples.setdefault(group, [])) < 8:
            examples[group].append([address, actual, expected])

    with tempfile.TemporaryDirectory() as td:
        p = Path(td)
        out = p / "results"
        out.mkdir()
        base = spec["base"]
        wb = load_workbook(path, keep_links=False)
        structure_checks, structure_gate = evaluate_inherited_preservation(wb, spec.get("inherited"))
        if not {"DCF", "Statements", "Inputs"}.issubset(wb.sheetnames):
            wb.close()
            return {"reward": 0.0, "pass_strict": False, "reason": "missing required sheet(s)",
                    "structure_gate": structure_gate, "structure_checks": structure_checks}
        records = list(filing_records(wb, spec)) if "filing_evidence" in spec else []
        filing_formulas = {r for _, r, _, _, eur in records if wb["Ledger"].cell(r, eur).data_type == "f"}
        for cell, v in spec["controls"].items():
            audit("controls", "Inputs!" + cell, wb["Inputs"][cell].value, v)

        # Statements row 8 is the exogenous operating budget.
        static_formula_ok = {}
        for section, cells in base.items():
            sheet = "DCF" if section == "Sensitivity" else section
            for cell in cells:
                if sheet == "DCF" or (cell[0] != "B" and int(cell[1:]) != 8):
                    static_formula_ok[(sheet, cell)] = resolves_to_computation(
                        wb, sheet, cell, scalar=spec.get("scalar")
                    )
        axes = {}
        if "Sensitivity" in base:
            growth = spec["terminal"] == "perpetuity"
            param = spec["scalar"]["g" if growth else "exit_multiple"]
            for i, step in enumerate(range(-2, 3)):
                axes[f"D{5+i}"] = base["DCF"]["B4"] + step * 0.005
                axes["EFGHI"[i] + "4"] = param + step * (0.005 if growth else 0.5)
            axis_live = {c: wb["DCF"][c].data_type == "f" and resolves_to_computation(wb, "DCF", c, True, scalar=spec.get("scalar"))
                         for c in axes}
            audit("sensitivity", "DCF!D4", wb["DCF"]["D4"].value, "Sensitivity (EUR/sh)",
                  ok=wb["DCF"]["D4"].value == "Sensitivity (EUR/sh)")
        wb.close()

        shutil.copyfile(path, p / "base.xlsx")
        build_leaf_probe_workbook(path, p / "leaf_probe.xlsx")
        if spec.get("filing_evidence"):
            build_filing_probe(path,p/"filing_probe.xlsx",spec)
        for k, v in (spec["shocks"] | spec.get("scenarios", {})).items():
            w = load_workbook(path, keep_links=False)
            for addr, n in v["changes"].items():
                w["Inputs"][addr] = n
            w.save(p / (k + ".xlsx"))
            w.close()

        if recalc_fn is not None:
            recalc_fn(p, out)
        else:
            run_soffice_recalc(p, out, timeout=125)

        # 1. Read recalculated base and leaf_probe workbooks
        w_base = load_workbook(out / "base.xlsx", data_only=True, read_only=False)
        w_probe = load_workbook(out / "leaf_probe.xlsx", data_only=True, read_only=False)

        actual_base = {"Statements": {}, "DCF": {}}
        for c, target in axes.items():
            value = w_base["DCF"][c].value
            audit("sensitivity", f"DCF!{c}", value, target, ok=axis_live[c] and close(value, target))
        for section, cs in base.items():
            sh = "DCF" if section == "Sensitivity" else section
            for c, v in cs.items():
                aval = w_base[sh][c].value
                actual_base[sh][c] = aval
                if is_excel_error(aval) and len(excel_errors) < 20:
                    excel_errors.append([sh + "!" + c, aval])
                r = int(c[1:])
                if section == "Sensitivity":
                    audit("sensitivity", f"DCF!{c}", aval, v)
                elif sh == "DCF":
                    audit("valuation", f"DCF!{c}", aval, v, weight=DCF_CELL_WEIGHTS.get(c, 1.25))
                elif c[0] == "B":
                    audit("history", f"Statements!{c}", aval, v)
                elif r >= 30:
                    audit("fcff", f"Statements!{c}", aval, v)
                else:
                    audit("forecast", f"Statements!{c}", aval, v)

        # Combine static checks with the live leaf perturbation.
        for (sh, c), ast_ok in static_formula_ok.items():
            bval = actual_base[sh][c]
            pval = w_probe[sh][c].value
            if not ast_ok:
                audit("formulas", f"{sh}!{c}", "non_formula_or_static_alias", "live_formula", ok=False)
            elif is_num(bval) and abs(bval) > 1e-9:
                moved = is_num(pval) and abs(pval - bval) > max(1e-9, abs(bval) * 1e-8)
                audit(
                    "formulas",
                    f"{sh}!{c}",
                    bval if not moved else "live_formula",
                    "live_formula_sensitive_to_inputs",
                    ok=moved,
                )
            else:
                audit("formulas", f"{sh}!{c}", "live_formula", "live_formula", ok=True)

        if spec.get("filing_evidence"):
            filing_probe=load_workbook(out/"filing_probe.xlsx",data_only=True)
            by_source = {}
            deltas = {}
            for ref in spec["filing_evidence"]:
                hist_row=FILING_HISTORY_ROWS[ref.split("#")[1]]
                deltas[hist_row]=deltas.get(hist_row,0)+filing_increment(ref)
            if "Ledger" in w_base.sheetnames:
                ledger=w_base["Ledger"]
                for ref, r, native, scale, eur in records:
                    values = [ledger.cell(r, col).value for col in (native, scale, eur)]
                    by_source.setdefault(ref, []).append((r, values, eur))
            for ref,expected in spec["filing_evidence"].items():
                found=by_source.get(ref,[])
                ok=(len(found)==1 and found[0][0] in filing_formulas and
                    all(close(v,target) for v,target in zip(found[0][1],expected)))
                if ok:
                    changed = filing_probe["Ledger"].cell(found[0][0], found[0][2]).value
                    ok=close(changed,expected[2]+filing_increment(ref))
                audit("filings",ref,found,expected,ok=ok)
            for hist_row,delta in deltas.items():
                addr=f"B{hist_row}"
                old=w_base["Statements"][addr].value
                new=filing_probe["Statements"][addr].value
                measured=new-old if is_num(new) and is_num(old) else None
                audit("filing_links","Statements!"+addr,measured,delta)
            filing_probe.close()
        ws_base = w_base["Statements"]
        for j, cc in enumerate("BCDEFG"):
            audit("controls", cc + "3", ws_base[cc + "3"].value, 2025 + j)
        audit("controls", "Workbook!zero_excel_errors", len(excel_errors), 0, ok=(len(excel_errors) == 0))

        base_ties = check_accounting_ties(ws_base)
        base_bs_by_col = {}
        for label, err, bs_sig in base_ties:
            base_bs_by_col[label.split(":")[0]] = bs_sig
            audit("ties", label, err, 0)

        w_base.close()
        w_probe.close()

        # 2. Evaluate the 3 shocks using Delta (shock - base) + post-shock accounting ties + responsiveness
        responsive_moves = 0
        responsive_total = 0
        for k, v in spec["shocks"].items():
            w_sh = load_workbook(out / (k + ".xlsx"), data_only=True, read_only=False)
            for section, cs in v["expected"].items():
                sh = "DCF" if section == "Sensitivity" else section
                for c, exp_sh in cs.items():
                    exp_b = base[section][c]
                    if abs(exp_sh - exp_b) <= max(1e-5, abs(exp_b) * 1e-5):
                        continue
                    act_sh = w_sh[sh][c].value
                    act_b = actual_base[sh][c]
                    responsive_total += 1
                    if is_num(act_sh) and is_num(act_b) and abs(act_sh - act_b) > 1e-9:
                        responsive_moves += 1
                    ok_d, act_d, exp_d = close_delta(act_sh, act_b, exp_sh, exp_b)
                    audit("shock_" + k, f"{sh}!{c}(Δ)", act_d, exp_d, ok=ok_d)

            # Operations and collection shocks directly alter BS/CFS; verify post-shock accounting ties hold
            if k in ("operations", "collection"):
                for label, err, sh_bs in check_accounting_ties(w_sh["Statements"]):
                    col_let = label.split(":")[0]
                    b_bs = base_bs_by_col.get(col_let, (None, None, None))
                    bs_moved = any(
                        is_num(sv) and is_num(bv) and abs(sv - bv) > 1e-6 for sv, bv in zip(sh_bs, b_bs)
                    )
                    tie_ok = close(err, 0) and bs_moved
                    audit("ties_shock", f"{k}:{label}", err if bs_moved else "static_unmoved_bs", 0, ok=tie_ok)
            w_sh.close()

        for k, scenario in spec.get("scenarios", {}).items():
            w = load_workbook(out / (k + ".xlsx"), data_only=True)
            for sh, cells in (("Statements", [c + r for c in "CDEFG" for r in ("6", "32")]),
                              ("DCF", ["B7", "B8", "B9"])):
                for c in cells:
                    audit("scenarios", f"{k}:{sh}!{c}", w[sh][c].value, scenario["expected"][sh][c])
            for label, err, _ in check_accounting_ties(w["Statements"]):
                if label.endswith((":balance", ":cash")):
                    audit("scenarios", f"{k}:{label}", err, 0)
            w.close()

    # Practitioner Four-Pillar Weights (Total = 100.0 points; `formulas` acts strictly via `dynamic_gate`)
    weights = dict(
        # Pillar 1: 3-Statement & FCFF Forecast Accuracy (40%)
        history=7.0,
        forecast=21.0,
        fcff=12.0,
        # Pillar 2: Valuation Bridge & Per-Share Accuracy (25%)
        valuation=20.0,
        sensitivity=5.0,
        # Pillar 3: Accounting Integrity & Model Hygiene (15%)
        ties=9.0,
        ties_shock=4.0,
        controls=2.0,
        # Pillar 4: Assumption Sensitivity Delta Linkage (20%)
        shock_operations=5.0,
        shock_collection=5.0,
        shock_discount=5.0,
        scenarios=5.0,
    )
    raw_score = sum(
        weights[g] * (weighted_pts[g][0] / weighted_pts[g][1])
        for g in weights
        if g in weighted_pts and weighted_pts[g][1] > 0
    ) / 100.0

    # Anti-Hardcoding Dynamic Gate: checks live formula integrity + non-zero shock responsiveness
    f_ok, f_tot = groups.get("formulas", [0, 0])
    formula_ratio = f_ok / f_tot if f_tot else 0.0
    responsiveness_ratio = responsive_moves / responsive_total if responsive_total else 0.0
    s_ok = sum(groups[g][0] for g in ("shock_operations", "shock_collection", "shock_discount") if g in groups)
    s_tot = sum(groups[g][1] for g in ("shock_operations", "shock_collection", "shock_discount") if g in groups)
    shock_delta_ratio = s_ok / s_tot if s_tot else 0.0

    dynamic_gate = 0.20 + 0.80 * (0.65 * formula_ratio + 0.35 * responsiveness_ratio)
    filing_factor = 1.0
    if "filings" in groups:
        correct,total=groups["filings"]
        linked,links=groups["filing_links"]
        filing_factor=0.80+0.20*(correct+linked)/(total+links)
    reward = round(raw_score * dynamic_gate * filing_factor * structure_gate, 9)
    pass_strict = (reward == 1.0) and (len(excel_errors) == 0)

    pillar_scores = {
        "statements_and_fcff_40": round(
            sum(weights[g] * weighted_pts[g][0] / weighted_pts[g][1] for g in ("history", "forecast", "fcff") if g in weighted_pts),
            4,
        ),
        "valuation_bridge_25": round(
            sum(weights[g] * weighted_pts[g][0] / weighted_pts[g][1] for g in ("valuation", "sensitivity") if g in weighted_pts),
            4,
        ),
        "accounting_integrity_15": round(
            sum(weights[g] * weighted_pts[g][0] / weighted_pts[g][1] for g in ("ties", "ties_shock", "controls") if g in weighted_pts),
            4,
        ),
        "sensitivity_delta_20": round(
            sum(
                weights[g] * weighted_pts[g][0] / weighted_pts[g][1]
                for g in ("shock_operations", "shock_collection", "shock_discount", "scenarios")
                if g in weighted_pts
            ),
            4,
        ),
    }

    return dict(
        reward=reward,
        pass_strict=pass_strict,
        raw_score=round(raw_score, 9),
        dynamic_gate=round(dynamic_gate, 9),
        structure_gate=structure_gate,
        structure_checks=structure_checks,
        formula_ratio=round(formula_ratio, 6),
        responsiveness_ratio=round(responsiveness_ratio, 6),
        shock_ratio=round(shock_delta_ratio, 6),
        pillars=pillar_scores,
        excel_errors=excel_errors,
        groups=groups,
        examples=examples,
    )


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("workbook", type=Path)
    a.add_argument("answers", type=Path)
    a.add_argument("report", type=Path)
    args = a.parse_args()
    try:
        res = grade(args.workbook, json.loads(args.answers.read_text()))
    except (ValueError, KeyError, OSError, zipfile.BadZipFile, TypeError) as e:
        if isinstance(e, FileNotFoundError) and "results/" in str(e):
            res = {"reward": 0.0, "pass_strict": False, "reason": "Calc could not open submission"}
        elif isinstance(e, (FileNotFoundError, PermissionError)):
            raise
        else:
            res = {"reward": 0.0, "pass_strict": False, "reason": str(e)[:480]}
    args.report.parent.mkdir(exist_ok=True, parents=True)
    args.report.write_text(json.dumps(res, indent=2, ensure_ascii=False))
    (args.report.parent / "reward.txt").write_text(str(res["reward"]) + "\n")
