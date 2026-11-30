"""Verify public-only build oracles, equivalent implementations and negative fixtures with Calc."""
import argparse
import hashlib
import json
import re
import shutil
import tempfile
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path
from collections import defaultdict
from openpyxl import Workbook, load_workbook

from audit_sources import reconstruct
from filings import plan_and_peers, read_ledger
from reference import BRIDGE_INPUTS, CHART_TO_KEY, FACILITY_INPUTS, add_name
from dcf_gate import MEMOS, submit
from grade import CROSSCHECK, PHASE_FILES, combine_phases, evaluate_batch, run_soffice_recalc


def find_otm_row(ws_cap):
    quote = None
    for r in range(1, ws_cap.max_row + 1):
        if ws_cap.cell(row=r, column=1).value == "Market quote (EUR)":
            quote = float(ws_cap.cell(row=r, column=2).value)
            break
    for r in range(1, ws_cap.max_row + 1):
        lbl = ws_cap.cell(row=r, column=1).value
        if isinstance(lbl, str) and lbl.startswith("Tranche "):
            strike = float(ws_cap.cell(row=r, column=3).value)
            if quote is not None and strike > quote:
                return r
    raise ValueError("No OTM option tranche found in Capital sheet")


def build_alt_layout_workbook(task: Path, out_path: Path):
    """Build a valid DCF workbook with a completely different layout & equivalent formulas."""
    pub = task / "environment/data"
    d, _, _ = reconstruct(pub)
    s = d["scalar"]
    series = d["series"]

    wb = Workbook()
    # Only the four editable assumptions live on Inputs.
    ws_in = wb.active
    ws_in.title = "Inputs"
    ws_in["A3"], ws_in["B3"] = "Scenario", s["scenario"]
    ws_in["A4"], ws_in["B4"] = "price_multiplier", s["price_multiplier"]
    ws_in["A5"], ws_in["B5"] = "dso_shift", s["dso_shift"]
    ws_in["A6"], ws_in["B6"] = "risk_free", s["risk_free"]

    # Completely different helper sheet names & coordinates
    ws_ops = wb.create_sheet("Ops_Budget")
    ws_cap = wb.create_sheet("WACC_TSM")
    ws_st = wb.create_sheet("Statements")
    ws_dcf = wb.create_sheet("DCF")

    # Store non-editable scalar assumptions on WACC_TSM (not on Inputs!)
    ws_cap["A2"], ws_cap["B2"] = "ERP", s["erp"]
    ws_cap["A3"], ws_cap["B3"] = "DebtWeight", s["debt_weight"]
    ws_cap["A4"], ws_cap["B4"] = "DebtCost", s["debt_cost"]
    ws_cap["A5"], ws_cap["B5"] = "TaxRate", s["tax_rate"]
    ws_cap["A6"], ws_cap["B6"] = "GrowthG", s["g"]
    ws_cap["A7"], ws_cap["B7"] = "ExitMult", s["exit_multiple"]
    ws_cap["A8"], ws_cap["B8"] = "DepRate", s["dep_rate"]
    for row, key in enumerate(FACILITY_INPUTS, 32):
        ws_cap[f"A{row}"], ws_cap[f"B{row}"] = key, s[key]
    for name, addr in (("TermGrowth","B6"), ("ExitMultiple","B7"), ("TSMIncremental","B22")):
        add_name(wb, name, "'WACC_TSM'!$B$" + addr[1:])
    for row, measure, control in ((10, "price", "B4"), (11, "dso", "B5")):
        ws_ops[f"A{row}"] = s["bear_" + measure + "_delta"]
        ws_ops[f"B{row}"] = s["bull_" + measure + "_delta"]
        ws_ops[f"C{row}"] = f"=Inputs!{control}+IF(Inputs!B3=3,B{row},IF(Inputs!B3=1,A{row},0))"

    # Peer unlevering table in columns D:H of WACC_TSM
    _,peers=plan_and_peers(pub)
    for i, rec in enumerate(peers, start=2):
        ws_cap[f"D{i}"] = rec["peer"]
        ws_cap[f"E{i}"] = float(rec["observed_equity_beta"])
        ws_cap[f"F{i}"] = float(rec["net_debt_to_equity_x"])
        ws_cap[f"G{i}"] = float(rec["statutory_tax_pct"]) / 100.0
        ws_cap[f"H{i}"] = f"=E{i}/(1+(1-G{i})*F{i})"
    peer_end = 1 + len(peers)
    # Compute capital metrics on WACC_TSM and cross-link into DCF!B12:B15
    ws_cap["B11"] = f"=MEDIAN(H2:H{peer_end})"
    ws_cap["B12"] = "=B11*(1+(1-B5)*B3/(1-B3))"

    note = (pub / "treasury_note.md").read_text()
    basic = float(re.search(r"outstanding:\s*([\d.]+)\s*shares", note).group(1)) / 1e6
    quote = float(re.search(r"quote:\s*EUR\s*([\d.]+)", note).group(1))
    opts = re.findall(r"([\d.]+)\s*options at EUR\s*([\d.]+)", note)
    ws_cap["B14"] = basic
    ws_cap["B15"] = quote
    for i, (cnt, stk) in enumerate(opts, start=17):
        ws_cap[f"A{i}"] = float(cnt) / 1e6
        ws_cap[f"B{i}"] = float(stk.rstrip("."))
        # Equivalent IF formula instead of MAX(0, ...)
        ws_cap[f"C{i}"] = f"=IF(B{i}<$B$15,A{i}*(1-B{i}/$B$15),0)"
    opt_end = 16 + len(opts)
    ws_cap["B22"] = f"=SUM(C17:C{opt_end})"
    ws_cap["B23"] = "=B14+B22"

    # Put annual drivers in Ops_Budget rows 2..6 (transposed vs reference!)
    drv_keys = ["A", "B", "C", "unit_price", "cogs_pct", "opex_fixed", "capex_pct", "dso", "dio", "dpo", "repay", "fx_fwd"]
    for t in range(5):
        r = 2 + t
        ws_ops.cell(r, 1, 2026 + t)
        for j, k in enumerate(drv_keys, start=2):
            ws_ops.cell(r, j, series[k][t])

    # Statements years
    for j, y in enumerate(range(2025, 2031), start=2):
        ws_st.cell(3, j, y)

    ledger = wb.create_sheet("Ledger")
    for col, label in enumerate(("Scale/divisor", "Site", "source_ref", "EUR_millions", "Account", "native_amount", "FX factor to EUR"), 1):
        ledger.cell(10, col, label)
    row_refs = defaultdict(list)
    idx = 11
    for site in ("North", "South"):
        entries = read_ledger(pub, site)
        amounts = {code: amount for code, amount, *_ in entries}
        for code, native, scale, factor, cite in reversed(entries):
            if cite.endswith("#N03-N04"):
                ledger[f"H{idx}"] = float(native + amounts["2112"])
                ledger[f"I{idx}"] = float(amounts["2112"])
                native = f"=H{idx}-I{idx}"
            elif cite.split("#")[-1] in ("IS02", "IS03", "IS04", "IS05", "IS06"):
                native = -native
            values = [scale, site, cite, f"=ABS(F{idx})/A{idx}*G{idx}", code, native, float(factor)]
            for col, value in enumerate(values, 1):
                ledger.cell(idx, col, value)
            row_refs[CHART_TO_KEY[code]].append(f"Ledger!D{idx}")
            idx += 1
    ws_st["B34"] = "=0"
    ws_st["B36"] = ws_st["B37"] = "=WACC_TSM!B32"
    ws_st["B4"] = s["opening_units"]
    for row_num, key in [
        (6, "revenue"), (7, "cogs"), (8, "opex"), (9, "da"), (11, "interest"),
        (12, "tax"), (14, "ar"), (15, "inv"), (16, "ap"), (19, "ppe"),
        (20, "debt"), (22, "cash"), (23, "equity"),
    ]:
        ws_st[f"B{row_num}"] = "=" + "+".join(row_refs[key])
    ws_st["B10"] = "=B6-B7-B8-B9"
    ws_st["B13"] = "=B10-B11-B12"
    ws_st["B17"] = "=B14+B15-B16"
    ws_st["B24"] = "=B22+B14+B15+B19"
    ws_st["B25"] = "=B16+B20+B23"

    # Forecast columns C..G using DIFFERENT equivalent Excel formulas + numeric Row 8!
    for t in range(5):
        col = "CDEFG"[t]
        prev = "BCDEF"[t]
        orow = 2 + t
        A, B, C = f"Ops_Budget!B{orow}", f"Ops_Budget!C{orow}", f"Ops_Budget!D{orow}"
        P, CG, CP, DSO, DIO, DPO, REP = (
            f"Ops_Budget!E{orow}", f"Ops_Budget!F{orow}", f"Ops_Budget!H{orow}",
            f"Ops_Budget!I{orow}", f"Ops_Budget!J{orow}", f"Ops_Budget!K{orow}", f"Ops_Budget!L{orow}",
        )
        u = f"{prev}4"
        end = f"{col}4"
        op = {
            "saas": (f"{u}-{u}*{B}+{A}", f"0.5*({u}+{end})*(1+{C})"),
            "foundry": (f"{u}+{A}", f"IF({end}<{B},{end},{B})*{C}"),
            "orders": (f"{u}+{A}-{col}5", f"{u}*{B}+{A}*{C}"),
            "storage": (f"{u}*(1-{B})+MIN({A},IF({C}-{u}*(1-{B})>0,{C}-{u}*(1-{B}),0))", f"{u}*(1-{B})+0.5*({end}-{u}*(1-{B}))"),
            "fleet": (f"{u}*(1-{B})+{A}", f"({u}*(1-{B})+0.5*{A})*{C}"),
            "license": (f"{u}*{B}+{A}", f"{u}*{B}+{A}*(0.5+{C})"),
            "mine": (f"IF({u}+{A}>{B},{u}+{A}-{B},0)", f"({u}+{A}-{end})*{C}"),
            "retail": (f"{u}*(1-{B})+{A}", f"{u}*(1-{B})+{A}*{C}"),
            "royalty": (f"{u}+{A}", f"MAX(0.9*{u},MIN({end},{B})+IF({end}>{B},{end}-{B},0)*{C})"),
            "returns": (f"{u}*(1-{B})+{A}", f"{u}*(1-{B})+0.5*{A}-0.4*{u}*{C}"),
        }[d["slug"]]

        ws_st[f"{col}4"] = "=" + op[0]
        ws_st[f"{col}5"] = "=" + op[1]
        fx = ("/" if d["currency"] == "USD" else "*") + f"Ops_Budget!M{orow}"
        ws_st[f"{col}6"] = f"={col}5*{P}{fx}*Ops_Budget!$C$10"
        ws_st[f"{col}7"] = f"={col}6*{CG}"
        # Deliberately put exogenous fixed opex as a PLAIN NUMERIC VALUE (not a formula!)
        ws_st[f"{col}8"] = series["opex_fixed"][t]
        ws_st[f"{col}18"] = f"={col}6*{CP}"
        ws_st[f"{col}9"] = f"=WACC_TSM!$B$8*({prev}19+0.5*{col}18)"
        ws_st[f"{col}10"] = f"={col}6-{col}7-{col}8-{col}9"
        ws_st[f"{col}21"] = f"=IF({prev}20<{REP},{prev}20,{REP})"
        ws_st[f"{col}20"] = f"={prev}20-{col}21"
        ws_st[f"{col}11"] = (f"=({prev}34+{prev}20)*WACC_TSM!B4+{prev}34*WACC_TSM!B36"
                              f"+(WACC_TSM!B35-{prev}34)*WACC_TSM!B37")
        for pool, taxrow, income in ((36,12,f"({col}10-{col}11)"), (37,30,f"{col}10")):
            used = f"IF({col}3<=WACC_TSM!B34,MIN({prev}{pool},MAX(0,{income})*WACC_TSM!B33),0)"
            ws_st[f"{col}{taxrow}"] = f"=(MAX(0,{income})-{used})*WACC_TSM!B5"
            ws_st[f"{col}{pool}"] = f"=IF({col}3<WACC_TSM!B34,{prev}{pool}+MAX(0,-{income})-{used},0)"
        ws_st[f"{col}13"] = f"={col}10-{col}11-{col}12"
        ws_st[f"{col}14"] = f"={col}6*({DSO}+Ops_Budget!$C$11)/365"
        ws_st[f"{col}15"] = f"={col}7*{DIO}/365"
        ws_st[f"{col}16"] = f"={col}7*{DPO}/365"
        ws_st[f"{col}17"] = f"={col}14+{col}15-{col}16"
        ws_st[f"{col}19"] = f"={prev}19+{col}18-{col}9"
        ws_st[f"{col}31"] = f"={col}17-{prev}17"
        ws_st[f"{col}26"] = f"={col}13+{col}9-{col}31"
        ws_st[f"{col}27"] = f"=-{col}18"
        ws_st[f"{col}34"] = (f"=MAX(0,MIN(WACC_TSM!B35,{prev}34+WACC_TSM!B38+WACC_TSM!B25"
                              f"-{prev}22-{col}26-{col}27+{col}21))")
        ws_st[f"{col}35"] = f"={col}34-{prev}34"
        ws_st[f"{col}28"] = f"={col}35-{col}21"
        ws_st[f"{col}29"] = f"={col}26+{col}27+{col}28"
        ws_st[f"{col}22"] = f"={prev}22+{col}29"
        ws_st[f"{col}23"] = f"={prev}23+{col}13"
        ws_st[f"{col}24"] = f"={col}22+{col}14+{col}15+{col}19"
        ws_st[f"{col}25"] = f"={col}16+{col}20+{col}34+{col}23"
        ws_st[f"{col}32"] = f"={col}10-{col}30+{col}9-{col}18-{col}31"
        exp = (t + 0.5) if d["timing"] == "midyear" else (t + 1)
        ws_st[f"{col}33"] = f"={col}32/((1+DCF!$B$4)^{exp})"

    # DCF sheet: cross-link B12:B15 from WACC_TSM (tests recursive computation tracing!)
    ws_dcf["B14"] = "=WACC_TSM!B11"
    ws_dcf["B12"] = "=WACC_TSM!B12"
    ws_dcf["B15"] = "=TSMIncremental"
    for r, key in enumerate(BRIDGE_INPUTS, 25):
        ws_cap[f"A{r}"], ws_cap[f"B{r}"] = key, s[key]
    ws_cap["B30"] = "=Statements!B22-B25+B26-Statements!B20-B27-B28"
    ws_cap["A30"] = "Equity adjustment treating note as debt"
    ws_dcf["B16"] = "=IF(B7+WACC_TSM!B30>WACC_TSM!B29*WACC_TSM!B23,WACC_TSM!B28/WACC_TSM!B29,0)"
    ws_dcf["B13"] = "=WACC_TSM!B23+B16"
    ws_dcf["B4"] = "=(Inputs!$B$6+B12*WACC_TSM!$B$2)*(1-WACC_TSM!$B$3)+WACC_TSM!$B$4*(1-WACC_TSM!$B$5)*WACC_TSM!$B$3"
    ws_dcf["B5"] = (
        "=Statements!G32*(1+WACC_TSM!$B$6)/(B4-WACC_TSM!$B$6)"
        if d["terminal"] == "perpetuity"
        else "=(Statements!G10+Statements!G9)*WACC_TSM!$B$7"
    )
    ws_dcf["B6"] = "=B5/((1+B4)^5)"
    if d["finite_life"]:
        ws_dcf["B5"] = ws_dcf["B6"] = "=0"
    ws_dcf["B7"] = "=Statements!C33+Statements!D33+Statements!E33+Statements!F33+Statements!G33+B6"
    ws_dcf["B8"] = "=B7+WACC_TSM!B30+B16*WACC_TSM!B29"
    ws_dcf["B9"] = "=B8/B13"
    ws_dcf["D4"] = "Sensitivity (EUR/sh)"
    growth = d["terminal"] == "perpetuity"
    for i, col in enumerate("EFGHI"):
        row = i + 5
        ws_dcf[f"D{row}"] = f"=B4+({i}-2)*0.005"
        offset = (i-2) * (.005 if growth else .5)
        ws_dcf[col+"4"] = ("=TermGrowth" if growth else "=ExitMultiple") + (f"{offset:+g}" if offset else "")
    for row in range(5, 10):
        rate = f"$D{row}"
        flows = f"NPV({rate},Statements!$C$32:$G$32)"
        if d["timing"] == "midyear":
            flows += f"*(1+{rate})^0.5"
        for col in "EFGHI":
            param = col + "$4"
            tv = (f"Statements!$G$32*(1+{param})/({rate}-{param})" if growth else
                  f"{param}*(Statements!$G$9+Statements!$G$10)")
            if d["finite_life"]:
                tv = f"IF(Statements!$G$4>0,{tv},0)"
            pre = f"({flows}+({tv})/(1+{rate})^5+WACC_TSM!$B$30)"
            # Above the strike the converted price lies between strike and debt-case
            # price; below the strike the debt-case price is the smaller of the two.
            ws_dcf[f"{col}{row}"] = (f"=MIN({pre}/WACC_TSM!$B$23,({pre}+WACC_TSM!$B$28)"
                                     "/(WACC_TSM!$B$23+WACC_TSM!$B$28/WACC_TSM!$B$29))")

    wb.save(out_path)


def build_negatives(task, spec, ref, tp):
    """Phase 1 controls inherited from the original four-pillar acceptance suite."""
    dep_bug_path = tp / "single_dep_bug.xlsx"
    w_bug = load_workbook(ref)
    dep_sheet = w_bug["FixedAssets" if "FixedAssets" in w_bug else "Statements"]
    for idx_c, col_c in enumerate("CDEFG"):
        prev_c = "BCDEF"[idx_c]
        dep_sheet[f"{col_c}9"] = f"=Inputs!$B$16*Statements!{prev_c}19+Statements!{col_c}18/2"
    w_bug.save(dep_bug_path)
    w_bug.close()

    staged_paths = {"single_dep_bug": dep_bug_path}
    formula_neg_modes = ["terminal", "fake_formula", "alias_hardcode", "zero_mul_cheat",
                         "magic_number_cheat", "scenario_dead", "matrix_hardcoded", "wrong_source"] + (
        ["itm_filter"] if "B15" in spec["base"]["DCF"] else []
    )
    for mode in formula_neg_modes:
        p = tp / f"{mode}.xlsx"
        if mode in ("magic_number_cheat", "scenario_dead", "matrix_hardcoded", "wrong_source"):
            w = load_workbook(ref)
            if mode == "magic_number_cheat":
                for col in "CDEFG":
                    for row in (12, 30):
                        cell = w["Tax" if "Tax" in w else "Statements"][f"{col}{row}"]
                        cell.value = cell.value.replace("Inputs!$B$11", str(spec["scalar"]["tax_rate"]))
            elif mode == "scenario_dead":
                w["Inputs"]["B17"] = "=B4"
                w["Inputs"]["B18"] = "=B5"
            elif mode == "matrix_hardcoded":
                for addr, value in spec["base"]["Sensitivity"].items():
                    w["DCF"][addr] = value
            else:
                w["Ledger"]["G4"] = "Superseded filing#IS01"
            w.save(p)
            w.close()
        elif mode == "terminal":
            w = load_workbook(ref)
            w["DCF"]["B6"] = "=B5/(1+B4)^4"
            w.save(p)
            w.close()
        elif mode == "fake_formula":
            w = load_workbook(ref)
            for cell in ("B12", "B13", "B14", "B15"):
                if cell in spec["base"]["DCF"]:
                    w["DCF"][cell] = f"={spec['base']['DCF'][cell]}"
            w.save(p)
            w.close()
        elif mode == "alias_hardcode":
            w = load_workbook(ref)
            helper = w.create_sheet("Helper")
            for idx, cell in enumerate(("B12", "B13", "B14", "B15"), start=1):
                if cell in spec["base"]["DCF"]:
                    helper[f"A{idx}"] = spec["base"]["DCF"][cell]
                    w["DCF"][cell] = f"=Helper!A{idx}"
            w.save(p)
            w.close()
        elif mode == "zero_mul_cheat":
            w = load_workbook(ref)
            for col_c in "CDEFG":
                for row_r in (4, 5):
                    addr = f"{col_c}{row_r}"
                    w["Statements"][addr] = f"={spec['base']['Statements'][addr]}+0*Inputs!$B$4"
            for cell in ("B12", "B13", "B14", "B15"):
                if cell in spec["base"]["DCF"]:
                    w["DCF"][cell] = f"={spec['base']['DCF'][cell]}+0*Inputs!$B$4"
            w.save(p)
            w.close()
        elif mode == "itm_filter":
            w = load_workbook(ref)
            otm_r = find_otm_row(w["Capital"])
            quote_r = next(
                r for r in range(1, w["Capital"].max_row + 1) if w["Capital"].cell(row=r, column=1).value == "Market quote (EUR)"
            )
            w["Capital"][f"D{otm_r}"] = f"=B{otm_r}*(1-C{otm_r}/$B${quote_r})"
            w.save(p)
            w.close()
        staged_paths[mode] = p


    return staged_paths


def alternate_later_phases(temp, task):
    p1, p2, p3 = (temp / name for name in PHASE_FILES)
    case, _, _ = reconstruct(task / "environment/data", phase=3)
    revision = case["phase2"]
    w = load_workbook(p1)
    schedule = w["Ops_Budget"]
    for addr in ("I3", "I4"):
        schedule[addr].value += revision["dso_bump_fy27_28"]
    schedule["N2"] = revision["capex_add_fy26"]
    capex = w["Statements"]["C18"]
    capex.value = f"={schedule.title}!N2+(" + capex.value[1:] + ")"
    w.save(p2)
    w.close()
    w = load_workbook(p2)
    g, multiple = ("TermGrowth", "ExitMultiple")
    terminal = (f"{multiple}*SUM(Statements!G9:G10)" if case["complementary"] == "exit EBITDA"
                else f"(1+{g})/(B4-{g})*Statements!G32")
    if case["finite_life"]:
        terminal = f"IF(Statements!G4>0,{terminal},0)"
    pre, tsm, face, strike = "B20+WACC_TSM!B30", "WACC_TSM!B23", "WACC_TSM!B28", "WACC_TSM!B29"
    w["DCF"]["B25"] = f"=IF(({pre})>{tsm}*{strike},{face}/{strike},0)"
    for r, formula in enumerate((terminal, "B18*(1+B4)^(-5)", "B19+SUM(Statements!C33:G33)",
        f"{pre}+B25*{strike}", f"B21/({tsm}+B25)", "(B9+B22)/2", "IF(B9=0,0,B22/B9-1)"), 18):
        w["DCF"][f"B{r}"] = "=" + formula
    if case["finite_life"]:
        for addr in ("B18", "B19", "B24"):
            w["DCF"][addr] = "=0"
    w.save(p3)
    w.close()


def eval_task(task, full_negatives_waves=0):
    spec = json.loads((task / "tests/answers.json").read_text())
    phases = [spec["phases"][f"phase{i}"] for i in (1, 2, 3)]
    refs = [task / "solution" / name for name in PHASE_FILES]
    task_number = int(task.name.split("-")[1])
    full = task_number == 1 or task_number <= 10 * full_negatives_waves
    with tempfile.TemporaryDirectory() as tmp:
        temp = Path(tmp)
        trial = temp / "work"
        snapshots = trial / "deliverables"
        snapshots.mkdir(parents=True)
        public = trial / "data"
        shutil.copytree(task / "environment/data", public)
        events = []
        memos = []
        for i, ref in enumerate(refs, 1):
            payload = ref.read_bytes()
            assert [f for f in MEMOS if (public / ("mentor_"+f)).exists()] == list(MEMOS[:i-1])
            memo_name = f"phase{i}_ic_memo.md"
            ic_memo = (task / "solution" / memo_name).read_bytes()
            reply = submit(i, payload, snapshots, public, task / "environment/mentor_memos", trial/"output.xlsx", ic_memo)
            assert (snapshots / memo_name).read_bytes() == ic_memo and not (snapshots / memo_name).stat().st_mode & 0o222
            memos.append((snapshots / memo_name).read_text())
            if i < 3:
                assert reply == (public / ("mentor_"+MEMOS[i-1])).read_text()
            assert not (snapshots / ref.name).stat().st_mode & 0o222
            events.append(dict(phase=i, snapshot=ref.name, sha256=hashlib.sha256(payload).hexdigest(),
                               ic_memo=memo_name, ic_memo_sha256=hashlib.sha256(ic_memo).hexdigest(),
                               released_memo=MEMOS[i-1] if i < 3 else None))
        assert (trial / "output.xlsx").read_bytes() == refs[2].read_bytes()
        def oracle_calc(src, out):
            run_soffice_recalc(src, out)
            shutil.copyfile(out / "p1__base.xlsx", temp / "calculated.xlsx")
        tags = [f"p{i}__" for i in (1, 2, 3)]
        evaluations = evaluate_batch(dict(zip(tags, zip([snapshots / p.name for p in refs], phases))), oracle_calc)
        baseline = [evaluations[t] for t in tags]
        oracle = combine_phases(baseline, spec, refs[2].read_bytes() == (task/"solution/reference.xlsx").read_bytes(), memos)
        assert oracle["pass_strict"] and oracle["reward"] == 1, (task.name, oracle)
        result = {"oracle_local": oracle, "submissions": events, "negative": {}}
        fixtures = build_negatives(task, phases[0], refs[0], temp) if full else {}
        build_alt_layout_workbook(task, temp / PHASE_FILES[0])
        w = load_workbook(temp / "calculated.xlsx", data_only=True)
        if full:
            fixtures["frozen"] = temp / "frozen.xlsx"
            w.save(fixtures["frozen"])
        w.close()
        alternate_later_phases(temp, task)
        cases = {name: (1, path) for name, path in fixtures.items()}
        errors = ["restricted_cash_included", "minority_book_used", "convertible_not_switched"] if full else []
        if spec["finite_life"]:
            errors.append("finite_mine_fake_tv")
        for name in errors:
            w = load_workbook(refs[0])
            if name == "restricted_cash_included":
                w["DCF"]["B10"].value += "+Inputs!$B$32"
            elif name == "minority_book_used":
                w["Inputs"]["B34"] = spec["scalar"]["minority_book"]
            elif name == "convertible_not_switched":
                w["DCF"]["B16"] = "=IF(Inputs!$B$35>0,0,Inputs!$B$35)"
            else:
                w["DCF"]["B5"] = "=Statements!G32*(1+Inputs!$B$12)/(B4-Inputs!$B$12)"
            path = temp / (name + ".xlsx")
            w.save(path)
            w.close()
            cases[name] = (1, path)
        if full:
            cases["phase2_ignored"] = (2, refs[0])
        for name, phase in (("phase2_capex_hardcoded", 2), ("phase2_broke_structure", 2),
                            ("phase3_overwrote_primary", 3), ("phase3_static_crosscheck", 3),
                            ("phase2_dropped_name", 2), ("phase2_shifted_row", 2), ("mine_fake_crosscheck", 3)):
            if name == "mine_fake_crosscheck":
                if not spec["finite_life"]:
                    continue
            elif not full:
                continue
            w = load_workbook(refs[phase-1])
            if name == "phase2_capex_hardcoded":
                capex = w["Statements"]["C18"]
                capex.value = capex.value.replace("Inputs!$B$19", str(phases[1]["phase2_params"]["capex_add_fy26"]))
            elif name == "phase2_broke_structure":
                del w["Ledger"]
            elif name == "phase2_dropped_name":
                del w.defined_names["PriceMultiplier"]
            elif name == "phase2_shifted_row":
                w["Statements"].insert_rows(34)
            elif name == "mine_fake_crosscheck":
                w["DCF"]["B18"] = "=SUM(Statements!G9:G10)*Inputs!B13"
            elif name == "phase3_overwrote_primary":
                for row in range(5, 10):
                    w["DCF"][f"B{row}"] = f"=B{row+13}"
            else:
                for addr in CROSSCHECK:
                    w["DCF"][addr] = phases[2]["base"]["DCF"][addr]
            path = temp / (name + ".xlsx")
            w.save(path)
            w.close()
            cases[name] = (phase, path)
        # Exercise each economic mistake on a case where it changes the output.
        macro_errors = (["closing_spot_for_income", "uncapped_nol", "unshielded_fcff",
                         "no_revolver", "book_weight", "euribor", "legacy_coupon",
                         "effective_tax", "constant_decimal", "constant_arithmetic"] if full else [])
        treasury = (public / "treasury_note.md").read_text()
        if "1 EUR = X USD" in treasury and (full or task_number == 2):
            macro_errors.append("reversed_usd_forward")
        st = phases[0]["base"]["Statements"]
        expiry = spec["scalar"]["nol_expiry_fy"]
        if expiry == 2028 and (full or task_number <= 10) and (
                st["D37"] > sum(max(0, st[c+"10"]) for c in "EF") * spec["scalar"]["nol_cap_pct"]):
            macro_errors.append("nol_used_in_fy2030")
        for name in macro_errors:
            w = load_workbook(refs[0])
            inputs, statements = w["Inputs"], w["Statements"]
            if name == "reversed_usd_forward":
                for col in "CDEFG":
                    statements[col+"6"].value = statements[col+"6"].value.replace("/Inputs!", "*Inputs!")
            elif name == "closing_spot_for_income":
                for row in w["Ledger"].iter_rows(min_row=4):
                    if row[0].value == "South" and row[8].value == "=Inputs!$B$44":
                        row[8].value = "=Inputs!$B$45"
            elif name == "uncapped_nol":
                inputs["B38"] = 1
            elif name == "nol_used_in_fy2030":
                inputs["B39"] = 2030
            elif name == "unshielded_fcff":
                for col in "CDEFG":
                    statements[col+"30"] = f"=MAX(0,{col}10)*Inputs!$B$11"
            elif name == "no_revolver":
                inputs["B40"] = 0
            elif name in ("constant_decimal", "constant_arithmetic"):
                w["DCF"]["B15"] = "=7.43" if name == "constant_decimal" else "=5732.126/1000"
            else:
                addr, pattern, divisor = {
                    "book_weight": ("B9", r"book debt weight was ([\d.]+)%", 100),
                    "euribor": ("B6", r"Euribor was ([\d.]+) bp", 10000),
                    "legacy_coupon": ("B10", r"coupon of ([\d.]+) bp", 10000),
                    "effective_tax": ("B11", r"effective tax rate to ([\d.]+)%", 100),
                }[name]
                inputs[addr] = float(re.search(pattern, treasury)[1]) / divisor
            path = temp / (name + ".xlsx")
            w.save(path)
            w.close()
            cases[name] = (1, path)
        jobs = {name+"__": (path, phases[phase-1]) for name, (phase, path) in cases.items()}
        jobs.update({f"alt{i}__": (temp / name, phases[i-1]) for i, name in enumerate(PHASE_FILES, 1)})
        # Every distinct workbook and probe goes through Calc. Shared unmodified
        # snapshots reuse the oracle evaluation in the corresponding engagement.
        tested = {}
        # Bound Calc's process memory when many damaged-workbook controls share a task.
        job_items = list(jobs.items())
        for start in range(0, len(job_items), 4):
            tested.update(evaluate_batch(dict(job_items[start:start+4]),
                                         lambda src, out: run_soffice_recalc(src, out, timeout=240)))
        for tag, (evaluation, state) in tested.items():
            assert state is not None, (task.name, tag, evaluation.get("reason"))
        alt = combine_phases([tested[f"alt{i}__"] for i in (1, 2, 3)], spec, memos=memos)
        assert alt["pass_strict"] and alt["reward"] == 1, (task.name, alt)
        result["alt_layout"] = alt
        stale = combine_phases(baseline, spec, memos=[memos[0]] * 3)
        assert stale["phase_scores"]["phase1"] == 1 and not stale["pass_strict"]
        assert all(stale["phases"][f"phase{i}"]["memo_factor"] < 1 for i in (2, 3))
        result["negative"]["stale_ic_memo"] = stale
        for name, (phase, _) in cases.items():
            combo = baseline.copy()
            combo[phase-1] = tested[name+"__"]
            report = combine_phases(combo, spec, memos=memos)
            detail = report["phases"][f"phase{phase}"]
            assert not report["pass_strict"] and report["reward"] < 1 and not detail["pass_strict"], (task.name, name, detail)
            if name in ("magic_number_cheat", "zero_mul_cheat", "phase3_static_crosscheck"):
                assert detail["formula_ratio"] < 1, (task.name, name)
            if name == "phase2_capex_hardcoded":
                assert any(x[0] == "FY2026 editable CapEx increment" for x in detail["examples"]["controls"])
            if name == "phase2_broke_structure":
                assert not detail["p1_to_p2_gate"]["worksheets"]
            if name == "phase2_ignored":
                assert not detail["p1_to_p2_gate"]["fy26_capex_revision"]
            if name == "convertible_not_switched":
                assert detail["groups"]["scenarios"][0] < detail["groups"]["scenarios"][1]
            if name == "phase3_overwrote_primary":
                check = "retained_primary_formulas"
                assert not detail["p2_to_p3_gate"][check]
            if name == "single_dep_bug":
                assert detail["groups"]["ties"] == [30, 30] and detail["groups"]["ties_shock"] == [60, 60]
                # Incorrect depreciation can keep the note on one side of the
                # strike during a shock. The schedules must still be live.
                assert detail["groups"]["forecast"][0] < detail["groups"]["forecast"][1]
                assert 0 < detail["reward"] < 1, (task.name, name, detail)
            # Store detailed diagnostics for the changed phase; the other phases
            # reuse the task's already recorded oracle snapshots.
            result["negative"][name] = dict(reward=report["reward"], pass_strict=report["pass_strict"],
                phase_scores=report["phase_scores"], changed_phase=phase, details=detail)
    print(f"checked {task.name}: three-phase oracle, equivalent submission and {len(result['negative'])} negatives", flush=True)
    return task.name, result


def export_oracle_trajectories(result: dict, out_dir: Path):
    if out_dir.exists():
        shutil.rmtree(out_dir)
    for task_name, entry in sorted(result.items()):
        tdir = out_dir / task_name
        (tdir / "verifier").mkdir(parents=True, exist_ok=True)
        (tdir / "agent").mkdir(parents=True, exist_ok=True)
        good = entry["oracle_local"]
        (tdir / "verifier/details.json").write_text(json.dumps(good, indent=2, ensure_ascii=False) + "\n")
        (tdir / "verifier/reward.txt").write_text(f"{good['reward']}\n")
        (tdir / "agent/trajectory.json").write_text(
            json.dumps(
                {
                    "model": "oracle",
                    "agent": "oracle (three reference submissions)",
                    "task": task_name,
                    "delivered": True,
                    "turns": 3,
                    "phase_scores": good["phase_scores"],
                    "submissions": entry["submissions"],
                    "input_tokens": 0,
                    "output_tokens": 0,
                    "total_tokens": 0,
                    "reward": good["reward"],
                    "pass_strict": good["pass_strict"],
                },
                indent=2,
                ensure_ascii=False,
            )
            + "\n"
        )


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path, nargs="?", default=root.parent / "DCFEval")
    parser.add_argument("report", type=Path, nargs="?", default=root.parent / "results/acceptance.json")
    parser.add_argument("trajectories", type=Path, nargs="?", default=root.parent / "trajectories/oracle")
    parser.add_argument("--full-negatives-waves", type=int, default=0, help="Repeat the full negative suite for this many ten-task waves")
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()
    if args.full_negatives_waves < 0 or args.workers < 1:
        parser.error("Expected nonnegative waves and positive workers")
    target = args.target
    tasks = sorted(target.glob("dcf-*"))
    assert len(tasks) >= 10, f"expected >=10 tasks in {target}, got {len(tasks)}"
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        result = dict(ex.map(partial(eval_task, full_negatives_waves=args.full_negatives_waves), tasks))
    dest = args.report
    dest.parent.mkdir(exist_ok=True, parents=True)
    dest.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    export_oracle_trajectories(result, args.trajectories)
    for key, entry in result.items():
        print(key, "oracle", entry["oracle_local"]["reward"],
              "counterexamples", {m:r["reward"] for m,r in entry["negative"].items()})
