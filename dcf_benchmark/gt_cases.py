"""Small closed-form valuation cases and controlled changes to the actual source exhibits."""
import csv
import re
from decimal import Decimal
from filings import overhaul, read_ledger

# Constants are handwritten. Monetary amounts and share counts are in millions.
HAND_CASES = {
    'level': {'DCF!B7': 100, 'DCF!B8': 102, 'DCF!B9': 51, 'Statements!C32': 10},
    'terminal': {'DCF!B5': 161.051, 'DCF!B6': 100, 'DCF!B7': 100,
                 'DCF!B9': 51, 'Statements!C32': 0, 'Statements!G32': 0},
    'options': {'DCF!B15': 0.5, 'DCF!B13': 2.5, 'DCF!B7': 100, 'DCF!B9': 40.8},
    'collections': {'Statements!C32': 21, 'Statements!D32': 10, 'DCF!B7': 110, 'DCF!B9': 56},
}


def write_rows(path, fields, rows):
    with path.open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def write_specimen(pub, kind):
    pub.mkdir(parents=True)
    posted = {'4100': 10, '5105': 0, '6202': 0, '6710': 0, '7102': 0, '7900': 0,
              '1210': 11 if kind == 'collections' else 0, '1320': 0, '2315': 0, '1520': 0,
              '2112': 0, '2710': 0, '1015': 2}
    posted['2399'] = 0
    posted['3105'] = posted['1210'] + posted['1015']
    for site, unit, scale in [('north', 'thousands', 1000), ('south', 'units', 1000000)]:
        field = 'amount_' + ('EUR' if site == 'north' else 'GBP') + '_thousands'
        rows = []
        for account, amount in posted.items():
            side = "Cr" if account in ("4100", "2315", "2112", "2710", "3105") else "Dr"
            rows.append({
                "year": 2025, "status": "POSTED", "account": account, "local_caption": account,
                "normal_side": side, field: amount * scale if site == "north" else 0,
            })
        write_rows(pub / f"{site}_close.csv", list(rows[0]), rows)
    ops = ['FY2025 closing subscribers: 10. Recurring annual subscribers remain active.']
    plan = []
    for year in range(2026, 2031):
        ops.append(f'FY{year}: additions (A) = 0; churn (B) = 0; expansion (C) = 0; full annual price per revenue-equivalent unit = GBP 1000000 per unit')
        plan.append(dict(fy=year, cash_cost_pct_of_sales=0, fixed_expense_EUR_thousands=0,
                         investment_pct_of_sales=100 if kind == 'terminal' else 0,
                         collection_days=0, stock_days=0, supplier_days=0, debt_amort_EUR_thousands=0))
    ops += ['Forecast price multiplier 1.0; additive shift to budget collection days 0.',
            'Scenario default = 2.', 'Bear: -0.08, +5', 'Bull: +0.08, -5']
    (pub / 'operations_memo.md').write_text('\n'.join(ops)+'\n')
    write_rows(pub / 'finance_budget.csv', list(plan[0]), plan)
    peers = [dict(peer=p, observed_equity_beta=1, net_debt_to_equity_x=0, statutory_tax_pct=0) for p in 'ABC']
    write_rows(pub / 'peer_set.csv', list(peers[0]), peers)
    options = '1000000 options at EUR 10; 1000000 options at EUR 20; 1000000 options at EUR 30' if kind == 'options' else '1000000 options at EUR 30'
    method = 'exit EBITDA' if kind == 'terminal' else 'perpetuity'
    timing = 'midyear' if kind == 'terminal' else 'year-end'
    (pub / 'treasury_note.md').write_text(f"""FY2025 book debt weight was 0%. The board-approved market-value target debt weight is 0%.
Historical weighted-average coupon of 325 bp. Current marginal pre-tax borrowing YTM is 440 bp.
Three-month Euribor was 910 bp. The 10-year sovereign benchmark yield is 1000 bp. The equity risk premium is 0 bp.
FY2025 effective tax rate to 0%. The statutory marginal corporate tax rate is 0%.
Issued ordinary shares outstanding: 2000000 shares. Reference market quote: EUR 20 per share. Outstanding tranches: {options}.
[N05] Consolidated restricted cash: EUR 0 million.
[N06] Associates: historical carrying cost EUR 0 million; fair value EUR 0 million.
[N07] Minority: book value EUR 0 million; fair value EUR 0 million.
[N08] Parent convertible: face EUR 0 million; conversion price EUR 100 per share.
[N09] South's functional currency is GBP. Quotation: 1 GBP = Y EUR.
FY2025 average spot: 1.0200. FY2025 closing spot: 1.0500.
[N10] Opening FY2026 loss pool: EUR 0 million. Annual utilization limit: 70%. Final eligible fiscal year: 2028.
[N11] Committed limit: EUR 0 million. Drawn at FY2025 close: EUR 0 million. Drawn spread over the term facility: 125 bp. Undrawn commitment fee: 0 bp. Minimum unrestricted operating cash: EUR 0 million.
Annual net PP&E depreciation rate 0%. Timing: {timing} for annual FCFFs. Terminal method is {method}; the going-concern growth mandate is 0% and the exit EBITDA assumption is 16.1051x.
""" + "".join(f"FY{y} forward: 1.0000.\n" for y in range(2026,2031)))
    overhaul(pub, "Closed-form specimen", 1)


def contribute_cash(pub):
    path = pub / "north_annual_report.txt"
    def add(match):
        return match[1] + format(Decimal(match[2].replace(",", "")) + 1000, ",f") + "."
    text, count = re.subn(r"(^\[BS0[56]\][^\n]+?FY2025 reported )([\d,.]+)\.$", add, path.read_text(), flags=re.M)
    assert count == 2
    path.write_text(text)
    totals = {"debt": Decimal(0), "capital": Decimal(0)}
    for site in ("North", "South"):
        for code, native, scale, factor, _ in read_ledger(pub, site):
            if code in ("2112", "2710", "3105"):
                totals["capital" if code == "3105" else "debt"] += native * factor / scale
    weight = 100 * totals["debt"] / sum(totals.values())
    tr = pub / "treasury_note.md"
    tr.write_text(re.sub(r"book debt weight was [\d.]+%", f"book debt weight was {weight:.2f}%", tr.read_text()))


def split_shares(pub):
    path = pub / 'treasury_note.md'
    text = path.read_text()

    def change(pattern, transform):
        nonlocal text
        text, count = re.subn(pattern, transform, text)
        if not count:
            raise ValueError(f'Missing share-split input: {pattern}')

    change(r'(?<=outstanding: )\d+(?= shares)', lambda m: str(int(m[0]) * 2))
    change(r'(?<=quote: EUR )\d+(?:\.\d+)?', lambda m: str(Decimal(m[0]) / 2))
    change(r'(?<=conversion price EUR )\d+(?:\.\d+)?', lambda m: str(Decimal(m[0]) / 2))
    change(r'(\d+) options at EUR (\d+(?:\.\d+)?)',
           lambda m: f'{2*int(m[1])} options at EUR {Decimal(m[2])/2}')
    path.write_text(text)
