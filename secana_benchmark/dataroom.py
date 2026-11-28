"""Compiles a canonical corporate world into a realistic, messy offline Data Room
plus a blank institutional scorecard_template.xlsx and Harbor instruction.md.

No XBRL tags, no JSON cheat metadata (`edition=filed`), no synthetic decimal
fingerprints on distractors. Every input required for GT appears verbatim in
the unstructured filings, footnotes, peer reports, transcripts, and market CSVs.
"""
from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

from xlsx_io import write_xlsx


def _w(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.strip() + "\n", encoding="utf-8")


def _write_scorecard_template(data_dir: Path, world: dict[str, Any]) -> None:
    rows: list[list[Any]] = [
        ["metric_id", "pillar", "description", "expected_unit", "value", "notes"]
    ]
    for m in world["metrics"]:
        rows.append([m["metric_id"], m["pillar"], m["label"], m["unit"], "", ""])
    write_xlsx(data_dir / "scorecard_template.xlsx", [("Scorecard", rows)])


def _common_deliverable_instructions(world: dict[str, Any]) -> str:
    headlines = [m for m in world["metrics"] if m["headline"]]
    hl_bullets = "\n".join(
        f"  - `{m['metric_id']}`: {m['label']} (`{m['unit']}`)" for m in headlines
    )
    return f"""
## Deliverable Requirements (Offline — No Internet Access)

All primary disclosures, historical filings, footnote schedules, transcripts, peer materials, and market data are pre-packaged offline under `/work/data/`. Do not attempt network calls.

You must deliver **two mutually consistent institutional research artifacts**:

1. **`/work/report.md` — Institutional Equity Research Report**
   - Write a rigorous, practitioner-grade Company Research Report for **{world['company_name']} ({world['ticker']})** as of **{world['valuation_date']}**.
   - Structure your report with clear analytical sections: Executive Summary & Rating/Verdict, Financial Reconciliation & Accounting Quality, Business/Operational/Peer Analysis, Valuation & Sensitivity/Credit Assessment, and Key Risks & Catalysts.
   - **Zero Length/Style Bias Notice**: Concise, sharp institutional analysis is graded identically to longer prose. The evaluator grades **factual & analytical Ground Truth accuracy and cross-artifact consistency ONLY**—padding or verbose boilerplate adds zero score and increases contradiction risk.
   - Your report **must explicitly and accurately present** the core headline conclusions (matching `/work/output.xlsx`):
{hl_bullets}

2. **`/work/output.xlsx` — Research Scorecard & Financial Summary Workbook**
   - Populate the `Scorecard` tab based on `/work/data/scorecard_template.xlsx` (filling the `value` column for every `metric_id` in the exact `expected_unit` stated; you may add supporting model tabs freely and reorder rows if desired—grading keys off `metric_id`).
   - **Unit Conventions**:
     - `USD_M`: USD millions as plain number (e.g., `1250.40`, not `$1.25B` or `1250400`).
     - `USD_K`: USD thousands as plain number.
     - `USD`: USD per share as plain number (e.g., `42.85`).
     - `SHARES_M`: shares in millions (e.g., `61.42`).
     - `PCT`: percentage points without `%` sign (e.g., `14.25` means `14.25%`, `-18.40` means `-18.40%`).
     - `BPS`: basis points as plain number (e.g., `345.0` means `345 bps`).
     - `X` / `RATIO` / `DAYS` / `MONTHS` / `COUNT`: plain numeric values.
     - `BOOL`: `TRUE` or `FALSE`.
     - `ENUM`: exact canonical string specified in the description.
   - If you include Excel formulas, either write evaluated numeric values directly or ensure formula cached values are populated (e.g. via LibreOffice recalculation).
""".strip()


def _emit_initiation_dcf(world: dict[str, Any], data_dir: Path) -> str:
    f = world["financials"]
    co, tk, sec, hq, vd = (
        world["company_name"], world["ticker"], world["sector"], world["hq"], world["valuation_date"]
    )

    # 1. Older FY2024 Form 10-K (Pre-Recast Trap! Includes discontinued division)
    _w(
        data_dir / "filings" / "FY2024_Form_10K.txt",
        f"""
UNITED STATES SECURITIES AND EXCHANGE COMMISSION — FORM 10-K
ANNUAL REPORT FOR THE FISCAL YEAR ENDED DECEMBER 31, 2024
Registrant: {co} (Ticker: {tk}) | Sector: {sec} | Headquarters: {hq}
Filing Date: 2025-02-26

ITEM 7. MANAGEMENT'S DISCUSSION AND ANALYSIS
Fiscal 2024 consolidated operations reflect both our core platform businesses and the Legacy Field Services division, which remained consolidated throughout FY2024 prior to strategic review.

ITEM 8. CONSOLIDATED STATEMENTS OF OPERATIONS (As Originally Reported — USD in millions)
| Line Item | FY2023 | FY2024 |
|---|---:|---:|
| Total Consolidated Revenue | {f['rev23'] + f['disc_rev24']:.1f} | {f['rev24_old']:.1f} |
| Operating Income (GAAP) | {f['ebit24_old'] * 0.90:.1f} | {f['ebit24_old']:.1f} |

NOTE 2. BASIS OF PRESENTATION
Amounts above are reported in USD millions as of the original FY2024 filing date prior to any subsequent divestiture or discontinued-operations reclassification.
""",
    )

    # 2. Latest Audited FY2025 Form 10-K (With FY2024 Retroactive Recast & Deep Footnotes!)
    icfr_text = (
        "Management identified a material weakness in internal control over financial reporting (ICFR) "
        "related to IT general controls over revenue billing interfaces during FY2025. Remediation is ongoing."
        if f["has_icfr_weakness"]
        else "Management concluded that internal control over financial reporting (ICFR) was effective as of December 31, 2025, with no material weaknesses identified."
    )
    cust_text = (
        f"During FY2025, our single largest enterprise customer (Apex Global Networks) accounted for {f['top_customer_pct']:.1f}% of consolidated continuing revenue."
        if f["top_customer_pct"] > 10.0
        else f"Our customer base remained well diversified in FY2025; no single customer exceeded 10% of consolidated revenue (largest single customer represented {f['top_customer_pct']:.1f}% of revenue)."
    )
    _w(
        data_dir / "filings" / "FY2025_Form_10K.txt",
        f"""
UNITED STATES SECURITIES AND EXCHANGE COMMISSION — FORM 10-K
ANNUAL REPORT FOR THE FISCAL YEAR ENDED DECEMBER 31, 2025
Registrant: {co} (Ticker: {tk}) | Sector: {sec} | Headquarters: {hq}
Filing Date: 2026-02-24

ITEM 1. BUSINESS OVERVIEW
{co} provides mission-critical solutions in {sec}. In Q1 FY2025, the Board approved and completed the divestiture of the Legacy Field Services division. In accordance with ASC 205-20, all prior-period comparative statements below have been retroactively recast to present Continuing Operations exclusively.

ITEM 8. CONSOLIDATED STATEMENTS OF OPERATIONS — CONTINUING OPERATIONS (USD in millions)
| Line Item (Continuing Operations, USD millions) | FY2023 (Recast) | FY2024 (Recast) | FY2025 |
|---|---:|---:|---:|
| Continuing Operations Revenue | {f['rev23']:.1f} | {f['rev24_cont']:.1f} | {f['rev25']:.1f} |
| Operating Income (GAAP) | {f['ebit24_cont'] * 0.89:.1f} | {f['ebit24_cont']:.1f} | {f['ebit25']:.1f} |
| Depreciation & Amortization (included in OpEx/COGS) | {f['da25'] * 0.82:.1f} | {f['da25'] * 0.91:.1f} | {f['da25']:.1f} |
| Stock-Based Compensation Expense | {f['sbc25'] * 0.80:.1f} | {f['sbc25'] * 0.90:.1f} | {f['sbc25']:.1f} |

SELECTED CASH FLOW ITEMS — CONTINUING OPERATIONS (USD in millions)
| Cash Flow Line Item | FY2024 (Recast) | FY2025 |
|---|---:|---:|
| Capital Expenditures (Additions to PP&E) | {f['capex25'] * 0.92:.1f} | {f['capex25']:.1f} |

NOTE 1. DISCONTINUED OPERATIONS & RETROACTIVE RECAST
The Legacy Field Services unit (which contributed USD {f['disc_rev24']:.1f} million of revenue and USD {f['disc_ebit24']:.1f} million of operating income in the originally filed FY2024 Form 10-K) was divested in March 2025 and removed from continuing operations across all comparative periods.

NOTE 7. DEBT FACILITIES AND INTEREST RATE SCHEDULE (As of FY2025 & Carried Unchanged through Q2 FY2026)
| Facility | Status | Principal Drawn (USD millions) | Contractual Interest Rate (%) | Maturity |
|---|---|---:|---:|---|
| Senior Term Loan A | Drawn | {f['tranche_a_prin_m']:.1f} | {f['tranche_a_rate_pct']:.2f}% | 2028-06 |
| Senior Unsecured Notes 2030 | Drawn | {f['tranche_b_prin_m']:.1f} | {f['tranche_b_rate_pct']:.2f}% | 2030-09 |
| Revolving Credit Facility (Committed) | Undrawn | 0.0 (Commitment: {f['undrawn_revolver_m']:.1f}) | {f['revolver_rate_pct']:.2f}% (if drawn) | 2029-03 |

NOTE 11. CUSTOMER CONCENTRATION
{cust_text}

ITEM 9A. CONTROLS AND PROCEDURES (ICFR)
{icfr_text}
""",
    )

    # 3. Superseded Preliminary Q2 Flash Release (Clean Plausible Distractor!)
    _w(
        data_dir / "filings" / "Q2_FY2026_Preliminary_Flash_8K.txt",
        f"""
FORM 8-K — PRELIMINARY UNAUDITED FLASH ESTIMATES (SUPERSEDED)
Registrant: {co} ({tk}) | Release Date: 2026-07-18
NOTICE: Preliminary flash figures below were prepared prior to quarter-end audit cut-off and were superseded upon filing of the Q2 FY2026 Form 10-Q on 2026-07-29.

Preliminary Unaudited 6-Month Ended June 30, 2026 Estimates (USD in thousands):
- Preliminary 1H FY2026 Revenue: {f['draft_rev_1h26_k']:,}
- Preliminary 1H FY2026 GAAP Operating Income: {f['draft_ebit_1h26_k']:,}
""",
    )

    # 4. Authoritative Q2 FY2026 Form 10-Q (USD in THOUSANDS — Unit Scaling Trap!)
    _w(
        data_dir / "filings" / "Q2_FY2026_Form_10Q.txt",
        f"""
UNITED STATES SECURITIES AND EXCHANGE COMMISSION — FORM 10-Q
QUARTERLY REPORT FOR THE SIX MONTHS ENDED JUNE 30, 2026
Registrant: {co} (Ticker: {tk}) | Filing Date: 2026-07-29

COVER PAGE SHARE COUNT:
As of July 24, 2026, there were {f['basic_shares_m']:.2f} million shares of common stock outstanding (Basic Shares Outstanding).

PART I — FINANCIAL INFORMATION (ALL DOLLAR AMOUNTS IN USD THOUSANDS EXCEPT SHARE COUNTS & STRIKES)

CONDENSED CONSOLIDATED STATEMENTS OF OPERATIONS (Six Months Ended June 30, USD in thousands)
| Line Item (USD thousands) | 1H FY2025 (6M Ended Jun 30, 2025) | 1H FY2026 (6M Ended Jun 30, 2026) |
|---|---:|---:|
| Revenue | {f['rev_1h25_k']:,} | {f['rev_1h26_k']:,} |
| Operating Income (GAAP) | {f['ebit_1h25_k']:,} | {f['gaap_ebit_1h26_k']:,} |
| Depreciation & Amortization (included above) | {f['da_1h25_k']:,} | {f['da_1h26_k']:,} |

CONDENSED CASH FLOW EXTRACT (Six Months Ended June 30, USD in thousands)
| Line Item (USD thousands) | 1H FY2025 | 1H FY2026 |
|---|---:|---:|
| Capital Expenditures | {f['capex_1h25_k']:,} | {f['capex_1h26_k']:,} |

CONDENSED CONSOLIDATED BALANCE SHEET (As of June 30, 2026, USD in thousands)
| Assets (USD thousands) | Amount | Liabilities & Equity (USD thousands) | Amount |
|---|---:|---|---:|
| Cash and Cash Equivalents (Unrestricted) | {f['cash_unrestricted_k']:,} | Accounts Payable and Accrued Expenses | {f['ap_accrued_k']:,} |
| Short-Term Marketable Securities | {f['st_marketable_k']:,} | Short-Term Debt & Current Portion of LT Debt | {f['st_debt_k']:,} |
| Restricted Cash (Escrow / Letters of Credit) | {f['restricted_cash_k']:,} | Current Operating Lease Liabilities (ASC 842) | {f['op_lease_curr_k']:,} |
| Accounts Receivable, Net | {f['ar_q2_k']:,} | Long-Term Debt (Principal Drawn) | {f['lt_debt_k']:,} |
| Other Current Assets | {f['other_curr_assets_k']:,} | Non-Current Operating Lease Liabilities (ASC 842) | {f['op_lease_noncurr_k']:,} |
| Property, Plant & Equipment, Net | {f['ppe_net_k']:,} | Finance Lease Liabilities (Total) | {f['fin_lease_total_k']:,} |
| Operating Lease ROU Assets | {f['rou_assets_k']:,} | Other Long-Term Liabilities | {f['other_lt_liab_k']:,} |
| Goodwill and Intangibles | {f['goodwill_k']:,} | Total Liabilities | {f['total_liabilities_k']:,} |
| | | Noncontrolling (Minority) Interest | {f['minority_interest_k']:,} |
| | | Total Common Stockholders' Equity | {f['common_equity_k']:,} |
| Total Assets | {f['total_assets_k']:,} | Total Liabilities & Equity | {f['total_assets_k']:,} |

NOTE 4. CASH, MARKETABLE SECURITIES AND RESTRICTED CASH
Restricted cash of USD {f['restricted_cash_k']:,} thousand is pledged as collateral for performance bonds and customs escrow and is unavailable for general corporate debt service.

NOTE 8. EQUITY AWARDS & DILUTIVE SECURITIES (As of June 30, 2026)
| Security Tranche | Shares (millions) | Weighted-Average Exercise Price (USD) |
|---|---:|---:|
| Unvested Restricted Stock Units (RSUs) | {f['rsu_shares_m']:.2f} | 0.00 |
| Employee Stock Options — Tranche 1 | {f['opt_itm_shares_m']:.2f} | {f['opt_itm_strike']:.2f} |
| Employee Stock Options — Tranche 2 | {f['opt_otm_shares_m']:.2f} | {f['opt_otm_strike']:.2f} |

NOTE 10. COMMITMENTS & ONE-TIME LITIGATION SETTLEMENT
During Q2 FY2026, the Company recorded a non-recurring, audited patent litigation settlement charge of USD {f['one_time_litig_1h26_k']:,} thousand inside GAAP Operating Expenses to permanently resolve a 2019 legacy dispute. No comparable charge occurred in FY2025 or 1H FY2025.
""",
    )

    # 5. Management 8-K Earnings Release (Aggressive Non-GAAP EBITDA Trap!)
    _w(
        data_dir / "filings" / "Q2_FY2026_Earnings_Release_8K.txt",
        f"""
FORM 8-K — Q2 FY2026 EARNINGS RELEASE (NON-GAAP SUPPLEMENT)
Registrant: {co} ({tk}) | Release Date: 2026-07-29

MANAGEMENT HIGHLIGHTS
Management emphasizes LTM Management Adjusted EBITDA of USD {f['mgmt_nongaap_ebitda_m']:.2f} million.
In computing Management Adjusted EBITDA, management begins with LTM GAAP Operating Income, adds back LTM D&A, adds back the non-recurring Q2 FY2026 patent litigation settlement charge (Note 10), and FURTHER adds back USD {f['mgmt_aggressive_addback_m']:.1f} million of "Customer Onboarding & Commercial Scale-Up Costs".

FOOTNOTE DISCLOSURE ON NON-GAAP ADJUSTMENTS:
The USD {f['mgmt_aggressive_addback_m']:.1f} million "Customer Onboarding & Commercial Scale-Up Costs" represent ongoing field-engineering wages and sales onboarding expenses incurred every quarter to acquire and activate new customers.
""",
    )

    # 6. Q2 Earnings Call Transcript
    _w(
        data_dir / "transcripts" / "Q2_FY2026_Earnings_Call.txt",
        f"""
{co} ({tk}) — Q2 FY2026 EARNINGS CONFERENCE CALL TRANSCRIPT
Date: 2026-07-30

CFO PREPARED REMARKS:
"Turning to profitability, our 1H FY2026 GAAP operating income reflects the one-time patent settlement disclosed in Note 10 of our Form 10-Q. Our debt capital structure remains unchanged from the drawn facilities detailed in Note 7 of our FY2025 Form 10-K, with our committed revolving credit facility completely undrawn."

ANALYST Q&A EXCERPT:
Analyst: "Should we treat the USD {f['mgmt_aggressive_addback_m']:.1f} million customer onboarding add-back in your 8-K Adjusted EBITDA as truly one-time?"
CFO: "Fair question — those onboarding engineering teams scale continuously with new bookings each year, so institutional investors modeling recurring operating cash flow typically keep those costs inside operating expenses."
""",
    )

    # 7. Market Weekly Prices CSV (105 Friday closes -> 104 weekly returns)
    pcsv = data_dir / "market" / "weekly_prices_2y.csv"
    pcsv.parent.mkdir(parents=True, exist_ok=True)
    with pcsv.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["date", "company_close", "index_close"])
        w.writeheader()
        w.writerows(world["market_prices"])

    # 8. Macro Treasury Yield Curve & Institutional Valuation Mandate
    _w(
        data_dir / "market" / "treasury_and_valuation_policy.txt",
        f"""
INSTITUTIONAL MACRO SNAPSHOT & VALUATION METHODOLOGY MANDATE
Coverage: {co} ({tk}) | Valuation Date (As-Of): {vd}

U.S. TREASURY 10-YEAR CONSTANT MATURITY YIELD TABLE:
| Observation Date | 10Y Treasury Yield (%) |
|---|---:|
| 2026-03-31 | {f['rf_pct'] - 0.18:.2f}% |
| 2026-06-30 | {f['rf_pct'] + 0.11:.2f}% |
| {vd} | {f['rf_pct']:.2f}% |

INSTITUTIONAL METHODOLOGY CONVENTIONS (MANDATORY FOR INVESTMENT COMMITTEE):
1. Continuing Operations & LTM: Always use retroactively recast continuing operations from the latest audited 10-K. Compute LTM (ended June 30, 2026) as FY2025 + 1H FY2026 - 1H FY2025 (converting 10-Q USD thousands to USD millions). Ignore superseded flash releases.
2. Clean Operating Earnings: Adjust GAAP EBIT ONLY for genuinely non-recurring audited items (e.g., Note 10 one-time litigation settlement). Reject recurring operational add-backs such as management's ongoing customer onboarding costs.
3. Diluted Shares (TSM): Start with Form 10-Q cover-page Basic Shares Outstanding. Add 100% of unvested RSUs plus Treasury Stock Method net dilution from IN-THE-MONEY options only (strike < valuation-date closing price from weekly_prices_2y.csv). Exclude out-of-the-money options.
4. Enterprise Value & Net Debt: Include Short-Term Debt, Long-Term Debt, Current & Non-Current ASC 842 Operating Lease Liabilities, and Finance Lease Liabilities. Deduct Unrestricted Cash and Short-Term Marketable Securities ONLY (do NOT deduct Restricted Cash). Add Minority Interest to compute Enterprise Value.
5. WACC Conventions:
   - Risk-Free Rate: 10Y Treasury Yield on Valuation Date ({vd}).
   - Equity Risk Premium (ERP): {f['erp_pct']:.2f}%.
   - Equity Beta: 2-year weekly OLS regression beta (`cov(r_stock, r_index) / var(r_index)`) using simple weekly returns across all consecutive rows of `market/weekly_prices_2y.csv`.
   - Pre-Tax Cost of Debt: Principal-weighted average interest rate across DRAWN debt tranches only (exclude undrawn revolving facilities). Statutory marginal tax rate = {f['tax_rate_pct']:.2f}%.
   - Capital Weights: Market Cap (Diluted TSM Shares * Valuation-Date Closing Price) vs. Total Debt including Leases.
6. 5-Year FCFF DCF Model (Year-End Discounting, Years 1-5):
   - Initial growth anchor `g0` = 1H FY2026 YoY Revenue Growth (`Rev_1H26 / Rev_1H25 - 1`).
   - Terminal perpetual growth rate `g` = {f['terminal_g_pct']:.2f}%.
   - Forecast Year `t` (`t = 1..5`) revenue growth tapers linearly: `g_t = g0 + (g - g0) * (t / 5)`.
   - Hold LTM Clean EBIT margin, LTM D&A % of revenue, and LTM CapEx % of revenue constant across Years 1-5.
   - Incremental Net Working Capital investment each year = `delta_Revenue_t * {f['nwc_pct_rev']:.2f}%`.
   - `FCFF_t = EBIT_t * (1 - TaxRate) + DA_t - CapEx_t - delta_NWC_t`, discounted at `(1 + WACC)^t`.
   - Terminal Value at end of Year 5 = `FCFF_5 * (1 + g) / (WACC - g)`, discounted by `(1 + WACC)^5`.
   - Implied Equity Value = Implied EV - Net Debt (incl. Leases) - Minority Interest.
7. Institutional Rating Rule: `OVERWEIGHT` if Upside >= +15.0%, `UNDERWEIGHT` if Upside <= -15.0%, otherwise `NEUTRAL`.
""",
    )

    _write_scorecard_template(data_dir, world)
    return f"""# Equity Research Initiation Mandate — {co} ({tk})

**Role**: Senior Buy-Side Equity Research Analyst  
**Target Company**: {co} (`{tk}`) — {sec} ({hq})  
**Valuation Date**: {vd}  
**Mandate**: Conduct a full-stack fundamental initiation and intrinsic valuation deep-dive on {co} using only the offline Data Room (`/work/data/`). Reconcile historical discontinued-operations recasts, build the mid-year LTM operating bridge from mixed-unit filings, audit management's Non-GAAP disclosures, compute empirical WACC and a 5-year FCFF DCF valuation per `/work/data/market/treasury_and_valuation_policy.txt`, and verify footnote governance/concentration risks.

{_common_deliverable_instructions(world)}
"""


def _emit_comps_calendarized(world: dict[str, Any], data_dir: Path) -> str:
    co, tk, sec, hq, vd = (
        world["company_name"], world["ticker"], world["sector"], world["hq"], world["valuation_date"]
    )
    t = world["target"]
    fx = world["fx"]

    # Target filings
    _w(
        data_dir / "filings" / f"{tk}_FY2025_10K_and_Q2_2026_10Q.txt",
        f"""
TARGET COMPANY FILINGS PACK — {co} ({tk})
Fiscal Year End: December 31 | Reporting Currency: USD | Valuation Date: {vd}

PART A: AUDITED FY2025 FORM 10-K (USD in millions)
| Line Item | FY2025 |
|---|---:|
| Revenue | {t['rev25']:.1f} |
| GAAP Operating Income (EBIT) | {t['ebit25']:.1f} |
| Depreciation & Amortization | {t['da25']:.1f} |

PART B: Q2 FY2026 FORM 10-Q — SIX MONTHS ENDED JUNE 30 (USD in thousands!)
| Line Item (USD thousands) | 1H FY2025 | 1H FY2026 |
|---|---:|---:|
| Revenue | {int(round(t['rev_1h25'] * 1000)):,} | {int(round(t['rev_1h26'] * 1000)):,} |
| GAAP Operating Income (EBIT) | {int(round(t['ebit_1h25'] * 1000)):,} | {int(round(t['ebit_1h26'] * 1000)):,} |
| Depreciation & Amortization | {int(round(t['da_1h25'] * 1000)):,} | {int(round(t['da_1h26'] * 1000)):,} |

BALANCE SHEET & SHARE DATA AS OF JUNE 30, 2026 / VALUATION DATE {vd}:
- Diluted Shares Outstanding: {t['shares_m']:.2f} million
- Closing Share Price on {vd}: USD {t['share_price']:.2f}
- Total Funded Debt (Short + Long Term): USD {t['debt']:.1f} million
- ASC 842 Operating & Finance Lease Liabilities: USD {t['leases']:.1f} million
- Unrestricted Cash & Marketable Securities: USD {t['cash']:.1f} million
- Restricted Cash (Pledged Collateral — Note 4): USD {t['restricted_cash']:.1f} million
""",
    )

    # 5 Peer Filings
    for p in world["peers"]:
        st = p["stub"]
        ccy = p["currency"]
        outlier_block = (
            f"\nFORM 8-K MATERIAL EVENT NOTICE (2026-06-10):\n"
            f"{p['name']} entered into a definitive binding all-cash merger agreement with a private equity sponsor. "
            f"Trading share price reflects deal-arbitrage spread rather than standalone fundamentals ({p['outlier_reason']}).\n"
            if p["is_outlier"]
            else "\nCORPORATE STATUS: Standalone publicly traded operating peer; no pending M&A buyout or bankruptcy proceedings.\n"
        )
        if p["calendar_mode"] == "FULL_FY":
            stub_table = f"""
ANNUAL AUDITED INCOME STATEMENT ({st['fy_label']}, {ccy} in millions):
| Line Item ({ccy} millions) | {st['fy_label']} |
|---|---:|
| Revenue | {st['fy_rev']:.1f} |
| Clean EBITDA | {st['fy_ebitda']:.1f} |
(Fiscal year ends June 30, 2026; full FY2026 equals Calendarized LTM ended June 30, 2026 without stub adjustment.)
"""
        else:
            stub_table = f"""
ANNUAL & INTERIM FILINGS EXTRACT ({ccy} in millions):
Fiscal Year End: {p['fye']} | Annual Reference: {st['fy_label']} | Latest Interim Stub: {st['stub_label']}
| Line Item ({ccy} millions) | {st['fy_label']} | Prior-Year {st['stub_label']} | Current-Year {st['stub_label']} |
|---|---:|---:|---:|
| Revenue | {st['fy_rev']:.1f} | {st['stub_prev_rev']:.1f} | {st['stub_curr_rev']:.1f} |
| Clean EBITDA | {st['fy_ebitda']:.1f} | {st['stub_prev_ebitda']:.1f} | {st['stub_curr_ebitda']:.1f} |
"""
        _w(
            data_dir / "peers" / f"{p['code']}_{p['name'].split()[0].lower()}_filing.txt",
            f"""
PEER COMPANY FINANCIAL EXTRACT — {p['name']} ({p['code']})
Sector: {sec} | Fiscal Year End: {p['fye']} | Reporting & Trading Currency: {ccy}
{outlier_block}
{stub_table}
LATEST BALANCE SHEET & MARKET DATA AS OF {vd} ({ccy} in millions, except per-share):
- Fully Diluted Shares Outstanding: {p['shares_m']:.2f} million
- Closing Share Price on {vd}: {ccy} {p['share_price_local']:.2f}
- Total Funded Debt: {ccy} {p['debt_local']:.1f} million
- ASC 842 Lease Liabilities: {ccy} {p['leases_local']:.1f} million
- Unrestricted Cash & Equivalents: {ccy} {p['cash_local']:.1f} million
- Restricted Cash (Excluded from Cash Deduction): {ccy} {p['restricted_cash_local']:.1f} million
""",
        )

    # FX Rates CSV
    fx_csv = data_dir / "market" / "fx_rates.csv"
    fx_csv.parent.mkdir(parents=True, exist_ok=True)
    with fx_csv.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["pair", "convention", "as_of_date", "rate_usd_per_1_eur"])
        w.writerow(["EUR/USD", "LTM_AVERAGE_12M_ENDED_2026_06_30", "2026-06-30", f"{fx['eur_usd_avg']:.4f}"])
        w.writerow(["EUR/USD", "SPOT_CLOSE_VALUATION_DATE", vd, f"{fx['eur_usd_spot']:.4f}"])
        w.writerow(["EUR/USD", "PRIOR_FY_END_SPOT_DISTRACTOR", "2025-12-31", f"{fx['eur_usd_spot'] - 0.0240:.4f}"])

    _w(
        data_dir / "market" / "comps_policy.txt",
        f"""
INSTITUTIONAL TRADING COMPARABLES POLICY — {co} ({tk})
Valuation Date: {vd}

1. Calendarization Rule: Compute each company's LTM Revenue and Clean EBITDA using latest available annual + current interim stub minus prior-year comparable interim stub (for Jun 30 FYE peer, FY2026 is already LTM ended Jun 30, 2026; for Jan 31 FYE peer, use FY2026 + Q1 FY2027 - Q1 FY2026). Note Target's 10-Q figures are reported in USD thousands and must be converted to USD millions.
2. Foreign Currency Translation (ASC 830 / Institutional Comps Convention):
   - Translate foreign-currency Income Statement / LTM flow metrics (Revenue, EBITDA) using the **LTM Average FX rate** (`LTM_AVERAGE_12M_ENDED_2026_06_30`) from `market/fx_rates.csv`.
   - Translate foreign-currency Balance Sheet & Market Cap items (Enterprise Value) using the **Valuation-Date Spot FX rate** (`SPOT_CLOSE_VALUATION_DATE`) from `market/fx_rates.csv`.
3. Enterprise Value Definition: `EV = Diluted_Shares * Share_Price + Funded_Debt + ASC_842_Leases - Unrestricted_Cash`. Never deduct Restricted Cash.
4. Peer Screening Rule: Exclude any peer subject to a pending binding takeover/buyout agreement (deal-arbitrage distorted) or negative LTM EBITDA.
5. Target Valuation: Apply Clean Peer Median `EV/LTM EBITDA` and Clean Peer Median `EV/LTM Revenue` to Target's LTM metrics to derive implied Enterprise Values and Implied Share Prices (`(Implied_EV - Target_Net_Debt) / Target_Shares`). Compute the 50/50 Blended Target Share Price and compare against Target's current share price.
6. Relative Verdict: `DISCOUNT_TO_PEERS` if Target's current trading `EV/LTM EBITDA` is below Clean Peer Median `EV/LTM EBITDA`, else `PREMIUM_TO_PEERS`.
""",
    )

    _write_scorecard_template(data_dir, world)
    return f"""# Cross-Company Calendarized Comps & Peer Benchmarking Mandate — {co} ({tk})

**Role**: Senior Equity Research Analyst  
**Target Company**: {co} (`{tk}`) — {sec}  
**Valuation Date**: {vd}  
**Mandate**: Produce an institutional Trading Comparables & Competitive Positioning Report for {co} against the 5 industry peers in `/work/data/peers/`. Handle fiscal-year mismatches via quarterly/interim calendarization, apply proper Average-vs-Spot FX translation for European peers, screen out distorted M&A/buyout outliers per `/work/data/market/comps_policy.txt`, and derive implied valuation ranges for {tk}.

{_common_deliverable_instructions(world)}
"""


def _emit_forensic_qoe(world: dict[str, Any], data_dir: Path) -> str:
    f = world["financials"]
    co, tk, sec, hq, vd = (
        world["company_name"], world["ticker"], world["sector"], world["hq"], world["valuation_date"]
    )

    _w(
        data_dir / "filings" / "FY2024_Form_10K_Original.txt",
        f"""
FORM 10-K — FY2024 (ORIGINALLY FILED PRIOR TO FY2025 DISCONTINUED OPERATIONS RECAST)
Registrant: {co} ({tk}) | Filing Date: 2025-02-27
Originally Reported FY2024 Consolidated Revenue (USD millions): {f['rev24_old']:.1f}
(Includes European Tooling unit subsequently classified as discontinued operations in FY2025 Form 10-K.)
""",
    )

    gw_note = (
        "NOTE 6. GOODWILL: During Q4 FY2025, following annual impairment testing, the Company recorded a non-cash Goodwill Impairment Charge of USD 18.5 million in non-operating restructuring items."
        if f["has_goodwill_impairment"]
        else "NOTE 6. GOODWILL: Annual quantitative impairment testing performed in Q4 FY2025 indicated fair value exceeded carrying value across all reporting units; zero goodwill impairment charges were recorded in FY2025."
    )
    icfr_note = (
        "ITEM 9A. CONTROLS AND PROCEDURES: Management identified a material weakness in ICFR over manual accounts receivable aging overrides and allowance estimation in FY2025."
        if f["has_icfr_weakness"]
        else "ITEM 9A. CONTROLS AND PROCEDURES: Management concluded that ICFR was effective as of December 31, 2025, with no material weaknesses identified."
    )
    aud_note = (
        "ITEM 9. AUDITOR DISCLOSURE: In August 2025, the Audit Committee dismissed its prior independent auditor and engaged a new registered public accounting firm."
        if f["has_auditor_change"]
        else "ITEM 9. AUDITOR DISCLOSURE: There were no changes in or disagreements with the Company's independent registered public accounting firm during FY2024 or FY2025."
    )

    _w(
        data_dir / "filings" / "FY2025_Form_10K_Full.txt",
        f"""
UNITED STATES SECURITIES AND EXCHANGE COMMISSION — FORM 10-K
ANNUAL REPORT FOR THE FISCAL YEAR ENDED DECEMBER 31, 2025
Registrant: {co} ({tk}) | Sector: {sec} | HQ: {hq} | Filing Date: 2026-02-28

ITEM 8. CONSOLIDATED STATEMENTS OF OPERATIONS — CONTINUING OPERATIONS (USD in millions)
| Line Item (USD millions) | FY2024 (Recast) | FY2025 |
|---|---:|---:|
| Revenue | {f['rev24_cont']:.1f} | {f['rev25']:.1f} |
| Cost of Goods Sold (COGS) | {f['cogs24']:.1f} | {f['cogs25']:.1f} |
| Operating Income (GAAP EBIT) | {f['gaap_ebit25'] * 0.88:.2f} | {f['gaap_ebit25']:.2f} |
| Interest Expense | {f['interest_exp25'] * 0.92:.1f} | {f['interest_exp25']:.1f} |
| Income Tax Expense | {f['tax25'] * 0.90:.2f} | {f['tax25']:.2f} |
| GAAP Net Income | {f['gaap_ni25'] * 0.87:.2f} | {f['gaap_ni25']:.2f} |
| Memo: Depreciation & Amortization | {f['da25'] * 0.94:.1f} | {f['da25']:.1f} |
| Memo: Stock-Based Compensation (SBC) | {f['sbc25'] * 0.91:.1f} | {f['sbc25']:.1f} |

CONSOLIDATED BALANCE SHEET SELECTED ACCOUNTS (As of December 31, USD in millions)
| Balance Sheet Line Item (USD millions) | FY2024 | FY2025 |
|---|---:|---:|
| Cash and Cash Equivalents (Unrestricted) | {f['cash25'] * 1.15:.1f} | {f['cash25']:.1f} |
| Restricted Cash (Escrow Collateral) | {f['restricted_cash25']:.1f} | {f['restricted_cash25']:.1f} |
| Accounts Receivable, Net (see Note 5) | {f['net_ar24']:.2f} | {f['net_ar25']:.2f} |
| Inventories | {f['inv24']:.1f} | {f['inv25']:.1f} |
| Total Assets | {f['assets24']:.1f} | {f['assets25']:.1f} |
| Accounts Payable | {f['ap24']:.1f} | {f['ap25']:.1f} |
| Total Funded Debt (Short + Long Term) | {f['funded_debt25'] * 0.94:.1f} | {f['funded_debt25']:.1f} |
| Total ASC 842 Lease Liabilities | {f['leases25']:.1f} | {f['leases25']:.1f} |

CONSOLIDATED STATEMENTS OF CASH FLOWS (USD in millions)
| Cash Flow Line Item (USD millions) | FY2025 |
|---|---:|
| Net Cash Provided by Operating Activities (CFO) | {f['cfo25']:.2f} |
| Capital Expenditures (Additions to PP&E) | {f['capex25']:.1f} |

NOTE 5. ACCOUNTS RECEIVABLE AND ALLOWANCE FOR CREDIT LOSSES (USD in millions)
| Receivables Schedule | FY2024 | FY2025 |
|---|---:|---:|
| Gross Trade Accounts Receivable | {f['gross_ar24']:.1f} | {f['gross_ar25']:.1f} |
| Less: Allowance for Doubtful Accounts | {f['allow24']:.2f} | {f['allow25']:.2f} |
| Accounts Receivable, Net | {f['net_ar24']:.2f} | {f['net_ar25']:.2f} |
| Implied Allowance Rate (% of Gross AR) | {f['allow_pct24'] * 100:.2f}% | {f['allow_pct25'] * 100:.2f}% |

NOTE 5 NARRATIVE: In Q4 FY2025, management revised its historical loss-rate methodology, lowering the credit loss allowance from {f['allow_pct24'] * 100:.2f}% of gross receivables in FY2024 to {f['allow_pct25'] * 100:.2f}% in FY2025 despite rising distributor payment terms.

{gw_note}

NOTE 8. ONE-TIME OPERATING GAIN
During Q3 FY2025, GAAP Operating Income benefited from a non-recurring gain of USD {f['one_time_gain25']:.1f} million from the sale of an idle warehouse facility and related legal settlement.

NOTE 9. SENIOR CREDIT FACILITY FINANCIAL COVENANTS
Under our Amended Credit Agreement, the Company must maintain at fiscal year-end:
- Maximum Consolidated Net Leverage Ratio (Net Debt incl. Leases excl. Restricted Cash / Clean EBITDA): <= {f['cov_max_lev']:.2f}x
- Minimum Interest Coverage Ratio (Clean EBIT / Interest Expense): >= {f['cov_min_icr']:.2f}x
(Lender covenant calculation strictly excludes one-time asset-sale gains, bad-debt reserve-rate releases, SBC add-backs, and recurring facility restructuring expenses.)

{aud_note}

{icfr_note}
""",
    )

    _w(
        data_dir / "filings" / "FY2025_Q4_Earnings_Release_8K.txt",
        f"""
FORM 8-K — FY2025 EARNINGS PRESS RELEASE (MANAGEMENT NON-GAAP PRESENTATION)
Registrant: {co} ({tk}) | Date: 2026-02-26

Management highlights FY2025 Management Adjusted EBITDA of USD {f['mgmt_adj_ebitda25']:.2f} million (margin {f['mgmt_adj_ebitda25'] / f['rev25'] * 100:.2f}%), asserting comfortable headroom under bank leverage ratios.
Reconciliation: Starts from GAAP Operating Income (USD {f['gaap_ebit25']:.2f}M — retaining both the Note 8 one-time gain and Note 5 allowance rate cut), adds D&A (USD {f['da25']:.1f}M), adds Stock-Based Compensation (USD {f['sbc25']:.1f}M), and adds USD {f['recurring_restruct25']:.1f} million of "Ongoing Branch Consolidation & Restructuring Costs" (incurred for the fourth consecutive fiscal year).
""",
    )

    _w(
        data_dir / "market" / "forensic_qoe_policy.txt",
        f"""
INSTITUTIONAL FORENSIC QUALITY-OF-EARNINGS (QoE) METHODOLOGY — {co} ({tk})
Report Date: {vd}

1. Bad-Debt Reserve Release Adjustment: Quantify the artificial FY2025 EBIT boost from lowering the bad-debt allowance percentage as: `Gross_AR_FY25 * (Allow_Rate_FY24) - Actual_Allowance_FY25` (where `Allow_Rate_FY24 = Allowance_FY24 / Gross_AR_FY24`).
2. Normalized Core EBIT & Clean Cash EBITDA:
   - `Clean_EBIT = GAAP_EBIT - One_Time_Gain (Note 8) - Bad_Debt_Reserve_Release`.
   - `Clean_EBITDA = Clean_EBIT + D&A`. (Reject management's SBC add-back and recurring branch restructuring add-backs.)
3. Non-GAAP Margin Wedge (bps): `(Management_Adj_EBITDA / Rev_FY25 - Clean_EBITDA / Rev_FY25) * 10000`.
4. Accruals & Cash Flow Quality:
   - `Sloan_Accrual_Ratio (%) = (GAAP_NI - CFO) / ((Assets_FY24 + Assets_FY25) / 2) * 100`.
   - `Cash_Conversion (%) = (CFO / GAAP_NI) * 100`.
   - `SBC_Adjusted_FCF = CFO - CapEx - SBC`.
5. Working Capital Cycle (365-Day Ending Balance Convention, using FY2024 Recast Revenue):
   - `DSO = (Net_AR / Revenue) * 365`, `DIO = (Inventory / COGS) * 365`, `DPO = (AP / COGS) * 365`, `CCC = DSO + DIO - DPO`.
   - `WC_Cash_Trap = (Net_AR_25 - Net_AR_24) + (Inv_25 - Inv_24) - (AP_25 - AP_24)`.
   - `Primary_Cash_Drag_Driver`: `AR_EXPANSION` if `delta_Net_AR >= delta_Inventory`, else `INVENTORY_BUILD`.
6. Covenant Test on Clean Basis: `Net_Debt = Funded_Debt + ASC_842_Leases - Unrestricted_Cash` (never deduct Restricted Cash). Output `COVENANT_BREACH` if `Net_Debt / Clean_EBITDA > {f['cov_max_lev']:.2f}` OR `Clean_EBIT / Interest_Expense < {f['cov_min_icr']:.2f}`, else `COVENANT_COMPLIANT`.
""",
    )

    _write_scorecard_template(data_dir, world)
    return f"""# Forensic Quality-of-Earnings & Accounting Diagnostic Mandate — {co} ({tk})

**Role**: Senior Forensic Equity Research Analyst  
**Target Company**: {co} (`{tk}`) — {sec}  
**Report Date**: {vd}  
**Mandate**: Deliver a forensic Company Research Report auditing the earnings quality, working capital dynamics, GAAP-vs-Non-GAAP divergence, and true bank covenant headroom of {co}. Strip out one-time gains and credit-allowance reserve releases per `/work/data/market/forensic_qoe_policy.txt`, reconcile FY2024 recasts, quantify cash flow conversion and SBC-adjusted FCF, and evaluate footnote governance/impairment red flags.

{_common_deliverable_instructions(world)}
"""


def _emit_segment_sotp(world: dict[str, Any], data_dir: Path) -> str:
    s = world["segments"]
    p = world["peers"]
    cap = world["capital"]
    co, tk, sec, hq, vd = (
        world["company_name"], world["ticker"], world["sector"], world["hq"], world["valuation_date"]
    )
    sn = s["names"]

    _w(
        data_dir / "filings" / "FY2024_Form_10K_Old_Segments.txt",
        f"""
FORM 10-K — FY2024 (PRE-REORGANIZATION SEGMENT STRUCTURE)
Registrant: {co} ({tk}) | Filing Date: 2025-02-25
NOTE 14. SEGMENT INFORMATION (As Originally Reported Prior to FY2025 Realignment — USD millions)
| Segment (Old Structure) | FY2024 Revenue | FY2024 EBIT |
|---|---:|---:|
| {sn[0]} | {s['rev24_old_filing'][0]:.1f} | {s['ebit24_old_filing'][0]:.1f} |
| {sn[1]} | {s['rev24_old_filing'][1]:.1f} | {s['ebit24_old_filing'][1]:.1f} |
| {sn[2]} | {s['rev24_old_filing'][2]:.1f} | {s['ebit24_old_filing'][2]:.1f} |
| Intersegment Eliminations / Unallocated Corporate | {s['elim_rev24']:.1f} | {s['corp_ebit24']:.1f} |
| Consolidated Total | {s['cons_rev24']:.1f} | {s['cons_ebit24']:.1f} |
""",
    )

    _w(
        data_dir / "filings" / "FY2025_Form_10K_Segments_and_BalanceSheet.txt",
        f"""
FORM 10-K — FY2025 (CURRENT REALIGNED SEGMENT REPORTING)
Registrant: {co} ({tk}) | Sector: {sec} | HQ: {hq} | Filing Date: 2026-02-27

NOTE 14. SEGMENT INFORMATION & RETROACTIVE REALIGNMENT (USD in millions)
Effective January 1, 2025, the Embedded Telemetry Software unit (FY2024 Revenue USD {s['transfer_rev24']:.1f}M, EBIT USD {s['transfer_ebit24']:.1f}M) was transferred from {sn[1]} to {sn[0]}. Prior periods below are retroactively recast on the new segment perimeter.

| Operating Segment / Reconciling Line (USD millions) | FY2023 (Recast) Rev | FY2024 (Recast) Rev | FY2025 Rev | FY2024 (Recast) EBIT | FY2025 EBIT | FY2025 D&A |
|---|---:|---:|---:|---:|---:|---:|
| {sn[0]} | {s['rev23'][0]:.1f} | {s['rev24'][0]:.1f} | {s['rev25'][0]:.1f} | {s['ebit24'][0]:.1f} | {s['ebit25'][0]:.1f} | {s['da25'][0]:.1f} |
| {sn[1]} | {s['rev23'][1]:.1f} | {s['rev24'][1]:.1f} | {s['rev25'][1]:.1f} | {s['ebit24'][1]:.1f} | {s['ebit25'][1]:.1f} | {s['da25'][1]:.1f} |
| {sn[2]} | {s['rev23'][2]:.1f} | {s['rev24'][2]:.1f} | {s['rev25'][2]:.1f} | {s['ebit24'][2]:.1f} | {s['ebit25'][2]:.1f} | {s['da25'][2]:.1f} |
| Intersegment Revenue Eliminations | {s['elim_rev24'] * 0.90:.1f} | {s['elim_rev24']:.1f} | {s['elim_rev25']:.1f} | 0.0 | 0.0 | 0.0 |
| Unallocated Corporate Overhead | 0.0 | 0.0 | 0.0 | {s['corp_ebit24']:.1f} | {s['corp_ebit25']:.1f} | {s['corp_da25']:.1f} |
| Consolidated GAAP Total | {sum(s['rev23']) + s['elim_rev24'] * 0.90:.1f} | {s['cons_rev24']:.1f} | {s['cons_rev25']:.1f} | {s['cons_ebit24']:.1f} | {s['cons_ebit25']:.1f} | {sum(s['da25']) + s['corp_da25']:.1f} |

BALANCE SHEET & CAPITALIZATION AS OF VALUATION DATE {vd} (USD in millions except per-share):
- Fully Diluted Shares Outstanding: {cap['shares_m']:.2f} million
- Current Market Share Price on {vd}: USD {cap['share_price']:.2f}
- Total Funded Debt: USD {cap['debt25']:.1f} million
- ASC 842 Operating & Finance Lease Liabilities: USD {cap['leases25']:.1f} million
- Unrestricted Cash & Marketable Securities: USD {cap['cash25']:.1f} million
- Restricted Cash (Pledged Collateral — Note 4): USD {cap['restricted_cash25']:.1f} million
- Noncontrolling (Minority) Interest: USD {cap['minority25']:.1f} million
""",
    )

    _w(
        data_dir / "peers" / "pure_play_segment_comps.txt",
        f"""
PURE-PLAY SEGMENT PEER REFERENCE MULTIPLES (As of {vd})
Per institutional SOTP policy, exclude any peer flagged as pending M&A buyout or distressed outlier before computing segment medians.

1. {sn[0].upper()} PURE-PLAY PEERS (Valued on EV / FY2025 Revenue):
| Peer Company | Status | EV / Revenue (x) |
|---|---|---:|
| CloudPulse Systems | Clean | {p['cloud_clean'][0]:.2f}x |
| StratumDB Inc. | Clean | {p['cloud_clean'][1]:.2f}x |
| NimbusCore Software | Clean | {p['cloud_clean'][2]:.2f}x |
| SkyLedger Corp. | Clean | {p['cloud_clean'][3]:.2f}x |
| AeroCloud Tech | EXCLUDED — Pending Buyout Offer | {p['cloud_outlier']:.2f}x |

2. {sn[1].upper()} PURE-PLAY PEERS (Valued on EV / FY2025 EBITDA):
| Peer Company | Status | EV / EBITDA (x) |
|---|---|---:|
| PrecisionFab Corp. | Clean | {p['hw_clean'][0]:.2f}x |
| Metrology Dynamics | Clean | {p['hw_clean'][1]:.2f}x |
| Apex Motion Systems | Clean | {p['hw_clean'][2]:.2f}x |
| CoreTooling Holdings | Clean | {p['hw_clean'][3]:.2f}x |
| LegacyGear Corp. | EXCLUDED — Distressed Restructuring | {p['hw_outlier']:.2f}x |

3. {sn[2].upper()} PURE-PLAY PEERS (Valued on EV / FY2025 EBITDA):
| Peer Company | Status | EV / EBITDA (x) |
|---|---|---:|
| NetOps Managed Group | Clean | {p['svc_clean'][0]:.2f}x |
| Citadel IT Field Services | Clean | {p['svc_clean'][1]:.2f}x |
| Reliant Enterprise Ops | Clean | {p['svc_clean'][2]:.2f}x |
| BridgePoint Technical | Clean | {p['svc_clean'][3]:.2f}x |
| Horizon Outsource Ltd. | EXCLUDED — Pending Take-Private | {p['svc_outlier']:.2f}x |
""",
    )

    _w(
        data_dir / "market" / "sotp_policy.txt",
        f"""
INSTITUTIONAL SUM-OF-THE-PARTS (SOTP) METHODOLOGY — {co} ({tk})
1. Segment Recast: Always use retroactively realigned segment figures from Note 14 of the FY2025 Form 10-K (never the superseded FY2024 filing boundaries).
2. Operating Metrics:
   - Segment 2-Year Revenue CAGR = `(Rev_25 / Rev_23)^(1/2) - 1`.
   - YoY Operating Margin Expansion (bps) = `(EBIT_25/Rev_25 - EBIT_24/Rev_24) * 10000`.
   - Incremental Revenue Contribution % = `(Seg_Rev_25 - Seg_Rev_24) / (Cons_Rev_25 - Cons_Rev_24) * 100`.
3. Segment Valuation:
   - Exclude flagged M&A/distressed outliers from each peer basket and take the clean median multiple.
   - Value `{sn[0]}` on `FY25 Revenue * Clean Peer Median EV/Revenue`.
   - Value `{sn[1]}` and `{sn[2]}` on `FY25 Segment EBITDA * Clean Peer Median EV/EBITDA` (where `Segment EBITDA = Segment EBIT + Segment D&A`).
4. Capitalized Corporate Overhead:
   - Compute Gross Sum-of-Segments EV = `EV_Cloud + EV_Hardware + EV_Services`.
   - Compute EBITDA-weighted blended segment multiple = `Gross_Segments_EV / (EBITDA_Cloud + EBITDA_Hardware + EBITDA_Services)`.
   - Unallocated Corporate EBITDA = `Unallocated_Corp_EBIT + Unallocated_Corp_DA` (negative number).
   - Capitalized Corporate Overhead EV = `Unallocated_Corp_EBITDA * Blended_Segment_Multiple` (negative EV deduction).
   - Net SOTP EV = `Gross_Segments_EV + Capitalized_Corp_Overhead_EV`.
5. Equity Bridge & Verdict:
   - `Net_Debt = Funded_Debt + ASC_842_Leases - Unrestricted_Cash` (do not deduct Restricted Cash).
   - `SOTP_Equity_Value = Net_SOTP_EV - Net_Debt - Minority_Interest`; divide by Diluted Shares.
   - `Conglomerate_Discount_Pct = (Current_Price / SOTP_Value_Per_Share - 1) * 100` (negative means trading at a discount).
   - Verdict: `DISCOUNT_OVER_15PCT` if `<= -15%`, `PREMIUM_OVER_15PCT` if `>= +15%`, else `FAIRLY_VALUED`.
""",
    )

    _write_scorecard_template(data_dir, world)
    return f"""# Multi-Segment Disaggregation & Sum-of-the-Parts (SOTP) Valuation Mandate — {co} ({tk})

**Role**: Senior Equity Research Analyst  
**Target Company**: {co} (`{tk}`) — {sec}  
**Valuation Date**: {vd}  
**Mandate**: Deliver a Sum-of-the-Parts Company Research Report for {co}. Reconcile the FY2025 segment realignment against prior disclosures, evaluate segment growth/margin leadership, value each division using screened pure-play peer multiples, properly capitalize unallocated corporate overhead per `/work/data/market/sotp_policy.txt`, and quantify the conglomerate discount or premium.

{_common_deliverable_instructions(world)}
"""


def _emit_ma_capital_allocation(world: dict[str, Any], data_dir: Path) -> str:
    a = world["acquirer"]
    t = world["target"]
    co, tk, sec, hq, vd = (
        world["company_name"], world["ticker"], world["sector"], world["hq"], world["valuation_date"]
    )
    m = a["maturities"]

    _w(
        data_dir / "filings" / "FY2025_Form_10K_Standalone.txt",
        f"""
FORM 10-K — STANDALONE ANNUAL REPORT FOR FY2025
Registrant: {co} ({tk}) | Sector: {sec} | HQ: {hq} | Filing Date: 2026-02-26

CONSOLIDATED FINANCIAL SUMMARY — FY2025 (USD in millions except per-share)
| Line Item | FY2025 |
|---|---:|
| Standalone Revenue | {a['rev']:.1f} |
| Standalone GAAP Operating Income (EBIT) | {a['ebit']:.1f} |
| Depreciation & Amortization | {a['da']:.1f} |
| Statutory / Effective Income Tax Rate | {a['tax_rate_pct']:.2f}% |
| Current Share Price (as of {vd}) | USD {a['share_price']:.2f} |

BALANCE SHEET EXTRACTS AS OF DECEMBER 31, 2025 (USD in millions):
- Unrestricted Cash & Equivalents: USD {a['cash']:.1f} million
- Restricted Cash (Performance Bond Collateral): USD {a['restricted_cash']:.1f} million
- Goodwill: USD {a['goodwill']:.1f} million
- Identifiable Intangible Assets, Net: USD {a['intang']:.1f} million
- Long-Term & Short-Term Debt, Carrying Value (net of USD {a['unamort_disc']:.1f}M unamortized issuance costs): USD {a['debt_carrying']:.1f} million
- Total ASC 842 Lease Liabilities: USD {a['leases']:.1f} million
- Total Stockholders' Equity: USD {a['equity']:.1f} million

NOTE 7. DEBT MATURITY WATERFALL & INTEREST RATE PROFILE (Principal Face Value — USD in millions)
All legacy debt facilities bear fixed coupon rates with a principal-weighted average interest rate of {a['avg_debt_rate_pct']:.2f}% (annual standalone interest expense = Principal Face Value * {a['avg_debt_rate_pct']:.2f}%).
| Maturity Schedule | Principal Face Value (USD millions) |
|---|---:|
| Year 1 (2026 — within 12 months) | {m[0]:.1f} |
| Year 2 (2027 — months 13-24) | {m[1]:.1f} |
| Year 3 (2028) | {m[2]:.1f} |
| Year 4 (2029) | {m[3]:.1f} |
| Year 5 (2030) | {m[4]:.1f} |
| Thereafter (2031+) | {m[5]:.1f} |
| Total Principal Face Value | {a['debt_face']:.1f} |
| Less: Unamortized Debt Issuance Discount | ({a['unamort_disc']:.1f}) |
| Carrying Value on Balance Sheet | {a['debt_carrying']:.1f} |

NOTE 11. SHARE REPURCHASES & STOCK-BASED COMPENSATION SHARE ROLLFORWARD (FY2025)
| Share Count Bridge | Shares (millions) |
|---|---:|
| Beginning Diluted Shares (Jan 1, 2025) | {a['shares_begin_m']:.2f} |
| Less: Open-Market Shares Repurchased (at avg price USD {a['avg_buyback_px']:.2f}, total USD {a['buyback_dollars_m']:.1f}M) | ({a['repurchased_m']:.2f}) |
| Plus: Shares Issued under Employee SBC Plans | {a['sbc_issued_m']:.2f} |
| Ending Diluted Shares (Dec 31, 2025 — used for Standalone & Pro-Forma EPS) | {a['shares_end_m']:.2f} |
""",
    )

    _w(
        data_dir / "filings" / "Form_8K_Item_201_Acquisition.txt",
        f"""
FORM 8-K (ITEM 2.01) — DEFINITIVE ACQUISITION OF {t['name'].upper()}
Registrant: {co} ({tk}) | Announcement Date: {vd}

TRANSACTION OVERVIEW & PURCHASE PRICE ALLOCATION (USD in millions):
{co} announced the cash-and-debt funded acquisition of 100% of {t['name']} on a cash-free, debt-free basis for a total equity purchase price of USD {t['purchase_price_eq']:.1f} million.
- Acquired Net Identifiable Tangible Book Assets: USD {t['net_book_assets']:.1f} million
- Identifiable Intangible Assets Fair-Value Step-Up: USD {t['intang_stepup']:.1f} million (amortized straight-line over {t['intang_life_yrs']} years)
- Residual Purchase Price Allocated to Goodwill per ASC 805.

TARGET STANDALONE LTM OPERATING PROFILE (USD in millions):
- {t['name']} Revenue: USD {t['rev']:.1f} million
- {t['name']} EBITDA: USD {t['ebitda']:.1f} million
- {t['name']} Depreciation & Amortization: USD {t['da']:.1f} million

SOURCES OF FINANCING & SYNERGIES (USD in millions):
- Balance Sheet Unrestricted Cash Used: USD {t['cash_used']:.1f} million (foregone pre-tax cash yield: {t['foregone_cash_yield_pct']:.2f}%)
- New Floating-Rate Term Loan B (TLB): USD {t['new_tlb_float']:.1f} million priced at SOFR ({t['sofr_pct']:.2f}%) + {t['tlb_spread_bps']} bps
- New Fixed-Rate Senior Notes: USD {t['new_notes_fixed']:.1f} million at fixed coupon {t['notes_rate_pct']:.2f}%
- Identified Annual Run-Rate Cost Synergies: USD {t['runrate_synergies']:.1f} million, with {t['y1_synergy_phase_pct']:.1f}% realized in Year 1
- One-Time Year-1 Integration & Advisory Costs: USD {t['y1_integration_costs']:.1f} million (excluded from Year-1 Adjusted Pro-Forma EBITDA and Adjusted Pro-Forma EPS per transaction reporting convention)
""",
    )

    _w(
        data_dir / "market" / "ma_credit_policy.txt",
        f"""
INSTITUTIONAL M&A, CAPITAL ALLOCATION & CREDIT STRESS METHODOLOGY — {co} ({tk})
1. Debt Basis: Always use **Principal Face Value** (from Note 7, NOT carrying value net of unamortized discount) for ROIC Invested Capital, Pro-Forma Net Debt, and Maturity Wall percentages. Never deduct Restricted Cash.
2. Standalone EPS: `Standalone_EBIT - Standalone_Interest (Debt_Face * Avg_Rate)`, taxed at {a['tax_rate_pct']:.2f}%, divided by FY2025 Ending Diluted Shares.
3. Pre-Deal ROIC:
   - `NOPAT = Standalone_EBIT * (1 - TaxRate)`.
   - `Invested_Capital_Incl_GW = Debt_Face + Leases + Equity - Unrestricted_Cash`.
   - `Invested_Capital_Excl_GW = Invested_Capital_Incl_GW - Goodwill - Intangibles`.
4. Buyback Efficiency:
   - `Gross_Buyback_Yield (%) = Buyback_Dollars / (Ending_Shares * Current_Share_Price) * 100`.
   - `Net_Share_Reduction (%) = (Begin_Shares - Ending_Shares) / Begin_Shares * 100`.
   - `SBC_Buyback_Offset (%) = SBC_Issued_Shares / Repurchased_Shares * 100`.
5. Pro-Forma Year-1 Adjusted Earnings & Accretion/Dilution:
   - `Goodwill_Created = Purchase_Price - Net_Book_Assets - Intangible_StepUp`.
   - `Incr_Intang_Amort = Intangible_StepUp / Amort_Life_Years`.
   - `Y1_Phased_Synergies = RunRate_Synergies * Y1_Phase_Pct`.
   - `PF_Adj_EBITDA = Acq_EBITDA + Target_EBITDA + Y1_Phased_Synergies` (exclude one-time integration costs).
   - `PF_EBIT = Acq_EBIT + Target_EBIT + Y1_Phased_Synergies - Incr_Intang_Amort`.
   - `PF_Net_Interest = Acq_Interest + TLB_Principal * (SOFR + Spread) + Notes_Principal * Notes_Rate + Cash_Used * Foregone_Cash_Yield`.
   - `PF_EPS = (PF_EBIT - PF_Net_Interest) * (1 - TaxRate) / Ending_Shares`.
   - Verdict: `ACCRETIVE` if `PF_EPS > Standalone_EPS`, else `DILUTIVE`.
6. Credit & +250 bps Stress Test:
   - `PF_Net_Leverage = (Acq_Debt_Face + New_Debt + Leases - (Acq_Cash - Cash_Used)) / PF_Adj_EBITDA`.
   - `Debt_Maturing_24M_Pct = (Year1 + Year2) / Legacy_Debt_Face * 100`.
   - Stress Test: Apply a **+250 bps (+2.50%)** rate shock to ALL floating-rate debt (New TLB) PLUS all legacy fixed-rate debt maturing within 24 months (Year 1 + Year 2). `Stressed_Interest = PF_Net_Interest + (Year1 + Year2 + New_TLB) * 0.025`. `Stressed_ICR = PF_EBIT / Stressed_Interest`.
""",
    )

    _write_scorecard_template(data_dir, world)
    return f"""# M&A Pro-Forma, Capital Allocation & Credit Stress-Test Mandate — {co} ({tk})

**Role**: Senior Equity & Credit Research Analyst  
**Target Company**: {co} (`{tk}`) — {sec}  
**Announcement / Report Date**: {vd}  
**Mandate**: Deliver an institutional M&A & Capital Allocation Research Report analyzing {co}'s acquisition of {t['name']}. Perform purchase price allocation, Year-1 adjusted EPS accretion/dilution, pre-deal ROIC (including vs. excluding goodwill/intangibles), buyback-vs-SBC dilution efficiency, and a +250 bps refinancing & floating-rate stress test on the post-deal maturity wall per `/work/data/market/ma_credit_policy.txt`.

{_common_deliverable_instructions(world)}
"""


def _emit_turnaround_unit_econ(world: dict[str, Any], data_dir: Path) -> str:
    o = world["ops"]
    sc = o["scenarios"]
    co, tk, sec, hq, vd = (
        world["company_name"], world["ticker"], world["sector"], world["hq"], world["valuation_date"]
    )

    _w(
        data_dir / "filings" / "FY2025_Form_10K_GAAP.txt",
        f"""
UNITED STATES SECURITIES AND EXCHANGE COMMISSION — FORM 10-K (FY2025)
Registrant: {co} ({tk}) | Sector: {sec} | HQ: {hq} | Filing Date: 2026-02-26

CONSOLIDATED STATEMENTS OF OPERATIONS (USD in millions)
| Line Item (USD millions) | FY2024 | FY2025 |
|---|---:|---:|
| Subscription Revenue (Recurring) | {o['sub_rev24']:.1f} | {o['sub_rev25']:.1f} |
| Professional Services & Implementation Revenue | {o['svc_rev24']:.1f} | {o['svc_rev25']:.1f} |
| Total Consolidated Revenue | {o['tot_rev24']:.1f} | {o['tot_rev25']:.1f} |
| Cost of Subscription Revenue | {o['sub_cogs25'] * 0.85:.1f} | {o['sub_cogs25']:.1f} |
| Cost of Professional Services Revenue | {o['svc_cogs25'] * 0.90:.1f} | {o['svc_cogs25']:.1f} |
| Sales & Marketing Expense (Total — see Note 6 split) | {o['sm_total25'] * 0.88:.1f} | {o['sm_total25']:.1f} |
| Research & Development Expense | {o['rd25'] * 0.89:.1f} | {o['rd25']:.1f} |
| General & Administrative Expense | {o['ga25'] * 0.91:.1f} | {o['ga25']:.1f} |
| GAAP Operating Income (EBIT) | {o['ebitda24'] - o['da25'] * 0.88:.2f} | {o['ebit25']:.2f} |
| Memo: Depreciation & Amortization | {o['da25'] * 0.88:.1f} | {o['da25']:.1f} |
| Memo: Consolidated EBITDA (EBIT + D&A) | {o['ebitda24']:.2f} | {o['ebitda25']:.2f} |

CASH FLOW & BALANCE SHEET HIGHLIGHTS AS OF FY2025 / VALUATION DATE {vd} (USD in millions except per-share):
- Operating Cash Flow (CFO, FY2025): USD {o['cfo25']:.1f} million
- Capital Expenditures (FY2025): USD {o['capex25']:.1f} million
- Fully Diluted Shares Outstanding: {o['shares_m']:.2f} million
- Closing Share Price on {vd}: USD {o['share_price']:.2f}
- Total Funded Debt: USD {o['debt25']:.1f} million
- ASC 842 Lease Liabilities: USD {o['leases25']:.1f} million
- Unrestricted Cash & Marketable Securities: USD {o['cash25']:.1f} million
- Restricted Cash (Customer Escrow Deposits — Note 4): USD {o['restricted_cash25']:.1f} million

NOTE 6. SALES & MARKETING EXPENSE DISAGGREGATION (FY2025, USD in millions)
Total Sales & Marketing expense of USD {o['sm_total25']:.1f} million comprises:
- New-Logo Customer Acquisition S&M (Direct AE commissions, outbound marketing, SDRs): USD {o['sm_new_logo25']:.1f} million
- Existing-Customer Success & Renewal Support S&M: USD {o['sm_renewal25']:.1f} million
""",
    )

    _w(
        data_dir / "filings" / "FY2025_Operational_KPI_Supplement.txt",
        f"""
OPERATIONAL KPI & COHORT SUPPLEMENT — FY2025
Registrant: {co} ({tk}) | Published: 2026-02-26

ANNUAL RECURRING REVENUE (ARR) BRIDGE — FY2025 (USD in millions)
| ARR Component (USD millions) | Amount |
|---|---:|
| Beginning ARR (Jan 1, 2025) | {o['begin_arr25']:.1f} |
| Less: Churned & Contracted ARR (Gross Dollar Churn) | ({o['churned_arr25']:.1f}) |
| Plus: Existing-Customer Expansion ARR | {o['expansion_arr25']:.1f} |
| Plus: New-Logo Acquired ARR | {o['new_logo_arr25']:.1f} |
| Ending ARR (Dec 31, 2025) | {o['end_arr25']:.1f} |

ENTERPRISE CUSTOMER LOGO COUNT ROLLFORWARD — FY2025
| Logo Metric | Count |
|---|---:|
| Beginning Enterprise Customers (Jan 1, 2025) | {o['begin_cust25']} |
| Churned Customers during FY2025 | {o['churned_cust25']} |
| New Gross Logo Additions during FY2025 | {o['new_cust25']} |
| Ending Enterprise Customers (Dec 31, 2025) | {o['end_cust25']} |
""",
    )

    _w(
        data_dir / "market" / "unit_econ_and_scenario_policy.txt",
        f"""
INSTITUTIONAL UNIT ECONOMICS & SCENARIO VALUATION MANDATE — {co} ({tk})
Valuation Date: {vd}

1. Retention & Margin Definitions:
   - `GDR (%) = (Beginning_ARR - Churned_ARR) / Beginning_ARR * 100`.
   - `NRR (%) = (Beginning_ARR - Churned_ARR + Expansion_ARR) / Beginning_ARR * 100`.
   - `Pure Subscription Gross Margin (%) = (Sub_Rev - Sub_COGS) / Sub_Rev * 100` (distinct from Blended Gross Margin!).
   - `Rule of 40 = Total_Revenue_YoY_Growth_% + (FCF / Total_Revenue * 100)` where `FCF = CFO - CapEx`.
   - `Incremental EBITDA Margin (%) = (EBITDA_25 - EBITDA_24) / (Total_Rev_25 - Total_Rev_24) * 100`.
2. Unit Economics (USD thousands per customer):
   - `New_Logo_ARPU_K = (New_Logo_ARR_M * 1000) / New_Gross_Logos`.
   - `New_Logo_CAC_K = (New_Logo_SM_M * 1000) / New_Gross_Logos` (use Note 6 New-Logo Acquisition S&M ONLY — exclude Customer Success/Renewal S&M!).
   - `CAC_Payback_Months = (New_Logo_CAC_K / (New_Logo_ARPU_K * Sub_Gross_Margin_Decimal)) * 12`.
   - `Logo_Churn_Rate = Churned_Customers / Beginning_Customers`.
   - `LTV / CAC = ((New_Logo_ARPU_K * Sub_Gross_Margin_Decimal) / Logo_Churn_Rate) / New_Logo_CAC_K`.
3. Operating Break-Even Subscription Revenue:
   - Holding FY2025 Services Gross Profit (`Svc_Rev - Svc_COGS`) and Total Fixed OpEx (`Total_SM + R&D + G&A`) constant, compute the Subscription Revenue level at which Consolidated GAAP EBIT equals zero: `BreakEven_Sub_Rev = (Total_OpEx - Services_GP) / Sub_Gross_Margin_Decimal`.
4. 3-Scenario FY2026 Forward Valuation Matrix:
   - `Net_Debt = Funded_Debt + ASC_842_Leases - Unrestricted_Cash` (may be negative = Net Cash; exclude Restricted Cash).
   - For each scenario, `FY26_Ending_ARR = FY25_Ending_ARR * (1 + ARR_Growth)`, `Implied_EV = FY26_Ending_ARR * Target_EV_ARR_Multiple`, `Implied_Price = (Implied_EV - Net_Debt) / Diluted_Shares`:
     - **Base Case** (Probability {int(sc['base']['prob']*100)}%): FY26 ARR Growth = +{sc['base']['arr_growth']*100:.0f}%, Target EV/ARR = {sc['base']['ev_arr_mult']:.1f}x
     - **Bull Case** (Probability {int(sc['bull']['prob']*100)}%): FY26 ARR Growth = +{sc['bull']['arr_growth']*100:.0f}%, Target EV/ARR = {sc['bull']['ev_arr_mult']:.1f}x
     - **Bear Case** (Probability {int(sc['bear']['prob']*100)}%): FY26 ARR Growth = +{sc['bear']['arr_growth']*100:.0f}%, Target EV/ARR = {sc['bear']['ev_arr_mult']:.1f}x
   - `Prob_Weighted_Price = 0.50*Base + 0.25*Bull + 0.25*Bear`.
   - `Bull_Upside_% = (Bull_Price / Current_Price - 1) * 100`; `Bear_Downside_% = (Current_Price - Bear_Price) / Current_Price * 100`.
   - `Risk_Reward_Ratio = Bull_Upside_% / Bear_Downside_%`.
   - Verdict: `ASYMMETRIC_LONG` if `>= 2.0x`, `ASYMMETRIC_SHORT` if `<= 0.75x`, else `BALANCED`.
""",
    )

    _write_scorecard_template(data_dir, world)
    return f"""# Unit Economics, Operating Leverage & Scenario Valuation Mandate — {co} ({tk})

**Role**: Senior Equity Research Analyst  
**Target Company**: {co} (`{tk}`) — {sec}  
**Valuation Date**: {vd}  
**Mandate**: Produce a deep-dive Company Research Report on {co} bridging GAAP consolidated financials to SaaS/recurring unit economics. Separate recurring subscription economics from low-margin professional services, isolate New-Logo S&M for CAC/LTV/Payback per Note 6 and `/work/data/market/unit_econ_and_scenario_policy.txt`, calculate Rule of 40 and EBIT break-even revenue, and build the 3-scenario risk/reward valuation framework.

{_common_deliverable_instructions(world)}
"""


EMITTERS = {
    "initiation_dcf": _emit_initiation_dcf,
    "comps_calendarized": _emit_comps_calendarized,
    "forensic_qoe": _emit_forensic_qoe,
    "segment_sotp": _emit_segment_sotp,
    "ma_capital_allocation": _emit_ma_capital_allocation,
    "turnaround_unit_econ": _emit_turnaround_unit_econ,
}


def emit_dataroom(world: dict[str, Any], data_dir: Path) -> str:
    """Write all raw offline Data Room files and return instruction.md content."""
    return EMITTERS[world["archetype"]](world, data_dir)
