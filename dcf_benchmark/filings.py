"""Synthetic annual filings and signed source documents."""
import csv
import random
import re
from decimal import Decimal


# Captions are terms as reported by the subsidiaries. No standardized ledger is public.
LINES = {
    "4100": ("IS01", "Customer billings"),
    "5105": ("IS02", "Direct fulfilment costs"),
    "6202": ("IS03", "Selling and administration"),
    "6710": ("IS04", "Depreciation"),
    "7102": ("IS05", "Finance expense"),
    "7900": ("IS06", "Current tax expense"),
    "1210": ("BS01", "Customer receivables"),
    "1320": ("BS02", "Merchandise on hand"),
    "2315": ("BS03", "Trade creditors"),
    "1520": ("BS04", "Operating plant, net"),
    "1015": ("BS05", "Cash at bank"),
    "3105": ("BS06", "Closing book capital"),
    "2112": ("N04", "Facility payable within one year"),
    "2710": ("N03-N04", "Non-current facility"),
}
BUDGET_FIELDS = ("cash_cost_pct_of_sales", "fixed_expense_EUR_thousands", "investment_pct_of_sales",
                 "collection_days", "stock_days", "supplier_days", "debt_amort_EUR_thousands")
PEER_FIELDS = ("peer", "observed_equity_beta", "net_debt_to_equity_x", "statutory_tax_pct")


PUBLIC_FILES = {"north_annual_report.txt", "south_annual_report.txt", "operations_memo.md",
                "budget_approval.txt", "treasury_note.md", "peer_research.txt",
                "board_governance_update.txt", "esg_highlights_2025.txt"}


def fx_terms(pub):
    text = (pub / "treasury_note.md").read_text()
    currency = re.search(r"South's functional currency is (USD|GBP)", text)[1]
    quote = "1 EUR = X USD" if currency == "USD" else "1 GBP = Y EUR"
    if quote not in text:
        raise ValueError("Missing FX quote convention")
    def rate(label):
        return Decimal(re.search(re.escape(label) + r": (\d+\.\d+)", text)[1])
    return currency, rate("FY2025 average spot"), rate("FY2025 closing spot"), [
        rate(f"FY{year} forward") for year in range(2026, 2031)]


def fx_factor(site, ref, terms):
    if site == "North":
        return Decimal(1)
    currency, average, close, _ = terms
    rate = average if ref.startswith("IS") or ref == "N01" else close
    return 1 / rate if currency == "USD" else rate


def overhaul(pub, company, seed):
    rng = random.Random(seed)
    evidence = {}
    fx = fx_terms(pub)
    for site in ("North", "South"):
        slug = site.lower()
        local = pub / (slug + "_close.csv")
        with local.open() as stream:
            rows = list(csv.DictReader(stream))
        field = next(f for f in rows[0] if f.startswith("amount_"))
        source = {r["account"]: Decimal(r[field]) for r in rows if r["status"]=="POSTED"}
        scale = 1000
        def show(n):
            v = format(abs(n), ",f")
            if "." in v:
                v = v.rstrip("0").rstrip(".")
            if site=="South":
                v = v.translate(str.maketrans({",":" ", ".":","}))
            return "(" + v + ")" if n < 0 else v

        filename = slug + "_annual_report.txt"
        lines = [f"{company} | {site} subsidiary | FY2025 annual financial report",
                 "Statement release dated 28 February 2026. Calendar-year accounts.",
                 ("Presentation currency: thousands of EUR. Commas group thousands; dot is decimal."
                  if site=="North" else f"Presentation currency: thousands of {fx[0]}. Spaces group thousands; comma is decimal."),
                 "Profit or loss expenses are shown in parentheses. Cost schedules use expense magnitudes.",
                 "Each comparative is FY2024. Flows span twelve months. Balances are at 31 December.",
                 "Use the signed amendment in note N01 for billings. Debt in BS07 is the total facility.", ""]
        prev = {k: (v * Decimal(rng.randint(850, 1120)) / 1000).quantize(Decimal("0.001"))
                for k, v in sorted(source.items())}
        assets = ("1015", "1210", "1320", "1520")
        liabilities = ("2315", "2112", "2710")
        clearing = source["2399"]
        assert sum(source[k] for k in assets) == sum(source[k] for k in liabilities) + source["3105"] + clearing
        prev_clearing = (clearing * Decimal("0.95")).quantize(Decimal("0.001"))
        prev["3105"] = sum(prev[k] for k in assets) - sum(prev[k] for k in liabilities) - prev_clearing
        bill_before = source["4100"] + Decimal(scale)*Decimal("0.37")
        for heading,prefix in (("Statement of profit or loss","IS"),("Statement of financial position","BS")):
            lines.append(heading)
            for k,(ref,caption) in LINES.items():
                if not ref.startswith(prefix): continue
                amount = bill_before if k=="4100" else source[k]
                sign = -1 if ref.startswith("IS") and k!="4100" else 1
                lines.append(f"[{ref}] {caption}. FY2024 comparative {show(sign*prev[k])}. FY2025 reported {show(sign*amount)}.")
            if prefix=="BS":
                lines.append(f"[BS07] Borrowings, current and non-current together. FY2024 comparative {show(prev['2112']+prev['2710'])}. FY2025 reported {show(source['2112']+source['2710'])}.")
                lines.append(f"[BS08] Interoffice clearing {'payable' if clearing>=0 else 'receivable'}. FY2024 comparative {show(abs(prev_clearing))}. FY2025 reported {show(abs(clearing))}. Eliminated on group consolidation.")
            lines.append("")
        lines += ["Notes and subsequent amendment",
                  f"[N01] Signed amendment, 14 March 2026. For FY2025, replace IS01 with {show(source['4100'])}. Do not add both releases.",
                  f"[N03] Audited facility principal outstanding at 31 December 2025 totals {show(source['2112']+source['2710'])}.",
                  f"[N04] Included in N03, the principal due within the next twelve months is {show(source['2112'])}.",
                  "The remainder of N03 is non-current. Both portions bear interest. Trade creditors exclude the facility.",
                  "The group treasury note separately reconciles restricted cash and non-operating claims. BS05 includes all cash at bank, including restricted deposits.",
                  f"[M01] Prior unsigned credit proposal: projected new facility {show(source['2112']*2)}. It was never drawn.",
                  f"[M02] A non-recurring settlement gain of {show(Decimal(scale)*Decimal('0.24'))} was excluded from the operating lines presented above. The closing balance sheet already reflects its settlement."]
        (pub/filename).write_text("\n".join(lines)+"\n")
        local.unlink()
        for k,(ref,_) in LINES.items():
            cite=filename+"#"+("N01" if k=="4100" else ref)
            factor = fx_factor(site, ref, fx)
            evidence[cite] = [float(source[k]), scale, float(factor), float(source[k] * factor / scale)]

    def convert_csv(name, dest, heading, render):
        file = pub/name
        with file.open() as stream: rows = list(csv.DictReader(stream))
        rng.shuffle(rows)
        (pub/dest).write_text(heading+"\n\n"+"\n".join(render(r) for r in rows)+"\n")
        file.unlink()
    convert_csv("finance_budget.csv","budget_approval.txt","Board minutes | Approved operating plan",
                lambda r: f"For FY{r['fy']} the approved expense is EUR {r['fixed_expense_EUR_thousands']} thousand. Cash costs absorb {r['cash_cost_pct_of_sales']}% of sales and investment absorbs {r['investment_pct_of_sales']}%. Collect in {r['collection_days']} days, hold stock for {r['stock_days']} days and pay suppliers in {r['supplier_days']} days. Scheduled principal is EUR {r['debt_amort_EUR_thousands']} thousand.")
    convert_csv("peer_set.csv","peer_research.txt","Treasury research | Market observations",
                lambda r: f"{r['peer']} reports an observed equity beta of {r['observed_equity_beta']}. Net debt/equity is {r['net_debt_to_equity_x']}x and the statutory tax rate is {r['statutory_tax_pct']}%.")
    (pub / "board_governance_update.txt").write_text(
        f"{company} | Governance committee, FY2025\nThe board held 8 meetings. Attendance was 96%. "
        f"The remuneration register records EUR {rng.randint(120, 240)},000 in annual director fees, "
        "included in reported administration costs. No change to the approved budget was proposed.\n")
    (pub / "esg_highlights_2025.txt").write_text(
        f"{company} | Sustainability review, FY2025\nAverage headcount was {rng.randint(420, 950)}. "
        f"Operational carbon intensity was {rng.randint(12, 29)} tonnes CO2e per EUR million of revenue. "
        "Figures use the sustainability reporting perimeter.\n")
    return evidence


def read_ledger(pub, site):
    """Extract FY2025 values using filing hierarchy, units and maturity note."""
    name=site.lower()+"_annual_report.txt"
    text=(pub/name).read_text()
    scale = 1000
    if "currency: thousands of " not in text:
        raise ValueError(f"Unexpected filing scale: {name}")
    fx = fx_terms(pub)
    notes=dict(re.findall(r'^\[([^\]]+)\] (.+)$',text,re.M))
    def amount(note, phrase):
        value=re.search(re.escape(phrase)+r' (\(?[\d,. ]+\)?)\.',notes[note])[1].strip("() ")
        value=value.replace(",","") if site=="North" else value.replace(" ","").replace(",",".")
        return Decimal(value)
    result=[]
    for code,(ref,_) in LINES.items():
        if code=="4100":
            ref="N01"; v=amount(ref,"replace IS01 with")
        elif code in ("2112","2710"):
            current=amount("N04","next twelve months is")
            v=current if code=="2112" else amount("N03","2025 totals")-current
        else:
            v=amount(ref,"FY2025 reported")
        result.append((code, v, scale, fx_factor(site, ref, fx), name+"#"+ref))
    return result


def plan_and_peers(pub):
    if not (pub/"budget_approval.txt").exists():
        def csv_rows(file):
            with (pub/file).open() as stream: return list(csv.DictReader(stream))
        return csv_rows("finance_budget.csv"),csv_rows("peer_set.csv")
    plan=[]
    for line in (pub/"budget_approval.txt").read_text().splitlines():
        if not line.startswith("For FY"): continue
        year,expense,cost,investment,collection,stock,pay,repay=re.findall(r'\d+(?:\.\d+)?',line)
        plan.append(dict(fy=year,**dict(zip(BUDGET_FIELDS,(cost,expense,investment,collection,stock,pay,repay)))))
    market=[]
    for line in (pub/"peer_research.txt").read_text().splitlines():
        if "reports an observed" not in line: continue
        beta,lev,tax=re.findall(r'\d+(?:\.\d+)?',line)
        market.append(dict(zip(PEER_FIELDS,(line.split()[0],beta,lev,tax))))
    assert sorted(r["fy"] for r in plan)==list(map(str,range(2026,2031))) and len(market) in (3,5)
    return plan,market
