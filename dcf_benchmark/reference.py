"""Pure-Python openpyxl dynamic formula reference workbook builder.

In raw Harbor mode, ALL numeric inputs, schedules, and assumptions are parsed strictly from the
public source exhibits in `environment/data/` — zero reliance on private `canonical.json` —
making `reference.xlsx` + LibreOffice a genuinely independent verification path against `model.py`.
"""
import re
import shutil
import sys
from datetime import datetime
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
from openpyxl import Workbook, load_workbook
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.writer.excel import ExcelWriter
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

from audit_sources import reconstruct, read_revision, read_review
from dcf_gate import PHASE_FILES
from filings import read_ledger, plan_and_peers
from model import calculate, ROWS
from grade import memo_values, render_memo

NF_NUM = '#,##0.00;(#,##0.00);"-"'
NF_PCT = "0.00%"
NF_MULT = '0.00"x"'
HEADER_FILL = PatternFill("solid", fgColor="20485E")
SUB_FILL = PatternFill("solid", fgColor="E4EEF1")
FONT_BODY = Font(name="Arial", size=10)
FONT_BOLD = Font(name="Arial", size=10, bold=True)
FONT_TITLE = Font(name="Arial", size=14, bold=True, color="20485E")
FONT_HEADER = Font(name="Arial", size=10, bold=True, color="FFFFFF")
FONT_INPUT = Font(name="Arial", size=10, color="1646A0")

SCALAR_ORDER = [
    "price_multiplier",
    "dso_shift",
    "risk_free",
    "beta",
    "erp",
    "debt_weight",
    "debt_cost",
    "tax_rate",
    "g",
    "exit_multiple",
    "shares",
    "opening_units",
    "dep_rate",
]

SERIES_ORDER = ["A", "B", "C", "unit_price", "cogs_pct", "opex_fixed", "capex_pct", "dso", "dio", "dpo", "repay"]

BRIDGE_INPUTS = ("restricted_cash", "associates_fv", "minority_fv", "conv_face", "conv_price")


def terminal_formula(case, expression):
    return f"IF(Statements!$G$4<=0,0,{expression})" if case["finite_life"] else expression


def convertible_shares(ev):
    return f"IF(({ev}+$B$10-Inputs!$B$35)/$B$17>Inputs!$B$36,Inputs!$B$35/Inputs!$B$36,0)"


def equity_formula(ev, incremental):
    return f"{ev}+$B$10-IF({incremental}>0,0,Inputs!$B$35)"

FACILITY_INPUTS = ("nol_open", "nol_cap_pct", "nol_expiry_fy", "rev_limit", "rev_spread", "rev_fee", "min_cash")


def add_name(wb, name, target):
    entry = DefinedName(name, attr_text=target)
    if hasattr(wb.defined_names, "add"):
        wb.defined_names.add(entry)
    else:
        wb.defined_names.append(entry)

CHART_TO_KEY = {
    "4100": "revenue",
    "5105": "cogs",
    "6202": "opex",
    "6710": "da",
    "7102": "interest",
    "7900": "tax",
    "1210": "ar",
    "1320": "inv",
    "2315": "ap",
    "1520": "ppe",
    "2112": "debt",
    "2710": "debt",
    "1015": "cash",
    "3105": "equity",
}


def style_sheet(ws, max_row, max_col):
    ws.views.sheetView[0].showGridLines = False
    ws.column_dimensions["A"].width = 34
    for col_idx in range(2, max_col + 1):
        ws.column_dimensions[get_column_letter(col_idx)].width = 16
    for r in range(1, max_row + 1):
        for c in range(1, max_col + 1):
            cell = ws.cell(row=r, column=c)
            cell.font = FONT_BODY
            if r >= 4 and c >= 2:
                cell.number_format = NF_NUM
    ws["A1"].font = FONT_TITLE
    for c in range(1, max_col + 1):
        cell = ws.cell(row=3, column=c)
        cell.fill = HEADER_FILL
        cell.font = FONT_HEADER


def save_workbook(wb, path):
    """Give identical generated models stable OOXML properties, ZIP dates and hashes."""
    epoch = (1980, 1, 1, 0, 0, 0)
    wb.properties.created = wb.properties.modified = datetime(*epoch)
    buffer = BytesIO()
    ExcelWriter(wb, ZipFile(buffer, "w", ZIP_DEFLATED)).save()
    with ZipFile(buffer) as source, ZipFile(path, "w") as dest:
        for name in sorted(source.namelist()):
            dest.writestr(ZipInfo(name, epoch), source.read(name), compress_type=ZIP_DEFLATED)


def build_task_workbook(root: Path):
    pub = root / "environment/data"
    d, _, _ = reconstruct(pub)
    ops = (pub / "operations_memo.md").read_text().splitlines()
    first_year = next(line for line in ops if re.match(r"FY20\d\d:", line))
    d["driver_labels"] = {key: re.search(r"[:;]\s*([^:;]+?)\s*\(" + key + r"\)\s*=", first_year)[1]
                          for key in "ABC"}

    wb = Workbook()
    ws_dcf = wb.active
    ws_dcf.title = "DCF"
    ws_stmt = wb.create_sheet("Statements")
    ws_in = wb.create_sheet("Inputs")
    ws_led = wb.create_sheet("Ledger")

    style_sheet(ws_dcf, 16, 9)
    style_sheet(ws_stmt, 42, 7)
    style_sheet(ws_in, 47, 7)
    style_sheet(ws_led, 31, 9)

    ws_dcf["A1"] = "Enterprise valuation"
    ws_dcf["A3"], ws_dcf["B3"] = "As of FY2025 close", "EUR millions"

    ws_stmt["A1"] = "Operating and financial forecast"
    for j, val in enumerate(["EUR millions, except units", 2025, 2026, 2027, 2028, 2029, 2030], start=1):
        cell = ws_stmt.cell(row=3, column=j, value=val)
        if j >= 2:
            cell.number_format = "0"

    ws_in["A1"] = "Forecast assumptions"
    ws_in["A3"], ws_in["B3"] = "Scenario (1 Bear, 2 Base, 3 Bull)", d["scalar"]["scenario"]
    ws_in["B3"].fill = PatternFill(fill_type=None)
    ws_in["B3"].font = FONT_INPUT
    ws_in["B3"].number_format = "0"

    # Inputs scalar block: Inputs!B4:B6 MUST be price_multiplier, dso_shift, risk_free
    sc_keys = SCALAR_ORDER
    series_keys = SERIES_ORDER
    for idx, k in enumerate(sc_keys):
        r = 4 + idx
        ws_in.cell(row=r, column=1, value=k)
        c = ws_in.cell(row=r, column=2, value=d["scalar"][k])
        c.font = FONT_INPUT
        if r == 4:
            c.number_format = NF_MULT
        elif r in (6, 8, 9, 10, 11, 12, 16):
            c.number_format = NF_PCT

    def inp_ref(key):
        return f"Inputs!$B${4 + sc_keys.index(key)}"

    for row, key in enumerate(BRIDGE_INPUTS, 32):
        ws_in.cell(row, 1, key)
        ws_in.cell(row, 2, d["scalar"][key]).font = FONT_INPUT

    for row, key in enumerate(FACILITY_INPUTS, 37):
        ws_in.cell(row, 1, key)
        ws_in.cell(row, 2, d["scalar"][key]).font = FONT_INPUT
    for row, key in ((44, "fx_fy25_avg"), (45, "fx_fy25_close")):
        ws_in.cell(row, 1, key)
        ws_in.cell(row, 2, d["scalar"][key])
    ws_in["A46"] = "Forward FX quote"
    for col, rate in enumerate(d["series"]["fx_fwd"], 3):
        ws_in.cell(46, col, rate)
    add_name(wb, "PriceMultiplier", "'Inputs'!$B$4")
    add_name(wb, "EquityValue", "'DCF'!$B$8")
    for row, measure, control in ((17, "price", "B4"), (18, "dso", "B5")):
        ws_in[f"A{row}"] = f"Effective {measure}"
        ws_in[f"B{row}"] = f"={control}+IF($B$3=1,E{row},IF($B$3=3,G{row},0))"
        for label, col, scenario in (("D", "E", "bear"), ("F", "G", "bull")):
            ws_in[f"{label}{row}"] = f"{scenario.title()} {measure} delta"
            ws_in[f"{col}{row}"] = d["scalar"][f"{scenario}_{measure}_delta"]

    for j, val in enumerate(["Forecast driver", "Unit / basis", 2026, 2027, 2028, 2029, 2030], start=1):
        cell = ws_in.cell(row=20, column=j, value=val)
        cell.fill = HEADER_FILL
        cell.font = FONT_HEADER
        if j >= 3:
            cell.number_format = "0"
    ws_in.column_dimensions["B"].width = 25
    for idx, k in enumerate(series_keys):
        r = 21 + idx
        ws_in.cell(row=r, column=1, value=k)
        ws_in.cell(row=r, column=2, value=d["driver_labels"].get(k, ""))
        for j, val in enumerate(d["series"][k], start=3):
            ws_in.cell(row=r, column=j, value=val)

    account_cells = {}
    ws_led["A1"] = "FY2025 subsidiary filings"
    for col, label in enumerate(("Site", "Account", "Mapped key", "Native amount", "Scale",
                                 "EUR millions", "Filing reference", "FX factor to EUR", "Quoted FX rate"), 1):
        ws_led.cell(3, col, label)
    row_idx = 4
    for site in ("North", "South"):
        for acct, amount, scale, _, cite in read_ledger(pub, site):
            key = CHART_TO_KEY[acct]
            quote = 1 if site == "North" else "=Inputs!$B$" + ("44" if acct in ("4100","5105","6202","6710","7102","7900") else "45")
            factor = f"=1/I{row_idx}" if site == "South" and d["currency"] == "USD" else f"=I{row_idx}"
            values = [site, acct, key, float(amount), scale, f"=D{row_idx}*H{row_idx}/E{row_idx}", cite, factor, quote]
            for col, value in enumerate(values, 1):
                ws_led.cell(row_idx, col, value)
            account_cells.setdefault(key, []).append(f"Ledger!F{row_idx}")
            row_idx += 1
    ws_led.column_dimensions["G"].width = 40

    ws_cap = wb.create_sheet("Capital")
    _,peer_rows=plan_and_peers(pub)
    note_text = (pub / "treasury_note.md").read_text()
    basic_shares = float(re.search(r"outstanding:\s*([\d.]+)\s*shares", note_text).group(1))
    mkt_quote = float(re.search(r"quote:\s*EUR\s*([\d.]+)", note_text).group(1))
    opt_matches = re.findall(r"([\d.]+)\s*options at EUR\s*([\d.]+)", note_text)

    last_peer_row = 3 + len(peer_rows)
    basic_row = last_peer_row + 3
    quote_row = basic_row + 1
    opt_hdr_row = quote_row + 2
    opt_start = opt_hdr_row + 1
    opt_end = opt_start + len(opt_matches) - 1

    style_sheet(ws_cap, opt_end + 2, 5)
    ws_cap["A1"] = "Capital and dilution"
    for j, h in enumerate(["FY2025 peer", "Equity beta", "D/E", "Tax rate", "Asset beta"], start=1):
        ws_cap.cell(row=3, column=j, value=h)
    for idx, rec in enumerate(peer_rows):
        r = 4 + idx
        ws_cap.cell(row=r, column=1, value=rec["peer"])
        ws_cap.cell(row=r, column=2, value=float(rec["observed_equity_beta"]))
        ws_cap.cell(row=r, column=3, value=float(rec["net_debt_to_equity_x"]))
        tax_cell = ws_cap.cell(row=r, column=4, value=float(rec["statutory_tax_pct"]) / 100.0)
        tax_cell.number_format = NF_PCT
        ws_cap.cell(row=r, column=5, value=f"=B{r}/(1+(1-D{r})*C{r})")

    ws_cap.cell(row=basic_row, column=1, value="Basic shares (millions)")
    ws_cap.cell(row=basic_row, column=2, value=basic_shares / 1e6)
    ws_cap.cell(row=quote_row, column=1, value="Market quote (EUR)")
    ws_cap.cell(row=quote_row, column=2, value=mkt_quote)

    for j, h in enumerate(["Option tranche", "Count (millions)", "Strike (EUR)", "Incremental shares"], start=1):
        cell = ws_cap.cell(row=opt_hdr_row, column=j, value=h)
        cell.fill = HEADER_FILL
        cell.font = FONT_HEADER
    for idx, (cnt_str, stk_str) in enumerate(opt_matches):
        r = opt_start + idx
        ws_cap.cell(row=r, column=1, value=f"Tranche {idx + 1}")
        ws_cap.cell(row=r, column=2, value=float(cnt_str) / 1e6)
        ws_cap.cell(row=r, column=3, value=float(stk_str.rstrip(".")))
        ws_cap.cell(row=r, column=4, value=f"=MAX(0,1-C{r}/$B${quote_row})*B{r}")

    for j, label in enumerate(
        ["Relevered equity beta", "Diluted shares (millions)", "Median asset beta", "TSM incremental shares"]
    ):
        ws_dcf.cell(row=12 + j, column=1, value=label)

    ws_dcf["B14"] = f"=MEDIAN(Capital!E4:E{last_peer_row})"
    ws_dcf["B12"] = f"=B14*(1+(1-{inp_ref('tax_rate')})*{inp_ref('debt_weight')}/(1-{inp_ref('debt_weight')}))"
    ws_dcf["B15"] = f"=SUM(Capital!D{opt_start}:D{opt_end})"
    ws_dcf["B17"] = f"=Capital!B{basic_row}+B15"

    ws_in[f"B{4 + sc_keys.index('beta')}"] = "=DCF!B12"
    ws_in[f"B{4 + sc_keys.index('shares')}"] = "=DCF!B17"

    ws_dcf["A10"], ws_dcf["B10"] = "Bridge before convertible (EUR m)", "=Statements!$B$22-Inputs!$B$32+Inputs!$B$33-Statements!$B$20-Inputs!$B$34"
    ws_dcf["A16"], ws_dcf["B16"] = "Convertible incremental shares", "=" + convertible_shares("B7")
    ws_dcf["A17"] = "Pre-conversion diluted shares"
    ws_dcf["B13"] = "=B17+B16"

    for row, label in ROWS.items():
        ws_stmt.cell(row, 1, label)
    for row, label in enumerate(("Earnings before tax", "Levered NOL used", "Unlevered NOL used",
                                 "Cash above floor before revolver"), 39):
        ws_stmt.cell(row, 1, label)
    ws_stmt["B34"] = "=0"
    ws_stmt["B36"] = ws_stmt["B37"] = "=Inputs!$B$37"

    hist_map = {
        6: "revenue",
        7: "cogs",
        8: "opex",
        9: "da",
        11: "interest",
        12: "tax",
        14: "ar",
        15: "inv",
        16: "ap",
        19: "ppe",
        20: "debt",
        22: "cash",
        23: "equity",
    }
    for row_num, key in hist_map.items():
        ws_stmt[f"B{row_num}"] = "=" + "+".join(account_cells[key])

    ws_stmt["B4"] = "=" + inp_ref("opening_units")
    ws_stmt["B10"] = "=B6-B7-B8-B9"
    ws_stmt["B13"] = "=B10-B11-B12"
    ws_stmt["B17"] = "=B14+B15-B16"
    ws_stmt["B24"] = "=B22+B14+B15+B19"
    ws_stmt["B25"] = "=B16+B20+B34+B23"

    for t in range(5):
        col = "CDEFG"[t]
        prev = "BCDEF"[t]

        def q(r):
            return f"{col}{r}"

        def p(r):
            return f"{prev}{r}"

        def dr(k):
            return f"Inputs!{col}{21 + series_keys.index(k)}"

        a, b, c = dr("A"), dr("B"), dr("C")
        u = p(4)
        old = f"{u}*(1-{b})"
        end = q(4)

        op_formulas = {
            "saas": (f"{old}+{a}", f"({u}+{end})/2*(1+{c})"),
            "foundry": (f"{u}+{a}", f"MIN({end},{b})*{c}"),
            "orders": (f"{u}+{a}-{q(5)}", f"{u}*{b}+{a}*{c}"),
            "storage": (f"{old}+MIN({a},MAX(0,{c}-{old}))", f"{old}+({end}-{old})/2"),
            "fleet": (f"{old}+{a}", f"({old}+{a}/2)*{c}"),
            "license": (f"{u}*{b}+{a}", f"{u}*{b}+{a}/2+{a}*{c}"),
            "mine": (f"MAX(0,{u}+{a}-{b})", f"({u}+{a}-{end})*{c}"),
            "retail": (f"{old}+{a}", f"{old}+{a}*{c}"),
            "royalty": (f"{u}+{a}", f"MAX({u}*0.9,MIN({end},{b})+MAX(0,{end}-{b})*{c})"),
            "returns": (f"{old}+{a}", f"{old}+{a}/2-{c}*{u}*0.4"),
        }[d["slug"]]

        mid_adj = "-0.5" if d["timing"] == "midyear" else ""
        fx_op = "/" if d["currency"] == "USD" else "*"
        formulas = {
            4: op_formulas[0],
            5: op_formulas[1],
            6: f"{q(5)}*{dr('unit_price')}{fx_op}Inputs!{col}46*Inputs!$B$17",
            7: f"{q(6)}*{dr('cogs_pct')}",
            8: dr("opex_fixed"),
            9: f"({p(19)}+{q(18)}/2)*{inp_ref('dep_rate')}",
            10: f"{q(6)}-SUM({q(7)}:{q(9)})",
            11: f"{p(20)}*Inputs!$B$10+{p(34)}*(Inputs!$B$10+Inputs!$B$41)+(Inputs!$B$40-{p(34)})*Inputs!$B$42",
            12: f"(MAX(0,{q(39)})-{q(40)})*{inp_ref('tax_rate')}",
            13: f"{q(10)}-{q(11)}-{q(12)}",
            14: f"{q(6)}*({dr('dso')}+Inputs!$B$18)/365",
            15: f"{q(7)}*{dr('dio')}/365",
            16: f"{q(7)}*{dr('dpo')}/365",
            17: f"{q(14)}+{q(15)}-{q(16)}",
            18: f"{q(6)}*{dr('capex_pct')}",
            19: f"{p(19)}+{q(18)}-{q(9)}",
            20: f"{p(20)}-{q(21)}",
            21: f"MIN({p(20)},{dr('repay')})",
            22: f"{p(22)}+{q(29)}",
            23: f"{p(23)}+{q(13)}",
            24: f"{q(14)}+{q(15)}+{q(19)}+{q(22)}",
            25: f"{q(16)}+{q(20)}+{q(34)}+{q(23)}",
            26: f"{q(13)}+{q(9)}-{q(31)}",
            27: f"-{q(18)}",
            28: f"-{q(21)}+{q(35)}",
            29: f"SUM({q(26)}:{q(28)})",
            30: f"(MAX(0,{q(10)})-{q(41)})*{inp_ref('tax_rate')}",
            31: f"{q(17)}-{p(17)}",
            32: f"{q(10)}-{q(30)}+{q(9)}-{q(18)}-{q(31)}",
            34: f"{p(34)}+{q(35)}",
            35: f"IF({q(42)}<0,MIN(Inputs!$B$40-{p(34)},-{q(42)}),-MIN({p(34)},{q(42)}))",
            36: f"IF({q(3)}>=Inputs!$B$39,0,{p(36)}-{q(40)}+MAX(0,-{q(39)}))",
            37: f"IF({q(3)}>=Inputs!$B$39,0,{p(37)}-{q(41)}+MAX(0,-{q(10)}))",
            39: f"{q(10)}-{q(11)}",
            40: f"IF({q(3)}>Inputs!$B$39,0,MIN({p(36)},Inputs!$B$38*MAX(0,{q(39)})))",
            41: f"IF({q(3)}>Inputs!$B$39,0,MIN({p(37)},Inputs!$B$38*MAX(0,{q(10)})))",
            42: f"{p(22)}+{q(26)}+{q(27)}-{q(21)}-Inputs!$B$32-Inputs!$B$43",
            33: f"{q(32)}/(1+DCF!$B$4)^({col}3-$B$3{mid_adj})",
        }
        for row_num, expr in formulas.items():
            ws_stmt[f"{col}{row_num}"] = "=" + expr

    dcf_labels = [
        "WACC",
        "Terminal value (FY2030 close)",
        "PV of terminal value",
        "Enterprise value",
        "Equity value",
        "Value per diluted share (EUR)",
    ]
    for idx, label in enumerate(dcf_labels):
        ws_dcf.cell(row=4 + idx, column=1, value=label)

    ke_expr = f"{inp_ref('risk_free')}+{inp_ref('beta')}*{inp_ref('erp')}"
    tv_expr = (
        f"Statements!G32*(1+{inp_ref('g')})/(B4-{inp_ref('g')})"
        if d["terminal"] == "perpetuity"
        else f"(Statements!G10+Statements!G9)*{inp_ref('exit_multiple')}"
    )
    dcf_formulas = [
        f"({ke_expr})*(1-{inp_ref('debt_weight')})+{inp_ref('debt_cost')}*(1-{inp_ref('tax_rate')})*{inp_ref('debt_weight')}",
        terminal_formula(d, tv_expr),
        "B5/(1+B4)^5",
        "SUM(Statements!C33:G33)+B6",
        equity_formula("B7", "B16"),
        "B8/B13",
    ]
    for idx, expr in enumerate(dcf_formulas):
        ws_dcf[f"B{4 + idx}"] = "=" + expr
    ws_dcf["B4"].number_format = NF_PCT
    growth = d["terminal"] == "perpetuity"
    ws_dcf["D4"] = "Sensitivity (EUR/sh)"
    ws_dcf.column_dimensions["D"].width = 23
    for index, step in enumerate(range(-2, 3)):
        row, col = 5 + index, "EFGHI"[index]
        rate_offset = f"{step * 0.005:+g}" if step else ""
        param_offset = (f"{step * (0.005 if growth else 0.5):+g}" if step else "")
        ws_dcf[f"D{row}"] = "=$B$4" + rate_offset
        ws_dcf[f"D{row}"].number_format = NF_PCT
        ws_dcf[f"{col}4"] = "=" + inp_ref("g" if growth else "exit_multiple") + param_offset
        ws_dcf[f"{col}4"].number_format = NF_PCT if growth else NF_MULT
    for row in range(5, 10):
        rate = f"$D{row}"
        pv = "+".join(f"Statements!${year}$32/(1+{rate})^{exponent:g}"
                      for exponent, year in zip((t - (0.5 if d["timing"] == "midyear" else 0)
                                                  for t in range(1, 6)), "CDEFG"))
        for col in "EFGHI":
            param = f"{col}$4"
            tv = (f"Statements!$G$32*(1+{param})/({rate}-{param})" if growth else
                  f"(Statements!$G$10+Statements!$G$9)*{param}")
            ev = f"({pv}+{terminal_formula(d, tv)}/(1+{rate})^5)"
            # Each grid point has its own conversion decision, independent of B16.
            inc_cell = f"{col}{row+24}"
            ws_dcf[inc_cell] = "=" + convertible_shares(ev)
            ws_dcf[f"{col}{row}"] = f"=({equity_formula(ev, inc_cell)})/($B$17+{inc_cell})"
    ws_dcf["D28"] = "Sensitivity convertible shares (millions)"
    for r in (7, 8, 9):
        ws_dcf[f"A{r}"].font = FONT_BOLD
        ws_dcf[f"B{r}"].font = FONT_BOLD

    for rr in (6, 10, 13, 17, 24, 25, 29, 32, 33):
        for c_idx in range(1, 8):
            ws_stmt.cell(row=rr, column=c_idx).fill = SUB_FILL
    ws_stmt.freeze_panes = "A4"

    out_path = root / "solution" / PHASE_FILES[0]
    save_workbook(wb, out_path)
    print(f"built {root.name} -> {out_path}")


def evolve(root):
    folder = root / "solution"
    memos = root / "environment/mentor_memos"
    revision = read_revision(memos)
    wb = load_workbook(folder / PHASE_FILES[0])
    inputs = wb["Inputs"]
    inputs["A19"], inputs["B19"] = "FY2026 compliance CapEx (EUR m)", revision["capex_add_fy26"]
    inputs["B19"].font = FONT_INPUT
    for addr in ("D28", "E28"):
        inputs[addr].value += revision["dso_bump_fy27_28"]
    capex = wb["FixedAssets" if "FixedAssets" in wb.sheetnames else "Statements"]["C18"]
    capex.value += "+Inputs!$B$19"
    save_workbook(wb, folder / PHASE_FILES[1])
    wb.close()

    wb = load_workbook(folder / PHASE_FILES[1])
    case, _, _ = reconstruct(root / "environment/data")
    method = read_review(memos, case["terminal"])
    tv = ("(Statements!G10+Statements!G9)*Inputs!$B$13" if method == "exit EBITDA" else
          "Statements!G32*(1+Inputs!$B$12)/(B4-Inputs!$B$12)")
    ws = wb["DCF"]
    for row, (label, formula) in enumerate((
        ("Complementary terminal value", terminal_formula(case, tv)), ("PV of complementary terminal", "B18/(1+B4)^5"),
        ("Cross-check enterprise value", "SUM(Statements!C33:G33)+B19"),
        ("Cross-check equity value", equity_formula("B20", "B25")),
        ("Cross-check value per share", "B21/(B17+B25)"), ("Midpoint value per share", "AVERAGE(B9,B22)"),
        ("Spread vs primary", "IF(B9=0,0,(B22-B9)/B9)"),
        ("Cross-check convertible shares", convertible_shares("B20"))), 18):
        ws[f"A{row}"] = label
        ws[f"B{row}"] = "=" + formula
        ws[f"B{row}"].number_format = NF_PCT if row == 24 else NF_NUM
    save_workbook(wb, folder / PHASE_FILES[2])
    wb.close()
    shutil.copyfile(folder / PHASE_FILES[2], folder / "reference.xlsx")
    for phase in (1, 2, 3):
        public_case, _, _ = reconstruct(root / "environment/data", phase)
        states = [calculate(public_case, {"scenario": i}, phase)["DCF"] for i in (2, 1, 3)]
        (folder / f"phase{phase}_ic_memo.md").write_text(render_memo(memo_values(phase, *states)))


def main(target_dir: Path):
    for task in sorted(target_dir.glob("dcf-*")):
        if task.is_dir():
            build_task_workbook(task)
            evolve(task)


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("DCFEval"))
