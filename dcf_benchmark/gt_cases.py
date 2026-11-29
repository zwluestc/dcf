"""Small closed-form valuation cases and controlled changes to the actual source exhibits."""
import csv
import re
from decimal import Decimal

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
    posted['3105'] = posted['1210'] + posted['1015']
    for site, unit, scale in [('north', 'thousands', 1000), ('south', 'units', 1000000)]:
        field = 'amount_EUR_' + unit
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
        ops.append(f'FY{year}: additions (A) = 0; churn (B) = 0; expansion (C) = 0; full annual price per revenue-equivalent unit = EUR 1000000 per unit')
        plan.append(dict(fy=year, cash_cost_pct_of_sales=0, fixed_expense_EUR_thousands=0,
                         investment_pct_of_sales=100 if kind == 'terminal' else 0,
                         collection_days=0, stock_days=0, supplier_days=0, debt_amort_EUR_thousands=0))
    (pub / 'operations_memo.md').write_text('\n'.join(ops)+'\n')
    write_rows(pub / 'finance_budget.csv', list(plan[0]), plan)
    peers = [dict(peer=p, observed_equity_beta=1, net_debt_to_equity_x=0, statutory_tax_pct=0) for p in 'ABC']
    write_rows(pub / 'peer_set.csv', list(peers[0]), peers)
    options = '1000000 options at EUR 10; 1000000 options at EUR 20; 1000000 options at EUR 30' if kind == 'options' else '1000000 options at EUR 30'
    (pub / 'treasury_note.md').write_text(
        'Capital structure target: debt is 0% of total invested capital. Risk-free rate 1000 bp; equity risk premium 0 bp; pre-tax debt rate 0 bp. Corporate tax 0%.\n'
        'Issued ordinary shares outstanding: 2000000 shares. Reference market quote: EUR 20 per share. Outstanding tranches: ' + options + '.\n')
    method = 'exit EBITDA' if kind == 'terminal' else 'perpetuity'
    timing = 'midyear' if kind == 'terminal' else 'year-end'
    (pub / 'valuation_policy.md').write_text(
        'Forecast price multiplier 1.0; additive shift to budget collection days 0. Annual net PP&E depreciation rate 0%. '
        f'Timing: {timing} for annual FCFFs, five years for the terminal value. Terminal method is {method}; '
        'the going-concern growth mandate is 0% and the exit EBITDA assumption is 16.1051x.\n')


def contribute_cash(pub):
    # Cash contribution to paid-in capital without issuing shares or changing operations.
    path = pub / 'north_close.csv'
    with path.open(newline='') as stream:
        rows = list(csv.DictReader(stream))
    changed = set()
    for row in rows:
        if row['year'] == '2025' and row['status'] == 'POSTED' and row['account'] in ('1015', '3105'):
            field = 'amount_EUR_thousands'
            row[field] = str(Decimal(row[field]) + 1000)
            changed.add(row['account'])
    if changed != {'1015', '3105'}:
        raise ValueError('Missing capital contribution accounts')
    write_rows(path, list(rows[0]), rows)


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
    change(r'(\d+) options at EUR (\d+(?:\.\d+)?)',
           lambda m: f'{2*int(m[1])} options at EUR {Decimal(m[2])/2}')
    path.write_text(text)
