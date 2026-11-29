"""Reconstruct DCF from the public main-branch exhibits using direct cash collections/payments."""
import csv
import re
from collections import defaultdict
from decimal import Decimal as D, localcontext
from statistics import median

MILLION = D(10) ** 6


def records(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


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


def source_valuation(task, changes):
    with localcontext() as precision:
        precision.prec = 44
        return calculate_from_exhibits(task, changes)


def calculate_from_exhibits(task, changes):
    pub = task / 'environment/data'
    policy = (pub / 'valuation_policy.md').read_text()
    treasury = (pub / 'treasury_note.md').read_text()
    ops = (pub / 'operations_memo.md').read_text()
    ledger = defaultdict(D)
    for site, field, divisor in [('north', 'amount_EUR_thousands', 1000), ('south', 'amount_EUR_units', MILLION)]:
        for row in records(pub / (site + '_close.csv')):
            if row['year'] == '2025' and row['status'] == 'POSTED':
                ledger[row['account']] += D(row[field]) / divisor

    leverage = number(treasury, 'target: debt is') / 100
    tax = number(treasury, 'Corporate tax') / 100
    peer_betas = []
    for peer in records(pub / 'peer_set.csv'):
        tax_shield = 1 - D(peer['statutory_tax_pct']) / 100
        peer_betas.append(D(peer['observed_equity_beta']) / (1 + tax_shield * D(peer['net_debt_to_equity_x'])))
    asset_beta = median(peer_betas)
    equity_beta = asset_beta * (1 + (1 - tax) * leverage / (1 - leverage))
    overrides = {key: D(str(value)) for key, value in changes.items()}
    rf = overrides.get('B6', number(treasury, 'Risk-free rate') / 10000)
    wacc = ((1 - leverage) * (rf + equity_beta * number(treasury, 'equity risk premium') / 10000)
            + leverage * number(treasury, 'pre-tax debt rate') / 10000 * (1 - tax))

    market = number(treasury, 'quote: EUR')
    increment = D(0)
    for count, strike in re.findall(r'(\d+) options at EUR (\d+(?:\.\d+)?)', treasury):
        if D(strike) < market:
            # Gross shares issued less shares repurchased from exercise proceeds.
            increment += D(count) - D(count) * D(strike) / market
    shares = (number(treasury, 'shares outstanding:') + increment) / MILLION
    offset = overrides.get('B5', number(policy, 'shift to budget collection days'))
    multiplier = overrides.get('B4', number(policy, 'Forecast price multiplier'))
    depreciation_rate = number(policy, 'depreciation rate') / 100
    timing = re.search(r'Timing: (year-end|midyear) ', policy)[1]
    method = re.search(r'Terminal method is (perpetuity|exit EBITDA);', policy)[1]
    units = D(re.search(r'FY2025 closing [^:]+: (\d+(?:\.\d+)?)', ops)[1])
    operation_lines = {int(l[2:6]): l for l in ops.splitlines() if re.match(r'FY20\d\d:', l)}
    budget = {int(r['fy']): r for r in records(pub/'finance_budget.csv')}
    if set(budget) != set(range(2026, 2031)) or set(budget) != set(operation_lines):
        raise ValueError('Expected five distinct forecast years')
    cash, debt = ledger['1015'], ledger['2112'] + ledger['2710']
    old_ar, old_inv, old_ap, net_plant = [ledger[k] for k in ('1210', '1320', '2315', '1520')]
    result = {'Statements!B6': ledger['4100'], 'Statements!B22': cash, 'Statements!B20': debt,
              'DCF!B4': wacc, 'DCF!B12': equity_beta, 'DCF!B13': shares,
              'DCF!B14': asset_beta, 'DCF!B15': increment / MILLION}
    pv_forecast = D(0)
    for year in sorted(budget):
        row, line = budget[year], operation_lines[year]
        units, billable = volume(task.name.split('-', 2)[2], units, *(number(line, f'({k}) =') for k in 'ABC'))
        revenue = billable * number(line, '= EUR') * multiplier / MILLION
        cogs = revenue * D(row['cash_cost_pct_of_sales']) / 100
        overhead = D(row['fixed_expense_EUR_thousands']) / 1000
        capex = revenue * D(row['investment_pct_of_sales']) / 100
        depreciation = (net_plant + capex / 2) * depreciation_rate
        net_plant += capex - depreciation
        ebitda = revenue - cogs - overhead
        cash_tax = max(D(0), ebitda - depreciation) * tax
        ar = revenue * (D(row['collection_days']) + offset) / 365
        inv = cogs * D(row['stock_days']) / 365
        ap = cogs * D(row['supplier_days']) / 365
        receipts = revenue + old_ar - ar
        purchases = cogs + inv - old_inv
        paid_to_suppliers = purchases + old_ap - ap
        fcff = receipts - paid_to_suppliers - overhead - cash_tax - capex
        old_ar, old_inv, old_ap = ar, inv, ap
        period = D(year - 2025) - (D('0.5') if timing == 'midyear' else 0)
        present = fcff / (1 + wacc) ** period
        pv_forecast += present
        col = 'CDEFG'[year - 2026]
        for idx, value in [(6, revenue), (14, ar), (30, cash_tax), (32, fcff), (33, present)]:
            result[f'Statements!{col}{idx}'] = value
    growth = number(policy, 'growth mandate is') / 100
    if method == 'perpetuity':
        if growth >= wacc:
            raise ValueError('Terminal series does not converge')
        terminal = fcff * (1 + growth) / (wacc - growth)
    else:
        terminal = ebitda * number(policy, 'exit EBITDA assumption is')
    terminal_pv = terminal / (1 + wacc) ** 5
    enterprise = pv_forecast + terminal_pv
    equity = enterprise - (debt - cash)
    result.update({'DCF!B5': terminal, 'DCF!B6': terminal_pv, 'DCF!B7': enterprise,
                   'DCF!B8': equity, 'DCF!B9': equity / shares})
    return result
