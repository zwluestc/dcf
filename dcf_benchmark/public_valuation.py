"""Independent 44-digit, direct-cash-flow valuation from the signed v4 exhibits."""
import json
import sys
from pathlib import Path
from filings import PUBLIC_FILES, plan_and_peers
import re
from collections import defaultdict
from decimal import Decimal as D, localcontext
from statistics import median

MILLION = D(10) ** 6


def number(text, prefix):
    return D(re.search(re.escape(prefix) + r"\s*([-+]?\d+(?:\.\d+)?)", text)[1])


def volume(industry, opening, a, b, c):
    survivors = opening * (1 - b)
    if industry == 'saas':
        closing = survivors + a
        return closing, (opening + closing) * (1 + c) / 2
    if industry == 'storage':
        added = min(a, max(0, c - survivors))
        return survivors + added, survivors + added / 2
    if industry == 'orders':
        delivered = b * opening + c * a
        return opening + a - delivered, delivered
    if industry == 'mine':
        extracted = min(opening + a, b)
        return opening + a - extracted, c * extracted
    if industry == 'foundry':
        return opening + a, min(opening + a, b) * c
    if industry == 'fleet':
        return survivors + a, (survivors + a / 2) * c
    if industry == 'license':
        renewed = opening * b
        return renewed + a, renewed + a / 2 + a * c
    if industry == 'retail':
        return survivors + a, survivors + a * c
    if industry == 'royalty':
        installed = opening + a
        tiered = min(installed, b) + c * max(0, installed - b)
        return installed, max(D('0.9') * opening, tiered)
    if industry == 'returns':
        return survivors + a, survivors + a / 2 - D('0.4') * opening * c
    raise ValueError(industry)


def source_valuation(task, changes, phase=1):
    with localcontext() as precision:
        precision.prec = 44
        return calculate_from_exhibits(task, changes, phase)


def calculate_from_exhibits(task, changes, phase):
    pub = task / "environment/data"
    if {f.name for f in pub.iterdir()} != PUBLIC_FILES:
        raise ValueError(f"Unexpected public exhibits in {pub}")
    tr = (pub / "treasury_note.md").read_text()
    ops = (pub / "operations_memo.md").read_text()
    usd = "1 EUR = X USD" in tr
    def translate(value, quote):
        return value / quote if usd else value * quote

    # Read the filing captions, signed amendment and total debt independently.
    hist = defaultdict(D)
    for site in ("north", "south"):
        lines = dict(re.findall(r"^\[(\w+)\] (.+)$", (pub / (site+"_annual_report.txt")).read_text(), re.M))
        for row, note, field in (
            (6,"N01","replace IS01 with"), (7,"IS02","FY2025 reported"), (8,"IS03","FY2025 reported"),
            (9,"IS04","FY2025 reported"), (11,"IS05","FY2025 reported"), (12,"IS06","FY2025 reported"),
            (14,"BS01","FY2025 reported"), (15,"BS02","FY2025 reported"), (16,"BS03","FY2025 reported"),
            (19,"BS04","FY2025 reported"), (20,"N03","2025 totals"), (22,"BS05","FY2025 reported"),
            (23,"BS06","FY2025 reported")):
            local = re.search(re.escape(field) + r" \(?([\d., ]+)\)?\.(?: |$)", lines[note])[1]
            amount = D(local.replace(",", "") if site == "north" else local.replace(" ", "").replace(",", ".")) / 1000
            if site == "south":
                amount = translate(amount, number(tr, "FY2025 average spot:" if row <= 12 else "FY2025 closing spot:"))
            hist[row] += amount

    budget, peers = plan_and_peers(pub)
    leverage = number(tr, "market-value target debt weight is") / 100
    tax = number(tr, "statutory marginal corporate tax rate is") / 100
    beta = median(D(r["observed_equity_beta"]) / (1 + (1-D(r["statutory_tax_pct"])/100)*D(r["net_debt_to_equity_x"]))
                  for r in peers)
    relevered = beta * (1 + (1-tax)*leverage/(1-leverage))
    edits = {key: D(str(value)) for key, value in changes.items()}
    rf = edits.get("B6", number(tr, "10-year sovereign benchmark yield is") / 10000)
    cost = number(tr, "marginal pre-tax borrowing YTM is") / 10000
    wacc = (1-leverage)*(rf + relevered*number(tr, "equity risk premium is")/10000) + leverage*cost*(1-tax)
    market = number(tr, "quote: EUR")
    incremental = sum(max(0, D(count)*(1-D(strike)/market)) for count, strike in
                      re.findall(r"(\d+) options at EUR (\d+)", tr)) / MILLION
    shares = number(tr, "ordinary shares outstanding:") / MILLION + incremental
    price = edits.get("B4", number(ops, "Forecast price multiplier"))
    days = edits.get("B5", number(ops, "shift to budget collection days"))
    scenario = edits.get("B3", number(ops, "Scenario default ="))
    if scenario != 2:
        scenario_name = {1:"Bear", 3:"Bull"}[scenario]
        dp, dd = re.search(rf"^{scenario_name}: ([+-][\d.]+), ([+-]\d+)", ops, re.M).groups()
        price += D(dp)
        days += D(dd)
    cap = number(tr, "Annual utilization limit:") / 100
    expiry = number(tr, "Final eligible fiscal year:")
    limit = number(tr, "Committed limit: EUR")
    floor = number(tr, "Minimum unrestricted operating cash: EUR") + number(tr, "restricted cash: EUR")
    fee = number(tr, "Undrawn commitment fee:") / 10000
    spread = number(tr, "Drawn spread over the term facility:") / 10000
    bump = outlay = D(0)
    if phase >= 2:
        revision = (pub.parent / "mentor_memos/phase2_revision.md").read_text()
        bump = number(revision, "period by")
        outlay = number(revision, "Add EUR")
    hist[4] = D(re.search(r"FY2025 closing [^:]+: (\d+)", ops)[1])
    hist[10] = hist[6] - hist[7] - hist[8] - hist[9]
    hist[13] = hist[10] - hist[11] - hist[12]
    hist[17] = hist[14] + hist[15] - hist[16]
    hist[24] = hist[22] + hist[14] + hist[15] + hist[19]
    hist[25] = hist[16] + hist[20] + hist[23]
    hist[34] = number(tr, "Drawn at FY2025 close: EUR")
    hist[36] = hist[37] = number(tr, "Opening FY2026 loss pool: EUR")
    midyear = "Timing: midyear" in tr
    growth = number(tr, "growth mandate is") / 100
    multiple = number(tr, "exit EBITDA assumption is")
    primary_growth = "Terminal method is perpetuity;" in tr
    result = {f"Statements!B{r}": v for r, v in hist.items()}
    annual = []
    previous = hist
    for plan in sorted(budget, key=lambda r: r["fy"]):
        year = int(plan["fy"])
        line = re.search(rf"^FY{year}: (.+)$", ops, re.M)[1]
        x = {}
        x[4], x[5] = volume(task.name.split("-", 2)[2], previous[4], *(number(line, f"({k}) =") for k in "ABC"))
        native = number(line, "= USD" if usd else "= GBP")
        x[6] = translate(x[5] * native * price / MILLION, number(tr, f"FY{year} forward:"))
        x[7] = x[6] * D(plan["cash_cost_pct_of_sales"]) / 100
        x[8] = D(plan["fixed_expense_EUR_thousands"]) / 1000
        x[18] = x[6] * D(plan["investment_pct_of_sales"]) / 100 + (outlay if year == 2026 else 0)
        x[9] = (previous[19] + x[18]/2) * number(tr, "depreciation rate") / 100
        x[19] = previous[19] + x[18] - x[9]
        x[10] = x[6] - x[7] - x[8] - x[9]
        x[11] = cost*previous[20] + (cost+spread)*previous[34] + fee*(limit-previous[34])
        for pool, cash_tax, income in ((36,12,x[10]-x[11]), (37,30,x[10])):
            utilized = min(previous[pool], cap*max(0,income)) if year <= expiry else 0
            x[cash_tax] = (max(0,income)-utilized)*tax
            x[pool] = previous[pool] - utilized + max(0,-income) if year < expiry else 0
        x[13] = x[10] - x[11] - x[12]
        x[14] = x[6]*(D(plan["collection_days"])+days+(bump if year in (2027,2028) else 0))/365
        x[15] = x[7]*D(plan["stock_days"])/365
        x[16] = x[7]*D(plan["supplier_days"])/365
        x[17] = x[14]+x[15]-x[16]
        x[31] = x[17]-previous[17]
        receipts = x[6] + previous[14] - x[14]
        paid_to_suppliers = x[7] + x[15] - previous[15] + previous[16] - x[16]
        operating = receipts - paid_to_suppliers - x[8]
        x[32] = operating - x[30] - x[18]
        x[26] = operating - x[11] - x[12]
        x[27] = -x[18]
        x[21] = min(previous[20], D(plan["debt_amort_EUR_thousands"])/1000)
        x[20] = previous[20]-x[21]
        # Closing facility is clamped to the commitment and to zero after a full sweep.
        before_draw = previous[22] + x[26]+x[27]-x[21]
        x[34] = max(0, min(limit, previous[34]+floor-before_draw))
        x[35] = x[34]-previous[34]
        x[28] = x[35]-x[21]
        x[22] = before_draw+x[35]
        x[29] = x[22]-previous[22]
        x[23] = previous[23]+x[13]
        x[24] = x[22]+x[14]+x[15]+x[19]
        x[25] = x[16]+x[20]+x[23]+x[34]
        period = D(year-2025) - (D(".5") if midyear else 0)
        x[33] = x[32]/(1+wacc)**period
        annual.append((period, x[32]))
        result.update({f"Statements!{chr(67+year-2026)}{r}":v for r,v in x.items()})
        previous = x

    face = number(tr, "face EUR")
    strike = number(tr, "conversion price EUR")
    fair = [number(re.search(rf"^\[{note}\].+$", tr, re.M)[0], "fair value EUR") for note in ("N06", "N07")]
    adjust = hist[22] - number(tr, "restricted cash: EUR") - hist[20] + fair[0] - fair[1]
    def valuation(rate, growing, parameter):
        tv = x[32]*(1+parameter)/(rate-parameter) if growing else (x[10]+x[9])*parameter
        if "No economic reserve replacement" in ops and x[4] == 0:
            tv = D(0)
        terminal_pv = tv/(1+rate)**5
        ev = sum(cash/(1+rate)**term for term,cash in annual) + terminal_pv
        equity = ev + adjust - face
        extra = face/strike if equity > strike*shares else 0
        equity += face if extra else 0
        return tv, terminal_pv, ev, equity, equity/(shares+extra), extra

    primary = valuation(wacc, primary_growth, growth if primary_growth else multiple)
    metrics = {4:wacc, 12:relevered, 13:shares+primary[-1], 14:beta, 15:incremental, 16:primary[-1]}
    metrics.update(dict(zip(range(5,10), primary)))
    if phase == 3:
        review = (pub.parent / "mentor_memos/phase3_md_review.md").read_text()
        alt_growth = re.search(r"Complementary terminal method: (.+?)\.", review)[1] == "perpetuity"
        assert alt_growth != primary_growth
        alt = valuation(wacc, alt_growth, growth if alt_growth else multiple)
        metrics.update(dict(zip(range(18,23), alt)))
        metrics[23] = (primary[4]+alt[4])/2
        metrics[24] = alt[4]/primary[4]-1 if primary[4] else D(0)
    result.update({f"DCF!B{r}":v for r,v in metrics.items()})
    for i, row in enumerate(range(5,10), -2):
        for j, col in enumerate("EFGHI", -2):
            parameter = growth+j*D(".005") if primary_growth else multiple+j*D(".5")
            result[f"Sensitivity!{col}{row}"] = valuation(wacc+i*D(".005"), primary_growth, parameter)[4]
    return result


def verify(task):
    phases = json.loads((task / "tests/answers.json").read_text(), parse_float=D)["phases"]
    count = 0
    maximum = D(0)
    for i in (1, 2, 3):
        spec = phases[f"phase{i}"]
        states = {"base": {"changes": {}, "expected": spec["base"]}, **spec["scenarios"], **spec["shocks"]}
        for label, state in states.items():
            expected = {f"{section}!{addr}":v for section, cells in state["expected"].items() for addr,v in cells.items()}
            actual = source_valuation(task, state["changes"], i)
            if actual.keys() != expected.keys():
                raise ValueError((task, i, label, actual.keys() ^ expected.keys()))
            for addr, value in actual.items():
                error = abs(value-expected[addr])
                if error >= D("1e-8"):
                    raise ValueError((task, i, label, addr, value, expected[addr]))
                maximum = max(maximum, error)
                count += 1
    return count, maximum


if __name__ == "__main__":
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("DCFEval")
    checks = [verify(task) for task in sorted(root.glob("dcf-*"))]
    print(f"{len(checks)} tasks, {len(checks)*3} phases, {len(checks)*18} states, "
          f"{sum(n for n,_ in checks)} values; maximum absolute error {max(err for _,err in checks):.3E}.")
