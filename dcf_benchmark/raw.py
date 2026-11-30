"""Compile canonical cases into public Harbor tasks with filings, scenarios, peers and TSM options."""
import csv
import json
import random
import shutil
import sys
from decimal import Decimal
from pathlib import Path
from filings import overhaul
from generate import SCENARIO_RULE
from takeover import is_takeover, TASK_CONTRACT
from dcf_gate import MEMOS
from grade import memo_template

GL = {
    "revenue": ("4100", "Product and service billings", "Cr"),
    "cogs": ("5105", "Direct fulfilment", "Dr"),
    "opex": ("6202", "Administration and selling", "Dr"),
    "da": ("6710", "Depreciation expense", "Dr"),
    "interest": ("7102", "Interest charged", "Dr"),
    "tax": ("7900", "Current income tax", "Dr"),
    "ar": ("1210", "Trade receivables", "Dr"),
    "inv": ("1320", "Stock on hand", "Dr"),
    "ap": ("2315", "Supplier balances", "Cr"),
    "ppe": ("1520", "Net operating plant", "Dr"),
    "debt": ("2710", "Bank facility", "Cr"),
    "cash": ("1015", "Cash balances", "Dr"),
    "equity": ("3105", "Closing book equity", "Cr"),
}

PEER_POOL = [
    "Haven",
    "Aster",
    "Birch",
    "Cinder",
    "Dune",
    "Alder",
    "Beryl",
    "Cobalt",
    "Flint",
    "Linden",
    "Maple",
    "Onyx",
    "Quartz",
    "Slate",
    "Vesper",
]


def writecsv(p, head, rows):
    with p.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(head)
        w.writerows(rows)


def D(x):
    return Decimal(str(x))


def sources(d, p):
    p.mkdir(parents=True, exist_ok=True)
    s = d["scalar"]
    series = d["series"]
    rng = random.Random(int(d.get("seed", 1017)) + 9973)

    # Current vs noncurrent debt split ratio varies per task (always sums to 1.0 exactly)
    curr_frac = D(rng.choice(["0.20", "0.25", "0.30", "0.35"]))
    noncurr_frac = D("1") - curr_frac
    void_amt = D(rng.choice([2, 3, 4, 5]))

    for site in ["North", "South"]:
        factor = D(1000 if site == "North" else 1000000)
        rs = []
        for e in d["ledger"]:
            if e["site"] != site:
                continue
            code, label, side = GL[e["account"]]
            v = D(e["amount"]) * factor
            parts = (
                [(code, label, v)]
                if e["account"] != "debt"
                else [
                    ("2112", "Bank facility due within 12 months", v * curr_frac),
                    ("2710", "Bank facility due after 12 months", v * noncurr_frac),
                ]
            )
            for code, label, a in parts:
                rs.append([2025, "POSTED", code, label, side, a])
        rs.append([2025, "VOID", "4100", "Product and service billings", "Cr", void_amt * factor])
        writecsv(
            p / f"{site.lower()}_close.csv",
            ["year", "status", "account", "local_caption", "normal_side", "amount_EUR_" + ("thousands" if site == "North" else "units")],
            rs,
        )

    terms = [
        "# Operations committee | approved forecast",
        "",
        f"FY2025 closing {d['unit']}: {s['opening_units']}. Fractional activity is permitted. The following volumes, ratios and recognition policy supersede draft operational budgets.",
        d["rule"],
        "",
    ]
    for j, y in enumerate(range(2026, 2031)):
        price_eur = format((D(series["unit_price"][j]) * 1000000).normalize(), "f")
        terms.append(
            f"FY{y}: {d['driver_labels']['A']} (A) = {series['A'][j]}; "
            f"{d['driver_labels']['B']} (B) = {series['B'][j]}; "
            f"{d['driver_labels']['C']} (C) = {series['C'][j]}; "
            f"full annual price per revenue-equivalent unit = EUR {price_eur} per unit"
        )
    (p / "operations_memo.md").write_text("\n".join(terms) + "\n")

    keys = ("cogs_pct", "opex_fixed", "capex_pct", "dso", "dio", "dpo", "repay")
    writecsv(
        p / "finance_budget.csv",
        [
            "fy",
            "cash_cost_pct_of_sales",
            "fixed_expense_EUR_thousands",
            "investment_pct_of_sales",
            "collection_days",
            "stock_days",
            "supplier_days",
            "debt_amort_EUR_thousands",
        ],
        [
            [y, *[D(series[k][j]) * f for k, f in zip(keys, (100, 1000, 100, 1, 1, 1, 1000))]]
            for j, y in enumerate(range(2026, 2031))
        ],
    )

    # Dynamic peer set (3 or 5 peers, exact median asset beta == asset_beta)
    t = D(s["tax_rate"])
    dw = D(s["debt_weight"])
    asset_beta = D(s["beta"]) / (D(1) + (D(1) - t) * dw / (D(1) - dw))

    n_peers = rng.choice([3, 5])
    peer_names = rng.sample(PEER_POOL, n_peers)
    if n_peers == 3:
        deltas = [D(f"-0.{rng.randint(10, 18)}"), D("0"), D(f"0.{rng.randint(10, 19)}")]
    else:
        deltas = [
            D(f"-0.{rng.randint(14, 22)}"),
            D(f"-0.{rng.randint(5, 11):02d}"),
            D("0"),
            D(f"0.{rng.randint(5, 11):02d}"),
            D(f"0.{rng.randint(14, 22)}"),
        ]
    rng.shuffle(deltas)
    peers = []
    for name, delta in zip(peer_names, deltas):
        lev = D(str(round(rng.uniform(0.18, 0.68), 2)))
        ptax = D(str(rng.randint(18, 29))) / D(100)
        obs_beta = (asset_beta + delta) * (D(1) + (D(1) - ptax) * lev)
        peers.append([name, obs_beta, lev, ptax * 100])
    writecsv(p / "peer_set.csv", ["peer", "observed_equity_beta", "net_debt_to_equity_x", "statutory_tax_pct"], peers)

    # Dynamic TSM option tranches: exact decimal arithmetic, >=1 ITM and >=1 OTM tranche
    market = D(rng.choice([16, 20, 24, 25, 30, 32, 40]))
    n_itm = rng.choice([1, 2])
    tranches = []
    increment = D(0)
    used_strikes = set()
    for _ in range(n_itm):
        k_mult = rng.randint(1, 3)
        count_shares = int(market) * 10000 * k_mult  # guarantees exact count / market
        strike = rng.randint(int(market * D("0.40")), int(market * D("0.80")))
        while strike in used_strikes:
            strike += 1
        used_strikes.add(strike)
        tranches.append((count_shares, strike))
        increment += D(count_shares) * (D(1) - D(strike) / market) / D(1000000)

    # Always include 1 OTM tranche (strike > market) to test ITM filtering
    otm_count = rng.randrange(250000, 650000, 50000)
    otm_strike = int(market) + rng.randint(4, 12)
    tranches.append((otm_count, otm_strike))
    rng.shuffle(tranches)

    basic = D(s["shares"]) - increment
    assert basic > D(1), f"invalid basic shares {basic}"
    tranche_text = "; ".join(f"{cnt} options at EUR {stk}" for cnt, stk in tranches)

    basic_str = format((basic * D(1000000)).normalize(), "f")
    debt, equity = (sum(D(e["amount"]) for e in d["ledger"] if e["account"] == key)
                    for key in ("debt", "equity"))
    (p / "treasury_note.md").write_text(
        f"""# Treasury and equity note | FY2025 close
FY2025 book debt weight was {100 * debt / (debt + equity):.2f}% of book debt plus equity. The board-approved market-value target debt weight is {dw * 100}%.
Legacy facilities carry a historical weighted-average coupon of {D(s['debt_cost']) * 10000 - 115:.0f} bp. Current marginal pre-tax borrowing YTM is {D(s['debt_cost']) * 10000:.0f} bp.
Three-month Euribor was {D(s['risk_free']) * 10000 - 90:.0f} bp. The 10-year sovereign benchmark yield is {D(s['risk_free']) * 10000:.0f} bp. The equity risk premium is {D(s['erp']) * 10000:.0f} bp.
A prior-year credit reduced the FY2025 effective tax rate to {t * 100 - D("4.8")}%. The statutory marginal corporate tax rate is {t * 100}%. Unlever each peer beta with its own tax rate and D/E in peer_research.txt (zero debt beta). Relever the median asset beta at the group's target D/E and statutory rate.

Issued ordinary shares outstanding: {basic_str} shares. Reference market quote: EUR {market} per share, for the treasury stock method only. Outstanding tranches: {tranche_text}. Each option converts into one ordinary share. Add only incremental in-the-money option shares to basic shares to obtain the pre-conversion share count. TSM already accounts for hypothetical exercise proceeds.

[N05] Consolidated restricted cash: EUR {s['restricted_cash']:.2f} million, already included in reported FY2025 cash at bank.
[N06] Non-consolidated equity-method associates: historical carrying cost EUR {s['associates_book']:.2f} million; fair value EUR {s['associates_fv']:.2f} million.
[N07] Non-controlling interests in consolidated subsidiaries: book value EUR {s['minority_book']:.2f} million; fair value EUR {s['minority_fv']:.2f} million.
[N08] Separate non-operating zero-coupon convertible: face EUR {s['conv_face']:.1f} million; conversion price EUR {s['conv_price']:.2f} per share. This claim is outside the two subsidiaries' operating statements and bank facilities. Model it only in the valuation bridge.

Both bank facility accounts are interest-bearing debt. The current portion is not supplier credit. The book-equity balance already includes FY2025 earnings; do not add the year's income again to the historical equity balance.
"""
    )

    (p / "valuation_policy.md").write_text(
        f"""# CFO sign-off
Use only POSTED year-end source rows; amounts are unsigned magnitudes and the normal side is shown. North reports in thousands of euros; South in euros. The two sites are additive with no intercompany transactions. Sales, direct costs, administration, depreciation, interest and tax are FY2025 full-year flows; the other posted accounts are closing balances.

Forecast price multiplier {s['price_multiplier']}; additive shift to budget collection days {s['dso_shift']}. Annual net PP&E depreciation rate {D(s['dep_rate']) * 100}%. Timing: {d['timing']} for the five annual FCFFs, five years for the terminal value. Terminal method is {d['terminal']}; the going-concern growth mandate is {D(s['g']) * 100}% and the exit EBITDA assumption is {s['exit_multiple']}x. For any resource asset whose forecast closing reserves reach zero with no economic replacement, terminal value is zero under all terminal methods.

Use the market target weight for WACC and Hamada, the 10-year sovereign yield for CAPM, current marginal YTM for WACC and forecast interest, and the statutory marginal rate for forecast cash taxes, the group tax shield and relevering.
For mines without economic replacement, link the terminal test to FY2030 closing reserves in Statements!G4. Apply the assigned method when reserves remain positive and zero terminal value when reserves are exhausted.
For each EV, add unrestricted FY2025 cash and associates at fair value, subtract FY2025 term debt and minority interests at fair value. Treat the note as debt first: subtract its face and divide by basic plus TSM incremental shares. If and only if this per-share value strictly exceeds the conversion price, restore the face to equity and add face / conversion price to shares. Apply this test independently to every scenario, sensitivity cell and complementary EV.

{SCENARIO_RULE}
Signed scenario adjustments (price multiplier points, collection days):
Bear: {s['bear_price_delta']:+.2f}, {s['bear_dso_delta']:+d}
Bull: {s['bull_price_delta']:+.2f}, {s['bull_dso_delta']:+d}
"""
    )

    return float(asset_beta), float(increment)


def public_instruction(d, original):
    out = original[original.index("## Delivery contract") :]
    policy = original[original.index("Cash COGS is") : original.index("## Valuation")]
    return (
        f"# {d['title']} | FY2025 valuation\n\n"
        "Start from a blank workbook. Review the nine public documents in /work/data/. They are synthetic company records. "
        "Save your working model under /work. Use the operating memo, budget, two site extracts and treasury/peer and valuation notes to build your own schedules, "
        "including peer beta and option dilution. Preserve full precision. Inputs and outputs are in EUR millions and millions of shares unless a source explicitly uses different units. "
        "Price per share is in EUR. The required price is DCF intrinsic value, not the market quote.\n\n"
        "Reconstruct FY2025 actuals (income statement and closing balance sheet; FY2025 cash flow statement is NOT required) and forecast FY2026–2030 IS, BS and CF. "
        "No other balances, tax deferrals, distributions, funding, issuance or transactions. "
        "Revenue-equivalent billable units express full-price equivalent annual volume: deduct expected warranty credits (returns), ADD immediate upfront license fees recognised in full (license), "
        "and apply minimum billing guarantees (royalty), strictly following operations_memo.md. "
        "Forecast revenue = those revenue-equivalent billable units times full annual unit price (converted to EUR millions) times the effective scenario price multiplier. "
        "Budget rate fields suffixed pct are percentages (e.g., 45.0 = 45%), while operations memo ratios are decimal fractions (e.g., 0.08 = 8%).\n\n"
        + policy
        + "CAPM/WACC use the signed treasury policy. Discount each annual FCFF at year-end (1–5) or midyear (0.5–4.5) as signed. "
        "Terminal at FY2030 close; perpetuity grows last FCFF by g, exit method uses final EBITDA. "
        "Apply the signed reserve-exhaustion policy and the treasury notes N05–N08 to each valuation.\n\n"
        + out
        + "\nAdditional required formula outputs: "
        "DCF!B12 = relevered equity beta; DCF!B13 = diluted shares (millions); DCF!B14 = median unlevered peer beta; DCF!B15 = TSM incremental shares (millions). "
        "DCF!B16 = convertible incremental shares (millions). B13 includes B16. All five outputs must link to live calculations.\n"
    )


def write_memos(env, case):
    dest = env / "mentor_memos"
    dest.mkdir()
    params = case["phase2"]
    (dest / MEMOS[0]).write_text(f"""# Phase 2 | Revised operating budget
Continue in place from the submitted Phase 1 workbook (/work/model.xlsx). Increase the budget collection period by {params['dso_bump_fy27_28']} days in FY2027 and FY2028 only. Keep Inputs!B5 and the other three annual budgets unchanged.
Add EUR {params['capex_add_fy26']:.1f} million to FY2026 CapEx only, on top of the signed percentage of sales. Store the one-time equipment compliance outlay in an unused editable input cell and link it into the CapEx formula on its owning schedule (do not hardcode the amount into formulas).
Governance reminder: keep all Phase 1 worksheets in their exact prior prefix order and visibility (new supporting tabs may only be appended at the end), do not insert/delete rows or columns in occupied blocks, preserve defined names, anchor labels, Ledger provenance, scenario control, primary valuation, sensitivity formulas, and unaffected live formulas. Formatting/column-width updates and equivalent live formulas on modified cells are permitted. Update /work/ic_memo.md to the revised workbook values and submit phase 2.
{memo_template(2)}""")
    method = "exit EBITDA" if case["terminal"] == "perpetuity" else "perpetuity"
    (dest / MEMOS[1]).write_text(f"""# Phase 3 | Managing director review
Continue in place from the submitted Phase 2 workbook (/work/model.xlsx). Keep EVERY Phase 2 worksheet (prefix order & visibility), defined name, anchor label, Ledger source, statement, primary DCF output (B4:B16), and 5x5 sensitivity matrix (D4:I9) completely unchanged in place.
Complementary terminal method: {method}. Use its signed parameter in valuation_policy.md. An exit uses FY2030 EBITDA times the multiple. A perpetuity uses FY2030 FCFF times (1+g) divided by (WACC-g).
Append live formulas at DCF!B18:B24. B18 is the complementary terminal value subject to the same reserve-exhaustion policy. B19 discounts B18 for five full years. B20 adds B19 to the five PVs of FCFF. B21 applies the signed N05–N08 equity bridge, testing conversion independently using B20. B22 divides B21 by the share count under that test. B23 averages B9 and B22. B24 is (B22-B9)/B9, or zero if B9 is zero.
Link to editable assumptions (no magic numbers). Check both valuations in Bear, Base and Bull. Submit phase 3 to freeze the final model and publish /work/output.xlsx.
Update /work/ic_memo.md using Base for the three additional metrics.
{memo_template(3)}""")


WORKFLOW = """
## Three submissions & Multi-Turn Non-Destructive Workbook Governance
Save a working copy as /work/model.xlsx. Submit the initial valuation with `dcf_gate submit 1 /work/model.xlsx` (or the runner's `submit_phase` tool). This freezes `deliverables/phase1_initial.xlsx` and releases the next mentor brief under `/work/data`. Continue editing `/work/model.xlsx` in place, then submit phases 2 and 3 in order. Each submission freezes a separate workbook; phase 3 publishes `deliverables/phase3_final.xlsx` and `/work/output.xlsx`.

In real investment banking and equity research workflows, downstream pitch decks, IC memos, and audit comparisons link directly to your prior workbook coordinates. Across Phase 2 and Phase 3 revisions, you MUST obey these five structural governance rules:
1. **Tab Topology & Visibility Lock**: Do NOT delete, rename, reorder, or alter the hidden/visible state of any worksheet present in the prior phase deliverable. New supporting/audit tabs may only be appended at the **end** of the workbook.
2. **Zero Coordinate Drift in Occupied Blocks**: Do NOT insert or delete rows/columns inside any existing occupied block (`Inputs`, `Statements`, `DCF`, `Ledger`, or inherited schedules). Existing year headers (`Statements!B3:G3`), core line-item labels (Column A), editable controls (`Inputs!B3:B6`), primary outputs (`DCF!B4:B16`), and the 5×5 sensitivity matrix (`DCF!D4:I9`) must remain at their exact prior coordinates.
3. **Named Ranges & Filing Provenance Lock**: Retain all existing defined names (e.g., `PriceMultiplier`, `EquityValue`) and keep all `Ledger` source-reference links and conversion formulas intact and live.
4. **Append-Only Extension (Never Overwrite Prior Outputs)**: Place newly introduced revision assumptions in unused blank input rows and reference them via formulas (never hardcode business numbers into formulas). Place newly requested analyses in their designated expansion blocks without overwriting prior primary valuation outputs.
5. **Unaffected Live Formula Preservation**: Every formula cell outside the scope of the current revision must remain a live, error-free Excel formula (no value-pasting and zero `#REF!`, `#DIV/0!`, `#VALUE!`, or `#NAME?` errors).

**Explicitly Permitted**: Updating `number_format` (display formatting), adjusting column widths or row heights, adding styling, using algebraically equivalent live Excel formulas on modified cells, adding new assumption rows in blank space, or appending a new supporting/audit tab at the end of the workbook.
"""


def build(baseline, out, all_takeover=False):
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True, exist_ok=True)
    for src in sorted(baseline.glob("dcf-*")):
        dst = out / src.name
        d = json.loads((src / "environment/data/case.json").read_text())
        dst.mkdir(parents=True, exist_ok=True)
        asset, increment = sources(d, dst / "environment/data")
        pub = dst / "environment/data"
        evidence = overhaul(pub, d["company"], d["seed"])
        takeover = all_takeover or is_takeover(src.name)
        policy = pub / "valuation_policy.md"
        policy.write_text("# CFO sign-off\nUse the latest signed FY2025 subsidiary filings, including signed amendments. Normalize expense signs and currency units. Eliminate interoffice clearing when consolidating.\n\n"+policy.read_text().split("\n\n",1)[1])
        shutil.copy(src / "environment/Dockerfile", dst / "environment/Dockerfile")
        shutil.copy(Path(__file__).with_name("dcf_gate.py"), dst / "environment/dcf_gate.py")
        write_memos(dst / "environment", d)
        if len(list((dst / "environment/data").iterdir())) != 9:
            raise ValueError("unexpected public file(s)")
        brief=public_instruction(d,(src / "instruction.md").read_text()).replace("two site extracts","two subsidiary annual filings")
        brief += "\nClean both filings into Ledger, one row for each site and economic line. Label the FY2025 native amount, scale/divisor to millions, EUR millions conversion formula, and source reference (filename#note ID). Use N03-N04 for non-current debt. Include six income lines, six operating/equity balances and both debt maturities per site. Link historical statements to your cleaned records.\n"
        if takeover:
            brief=brief.replace("Start from a blank workbook.", "Continue the inherited /work/data/prior_model.xlsx.").replace("Other inputs and helper tabs may be laid out freely.","Preserve the inherited workbook layout.")
            brief += TASK_CONTRACT
        (dst / "instruction.md").write_text(brief + WORKFLOW +
            "\nMaintain /work/ic_memo.md alongside /work/model.xlsx at every submission. Use the exact labels below, "
            "two decimal places for values and percentages, and Debt or Converted for each scenario. "
            "Restore the workbook to Base after recording Bear and Bull. The gate freezes both artifacts.\n" + memo_template(1))
        mode="Inherited workbook repair" if takeover else "Financial filing reconstruction"
        (dst / "task.toml").write_text((src / "task.toml").read_text().replace("From-blank integrated",mode+" and integrated"))
        for sub in ("tests", "solution"):
            shutil.copytree(src / sub, dst / sub, dirs_exist_ok=True)
        (dst / "solution/canonical.json").write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n")
        p = dst / "tests/answers.json"
        a = json.loads(p.read_text())
        a["filing_evidence"] = evidence
        s = d["scalar"]
        extra = {"B12": s["beta"], "B14": asset, "B15": increment}
        for spec in a["phases"].values():
            spec["filing_evidence"] = evidence
            for y in [spec["base"]] + [v["expected"] for v in (spec["shocks"] | spec["scenarios"]).values()]:
                y["DCF"].update(extra)
        a.update(a["phases"]["phase3"])
        p.write_text(json.dumps(a, indent=2) + "\n")


if __name__ == "__main__":
    build(
        Path(sys.argv[1]) if len(sys.argv) > 1 else Path("DCFEvalStructured"),
        Path(sys.argv[2]) if len(sys.argv) > 2 else Path("DCFEval"),
    )
