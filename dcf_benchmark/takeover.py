"""Generate a functioning inherited analyst model, its previous version, and the repair contract."""
import json
from copy import copy
from openpyxl import load_workbook
from openpyxl.formula import Tokenizer
from openpyxl.workbook.defined_name import DefinedName

from grade import defined_name_entries
from reference import save_workbook
from dcf_gate import PHASE_FILES

# Three assignments per wave. Rotate industry mechanisms between successive waves.
SETS = ((2,5,9),(1,4,8),(3,6,10),(2,7,9),(1,5,8),(3,6,10))
BUGS = (
    ("WorkingCapital",14,"=Statements!{c}6*(Inputs!{c}28+Inputs!$B$18)/360"),
    ("Debt",11,"=Statements!{p}20*Inputs!$B$10"),
    ("FixedAssets",9,"=(Statements!{p}19+Statements!{c}18)*Inputs!$B$16"),
    ("CashFlow",26,"=Statements!{c}13+Statements!{c}9+Statements!{c}31"),
    ("Tax",30,"=MAX(0,Statements!{c}10-Statements!{c}11)*Inputs!$B$11"),
    ("Discounting",33,"=Statements!{c}32/(1+DCF!$B$4)^(Statements!{c}3-Statements!$B$3+0.5)"),
)
SCHEDULES = {"Operations":(4,5,6),"Margins":(7,8,10),"FixedAssets":(9,18,19),
             "Debt":(11,20,21),"Tax":(12,30),"WorkingCapital":(14,15,16,17,31),
             "CashFlow":(26,27,28,29,32),"BalanceSheet":(22,23,24,25),"Discounting":(33,)}
TASK_CONTRACT = """
## Inherited analyst model
Open prior_model.xlsx, update its previous close from the two signed filings, replace its Q3 draft assumptions with the signed CFO and treasury assumptions, and save the repaired working copy as /work/model.xlsx. Preserve all 15 tabs, their order and visibility, named ranges and report labels. Retain unaffected formulas, inputs and links. Correct the faulty formulas on their owning schedules. Equivalent formulas and changes to display formatting or column width are acceptable. The existing Ledger rows specify the site and line item. Update their native amounts and source references from the current filings. Deliver an editable model that recalculates after subsequent input changes.
"""


def case_index(name):
    return int(name.split("-")[1])-1


def is_takeover(name):
    idx=case_index(name)
    return idx%10+1 in SETS[(idx//10)%len(SETS)]


def qualify(formula):
    """Move a calculation out of Statements without changing any cell dependency."""
    tokens=Tokenizer(formula).items
    return "="+''.join("Statements!"+t.value if t.type=="OPERAND" and t.subtype=="RANGE" and "!" not in t.value else t.value for t in tokens)


def add_name(wb,name,dest):
    definition=DefinedName(name,attr_text=dest)
    if hasattr(wb.defined_names,"add"):
        wb.defined_names.add(definition)
    else:
        wb.defined_names.append(definition)


def install(task, all_takeover=False):
    if not (all_takeover or is_takeover(task.name)): return
    phase1 = task / "solution" / PHASE_FILES[0]
    wb=load_workbook(phase1)
    st=wb["Statements"]
    for name,rows in SCHEDULES.items():
        ws=wb.create_sheet(name)
        ws["A1"]=name+" | analyst schedule"
        ws.column_dimensions["A"].width=37
        ws.freeze_panes="C4"
        for col in "BCDEFG":
            ws[col+"3"]=f"=Statements!{col}3"
            ws.column_dimensions[col].width=15
        for row in rows:
            ws[f"A{row}"]=st[f"A{row}"].value
            for col in "CDEFG":
                addr=col+str(row)
                ws[addr]=qualify(st[addr].value)
                ws[addr]._style=copy(st[addr]._style)
                st[addr]=f"={name}!{addr}"
    check=wb.create_sheet("Checks")
    check["A1"]="Forecast reconciliation | zero indicates agreement"
    check.merge_cells("A1:G1")
    check.column_dimensions["A"].width=38
    for row,label in enumerate(("Assets less liabilities and equity","Cash roll-forward difference","FCFF bridge difference"),4):
        check.cell(row,1,label)
    for c,p in zip("CDEFG","BCDEF"):
        check[c+"3"]=f"=Statements!{c}3"
        check[c+"4"]=f"=Statements!{c}24-Statements!{c}25"
        check[c+"5"]=f"=Statements!{c}22-Statements!{p}22-Statements!{c}29"
        check[c+"6"]=f"=Statements!{c}32-Statements!{c}10+Statements!{c}30-Statements!{c}9+Statements!{c}18+Statements!{c}31"
    wb["Discounting"].sheet_state="hidden"
    add_name(wb,"PriceMultiplier","'Inputs'!$B$4")
    add_name(wb,"EquityValue","'DCF'!$B$8")
    save_workbook(wb, phase1)
    idx=case_index(task.name)
    slots=SETS[(idx//10)%len(SETS)]
    variant = ((idx//10*3 + slots.index(idx%10+1)) if is_takeover(task.name) else idx) % len(BUGS)
    sheet,row,wrong=BUGS[variant]
    addresses = [f"{c}{row}" for c in "CDEFG"]
    for addr, col, prev in zip(addresses, "CDEFG", "BCDEF"):
        wb[sheet][addr] = wrong.format(c=col, p=prev)
    # A second internal error affects the valuation bridge, independent of the first.
    bridge="B6" if variant%2==0 else "B8"
    wb["DCF"][bridge]="=B5/(1+B4)^4.5" if bridge=="B6" else "=B7+Statements!B22-Statements!C20"
    for k,value in {"B3":1,"B4":0.97,"B5":-2,"B6":round(wb["Inputs"]["B6"].value-0.004,6)}.items():
        wb["Inputs"][k]=value
    editable={"Inputs":["B3","B4","B5","B6"],"DCF":[bridge],sheet:addresses,"Ledger":[]}
    for r in range(4,32):
        # Stale native amounts from the old close must be replaced using disclosures.
        # Do not provide the new numeric history or the amended references.
        wb["Ledger"][f"D{r}"]=round(wb["Ledger"][f"D{r}"].value*(0.88+((r*7+idx)%13)/100),3)
        wb["Ledger"][f"G{r}"]="Prior close"
        editable["Ledger"].extend([f"D{r}",f"G{r}"])
    starter=task/"environment/data/prior_model.xlsx"
    contract = {"sheets": [[ws.title, ws.sheet_state] for ws in wb.worksheets],
                "defined_names": defined_name_entries(wb), "editable": editable,
                "preserved_labels": [], "unaffected_formulas": []}
    for ws in wb.worksheets:
        for cells in ws.iter_rows():
            for cell in cells:
                if cell.value is None or cell.coordinate in editable.get(ws.title, ()):
                    continue
                if cell.data_type == "s" and (cell.row in (1, 3) or cell.column == 1):
                    contract["preserved_labels"].append([ws.title, cell.coordinate, cell.value])
                if cell.data_type == "f" and (ws.title in SCHEDULES or ws.title == "Checks"):
                    contract["unaffected_formulas"].append([ws.title, cell.coordinate])
    save_workbook(wb, starter)
    wb.close()
    # Apply the public corrections to the actual starter, preserving unrelated cells.
    repaired = load_workbook(starter)
    signed = load_workbook(phase1)
    for name, cells in editable.items():
        for addr in cells:
            repaired[name][addr] = signed[name][addr].value
    save_workbook(repaired, phase1)
    repaired.close()
    signed.close()
    spec_path=task/"tests/answers.json"
    spec=json.loads(spec_path.read_text())
    spec["inherited"]=contract
    for phase in spec["phases"].values():
        phase["inherited"] = contract
    spec_path.write_text(json.dumps(spec,indent=2)+"\n")
