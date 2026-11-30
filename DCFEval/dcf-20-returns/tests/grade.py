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
from openpyxl.utils.exceptions import InvalidFileException

# This verifier is copied into each Harbor task as a standalone script.
PHASE_FILES = ("phase1_initial.xlsx", "phase2_revised.xlsx", "phase3_final.xlsx")
CROSSCHECK = tuple(f"B{r}" for r in range(18, 25))
PHASE_WEIGHTS = (0.35, 0.35, 0.30)
MEMO_FIELDS = ("Phase", "WACC (%)", "Base Enterprise Value (EUR m)", "Base Equity Value (EUR m)",
               "Base Intrinsic Value per Share (EUR)", "Bear Intrinsic Value per Share (EUR)",
               "Bull Intrinsic Value per Share (EUR)", "Convertible Status (Bear / Base / Bull)",
               "Cross-Check Value per Share (EUR)", "Blended Midpoint Value per Share (EUR)", "Method Spread (%)")
SUMMARY_HEADING = "## Key Valuation Summary"


def memo_values(phase, base, bear, bull):
    def percent(value):
        return value * 100 if is_num(value) else None

    incremental = [state.get("B16") for state in (bear, base, bull)]
    status = (" / ".join("Converted" if v > 0 else "Debt" for v in incremental)
              if all(is_num(v) and v >= 0 for v in incremental) else None)
    values = [phase, percent(base.get("B4")), base.get("B7"), base.get("B8"), base.get("B9"),
              bear.get("B9"), bull.get("B9"), status]
    if phase == 3:
        values.extend([base.get("B22"), base.get("B23"), percent(base.get("B24"))])
    return dict(zip(MEMO_FIELDS, values))


def memo_template(phase):
    values = [phase, "<xx.xx%>", "<xxx.xx>", "<xxx.xx>", "<xx.xx>", "<xx.xx>", "<xx.xx>",
              "<Debt|Converted> / <Debt|Converted> / <Debt|Converted>"]
    if phase == 3:
        values.extend(["<xx.xx>", "<xx.xx>", "<+/-x.xx%>"])
    return render_memo(dict(zip(MEMO_FIELDS, values)))


def render_memo(values):
    lines = [SUMMARY_HEADING]
    for label, value in values.items():
        if label != "Phase" and is_num(value):
            value = (f"{value:+.2f}%" if label == "Method Spread (%)" else
                     f"{value:.2f}%" if label == "WACC (%)" else f"{value:.2f}")
        lines.append(f"- {label}: {value}")
    return "\n".join(lines) + "\n"


def check_memo(content, expected, actual):
    lines = content.splitlines()
    entries = {}
    heading_idxs = [i for i, line in enumerate(lines)
                    if re.fullmatch(r"#{1,3}\s+Key Valuation Summary\s*", line.strip())]
    if len(heading_idxs) == 1:
        for line in lines[heading_idxs[0] + 1:]:
            if re.match(r"^#{1,6}\s", line):
                break
            match = re.fullmatch(r"- ([^:]+):\s*(.*?)\s*", line)
            if match:
                entries.setdefault(match[1], []).append(match[2])
    checks = {}
    for label, truth in expected.items():
        values = entries.get(label, [])
        value = values[0] if len(values) == 1 else ""
        calc = actual.get(label)
        if label in ("Phase", MEMO_FIELDS[7]):
            checks[label] = value == str(truth) and truth == calc
        else:
            pattern = r"[+-]?\d+\.\d{2}" + ("%" if label.endswith("(%)") else "")
            checks[label] = (bool(re.fullmatch(pattern, value)) and is_num(calc) and
                             all(abs(float(value.rstrip("%")) - target) <= 0.02 + 1e-12 for target in (truth, calc)))
    return checks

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


ALLOWED_LITERALS = {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 0.5, 1.5, 2.5, 3.5, 4.5, 0.4, 0.9, 0.005, 0.01, 100, 365, 1000, 10000, 1000000}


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


def name_target(wb, sheet, operand):
    """Resolve cell/range names with worksheet scope taking precedence (openpyxl 3.0/3.1)."""
    if "!" in operand:
        scope, operand = operand.rsplit("!", 1)
        sheet = scope.strip("'").replace("''", "'")
    if sheet not in wb:
        return None
    names = wb.defined_names
    entries = list(names.values() if hasattr(names, "values") else names.definedName)
    local = list(getattr(wb[sheet], "defined_names", {}).values())
    index = wb.sheetnames.index(sheet)
    local.extend(n for n in entries if n.localSheetId == index)
    for name in local + [n for n in entries if n.localSheetId is None]:
        if name.name.casefold() != operand.casefold():
            continue
        target = name.attr_text or ""
        match = re.fullmatch(r"(?:(?:'((?:[^']|'')+)'|([^!]+))!)?(\$?[A-Z]{1,3}\$?[1-9]\d*(?::\$?[A-Z]{1,3}\$?[1-9]\d*)?)", target, re.I)
        if match:
            title = (match[1] or match[2] or sheet).replace("''", "'")
            if title in wb:
                return title, match[3].replace("$", "").upper()
        return None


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
    try:
        tokens = [t for t in Tokenizer(expr).items if t.type != "WSPACE"]
    except (TokenizerError, IndexError, ValueError):
        return False
    operands = [t.value for t in tokens if t.type == "OPERAND" and t.subtype == "RANGE"]
    refs = []
    for operand in operands:
        bare = BARE_LINK_RE.fullmatch("=" + operand)
        if bare:
            refs.append((bare[1] or bare[2] or sheet_name, bare[3] + bare[4]))
        elif ":" in operand and all(CELL_REF_RE.fullmatch(part) for part in operand.split(":")):
            refs.append((sheet_name, operand))
        else:
            target = name_target(wb, sheet_name, operand)
            if target:
                refs.append(target)
    if not refs:
        return False
    if len(tokens) == 1:
        target_sheet, target_addr = refs[0]
        if ":" in target_addr:
            return False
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


def check_accounting_ties(ws, deep=True):
    """Return list of (col_label, err_val, bs_sig) for the 20 forecast accounting ties across C..G."""
    out = []
    for idx, cc in enumerate("CDEFG"):
        get = lambda i, col=cc: ws[col + str(i)].value
        prior = lambda i, pcol="BCDEF"[idx]: ws[pcol + str(i)].value
        bs_sig = (get(14), get(22), get(24))  # AR, Cash, Total Assets
        for label, fn in [
            ("balance", lambda: get(24) - get(25)),
            *([("funding", lambda: get(25) - get(16) - get(20) - get(34) - get(23)),
               ("financing", lambda: get(28) + get(21) - get(35))] if deep else []),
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
    def entry(n, scope):
        return [f"{scope}!{n.name}" if scope else n.name,
                re.sub(r"'([A-Za-z0-9_]+)'!", r"\1!", n.attr_text or "")]
    result = [entry(n, wb.sheetnames[n.localSheetId] if n.localSheetId is not None else "") for n in entries]
    for ws in wb:
        result.extend(entry(n, ws.title) for n in getattr(ws, "defined_names", {}).values())
    return sorted(result)


def evaluate_inherited_preservation(wb, contract):
    if not contract:
        return {}, 1.0
    names = defined_name_entries(wb)
    req_titles = [title for title, _ in contract["sheets"]]
    checks = {
        "sheets": wb.sheetnames[:len(req_titles)] == req_titles,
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
        refs = []
        for c in row:
            if isinstance(c.value, str):
                for tok in re.findall(r"[\w.-]+#[\w-]+", c.value):
                    if tok in spec["filing_evidence"]:
                        refs.append((c, tok))
        if not refs:
            fields = {}
            for c in row:
                label = str(c.value).lower().replace("_", " ")
                if ("native" in label or "local amount" in label) and "adjustment" not in label:
                    fields.setdefault("native", c.column)
                elif "divisor" in label or "scale" in label:
                    fields.setdefault("scale", c.column)
                elif "fx" in label or "exchange rate" in label:
                    fields.setdefault("fx", c.column)
                elif "eur" in label and ("million" in label or "eur m" in label):
                    fields.setdefault("converted", c.column)
                elif "source" in label or "filing ref" in label:
                    fields.setdefault("source", c.column)
            if len(fields) >= 2:
                headers = fields
            continue
        row_map = {c.column: c for c in row}
        for ref_cell, ref_key in refs:
            if headers.get("source", ref_cell.column) != ref_cell.column:
                continue
            expected = spec["filing_evidence"][ref_key]
            amount, divisor = expected[:2]
            fx = headers.get("fx")
            if len(expected) == 4 and not fx:
                fx = next((c.column for c in row if is_num(c.value) and close(c.value, expected[2])), None)
            scale = headers.get("scale") or next((c.column for c in row if c.value == divisor), 5)
            native = headers.get("native")
            if native is None or native not in row_map:
                num_match = next((c.column for c in row if c.column != scale
                                  and is_num(c.value) and close(abs(c.value), amount)), None)
                if num_match is not None:
                    native = num_match
                elif native is None:
                    native = next((c.column for c in row if c.column != scale and is_num(c.value)), 4)
            eur = headers.get("converted") or next((c.column for c in row if c.data_type == "f"), 6)
            if "inherited" in spec and (not 4 <= ref_cell.row <= 31 or (native, scale, eur, ref_cell.column) != (4, 5, 6, 7)):
                continue
            yield ref_key, ref_cell.row, native, scale, fx, eur


def build_filing_probe(src,dst,spec):
    wb=load_workbook(src)
    for ref, row, native, _, _, _ in filing_records(wb, spec):
        cell = wb["Ledger"].cell(row, native)
        expected = spec["filing_evidence"][ref]
        delta_native = filing_increment(ref) * expected[1] / (expected[2] if len(expected) == 4 else 1)
        if is_num(cell.value):
            cell.value = cell.value - delta_native if cell.value < 0 else cell.value + delta_native
        elif ref.endswith("#N03-N04") and cell.data_type == "f" and isinstance(cell.value, str) and cell.value.startswith("="):
            # Isolate this derived native amount from simultaneous N04 perturbations.
            cell.value = expected[0] + delta_native
    wb.save(dst)
    wb.close()


def validate_submission(path):
    if not path.is_file():
        raise ValueError("Missing phase workbook")
    with zipfile.ZipFile(path) as z:
        if sum(i.file_size for i in z.infolist()) > 30_000_000 or any(
            "vbaProject" in i.filename or "externalLinks/" in i.filename for i in z.infolist()
        ):
            raise ValueError("Expected a self-contained xlsx")

    wb = load_workbook(path, read_only=True, keep_links=False)
    try:
        if not {"DCF", "Statements", "Inputs"}.issubset(wb.sheetnames):
            raise ValueError("Missing required sheet(s)")
    finally:
        wb.close()


def stage_variants(path, spec, directory, prefix):
    def variant(name):
        return directory / (prefix + name + ".xlsx")

    shutil.copyfile(path, variant("base"))
    build_leaf_probe_workbook(path, variant("leaf_probe"))
    if spec.get("filing_evidence"):
        build_filing_probe(path, variant("filing_probe"), spec)
    if spec.get("phase2_params"):
        # Probe each possible input individually: a tranche strike, for example,
        # can have the same numeric value as the signed equipment outlay.
        wb = load_workbook(path, keep_links=False)
        amount = spec["phase2_params"]["capex_add_fy26"]
        candidates = []
        for ws in wb:
            for row in ws.iter_rows():
                for cell in row:
                    if is_num(cell.value) and any(math.isclose(abs(cell.value), amount * units, rel_tol=1e-12)
                                                  for units in (1, 1000, 1_000_000)):
                        candidates.append((cell, cell.value))
        # Bound the batch size even when an input is repeated throughout a sheet.
        for index in range(min(len(candidates), 12)):
            group = candidates[index::12]
            for cell, original in group:
                cell.value = original * (1 + 1.731 / amount)
            wb.save(variant(f"capex_probe_{index}"))
            for cell, original in group:
                cell.value = original
        wb.close()
    for k, v in (spec["shocks"] | spec.get("scenarios", {})).items():
        w = load_workbook(path, keep_links=False)
        for addr, n in v["changes"].items():
            w["Inputs"][addr] = n
        w.save(variant(k))
        w.close()


def score_variants(path, spec, directory, prefix):
    def result(name):
        return directory / (prefix + name + ".xlsx")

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

    base = spec["base"]
    wb = load_workbook(path, keep_links=False)
    structure_checks, structure_gate = evaluate_inherited_preservation(wb, spec.get("inherited"))
    records = list(filing_records(wb, spec)) if "filing_evidence" in spec else []
    filing_formulas = {r for _, r, _, _, _, eur in records if wb["Ledger"].cell(r, eur).data_type == "f"}
    for cell, v in spec["controls"].items():
        audit("controls", "Inputs!" + cell, wb["Inputs"][cell].value, v)

    # Statements row 8 is the exogenous operating budget.
    business = spec.get("scalar", {}) | spec.get("phase2_params", {})
    static_formula_ok = {}
    for section, cells in base.items():
        sheet = "DCF" if section == "Sensitivity" else section
        for cell in cells:
            if sheet == "DCF" or (cell[0] != "B" and int(cell[1:]) != 8):
                if spec.get("finite_life") and sheet == "DCF" and cell in ("B5", "B6", "B18", "B19", "B24"):
                    cval = wb[sheet][cell].value
                    static_formula_ok[(sheet, cell)] = (
                        resolves_to_computation(wb, sheet, cell, scalar=business)
                        or cval in ("=0", "=0.0")
                    )
                else:
                    static_formula_ok[(sheet, cell)] = resolves_to_computation(
                        wb, sheet, cell, scalar=business
                    )
    axes = {}
    if "Sensitivity" in base:
        growth = spec["terminal"] == "perpetuity"
        param = spec["scalar"]["g" if growth else "exit_multiple"]
        for i, step in enumerate(range(-2, 3)):
            axes[f"D{5+i}"] = base["DCF"]["B4"] + step * 0.005
            axes["EFGHI"[i] + "4"] = param + step * (0.005 if growth else 0.5)
        axis_live = {c: wb["DCF"][c].data_type == "f" and resolves_to_computation(wb, "DCF", c, True, scalar=business)
                     for c in axes}
        audit("sensitivity", "DCF!D4", wb["DCF"]["D4"].value, "Sensitivity (EUR/sh)",
              ok=wb["DCF"]["D4"].value == "Sensitivity (EUR/sh)")
    anchors = {}
    for sh, coords in (
        ("Statements", [f"A{r}" for r in range(4, 38)] + [f"{c}3" for c in "BCDEFG"]),
        ("DCF", [f"A{r}" for r in range(4, 10)] + (["D4"] if "Sensitivity" in base else [])),
    ):
        if sh in wb.sheetnames:
            anchors[sh] = {c: wb[sh][c].value for c in coords if wb[sh][c].value is not None}
    live_formulas = sorted([sh, c] for (sh, c), ok in static_formula_ok.items() if ok)
    layout = {
        "sheets": [(ws.title, ws.sheet_state) for ws in wb],
        "names": defined_name_entries(wb),
        "filing_coordinates": sorted(records),
        "anchors": anchors,
        "live_formulas": live_formulas,
    }
    layout["all_formulas"] = [(ws.title, c.coordinate) for ws in wb for row in ws.iter_rows()
                              for c in row if c.data_type == "f"]
    layout["primary_formulas"] = {c: wb["DCF"][c].value for c in (*base["DCF"], *base.get("Sensitivity", {}), *axes)
                                  if c not in CROSSCHECK}
    wb.close()

    # 1. Read recalculated base and leaf_probe workbooks
    w_base = load_workbook(result("base"), data_only=True, read_only=False)
    w_probe = load_workbook(result("leaf_probe"), data_only=True, read_only=False)
    if "inherited" in spec:
        def schedule_value(sheet, addr):
            if addr[1:] == "3":
                return 2025 + ord(addr[0]) - ord("B")
            if sheet == "Checks":
                return 0
            return w_base["Statements"][addr].value

        structure_checks["unaffected_schedule_values"] = all(
            sheet in w_base.sheetnames and is_num(schedule_value(sheet, addr))
            and close(w_base[sheet][addr].value, schedule_value(sheet, addr))
            for sheet, addr in spec["inherited"]["unaffected_formulas"])
        if not structure_checks["unaffected_schedule_values"]:
            structure_gate = min(structure_gate, 0.9)
    if spec.get("phase2_params"):
        linked = False
        for probe_path in directory.glob(prefix + "capex_probe_*.xlsx"):
            probe = load_workbook(probe_path, data_only=True)
            before, after = w_base["Statements"], probe["Statements"]
            b, a = before["C18"].value, after["C18"].value
            linked = (is_num(b) and is_num(a) and close(a - b, 1.731) and
                      all(is_num(before[c].value) and close(after[c].value, before[c].value)
                          for c in ("C6", "D18", "E18", "F18", "G18")))
            probe.close()
            if linked:
                break
        audit("controls", "FY2026 editable CapEx increment", linked, True, ok=linked)

    for sh, addr in layout["all_formulas"]:
        value = w_base[sh][addr].value
        if is_excel_error(value) and len(excel_errors) < 20:
            excel_errors.append([sh + "!" + addr, value])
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
            elif r in (30, 31, 32, 33, 37):
                audit("fcff", f"Statements!{c}", aval, v)
            else:
                audit("forecast", f"Statements!{c}", aval, v)

    # Combine static checks with the live leaf perturbation.
    for (sh, c), ast_ok in static_formula_ok.items():
        bval = actual_base[sh][c]
        pval = w_probe[sh][c].value
        if not ast_ok:
            audit("formulas", f"{sh}!{c}", "non_formula_or_static_alias", "live_formula", ok=False)
        elif spec.get("finite_life") and sh == "DCF" and c in ("B5", "B6", "B18", "B19", "B24"):
            audit("formulas", f"DCF!{c}", bval, 0, ok=close(bval, 0))
        elif is_num(bval) and (abs(bval) > 1e-9 or (sh == "DCF" and c in CROSSCHECK)):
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
        if sh == "DCF" and c in CROSSCHECK:
            live = (ast_ok and is_num(bval) and is_num(pval) and
                    abs(pval - bval) > max(1e-9, abs(bval) * 1e-8))
            if spec.get("finite_life") and c in ("B18", "B19", "B24"):
                live = ast_ok and close(bval, 0)
            audit("crosscheck_base", c, bval, base[sh][c], ok=live and close(bval, base[sh][c]))

    if spec.get("filing_evidence"):
        filing_probe=load_workbook(result("filing_probe"),data_only=True)
        by_source = {}
        deltas = {}
        for ref in spec["filing_evidence"]:
            hist_row=FILING_HISTORY_ROWS[ref.split("#")[1]]
            deltas[hist_row]=deltas.get(hist_row,0)+filing_increment(ref)
        if "Ledger" in w_base.sheetnames:
            ledger=w_base["Ledger"]
            for ref, r, native, scale, fx, eur in records:
                columns = (native, scale, fx, eur) if len(spec["filing_evidence"][ref]) == 4 else (native, scale, eur)
                values = [ledger.cell(r, col).value if col else None for col in columns]
                by_source.setdefault(ref, []).append((r, values, eur))
        for ref,expected in spec["filing_evidence"].items():
            found=by_source.get(ref,[])
            ok=(len(found)==1 and found[0][0] in filing_formulas and
                is_num(found[0][1][0]) and close(abs(found[0][1][0]), expected[0]) and
                close(found[0][1][1], expected[1]) and is_num(found[0][1][-1]) and
                close(abs(found[0][1][-1]), expected[-1]))
            if ok and len(expected) == 4:
                rate = found[0][1][2]
                ok = close(rate, expected[2]) or close(rate, 1 / expected[2])
            if ok:
                changed = filing_probe["Ledger"].cell(found[0][0], found[0][2]).value
                ok=is_num(changed) and close(abs(changed),expected[-1]+filing_increment(ref))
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

    deep = "B34" in base["Statements"]
    base_ties = check_accounting_ties(ws_base, deep)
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
        w_sh = load_workbook(result(k), data_only=True, read_only=False)
        for section, cs in v["expected"].items():
            sh = "DCF" if section == "Sensitivity" else section
            for c, exp_sh in cs.items():
                exp_b = base[section][c]
                if section == "DCF" and c in CROSSCHECK:
                    audit("crosscheck_shocks", f"{k}:DCF!{c}", w_sh[sh][c].value, exp_sh)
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
            for label, err, sh_bs in check_accounting_ties(w_sh["Statements"], deep):
                col_let = label.split(":")[0]
                b_bs = base_bs_by_col.get(col_let, (None, None, None))
                bs_moved = any(
                    is_num(sv) and is_num(bv) and abs(sv - bv) > 1e-6 for sv, bv in zip(sh_bs, b_bs)
                )
                tie_ok = close(err, 0) and bs_moved
                audit("ties_shock", f"{k}:{label}", err if bs_moved else "static_unmoved_bs", 0, ok=tie_ok)
        w_sh.close()

    scenario_dcf = {}
    for k, scenario in spec.get("scenarios", {}).items():
        w = load_workbook(result(k), data_only=True)
        scenario_dcf[k] = {cell: w["DCF"][cell].value for cell in ("B9", "B16")}
        for sh, cells in (("Statements", [c + r for c in "CDEFG" for r in (("6", "11", "12", "22", "28", "30", "32", "34", "35", "36", "37") if deep else ("6","32"))]),
                          ("DCF", [c for c in ("B7", "B8", "B9", "B13", "B16", *CROSSCHECK) if c in base["DCF"]])):
            for c in cells:
                audit("scenarios", f"{k}:{sh}!{c}", w[sh][c].value, scenario["expected"][sh][c])
                if sh == "DCF" and c in CROSSCHECK:
                    audit("crosscheck_scenarios", f"{k}:{c}", w[sh][c].value, scenario["expected"][sh][c])
        if deep:
            for c, target in scenario["expected"]["Sensitivity"].items():
                audit("scenarios", f"{k}:sensitivity!{c}", w["DCF"][c].value, target)
        for label, err, _ in check_accounting_ties(w["Statements"], deep):
            if deep or label.endswith((":balance", ":cash")):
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
    if "crosscheck_base" in groups:
        counts = [groups[k] for k in ("crosscheck_base", "crosscheck_scenarios", "crosscheck_shocks")]
        bridge_ratio = sum(passed for passed, _ in counts) / sum(total for _, total in counts)
        reward = round(reward * (0.5 + 0.5 * bridge_ratio), 9)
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

    layout["scenario_dcf"] = scenario_dcf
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
    ), (layout, actual_base)


def evaluate_batch(jobs, recalc_fn=None):
    """Stage each distinct submission and calculate all variants in one Calc process."""
    results = {}
    invalid = (ValueError, KeyError, TypeError, IndexError, SyntaxError, zipfile.BadZipFile, InvalidFileException)
    with tempfile.TemporaryDirectory() as tmp:
        src, out = Path(tmp) / "variants", Path(tmp) / "results"
        src.mkdir()
        out.mkdir()
        for tag, (path, spec) in jobs.items():
            try:
                validate_submission(path)
                stage_variants(path, spec, src, tag)
            except invalid as exc:
                results[tag] = (dict(reward=0.0, pass_strict=False, reason=str(exc)[:200]), None)
                for staged in src.glob(tag + "*.xlsx"):
                    staged.unlink()
        if len(results) < len(jobs):
            (recalc_fn or run_soffice_recalc)(src, out)
        for tag, (path, spec) in jobs.items():
            if tag in results:
                continue
            try:
                results[tag] = score_variants(path, spec, out, tag)
            except (FileNotFoundError, *invalid) as exc:
                detail = Path(exc.filename).name if isinstance(exc, FileNotFoundError) and exc.filename else str(exc)[:160]
                results[tag] = (dict(reward=0.0, pass_strict=False, reason=f"Unreadable recalculated workbook ({detail})"), None)
    return results


def grade_single_phase(workbook_path, phase_spec, recalc_fn=None):
    return evaluate_batch({"": (Path(workbook_path), phase_spec)}, recalc_fn)[""][0]


def continuity(previous, current, phase, revision):
    before, old = previous
    after, new = current
    prior_n = len(before["sheets"])
    after_live = set(map(tuple, after["all_formulas"]))
    checks = dict(
        worksheets=after["sheets"][:prior_n] == before["sheets"],
        filing_coordinates=before["filing_coordinates"] == after["filing_coordinates"],
        defined_names=all(name in after["names"] for name in before["names"]),
        anchor_labels=all(
            after.get("anchors", {}).get(sh, {}).get(c) == val
            for sh, mapping in before.get("anchors", {}).items()
            for c, val in mapping.items()
        ),
        preserved_live_formulas=all(tuple(pair) in after_live for pair in before["all_formulas"]),
    )
    if phase == 2:
        def days(st, col):
            ar, sales = st[col+"14"], st[col+"6"]
            return 365 * ar / sales if is_num(ar) and is_num(sales) and sales else None
        st1, st2 = old["Statements"], new["Statements"]
        def delta(a, b, expected):
            return is_num(a) and is_num(b) and close(b-a, expected)
        checks["fy26_capex_revision"] = delta(st1["C18"], st2["C18"], revision["capex_add_fy26"])
        checks["annual_collection_days"] = all(delta(days(st1, c), days(st2, c),
            revision["dso_bump_fy27_28"] if c in "DE" else 0) for c in "CDEFG")
    else:
        checks["retained_outputs"] = all(is_num(value) and close(new[sh].get(c), value)
                                         for sh, cells in old.items() for c, value in cells.items())
        checks["retained_primary_formulas"] = before["primary_formulas"] == after["primary_formulas"]
    return checks


def combine_phases(evaluations, spec, mirror_matches=None, memos=()):
    phases = {}
    for i, (report, state) in enumerate(evaluations, 1):
        report = dict(report)
        phase_spec = spec["phases"][f"phase{i}"]
        if "B16" in phase_spec["base"]["DCF"]:
            expected = memo_values(i, phase_spec["base"]["DCF"],
                                   *(phase_spec["scenarios"][k]["expected"]["DCF"] for k in ("bear", "bull")))
            actual = memo_values(i, state[1]["DCF"], *(state[0]["scenario_dcf"][k] for k in ("bear", "bull"))) if state else {}
            matches = check_memo(memos[i-1] if i <= len(memos) else "", expected, actual)
            ratio = sum(matches.values()) / len(matches)
            factor = 0.85 + 0.15 * ratio
            report.update(memo_checks=matches, memo_match_ratio=ratio, memo_factor=factor,
                          reward=round(report["reward"] * factor, 9), pass_strict=report["pass_strict"] and all(matches.values()))
        checks = {}
        if i > 1 and evaluations[i-2][1] and state:
            checks = continuity(evaluations[i-2][1], state, i, spec["phases"]["phase2"]["phase2_params"])
            if report["structure_checks"]:
                checks["inherited_model"] = all(report["structure_checks"].values())
        if i == 3 and mirror_matches is not None:
            checks["final_copy_matches"] = mirror_matches
        if i > 1:
            report[f"p{i-1}_to_p{i}_gate"] = checks or None
        if not all(checks.values()):
            report.update(reward=round(report["reward"] * 0.5, 9), pass_strict=False)
        phases[f"phase{i}"] = report
    scores = {key: p["reward"] for key, p in phases.items()}
    return dict(phases=phases, phase_scores=scores,
                reward=round(sum(w * s for w, s in zip(PHASE_WEIGHTS, scores.values())), 9),
                pass_strict=all(p["pass_strict"] for p in phases.values()))


def grade_engagement(target_path, spec, recalc_fn=None):
    target = Path(target_path)
    folder = target.parent / "deliverables" if target.suffix == ".xlsx" else target
    if (folder / "deliverables").is_dir():
        folder = folder / "deliverables"
    paths = [folder / filename for filename in PHASE_FILES]
    output = target if target.suffix == ".xlsx" else (
        folder.parent / "output.xlsx" if folder.name == "deliverables" else folder / "output.xlsx")
    mirror = None
    if not any(p.is_file() for p in paths) and output.is_file():
        paths[2] = output
    elif paths[2].is_file() and (output.exists() or folder.name == "deliverables"):
        mirror = output.is_file() and paths[2].read_bytes() == output.read_bytes()
    jobs = {f"p{i}__": (path, spec["phases"][f"phase{i}"]) for i, path in enumerate(paths, 1)}
    results = evaluate_batch(jobs, recalc_fn)
    memos = []
    for i in (1, 2, 3):
        path = folder / f"phase{i}_ic_memo.md"
        memos.append(path.read_text(encoding="utf-8", errors="replace") if path.is_file() and path.stat().st_size <= 1_000_000 else "")
    return combine_phases([results[tag] for tag in jobs], spec, mirror, memos)


def grade(path, spec, recalc_fn=None):
    if spec.get("schema") in ("v3-long-horizon", "v4-long-horizon"):
        return grade_engagement(path, spec, recalc_fn)
    return grade_single_phase(path, spec, recalc_fn)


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
