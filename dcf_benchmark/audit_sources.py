"""Reconstruct canonical inputs from public exhibits and verify each valuation state."""
import json
import math
import re
import sys
from decimal import Decimal
from pathlib import Path
from statistics import median

from filings import read_ledger, plan_and_peers, fx_terms, PUBLIC_FILES
from model import calculate
from forward import forward
from dcf_gate import MEMOS


def read_revision(memos):
    text = (memos / MEMOS[0]).read_text()
    bump = re.search(r"by (\d+) days in FY2027 and FY2028 only", text)
    capex = re.search(r"Add EUR (\d+\.\d) million to FY2026 CapEx only", text)
    if not bump or not capex:
        raise ValueError("Incomplete signed budget revision")
    return dict(dso_bump_fy27_28=int(bump[1]), capex_add_fy26=float(capex[1]))


def read_review(memos, primary):
    text = (memos / MEMOS[1]).read_text()
    method = re.search(r"^Complementary terminal method: (exit EBITDA|perpetuity)\.", text, re.M)
    if not method or method[1] == primary or not all(re.search(fr"\bB{r}\b", text) for r in range(18, 25)):
        raise ValueError("Invalid complementary valuation mandate")
    return method[1]


def reconstruct(p: Path, phase=1):
    read = lambda f: (p / f).read_text()
    numbers = r"([\d.]+)"

    def get(pattern, text):
        return float(re.search(pattern, text).group(1).rstrip("."))

    ops = read("operations_memo.md")
    tr = read("treasury_note.md")
    currency, avg, close, fwd = fx_terms(p)

    s = dict(
        opening_units=get(r"FY2025 closing .+?: " + numbers, ops),
        price_multiplier=get("price multiplier " + numbers, ops),
        dso_shift=get("days " + numbers, ops),
        dep_rate=get("depreciation rate " + numbers + "%", tr) / 100,
        g=get("mandate is " + numbers + "%", tr) / 100,
        exit_multiple=get("assumption is " + numbers + "x", tr),
    )
    s.update(
        fx_fy25_avg=float(avg), fx_fy25_close=float(close),
        nol_open=get("Opening FY2026 loss pool: EUR " + numbers, tr),
        nol_cap_pct=get("Annual utilization limit: " + numbers, tr) / 100,
        nol_expiry_fy=int(get("Final eligible fiscal year: " + numbers, tr)),
        rev_limit=get("Committed limit: EUR " + numbers, tr),
        rev_spread=get("Drawn spread over the term facility: " + numbers, tr) / 10000,
        rev_fee=get("Undrawn commitment fee: " + numbers, tr) / 10000,
        min_cash=get("Minimum unrestricted operating cash: EUR " + numbers, tr),
        tax_rate=get("statutory marginal corporate tax rate is " + numbers + "%", tr) / 100,
        debt_weight=get("market-value target debt weight is " + numbers + "%", tr) / 100,
        debt_cost=get("marginal pre-tax borrowing YTM is " + numbers + " bp", tr) / 10000,
        risk_free=get("10-year sovereign benchmark yield is " + numbers + " bp", tr) / 10000,
        erp=get("risk premium is " + numbers + " bp", tr) / 10000,
        restricted_cash=get(r"\[N05\] Consolidated restricted cash: EUR " + numbers, tr),
        conv_face=get(r"\[N08\].*?face EUR " + numbers, tr),
        conv_price=get("conversion price EUR " + numbers, tr),
    )
    for note, key in (("N06", "associates"), ("N07", "minority")):
        line = re.search(rf"^\[{note}\] (.+)$", tr, re.M)[1]
        s[key + "_book"] = get(r"(?:carrying cost|book value) EUR " + numbers, line)
        s[key + "_fv"] = get("fair value EUR " + numbers, line)
    s["scenario"] = int(get(r"Scenario default = (\d+)", ops))
    for name in ("Bear", "Bull"):
        price, days = re.search(rf"^{name}: ([+-][\d.]+), ([+-]\d+)$", ops, re.M).groups()
        s[name.lower() + "_price_delta"] = float(price)
        s[name.lower() + "_dso_delta"] = int(days)

    budget, peers = plan_and_peers(p)
    asset = median(
        float(e["observed_equity_beta"]) / (1 + (1 - float(e["statutory_tax_pct"]) / 100) * float(e["net_debt_to_equity_x"]))
        for e in peers
    )
    s["beta"] = asset * (1 + (1 - s["tax_rate"]) * s["debt_weight"] / (1 - s["debt_weight"]))

    quote = get("quote: EUR " + numbers, tr)
    options = re.findall(numbers + " options at EUR " + numbers, tr)
    dilution = sum(float(count) * max(0.0, 1.0 - float(strike.rstrip(".")) / quote) for count, strike in options) / 1e6
    s["shares"] = get("outstanding: " + numbers + " shares", tr) / 1e6 + dilution

    a = {key: [] for key in ("A", "B", "C", "unit_price", "cogs_pct", "opex_fixed", "capex_pct", "dso", "dio", "dpo", "repay")}
    for line in ops.splitlines():
        if not re.match(r"FY20\d\d:", line):
            continue
        for key in "ABC":
            a[key].append(get(r"\(" + key + r"\) = " + numbers, line))
        a["unit_price"].append(get(rf"=\s*{currency}\s*" + numbers, line) / 1e6)

    a["fx_fwd"] = list(map(float, fwd))
    for e in sorted(budget, key=lambda x: x["fy"]):
        for k, n, f in [
            ("cogs_pct", "cash_cost_pct_of_sales", 100),
            ("opex_fixed", "fixed_expense_EUR_thousands", 1000),
            ("capex_pct", "investment_pct_of_sales", 100),
            ("dso", "collection_days", 1),
            ("dio", "stock_days", 1),
            ("dpo", "supplier_days", 1),
            ("repay", "debt_amort_EUR_thousands", 1000),
        ]:
            a[k].append(float(e[n]) / f)

    chart = dict(
        zip(
            "4100 5105 6202 6710 7102 7900 1210 1320 2315 1520 2112 2710 1015 3105".split(),
            "revenue cogs opex da interest tax ar inv ap ppe debt debt cash equity".split(),
        )
    )
    led = []
    for site in ["north", "south"]:
        for account, native, scale, factor, cite in read_ledger(p,site.title()):
            led.append({"account":chart[account], "amount":float(native * factor / scale)})

    historical = {key: sum(e["amount"] for e in led if e["account"] == key)
                  for key in set(chart.values())}
    book_weight = historical["debt"] / (historical["debt"] + historical["equity"])
    effective_tax = historical["tax"] / (historical["revenue"] - sum(
        historical[key] for key in ("cogs", "opex", "da", "interest")))
    assert abs(get("book debt weight was " + numbers + "%", tr) - 100 * book_weight) <= .005000001
    assert abs(get("effective tax rate to " + numbers + "%", tr) - 100 * effective_tax) < .00001
    assert math.isclose(get("coupon of " + numbers + " bp", tr), s["debt_cost"] * 10000 - 115)
    assert math.isclose(get("Euribor was " + numbers + " bp", tr), s["risk_free"] * 10000 - 90)

    case = dict(
        currency=currency,
        finite_life="No economic reserve replacement exists beyond FY2030" in ops,
        slug=p.parent.parent.name.split("-", 2)[2],
        ledger=led,
        series=a,
        scalar=s,
        terminal=re.search("Terminal method is (.+?);", tr)[1],
        timing=re.search(r"Timing: (\S+)", tr)[1],
    )
    if phase >= 2:
        case["phase2"] = read_revision(p.parent / "mentor_memos")
    if phase >= 3:
        case["complementary"] = read_review(p.parent / "mentor_memos", case["terminal"])
    return case, asset, dilution


def audit_filings(pub, evidence):
    extracted = {}
    clearing_eur = Decimal(0)
    for site in ("North", "South"):
        entries = read_ledger(pub, site)
        assert len(entries) == 14
        for _, native, scale, factor, cite in entries:
            extracted[cite] = [native, scale, factor, native * factor / scale]
        report = (pub / (site.lower() + "_annual_report.txt")).read_text()
        lines = dict(re.findall(r"^\[(BS\d+)\] (.+)$", report, re.M))
        for period in ("FY2024 comparative", "FY2025 reported"):
            balances = {}
            for key, line in lines.items():
                value = re.search(period + r" (\(?[\d., ]+\)?)\.(?: |$)", line)[1]
                value = value.replace(",", "") if site == "North" else value.replace(" ", "").replace(",", ".")
                balances[key] = Decimal(value.strip("()")) * (-1 if value.startswith("(") else 1)
            assets = sum(balances[k] for k in ("BS01", "BS02", "BS04", "BS05"))
            funding = sum(balances[k] for k in ("BS03", "BS06", "BS07"))
            clearing = balances["BS08"] * (-1 if "receivable" in lines["BS08"] else 1)
            assert assets == funding + clearing, (pub, site, period)
            if period == "FY2025 reported":
                clearing_eur += clearing * entries[-1][3] / 1000
    assert abs(clearing_eur) < Decimal("1e-10"), (pub, clearing_eur)
    assert len(extracted) == 28 and extracted.keys() == evidence.keys(), pub
    for ref, values in extracted.items():
        assert all(math.isclose(a, b, rel_tol=1e-12) for a, b in zip(values, evidence[ref])), (pub, ref)


def audit(task: Path):
    assert {p.name for p in (task / "environment/data").iterdir()} == PUBLIC_FILES
    case, asset, inc = reconstruct(task / "environment/data", phase=3)
    root = task / "tests"
    gold = json.loads((root / "answers.json").read_text())
    canon = json.loads((task / "solution/canonical.json").read_text())
    audit_filings(task / "environment/data", gold["filing_evidence"])
    eq = lambda a, b: abs(a - b) < 1e-8
    assert case["phase2"] == canon["phase2"] == gold["phases"]["phase2"]["phase2_params"]
    assert case["finite_life"] == canon["finite_life"] == (case["slug"] == "mine" and canon["wave"] % 2 == 0)
    assert all(gold[k] == v for k, v in gold["phases"]["phase3"].items())

    assert case["currency"] == canon["currency"]
    for k, v in canon["scalar"].items():
        assert eq(case["scalar"][k], v), (task, k, case["scalar"][k], v)
    for k, v in canon["series"].items():
        assert len(case["series"][k]) == len(v) and all(eq(a, b) for a, b in zip(case["series"][k], v)), (task, k)

    n = sum(audit_phase(task, case, asset, inc, gold["phases"][f"phase{i}"], i) for i in (1, 2, 3))
    (task / "solution/reference_financials.json").write_text(json.dumps(forward(case, phase=3), ensure_ascii=False, indent=2) + "\n")
    return n


def audit_phase(task, case, asset, inc, gold, phase):
    n = 0
    for mode, target, override in [("base", gold["base"], {})] + [
        (key, data["expected"], {{"B3": "scenario", "B4": "price_multiplier", "B5": "dso_shift", "B6": "risk_free"}[cell]: v for cell, v in data["changes"].items()})
        for key, data in (gold["shocks"] | gold["scenarios"]).items()
    ]:
        computed = calculate(case, override, phase)
        assert abs(computed["Sensitivity"]["G7"] - computed["DCF"]["B9"]) < 1e-8
        dc, st, s = computed["DCF"], computed["Statements"], case["scalar"]
        if mode in ("base", "bear", "bull"):
            pre = (dc["B7"] + st["B22"] - s["restricted_cash"] + s["associates_fv"]
                   - st["B20"] - s["minority_fv"] - s["conv_face"]) / s["shares"]
            assert abs(pre - s["conv_price"]) >= 1.5 and (dc["B16"] > 0) == (pre > s["conv_price"])
            if mode != "base":
                assert (dc["B16"] > 0) == (mode == "bull")
        if case["finite_life"]:
            assert st["F4"] > 0 and st["G4"] == dc["B5"] == dc["B6"] == 0
            if phase == 3:
                assert dc["B18"] == dc["B19"] == dc["B24"] == 0
        elif case["slug"] == "mine":
            assert st["G4"] > 0 and dc["B5"] > 0
        dc.update(B12=s["beta"], B14=asset, B15=inc)
        for sh, values in target.items():
            assert values.keys() == computed[sh].keys()
            for cell, v in values.items():
                assert abs(computed[sh][cell] - v) < 1e-8, (task, phase, mode, sh, cell, computed[sh][cell], v)
                n += 1

    return n


if __name__ == "__main__":
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("DCFEval")
    res = {p.name: audit(p) for p in sorted(root.glob("dcf-*"))}
    print(json.dumps(res, indent=2))
