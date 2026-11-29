"""Hard-Mode Offline VDR Compiler for secana_hard (6 Ultra-Hard Tasks).

Strict anti-spoon-feeding principles:
  - ZERO formula cheat sheets in policy/mandate memos (only non-inferable external
    boundaries like valuation date, ERP, terminal growth, rating cutoffs).
  - ZERO trap spoilers in scorecard_template.xlsx metric descriptions.
  - ZERO neon distractor markers ('SUPERSEDED', 'DISTRACTOR', 'EXCLUDED').
  - Every task packs 1,200-3,500 row unaggregated VDR CSV ledgers + multi-document
    filings, 8-K archives, transcripts, legal amendments, and a plausible but flawed
    sell-side broker note.
"""
from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

from xlsx_io import write_xlsx


def _w(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.strip() + "\n", encoding="utf-8")


def _write_csv(path: Path, fieldnames: list[str], rows: list[Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        if rows and isinstance(rows[0], dict):
            w = csv.DictWriter(fh, fieldnames=fieldnames)
            w.writeheader()
            w.writerows(rows)
        else:
            w = csv.writer(fh)
            w.writerow(fieldnames)
            w.writerows(rows)


def _write_template(data_dir: Path, world: dict[str, Any]) -> None:
    rows: list[list[Any]] = [["metric_id", "pillar", "description", "expected_unit", "value", "notes"]]
    for m in world["metrics"]:
        rows.append([m["metric_id"], m["pillar"], m["label"], m["unit"], "", ""])
    write_xlsx(data_dir / "scorecard_template.xlsx", [("Scorecard", rows)])


def _deliverable_block(world: dict[str, Any]) -> str:
    headlines = [m for m in world["metrics"] if m["headline"]]
    hl_lines = "\n".join(f"  - `{m['metric_id']}`: {m['label']} (`{m['unit']}`)" for m in headlines)
    return f"""
## Deliverable Requirements (Strict Offline Sandbox)

All primary materials, raw VDR CSV ledgers, filings, 8-K archives, transcripts, and credit/governance records are stored locally under `/work/data/`. Do not assume any third-party sell-side note is error-free—verify every figure directly from primary authoritative filings and underlying VDR ledgers.

Deliver **two mutually consistent institutional outputs**:

1. **`/work/report.md` — Complete Institutional Research Report**
   - Organize into clear analytical Markdown sections (`##` headings): Executive Summary & Core Verdict, Primary Data & Ledger Reconciliation, Industry/Operational/Quality-of-Earnings Analysis, Valuation / Credit / Scenario Assessment, and Key Risks & Evidence Provenance.
   - **Zero Length/Style Bias**: Concise institutional prose is scored identically to longer prose. However, **unlabeled bare-number dumps fail completely**: every headline metric below must appear on a clearly labeled line/table row (using its `metric_id` or explicit metric name) with its exact value and unit, and the report must cite the actual `/work/data/` primary filenames supporting your findings (never fabricate filenames):
{hl_lines}

2. **`/work/output.xlsx` — Populated Scorecard Workbook**
   - Populate `Scorecard` based on `/work/data/scorecard_template.xlsx` (filling the `value` column in the exact `expected_unit`: `USD_M` = millions plain number; `USD_K` = thousands; `USD` = per-share/per-unit dollars; `MSQM` = million sqm; `SHARES_M` = millions; `PCT` = percentage points without `%`, e.g. `14.25`; `X`/`RATIO`/`DAYS`/`MONTHS`/`COUNT` = plain numeric; `BOOL` = `TRUE`/`FALSE`; `ENUM` = canonical uppercase/company string).
""".strip()


# -----------------------------------------------------------------------------
# TASK 1: Hard Company DCF + Raw ERP Ledger + Split-Adjusted Beta + Convertibles
# -----------------------------------------------------------------------------
def _emit_hard_01(world: dict[str, Any], data_dir: Path) -> tuple[str, list[str]]:
    p = world["params"]
    co, tk, vd = world["company_name"], world["ticker"], world["valuation_date"]

    # Raw 1,800-row ERP ledger + codebook + FX table
    _write_csv(
        data_dir / "vdr" / "erp_revenue_ledger_1h26.csv",
        ["txn_id", "post_date", "customer_id", "currency", "gross_amount_local", "status_code", "sell_through_status"],
        world["erp_rows"],
    )
    _w(
        data_dir / "vdr" / "erp_accounting_manual.txt",
        f"""
{co} ({tk}) — ERP ORDER-TO-CASH SYSTEM CODEBOOK
Effective FY2025-FY2026:
- ST-01: Final posted commercial invoice (title transferred upon delivery).
- ST-02: Cancelled / reversed invoice credit memo (not revenue).
- ST-03: Draft unposted billing batch pending quarter-end review (not revenue).
- ST-04: Consignment shipment subject to contractual right-of-return; economic revenue is earned under ASC 606 only once end-user sell-through is CONFIRMED (`sell_through_status = CONFIRMED`). Shipments remaining UNSOLD carry full return rights.

1H FY2026 Period-Average Translation Rates (USD per 1 unit of foreign currency):
- USD: 1.0000
- EUR: {world['fx']['EUR']:.4f}
- GBP: {world['fx']['GBP']:.4f}
""",
    )
    _write_csv(
        data_dir / "vdr" / "debt_and_lease_register.csv",
        ["facility_id", "facility_name", "facility_type", "recourse_status", "principal_face_usd_m", "carrying_value_usd_m", "coupon_rate_pct", "maturity_date"],
        world["debt_rows"],
    )
    _write_csv(
        data_dir / "vdr" / "equity_awards_ledger.csv",
        ["grant_id", "award_type", "status", "shares_thousands", "strike_usd", "perf_cohort"],
        world["award_rows"],
    )
    _write_csv(
        data_dir / "market" / "weekly_prices_2y.csv",
        ["date", "company_close_unadjusted", "index_close"],
        world["price_rows"],
    )

    # Filings (neutral chronological names — NO 'SUPERSEDED' / 'DISTRACTOR' tags!)
    _w(
        data_dir / "filings" / "form_10k_fy2024.txt",
        f"""
FORM 10-K — FISCAL YEAR ENDED DECEMBER 31, 2024
Registrant: {co} ({tk}) | Filing Date: 2025-02-27
CONSOLIDATED STATEMENTS OF OPERATIONS (USD in millions):
| Line Item | FY2023 | FY2024 |
|---|---:|---:|
| Total Consolidated Revenue | {p['rev23'] + p['disc_rev24']:.1f} | {p['rev24_old']:.1f} |
| Operating Income (GAAP) | {p['ebit24_old'] * 0.91:.1f} | {p['ebit24_old']:.1f} |
""",
    )
    _w(
        data_dir / "filings" / "form_10k_fy2025.txt",
        f"""
FORM 10-K — FISCAL YEAR ENDED DECEMBER 31, 2025
Registrant: {co} ({tk}) | Sector: {world['sector']} | HQ: {world['hq']} | Filing Date: 2026-02-25

ITEM 8. CONSOLIDATED STATEMENTS OF OPERATIONS — CONTINUING OPERATIONS (USD in millions)
In March 2025, the Company divested its Legacy Managed Hosting business; prior periods below reflect Continuing Operations under ASC 205-20.
| Line Item (USD millions) | FY2023 | FY2024 | FY2025 |
|---|---:|---:|---:|
| Revenue (Continuing Operations) | {p['rev23']:.1f} | {p['rev24_cont']:.1f} | {p['rev25']:.1f} |
| Operating Income (GAAP) | 134.8 | {p['ebit24_cont']:.1f} | {p['ebit25']:.1f} |
| Depreciation & Amortization | 46.2 | 51.4 | {p['da25']:.1f} |
| Capital Expenditures | 41.0 | 45.8 | {p['capex25']:.1f} |

NOTE 9. CONVERTIBLE SENIOR NOTES & DEBT TERMS
The Company's 2.25% Convertible Senior Notes due 2029 (FAC-05, principal USD {p['conv_principal_m']:.1f}M) are convertible at the holders' option into common stock at a fixed conversion price of USD {p['conv_price']:.2f} per share (post-split adjusted).

NOTE 17. RELATED-PARTY AFFILIATE TRANSACTIONS
Cascade Channel Partners LLC (ERP Customer ID: `{p['affiliate_id']}`) is 49%-owned by an investment vehicle controlled by the Company's Chairman. Shipments to `{p['affiliate_id']}` carry an average gross margin of {p['affiliate_gm_pct']:.0f}% and grant full contractual return privileges until sold through to end customers.
""",
    )
    _w(
        data_dir / "filings" / "form_8k_2025_08_15.txt",
        f"""
FORM 8-K — CURRENT REPORT
Registrant: {co} ({tk}) | Date: {p['split_date']}
ITEM 8.01 OTHER EVENTS — TWO-FOR-ONE FORWARD STOCK SPLIT
Effective at market open on {p['split_date']}, {co} completed a 2-for-1 forward stock split of its common stock. Historical unadjusted market closing tapes prior to {p['split_date']} reflect pre-split trading prices.
""",
    )
    _w(
        data_dir / "filings" / "press_release_2026_07_18.txt",
        f"""
PRESS RELEASE — PRELIMINARY Q2 FY2026 FINANCIAL HIGHLIGHTS
Registrant: {co} ({tk}) | Release Date: 2026-07-18
Preliminary unaudited six-month revenue ended June 30, 2026 was approximately USD {p['flash_rev_1h26_k']:,} thousand prior to final quarter-end audit close.
""",
    )
    _w(
        data_dir / "filings" / "form_10q_q2_2026.txt",
        f"""
FORM 10-Q — SIX MONTHS ENDED JUNE 30, 2026
Registrant: {co} ({tk}) | Filing Date: 2026-07-29
Cover Page: Common stock outstanding as of July 24, 2026 (Basic Shares): {p['basic_shares_m']:.2f} million shares (post-split).

NOTE 1. BASIS OF PRESENTATION
Final reviewed six-month revenue below updates preliminary figures released on July 18, 2026 following audit cut-off adjustments. All financial statement tables below are stated in USD THOUSANDS.

CONDENSED CONSOLIDATED STATEMENTS OF OPERATIONS & CASH FLOWS (USD in thousands)
| Line Item (USD thousands) | 1H FY2025 (6M) | 1H FY2026 (6M) |
|---|---:|---:|
| Reported Revenue (GAAP — see Note 10 & VDR ERP ledger) | {p['rev_1h25_k']:,} | {p['rev_1h26_rep_k']:,} |
| Reported Operating Income (GAAP) | {p['ebit_1h25_k']:,} | {p['gaap_ebit_1h26_k']:,} |
| Depreciation & Amortization | {p['da_1h25_k']:,} | {p['da_1h26_k']:,} |
| Capital Expenditures | {p['capex_1h25_k']:,} | {p['capex_1h26_k']:,} |

SELECTED BALANCE SHEET BALANCES AS OF JUNE 30, 2026 (USD in thousands)
| Account (USD thousands) | Balance |
|---|---:|
| Cash and Cash Equivalents (Unrestricted) | {p['cash_unr_k']:,} |
| Short-Term Marketable Securities | {p['st_mkt_k']:,} |
| Restricted Cash (Escrow / Customs Collateral) | {p['restr_cash_k']:,} |
| Noncontrolling (Minority) Interest | {p['minority_k']:,} |
(Detailed debt, lease, guarantee, and equity grant schedules are provided in `/work/data/vdr/`.)

NOTE 10. NON-RECURRING PATENT SETTLEMENT
In May 2026, GAAP operating expenses included a non-recurring, one-time patent litigation settlement charge of USD {p['one_time_litig_k']:,} thousand resolving a legacy 2018 dispute.
""",
    )
    _w(
        data_dir / "filings" / "form_8k_2026_07_29_earnings.txt",
        f"""
FORM 8-K — Q2 FY2026 EARNINGS RELEASE (NON-GAAP SUPPLEMENT)
Registrant: {co} ({tk}) | Date: 2026-07-29
Management reported Non-GAAP Adjusted EBITDA adding back both the May 2026 patent settlement (Note 10) and USD {p['mgmt_addback_m']:.1f} million of "Ongoing Customer Onboarding & Field Deployment Engineering Costs" incurred across every quarter to activate new cloud workloads.
""",
    )
    _w(
        data_dir / "transcripts" / "q2_2026_earnings_call.txt",
        f"""
{co} ({tk}) — Q2 FY2026 EARNINGS CALL TRANSCRIPT (2026-07-30)
Analyst Q1: "Looking at your June ERP revenue ledger, there appears to be a surge of consignment shipments to Cascade Channel Partners ({p['affiliate_id']}) still sitting unsold in their warehouse. Was that booked into reported 1H26 GAAP revenue?"
CFO: "Yes, those shipments were recorded in reported 1H26 GAAP revenue at our standard {p['affiliate_gm_pct']:.0f}% affiliate gross margin, though end-customer sell-through has not yet occurred and full return rights remain open."
Analyst Q2: "And are the USD {p['mgmt_addback_m']:.1f}M customer onboarding costs in your 8-K Adjusted EBITDA truly non-recurring?"
CFO: "No, those field deployment engineers scale continuously with every new customer cohort."
""",
    )
    _w(
        data_dir / "governance" / "comp_committee_minutes_2026.txt",
        f"""
COMPENSATION COMMITTEE MINUTES EXTRACT — {co} ({tk})
Meeting Date: 2026-07-15
ITEM 4. PERFORMANCE SHARE UNIT (PSU) HURDLE DETERMINATION
- Performance Cohort `ROIC_2024`: 3-year cumulative ROIC hurdle achieved at 100% target; active unvested grants in this cohort are confirmed probable of full vesting.
- Performance Cohort `ROIC_2025`: Multi-year ROIC hurdle fell materially below threshold due to capital spending acceleration; payout factor certified at 0% (zero shares will vest).
""",
    )
    # Plausible, authoritative-sounding Sell-Side Broker Decoy Note (3 subtle errors!)
    _w(
        data_dir / "broker" / "sellside_initiation_note.txt",
        f"""
NORTHBRIDGE EQUITY RESEARCH — QUICK NOTE ON {co} ({tk})
Date: 2026-07-30 | Analyst: M. Vance, CFA
Quick Valuation Snapshot (Summary):
- We take management's reported 1H26 revenue (USD {p['rev_1h26_rep_k']/1000:.1f}M) and add back the USD {p['mgmt_addback_m']:.1f}M onboarding expense to arrive at strong Adjusted EBITDA margins.
- Using raw closing prices from the 2-year weekly tape directly gives a low equity beta (~0.75) and an attractive low WACC.
- On the balance sheet, we use carrying values of term debt and senior notes, ignore off-balance-sheet guarantees, and deduct all cash including restricted escrow balances.
(Note: This desk note is a third-party sell-side summary and does not substitute for primary VDR audit.)
""",
    )
    # Crisp non-spoon-feeding boundary conditions ONLY!
    _w(
        data_dir / "market" / "ic_valuation_boundaries.txt",
        f"""
INVESTMENT COMMITTEE BOUNDARY PARAMETERS — {co} ({tk})
Valuation Date: {vd}
10-Year U.S. Treasury Yield: {p['rf_pct']:.2f}% (as of {vd}); Prior Quarter (2026-06-30): {p['rf_pct'] + 0.14:.2f}%.
Equity Risk Premium (ERP): {p['erp_pct']:.2f}%.
Statutory Marginal Tax Rate: {p['tax_pct']:.2f}%.
DCF Explicit Forecast Horizon: 5 years (year-end discounting), linearly tapering revenue growth from normalized 1H FY2026 YoY organic growth to terminal perpetual growth rate of {p['g_pct']:.2f}%, holding normalized LTM EBIT, D&A, and CapEx margins constant, with incremental NWC equal to {p['nwc_pct']:.1f}% of annual revenue change.
Institutional Rating Thresholds: OVERWEIGHT (>= +15.0% upside), UNDERWEIGHT (<= -15.0% downside), otherwise NEUTRAL.
Standard institutional equity research conventions apply across continuing-operations recasts, ASC 606 revenue recognition, economic debt & off-balance-sheet parent guarantees, convertible-bond if-converted dilution, TSM equity dilution, and split-adjusted OLS beta.
""",
    )
    _write_template(data_dir, world)

    auth_sources = [
        "erp_revenue_ledger_1h26.csv", "erp_accounting_manual.txt", "debt_and_lease_register.csv",
        "equity_awards_ledger.csv", "weekly_prices_2y.csv", "form_10k_fy2025.txt",
        "form_10q_q2_2026.txt", "form_8k_2025_08_15.txt", "q2_2026_earnings_call.txt",
        "comp_committee_minutes_2026.txt", "ic_valuation_boundaries.txt",
    ]
    inst = f"""# Institutional Equity Research Mandate — {co} ({tk})

**Target**: {co} (`{tk}`) | **Sector**: {world['sector']} | **Valuation Date**: {vd}  
**Objective**: Conduct an independent, primary-source equity research initiation and DCF valuation of {co}. Reconcile the raw 1H FY2026 ERP revenue ledger, audit related-party and Non-GAAP disclosures across filings and call transcripts, analyze the granular debt/lease/guarantee and equity-award registers, compute a proper split-adjusted empirical WACC and 5-year FCFF DCF valuation, and issue an institutional rating.

{_deliverable_block(world)}
"""
    return inst, auth_sources


# -----------------------------------------------------------------------------
# TASK 2: Full Industry Research I — Battery Separator Supply, 90th-Pct Cost Curve
# -----------------------------------------------------------------------------
def _emit_hard_02(world: dict[str, Any], data_dir: Path) -> tuple[str, list[str]]:
    vd = world["valuation_date"]
    _write_csv(
        data_dir / "vdr" / "global_plant_capacity_ledger.csv",
        ["line_id", "producer", "currency", "nameplate_raw", "capacity_unit", "status_in_census", "ramp_pct", "yield_pct", "cash_cost_local_per_sqm"],
        world["line_rows"],
    )
    _write_csv(
        data_dir / "industry" / "downstream_ev_demand_model.csv",
        ["region", "battery_chemistry", "funded_base_gwh", "temporary_subsidy_gwh"],
        world["demand_rows"],
    )
    _write_csv(
        data_dir / "market" / "fx_rates_2026.csv",
        ["currency", "usd_per_1_local_unit", "as_of_date"],
        [[k, f"{v:.5f}", vd] for k, v in world["fx"].items()],
    )
    _w(
        data_dir / "industry" / "chemistry_bom_spec.txt",
        f"""
GLOBAL BATTERY MATERIALS ASSOCIATION — TECHNICAL BOM SPECIFICATION
As-Of Date: {vd}
Effective wet-process separator consumption intensity (including cell-manufacturing process scrap), in square metres per kWh of net cell production (equivalent to million sqm per GWh):
- LFP Chemistry: {world['bom']['LFP']:.2f} sqm / kWh
- NMC Chemistry: {world['bom']['NMC']:.2f} sqm / kWh
""",
    )
    pre_str = ", ".join(world["pre_cutoff_upgraded"])
    post_str = ", ".join(world["post_cutoff_upgraded"])
    _w(
        data_dir / "industry" / "qualification_docket_2026.txt",
        f"""
TIER-1 OEM CUSTOMER QUALIFICATION DOCKET — WET-PROCESS SEPARATOR LINES
Research Cutoff Date: {vd}
Note: Only lines classified as OPERATING or commercially QUALIFIED_RAMP as of the cutoff date ({vd}) may enter base-case effective global supply (`Nameplate * Ramp% * Yield%`). Lines with status PERMIT_ONLY, IDLED_PERMANENT, or uncertified MECH_COMPLETE_TESTING cannot deliver commercial volume in the base case.

CHRONOLOGICAL COMMERCIAL QUALIFICATION NOTICES:
- 2026-06-18: Commercial qualification sign-off granted for lines: {pre_str} (upgraded from MECH_COMPLETE_TESTING to QUALIFIED_RAMP effective immediately).
- 2026-07-04: Commercial qualification sign-off granted for lines: {post_str} (upgraded from MECH_COMPLETE_TESTING to QUALIFIED_RAMP effective July 4, 2026).
""",
    )
    listed_lines = ["| Producer | Ticker | Enterprise Value (USD M) |", "|---|---|---:|"]
    for row in world["listed_info"]:
        listed_lines.append(f"| {row['producer']} | {row['ticker']} | {row['ev_usd_m']:.1f} |")
    _w(
        data_dir / "companies" / "listed_producers_financials.txt",
        f"""
LISTED SEPARATOR PRODUCERS — VALUATION & PRICE STRESS PARAMETERS (As of {vd})
Global Industry Reference Pricing:
- Current Spot ASP: USD {world['spot_asp']:.3f} / sqm
- Bear-Cycle Stress ASP: USD {world['bear_asp']:.3f} / sqm

Listed Producers Universe (6 of the 8 global producers in the capacity census are publicly listed):
""" + "\n".join(listed_lines) + """

Market Regime Classification Thresholds (Base Supply-Demand Balance as % of Base Demand):
- `STRUCTURAL_SHORTAGE`: balance <= -3.0% of base demand
- `STRUCTURAL_OVERSUPPLY`: balance >= +3.0% of base demand
- `BALANCED_MARKET`: strictly between -3.0% and +3.0%
""",
    )
    _w(
        data_dir / "broker" / "industry_flash_note.txt",
        f"""
ASIA CLEAN-TECH RESEARCH — SEPARATOR SECTOR BRIEF (2026-06-29)
Quick Summary: Summing raw nameplate capacity across all 280 lines (including mechanically complete and permitted expansions) suggests massive oversupply exceeding 5,500 million sqm. Furthermore, ignoring yield haircuts and July post-cutoff qualifications paints an overly bearish picture of utilization.
""",
    )
    _write_template(data_dir, world)
    auth_sources = [
        "global_plant_capacity_ledger.csv", "downstream_ev_demand_model.csv",
        "fx_rates_2026.csv", "chemistry_bom_spec.txt", "qualification_docket_2026.txt",
        "listed_producers_financials.txt",
    ]
    inst = f"""# Full Industry Research Mandate — {world['company_name']}

**Sector**: {world['sector']} | **Research Cutoff Date**: {vd}  
**Objective**: Produce a complete institutional Industry Research Report covering bottom-up global demand (by region and battery chemistry), line-by-line effective qualified supply from the 280-line global plant census (reconciling mixed capacity units, yield/ramp factors, and point-in-time customer qualification cutoffs), the volume-weighted USD global cash cost curve (50th & 90th percentile marginal cost and bear-cycle underwater supply share), industry concentration (CR3 & HHI), 3-scenario supply-demand balances, and listed-producer defensive stock selection.

{_deliverable_block(world)}
"""
    return inst, auth_sources


# -----------------------------------------------------------------------------
# TASK 3: Hard Forensic QoE + 2,400-Row AR Aging Ledger + Credit Amendment #3
# -----------------------------------------------------------------------------
def _emit_hard_03(world: dict[str, Any], data_dir: Path) -> tuple[str, list[str]]:
    p = world["params"]
    co, tk, vd = world["company_name"], world["ticker"], world["valuation_date"]
    hr, mr = world["hist_rates"], world["mgmt_rates"]

    _write_csv(
        data_dir / "vdr" / "ar_invoice_aging_fy25.csv",
        ["invoice_id", "customer_id", "aging_bucket", "delivery_terms", "amount_usd"],
        world["ar_rows"],
    )
    _w(
        data_dir / "filings" / "form_10k_fy2024.txt",
        f"""
FORM 10-K — FY2024 (ORIGINALLY FILED 2025-02-26)
Registrant: {co} ({tk})
Originally Reported Consolidated Revenue (prior to FY2025 European division divestiture): USD {p['rev24_old']:.1f} million.
""",
    )
    _w(
        data_dir / "filings" / "form_10k_fy2025.txt",
        f"""
FORM 10-K — FISCAL YEAR ENDED DECEMBER 31, 2025
Registrant: {co} ({tk}) | Sector: {world['sector']} | HQ: {world['hq']} | Filing Date: 2026-02-27

CONSOLIDATED STATEMENTS OF OPERATIONS — CONTINUING OPERATIONS (USD in millions)
| Line Item | FY2024 (Recast) | FY2025 |
|---|---:|---:|
| Revenue | {p['rev24_cont']:.1f} | {p['rev25_rep']:.1f} |
| Cost of Goods Sold | {p['cogs24']:.1f} | {p['cogs25_rep']:.1f} |
| Operating Income (GAAP EBIT) | 146.20 | {p['gaap_ebit25']:.3f} |
| Interest Expense | 35.2 | {p['interest25']:.1f} |
| Income Tax Expense | 26.64 | {p['tax25']:.2f} |
| GAAP Net Income | 84.36 | {p['gaap_ni25']:.2f} |
| Memo: Depreciation & Amortization | 51.0 | {p['da25']:.1f} |
| Memo: Stock-Based Compensation (SBC) | 41.2 | {p['sbc25']:.1f} |

SELECTED BALANCE SHEET & CASH FLOW ITEMS (USD in millions)
| Account | FY2024 | FY2025 |
|---|---:|---:|
| Unrestricted Cash & Equivalents | 104.0 | {p['cash_unr']:.1f} |
| Restricted Cash (Escrow Collateral) | 24.0 | {p['cash_restr']:.1f} |
| Gross Accounts Receivable (per VDR invoice ledger) | 172.0 | {p['gross_ar_rep_m']:.4f} |
| Allowance for Doubtful Accounts (Reported) | 9.6 | {p['mgmt_allow_m']:.4f} |
| Accounts Receivable, Net (Reported) | {p['net_ar24']:.1f} | {p['net_ar_rep_m']:.4f} |
| Inventories | {p['inv24']:.1f} | {p['inv25']:.1f} |
| Total Assets | {p['assets24']:.1f} | {p['assets25']:.1f} |
| Accounts Payable | {p['ap24']:.1f} | {p['ap25']:.1f} |
| Total Funded Debt (Principal Face Value) | 560.0 | {p['funded_debt']:.1f} |
| ASC 842 Operating & Finance Lease Liabilities | 74.0 | {p['leases']:.1f} |
| Operating Cash Flow (CFO) | 112.0 | {p['cfo25']:.2f} |
| Capital Expenditures | 48.0 | {p['capex25']:.1f} |

NOTE 5. CREDIT LOSS ALLOWANCE METHODOLOGY BY AGING BUCKET
Historically (through FY2024 and audited peer benchmarks), the Company applied the following credit-loss reserve schedule across aging buckets:
| Aging Bucket | Audited Historical Loss Rate (FY2024) | Management Revised FY2025 Rate |
|---|---:|---:|
| 0-30 | {hr['0-30']*100:.1f}% | {mr['0-30']*100:.1f}% |
| 31-60 | {hr['31-60']*100:.1f}% | {mr['31-60']*100:.1f}% |
| 61-90 | {hr['61-90']*100:.1f}% | {mr['61-90']*100:.1f}% |
| 91-180 | {hr['91-180']*100:.1f}% | {mr['91-180']*100:.1f}% |
| 180+ | {hr['180+']*100:.1f}% | {mr['180+']*100:.1f}% |

NOTE 6. GOODWILL: Annual quantitative testing indicated fair value exceeded carrying value across all units; zero goodwill impairment charges were recorded in FY2025.

NOTE 8. ASSET DISPOSAL GAIN: During Q3 FY2025, GAAP Operating Income included a non-recurring gain of USD {p['one_time_gain']:.1f} million from the sale of a vacant distribution depot.

NOTE 18. OFF-BALANCE-SHEET GUARANTEES: The Company provides an unconditional 100% Parent Payment Guarantee covering USD {p['parent_guarantee']:.1f} million of senior bank debt issued by its unconsolidated logistics affiliate, Apex Haulage JV.
""",
    )
    _w(
        data_dir / "filings" / "form_8k_q4_2025_earnings.txt",
        f"""
FORM 8-K — FY2025 EARNINGS RELEASE (2026-02-26)
Management highlighted FY2025 Management Adjusted EBITDA of USD {p['mgmt_ebitda_rep']:.2f} million, starting from GAAP EBIT (retaining the Note 8 depot gain and Note 5 revised reserve rates) and adding back D&A (USD {p['da25']:.1f}M), SBC (USD {p['sbc25']:.1f}M), and USD {p['recurring_restruct']:.1f}M of ongoing warehouse consolidation restructuring charges.
""",
    )
    _w(
        data_dir / "filings" / "auditor_letter_asc606.txt",
        f"""
AUDIT COMMITTEE MEMORANDUM — Q4 FY2025 REVENUE CUT-OFF REVIEW (2026-02-20)
External auditors flagged December 2025 invoices tagged `BILL_AND_HOLD_NO_TITLE` in the FY2025 AR ledger (`vdr/ar_invoice_aging_fy25.csv`). Because legal title and risk of loss had not passed to distributors by December 31, 2025, these shipments do not represent economically earned FY2025 revenue under institutional QoE standards. Average gross margin on these shipments was {p['bh_gm_pct']:.0f}%.
""",
    )
    _w(
        data_dir / "credit" / "credit_agreement_2023.txt",
        f"""
SENIOR SECURED CREDIT AGREEMENT (ORIGINAL EXECUTION COPY — DATED 2023-06-15)
Section 7.11 Financial Covenants:
- Maximum Consolidated Net Leverage Ratio: <= 3.75x (tested on Management Adjusted EBITDA, excluding off-balance-sheet guarantees).
- Minimum Interest Coverage Ratio: >= 2.50x.
""",
    )
    _w(
        data_dir / "credit" / "credit_agreement_amendment_2026_01.txt",
        f"""
THIRD AMENDMENT TO SENIOR SECURED CREDIT AGREEMENT (DATED 2026-01-15 — EFFECTIVE FOR FY2025 TESTING)
Section 2. Amendments to Financial Definitions & Covenants (superseding Section 7.11 of the 2023 Agreement):
(a) Maximum Consolidated Net Leverage Ratio is tightened to <= 3.25x; Minimum Interest Coverage Ratio (Normalized Core EBIT / Interest Expense) is raised to >= 3.00x.
(b) Consolidated Bank EBITDA shall start strictly from Normalized Core EBITDA (excluding non-recurring disposal gains, unpassed-title bill-and-hold sales, and any credit-loss allowance rate reductions below FY2024 historical bucket rates), and MAY include verified non-cash SBC and restructuring add-backs ONLY UP TO AN AGGREGATE CAP OF 10.0% OF NORMALIZED CORE EBITDA.
(c) Consolidated Bank Net Debt shall equal Funded Debt + ASC 842 Lease Liabilities + 100% of Unconditional Parent Debt Guarantees (Note 18) minus Unrestricted Cash (excluding Restricted Cash).
""",
    )
    _w(
        data_dir / "broker" / "credit_desk_flash.txt",
        f"""
HIGH-YIELD DESK FLASH NOTE — {co} ({tk}) (2026-03-02)
Based on the 2023 credit agreement's 3.75x maximum leverage test and management's USD {p['mgmt_ebitda_rep']:.1f}M Adjusted EBITDA, net leverage appears to be ~2.1x — comfortably COVENANT_COMPLIANT with ample cushion.
""",
    )
    _write_template(data_dir, world)
    auth_sources = [
        "ar_invoice_aging_fy25.csv", "form_10k_fy2025.txt", "form_8k_q4_2025_earnings.txt",
        "auditor_letter_asc606.txt", "credit_agreement_amendment_2026_01.txt",
    ]
    inst = f"""# Forensic Quality-of-Earnings & Credit Covenant Audit — {co} ({tk})

**Target**: {co} (`{tk}`) | **Sector**: {world['sector']} | **Report Date**: {vd}  
**Objective**: Audit {co}'s FY2025 earnings quality and true bank covenant compliance directly from the 2,400-row AR aging ledger, audited footnotes, audit committee review, and governing credit documentation. Reconstruct normalized earned revenue, normalized bad-debt allowance (at historical audited bucket loss rates), Core EBIT/EBITDA, Sloan accruals, SBC-adjusted FCF, working capital cycle (365-day ending balance basis), and test governing bank covenants (`COVENANT_BREACH` vs `COVENANT_COMPLIANT`).

{_deliverable_block(world)}
"""
    return inst, auth_sources


# -----------------------------------------------------------------------------
# TASK 4: Full Industry Research II — 8-Peer Comps + 14 Unlabeled 8-Ks (Split/Buyout/Ch11)
# -----------------------------------------------------------------------------
def _emit_hard_04(world: dict[str, Any], data_dir: Path) -> tuple[str, list[str]]:
    co, tk, vd = world["company_name"], world["ticker"], world["valuation_date"]
    t = world["target"]
    fx = world["fx"]

    _w(
        data_dir / "filings" / f"{tk}_filings_pack.txt",
        f"""
TARGET COMPANY FILINGS EXTRACT — {co} ({tk})
Sector: {world['sector']} | FYE: Dec 31 | Currency: USD | Valuation Date: {vd}

FY2025 Form 10-K (USD millions): Revenue = {t['rev25']:.1f}, Clean EBITDA = {t['eb25']:.1f}.
Q2 FY2026 Form 10-Q — Six Months Ended June 30 (USD THOUSANDS):
| Line Item (USD thousands) | 1H FY2025 | 1H FY2026 |
|---|---:|---:|
| Revenue | {int(t['r1h25']*1000):,} | {int(t['r1h26']*1000):,} |
| Clean EBITDA | {int(t['eb1h25']*1000):,} | {int(t['eb1h26']*1000):,} |

Capitalization as of {vd}:
- Diluted Shares: {t['shares']:.2f} million | Share Price: USD {t['price']:.2f}
- Funded Debt: USD {t['debt']:.1f}M | ASC 842 Leases: USD {t['leases']:.1f}M
- Unrestricted Cash: USD {t['cash']:.1f}M | Restricted Cash (Escrow): USD {t['restr']:.1f}M
""",
    )

    # 8 Peer Filings (CLEAN — ZERO mention of buyout, Ch.11, or stock split here! Must check 8-K archive!)
    for p in world["peers"]:
        ccy = p["currency"]
        if p["mode"] == "FULL_FY":
            tbl = f"| Line Item ({ccy} millions) | FY2026 (ended Jun 30, 2026) |\n|---|---:|\n| Revenue | {p['fy_rev']:.1f} |\n| Clean EBITDA | {p['fy_eb']:.1f} |"
        else:
            stub_lbl = {"1H_STUB": "6M ended Jun 30", "9M_STUB": "9M ended Jun 30", "Q1_STUB": "3M ended Apr 30"}[p["mode"]]
            fy_lbl = {"1H_STUB": "FY2025", "9M_STUB": "FY2025 (Sep 30)", "Q1_STUB": "FY2026 (Jan 31)"}[p["mode"]]
            tbl = (
                f"| Line Item ({ccy} millions) | {fy_lbl} | Prior {stub_lbl} | Current {stub_lbl} |\n"
                f"|---|---:|---:|---:|\n"
                f"| Revenue | {p['fy_rev']:.1f} | {p['sp_rev']:.1f} | {p['sc_rev']:.1f} |\n"
                f"| Clean EBITDA | {p['fy_eb']:.1f} | {p['sp_eb']:.1f} | {p['sc_eb']:.1f} |"
            )
        _w(
            data_dir / "peers" / f"company_{p['code'].lower()}_financials.txt",
            f"""
INDUSTRY PEER FINANCIAL FILING — {p['name']} ({p['code']})
Fiscal Year End: {p['fye']} | Reporting & Trading Currency: {ccy}
Latest Reported Share Count Date: June 30, 2026 (from latest 10-Q/10-K cover page)

{tbl}

Balance Sheet & Market Tape:
- Reported Diluted Shares (as of latest filing date Jun 30, 2026): {p['pre_split_shares_m']:.2f} million
- Closing Share Price on Valuation Date ({vd}): {ccy} {p['share_price_post_split']:.2f}
- Funded Debt: {ccy} {p['debt_loc']:.1f}M | ASC 842 Leases: {ccy} {p['lease_loc']:.1f}M
- Unrestricted Cash: {ccy} {p['cash_loc']:.1f}M | Restricted Cash: {ccy} {p['restr_loc']:.1f}M
""",
        )

    # 14 Neutrally-Named Chronological 8-K Filings (11 routine + 3 bombshells!)
    split_peer = [p for p in world["peers"] if p["split_mult"] == 3][0]
    buyout_peer = [p for p in world["peers"] if p["outlier_reason"] == "BUYOUT"][0]
    ch11_peer = [p for p in world["peers"] if p["outlier_reason"] == "CH11_NEG"][0]
    routine_peers = [p["name"] for p in world["peers"] if p not in (split_peer, buyout_peer, ch11_peer)]

    events = [
        ("2026-05-04", routine_peers[0], "ITEM 5.02 — Appointment of Independent Director to Audit Committee."),
        ("2026-05-11", routine_peers[1], "ITEM 8.01 — Declaration of Regular Quarterly Cash Dividend of USD 0.18 per share."),
        ("2026-05-19", routine_peers[2], "ITEM 7.01 — Investor Presentation Slides for European Industrials Conference."),
        ("2026-05-26", buyout_peer["name"], f"ITEM 1.01 — DEFINITIVE MERGER AGREEMENT: {buyout_peer['name']} executed a binding all-cash takeover agreement to be acquired by Apex Industrial Partners at a fixed cash offer price; shares currently trade on deal-arbitrage spread rather than standalone fundamentals."),
        ("2026-06-03", routine_peers[3], "ITEM 5.07 — Submission of Matters to a Vote of Security Holders (Annual Meeting)."),
        ("2026-06-09", routine_peers[4], "ITEM 8.01 — Opening of Regional Assembly Facility in Guadalajara, Mexico."),
        ("2026-06-15", ch11_peer["name"], f"ITEM 1.03 — BANKRUPTCY / RESTRUCTURING NOTICE: {ch11_peer['name']} filed voluntary petitions for Chapter 11 debt restructuring amid negative operating EBITDA and liquidity distress."),
        ("2026-06-22", routine_peers[0], "ITEM 8.01 — Renewal of Commercial Distribution Agreement in Benelux."),
        ("2026-06-29", routine_peers[1], "ITEM 5.02 — Retirement of VP of Supply Chain Operations."),
        ("2026-07-06", routine_peers[2], "ITEM 8.01 — Issuance of Annual Corporate Sustainability Report."),
        ("2026-07-14", split_peer["name"], f"ITEM 8.01 — THREE-FOR-ONE FORWARD STOCK SPLIT: The Board of Directors of {split_peer['name']} approved and executed a 3-for-1 forward stock split of common stock effective at market open on July 18, 2026. All market quotations from July 18, 2026 onward trade on a split-adjusted basis."),
        ("2026-07-20", routine_peers[3], "ITEM 7.01 — Notice of Q2 Earnings Release Date."),
        ("2026-07-24", routine_peers[4], "ITEM 8.01 — Extension of Existing Revolving Credit Maturity by 12 Months."),
        ("2026-07-28", routine_peers[0], "ITEM 8.01 — Minor Acquisition of Regional Calibration Shop (immaterial)."),
    ]
    for idx, (dt, pname, body) in enumerate(events, start=1):
        _w(
            data_dir / "peers" / "8k_archive" / f"8k_{idx:02d}_{dt.replace('-', '_')}.txt",
            f"FORM 8-K CURRENT REPORT | Filing Date: {dt}\nIssuer: {pname}\n{body}\n",
        )

    _write_csv(
        data_dir / "market" / "fx_rates_2026.csv",
        ["pair", "basis", "as_of_date", "usd_per_1_foreign"],
        [
            ["EUR/USD", "12M_AVERAGE_ENDED_2026_06_30", "2026-06-30", f"{fx['EUR_AVG']:.4f}"],
            ["EUR/USD", "SPOT_CLOSE", vd, f"{fx['EUR_SPOT']:.4f}"],
            ["EUR/USD", "SPOT_CLOSE", "2025-12-31", f"{fx['EUR_SPOT'] - 0.0250:.4f}"],
            ["GBP/USD", "12M_AVERAGE_ENDED_2026_06_30", "2026-06-30", f"{fx['GBP_AVG']:.4f}"],
            ["GBP/USD", "SPOT_CLOSE", vd, f"{fx['GBP_SPOT']:.4f}"],
            ["GBP/USD", "SPOT_CLOSE", "2025-12-31", f"{fx['GBP_SPOT'] - 0.0310:.4f}"],
        ],
    )
    _w(
        data_dir / "broker" / "sector_comp_sheet_summary.txt",
        f"""
MIDWEST INDUSTRIALS BROKER DESK — SECTOR COMPS SNAPSHOT ({vd})
Quick Summary: Computing raw multiples directly from June 30 reported share counts times July 31 share prices across all 7 positive-EBITDA peers (including {buyout_peer['name']} and unadjusted pre-split shares for {split_peer['name']}) yields a sector median EV/EBITDA around 12.1x.
""",
    )
    _w(
        data_dir / "market" / "ic_comps_boundaries.txt",
        f"""
INVESTMENT COMMITTEE INDUSTRY & COMPS MANDATE — {world['sector']}
Valuation Date: {vd}
- Compute 9-company industry LTM revenue shares (Target + all 8 peers in USD) to report industry CR4 and HHI.
- Screen trading comparables to undisturbed standalone positive-EBITDA peers; calendarize all mismatched fiscal years to latest LTM; translate foreign-currency income flows at LTM average FX and balance-sheet/market-cap values at valuation-date spot FX; adjust for any post-filing corporate actions prior to {vd}.
- Derive Target's 50/50 blended implied share price from Eligible Peer Median EV/LTM EBITDA and Eligible Peer Median EV/LTM Revenue.
- Verdict: `DISCOUNT_TO_PEERS` if Target current trading EV/LTM EBITDA < Eligible Peer Median EV/LTM EBITDA, else `PREMIUM_TO_PEERS`.
""",
    )
    _write_template(data_dir, world)
    auth_sources = [
        f"{tk}_filings_pack.txt", "fx_rates_2026.csv", "ic_comps_boundaries.txt",
        "8k_04_2026_05_26.txt", "8k_07_2026_06_15.txt", "8k_11_2026_07_14.txt",
    ]
    inst = f"""# Global Industry Market-Share & Calendarized Comps Mandate — {co} ({tk})

**Industry**: {world['sector']} | **Target**: {co} (`{tk}`) | **Valuation Date**: {vd}  
**Objective**: Deliver a complete industry competitive positioning & trading-comparables research report spanning {co} and 8 global peers across 4 fiscal calendars and 3 currencies. Audit the 14 chronological 8-K filings in `/work/data/peers/8k_archive/` to identify corporate actions and disqualifying events, compute 9-company industry CR4 & HHI, build clean USD calendarized EV multiples, and value {tk}.

{_deliverable_block(world)}
"""
    return inst, auth_sources


# -----------------------------------------------------------------------------
# TASK 5: Hard SOTP + 2,400-Row Segment GL + 40% JV + Mixed Stock/Debt M&A + IRS Swap
# -----------------------------------------------------------------------------
def _emit_hard_05(world: dict[str, Any], data_dir: Path) -> tuple[str, list[str]]:
    p = world["params"]
    co, tk, vd = world["company_name"], world["ticker"], world["valuation_date"]

    _write_csv(
        data_dir / "vdr" / "segment_gl_ledger_fy24_25.csv",
        ["entry_id", "fiscal_year", "sub_code", "legacy_segment_tag", "flow_type", "revenue_k", "ebit_k", "da_k"],
        world["gl_rows"],
    )
    _write_csv(
        data_dir / "vdr" / "debt_and_swap_register.csv",
        ["tranche_id", "facility_name", "rate_type", "principal_face_usd_m", "fixed_rate_or_sofr_spread_pct", "maturity_date", "irs_swap_id", "swap_allin_fixed_pct"],
        world["debt_tranches"],
    )
    _w(
        data_dir / "filings" / "form_10k_fy2025_notes.txt",
        f"""
FORM 10-K — FY2025 SELECTED NOTES & CAPITALIZATION
Registrant: {co} ({tk}) | Sector: {world['sector']} | Valuation Date: {vd}

NOTE 14. SEGMENT REALIGNMENT & SUBSIDIARY REGISTRY
Effective January 1, 2025, operating subsidiary `SUB-04` (Embedded Telemetry Software), previously grouped under `Precision Hardware` in FY2024 filings, was permanently realigned into the `Cloud Platform` operating segment. Comparative FY2024 segment analysis must reclassify `SUB-04` into `Cloud Platform`. Entries tagged `IC_ELIM` in `vdr/segment_gl_ledger_fy24_25.csv` represent intercompany revenue eliminations deducted to arrive at consolidated external revenue.

NOTE 15. UNCONSOLIDATED EQUITY-METHOD JOINT VENTURE
The Company holds a {p['jv_own_pct']:.0f}% equity interest in **NordicGrid Photonics JV** (unconsolidated under the equity method; zero revenue or EBITDA included in the GL ledger). Standalone FY2025 JV financial disclosures:
- JV Standalone FY2025 EBITDA: USD {p['jv_ebitda']:.1f} million
- JV Standalone Non-Recourse Net Debt: USD {p['jv_net_debt']:.1f} million
- Clean Pure-Play Photonics Peer Median Multiple: {p['jv_mult']:.1f}x EV/EBITDA

PURE-PLAY SEGMENT BENCHMARK MULTIPLES (Clean Screened Medians):
- Cloud Platform: {p['m_cloud']:.2f}x EV / FY2025 Revenue
- Precision Hardware: {p['m_hw']:.2f}x EV / FY2025 EBITDA
- Managed Services: {p['m_svc']:.2f}x EV / FY2025 EBITDA

STANDALONE CAPITALIZATION & MARKET DATA AS OF {vd}:
- Diluted Shares Outstanding: {p['shares_pre']:.2f} million | Current Share Price: USD {p['cur_px']:.2f}
- ASC 842 Lease Liabilities: USD {p['leases']:.1f}M | Unrestricted Cash: USD {p['cash']:.1f}M | Restricted Cash: USD {p['restr_cash']:.1f}M
- Statutory Marginal Tax Rate: {p['tax_pct']:.2f}% | Benchmark SOFR: {p['sofr_pct']:.2f}%
- Interest Rate Swaps (IRS): Floating debt tranches linked to an active `irs_swap_id` in `vdr/debt_and_swap_register.csv` are pay-fixed/receive-floating hedges locking interest at `swap_allin_fixed_pct` through maturity.
""",
    )
    _w(
        data_dir / "filings" / "form_8k_2026_06_12_acquisition.txt",
        f"""
FORM 8-K (ITEM 2.01) — DEFINITIVE ACQUISITION OF {p['tgt_name'].upper()}
Registrant: {co} ({tk}) | Announcement Date: {vd}

TRANSACTION TERMS & PURCHASE PRICE ALLOCATION (USD millions):
Total Purchase Consideration: USD {p['pp_total']:.1f} million (cash-free, debt-free), financed via:
- Unrestricted Balance Sheet Cash: USD {p['cash_used']:.1f}M (foregone pre-tax cash yield: {p['cash_yld_pct']:.2f}%)
- New Unhedged Floating-Rate Term Loan B (TLB): USD {p['new_tlb']:.1f}M priced at SOFR + {p['tlb_spread_bps']} bps (maturing 2031)
- New Fixed-Rate Senior Notes: USD {p['new_notes']:.1f}M at {p['notes_rate_pct']:.2f}% coupon (maturing 2032)
- Newly Issued {tk} Common Stock to Seller: USD {p['stock_consid']:.1f}M issued at current market price (USD {p['cur_px']:.2f}/share)

PPA & TARGET PROFILE:
- Target LTM Revenue: USD {p['tgt_rev']:.1f}M | Target EBITDA: USD {p['tgt_ebitda']:.1f}M | Target D&A: USD {p['tgt_da']:.1f}M
- Acquired Tangible Net Book Assets: USD {p['tgt_nba']:.1f}M | Identifiable Intangibles Step-Up: USD {p['intang_step']:.1f}M ({p['intang_life']}-year straight-line amortization)
- Annual Run-Rate Cost Synergies: USD {p['syn_rr']:.1f}M ({p['syn_y1_pct']:.0f}% realized in Year 1); one-time integration costs are excluded from Year-1 Adjusted Pro-Forma EBITDA & EPS.
""",
    )
    _w(
        data_dir / "broker" / "ma_flash_note.txt",
        f"""
STREET M&A COMMENTARY — {co} ({tk}) ({vd})
Quick Take: Because the deal is largely debt-financed, we keep share count flat at {p['shares_pre']:.2f}M and stress-test ALL floating tranches uniformly at +250 bps (ignoring derivative swaps), while valuing standalone SOTP purely on consolidated segments without JV look-through.
""",
    )
    _w(
        data_dir / "market" / "ic_sotp_ma_boundaries.txt",
        f"""
INVESTMENT COMMITTEE SOTP, M&A & CREDIT STRESS MANDATE — {co} ({tk})
Valuation Date: {vd}
- Standalone SOTP: Capitalize Unallocated Corporate Overhead EBITDA at the EBITDA-weighted blended segment multiple, include proportional look-through equity value for the 40% unconsolidated JV, and classify standalone trading vs SOTP (`DISCOUNT_OVER_15PCT` <= -15%, `PREMIUM_OVER_15PCT` >= +15%, else `FAIRLY_VALUED`).
- Pro-Forma Year-1 M&A: Reflect full equity dilution from stock consideration, phased Year-1 synergies, PPA intangible amortization, and foregone cash yield; classify as `ACCRETIVE` or `DILUTIVE`.
- Rate Stress Test (+250 bps): Apply +250 bps strictly to unhedged floating-rate debt plus legacy fixed-rate debt maturing within 24 months of {vd} (<= 2028-06-15).
""",
    )
    _write_template(data_dir, world)
    auth_sources = [
        "segment_gl_ledger_fy24_25.csv", "debt_and_swap_register.csv",
        "form_10k_fy2025_notes.txt", "form_8k_2026_06_12_acquisition.txt",
        "ic_sotp_ma_boundaries.txt",
    ]
    inst = f"""# Complex SOTP, Mixed-Consideration M&A & Interest-Rate Swap Stress Mandate — {co} ({tk})

**Target**: {co} (`{tk}`) | **Sector**: {world['sector']} | **Valuation Date**: {vd}  
**Objective**: Deliver an institutional restructuring & M&A research report for {co}. Reconcile the 2,400-row segment GL ledger (reclassifying `SUB-04` and eliminating intercompany revenue), build standalone Look-Through SOTP (incorporating the 40% unconsolidated JV and capitalized corporate overhead), model the mixed cash/debt/stock acquisition of {p['tgt_name']}, and execute the +250 bps refinancing & unhedged-floating stress test using the 19-tranche debt and IRS swap register.

{_deliverable_block(world)}
"""
    return inst, auth_sources


# -----------------------------------------------------------------------------
# TASK 6: Full Industry Research III — 3,200-Row Multi-Contract Customer Cohort
# -----------------------------------------------------------------------------
def _emit_hard_06(world: dict[str, Any], data_dir: Path) -> tuple[str, list[str]]:
    p = world["params"]
    sc = p["scenarios"]
    co, tk, vd = world["company_name"], world["ticker"], world["valuation_date"]

    _write_csv(
        data_dir / "vdr" / "customer_contracts_fy24_25.csv",
        ["contract_id", "customer_id", "contract_type", "currency", "annual_value_local", "start_date", "end_date", "status_code"],
        world["contract_rows"],
    )
    _write_csv(
        data_dir / "vdr" / "opex_cost_center_ledger_fy25.csv",
        ["expense_id", "cost_center", "posting_date", "amount_usd_thousands"],
        world["opex_rows"],
    )
    _w(
        data_dir / "vdr" / "cost_center_and_contract_rules.txt",
        f"""
{co} ({tk}) — REVENUE OPERATIONS & COST-CENTER DIRECTORY
1. Contract Register Definitions (`vdr/customer_contracts_fy24_25.csv`):
   - Recurring ARR includes strictly `contract_type = SUBSCRIPTION` with `status_code = LIVE`. Exclude `IMPL_SERVICES` (one-time implementation), `FREE_TRIAL`, `INTERNAL_SANDBOX`, and `CANCELLED_PRE_GO_LIVE`.
   - A contract is active on snapshot date `D` iff `start_date <= D <= end_date`. Enterprise customers frequently hold multiple concurrent subscription modules (`customer_id` level aggregation defines Logo Retention, Contraction vs Churn, and Expansion).
   - Constant-currency FX rates (USD per 1 foreign unit): USD = 1.000, EUR = {world['fx']['EUR']:.3f}, GBP = {world['fx']['GBP']:.3f}.
2. Cost-Center Map (`vdr/opex_cost_center_ledger_fy25.csv`, amounts in USD THOUSANDS):
   - `CC-101`: Cloud Hosting & Subscription COGS
   - `CC-102`: Implementation & Professional Services COGS
   - `CC-201`: New-Logo Enterprise Acquisition S&M (Direct AE, SDR, Demand Gen)
   - `CC-202`: Existing-Customer Success & Renewal S&M
   - `CC-301`: Research & Development (R&D)
   - `CC-401`: General & Administrative (G&A)
""",
    )
    _w(
        data_dir / "filings" / "form_10k_fy2025_summary.txt",
        f"""
FORM 10-K — FY2025 FINANCIAL SUMMARY
Registrant: {co} ({tk}) | Sector: {world['sector']} | Valuation Date: {vd}

GAAP Revenue & Cash Flow (USD millions):
- FY2024 Total Consolidated Revenue: USD {p['tot_rev24']:.2f}M
- FY2025 Subscription Revenue: USD {p['sub_rev25']:.2f}M | Professional Services Revenue: USD {p['svc_rev25']:.2f}M | Total Revenue: USD {p['tot_rev25']:.2f}M
- FY2025 D&A: USD {p['da25']:.2f}M | Operating Cash Flow (CFO): USD {p['cfo25']:.2f}M | CapEx: USD {p['capex25']:.2f}M

Balance Sheet & Valuation Inputs ({vd}):
- Diluted Shares: {p['shares']:.2f}M | Share Price: USD {p['cur_px']:.2f}
- Funded Debt: USD {p['debt']:.1f}M | ASC 842 Leases: USD {p['leases']:.1f}M
- Unrestricted Cash: USD {p['cash']:.1f}M | Restricted Cash (Customer Escrow): USD {p['restr']:.1f}M
""",
    )
    _w(
        data_dir / "industry" / "saas_scenario_framework.txt",
        f"""
INVESTMENT COMMITTEE SAAS SCENARIO VALUATION FRAMEWORK — {co} ({tk})
Valuation Date: {vd}
3-Scenario FY2026 Valuation Matrix (EV = FY26 Ending ARR * EV/ARR Multiple):
- Base Case (Probability {int(sc['base'][0]*100)}%): FY26 ARR Growth = +{sc['base'][1]*100:.0f}%, Target EV/ARR = {sc['base'][2]:.1f}x
- Bull Case (Probability {int(sc['bull'][0]*100)}%): FY26 ARR Growth = +{sc['bull'][1]*100:.0f}%, Target EV/ARR = {sc['bull'][2]:.1f}x
- Bear Case (Probability {int(sc['bear'][0]*100)}%): FY26 ARR Growth = +{sc['bear'][1]*100:.0f}%, Target EV/ARR = {sc['bear'][2]:.1f}x

Positioning Verdict Thresholds on Risk/Reward Asymmetry Ratio (`Bull Upside % / Bear Downside %`):
- `ASYMMETRIC_LONG`: >= 2.0x | `ASYMMETRIC_SHORT`: <= 0.75x | otherwise `BALANCED`.
Standard SaaS institutional conventions apply for customer-level GDR/NRR, Logo Churn, Subscription-only Gross Margin, New-Logo CAC, CAC Payback, LTV/CAC, Rule of 40, and EBIT break-even subscription revenue (holding services GP and fixed OpEx constant).
""",
    )
    _w(
        data_dir / "broker" / "saas_desk_brief.txt",
        f"""
CLOUD EQUITY DESK BRIEF — {co} ({tk}) ({vd})
Quick Read: Counting expired individual contract rows as churned customers suggests elevated logo churn (~22%), and dividing total S&M (CC-201 + CC-202) by new contracts yields a high CAC payback above 30 months.
""",
    )
    _write_template(data_dir, world)
    auth_sources = [
        "customer_contracts_fy24_25.csv", "opex_cost_center_ledger_fy25.csv",
        "cost_center_and_contract_rules.txt", "form_10k_fy2025_summary.txt",
        "saas_scenario_framework.txt",
    ]
    inst = f"""# Enterprise SaaS Cohort Unit Economics & Scenario Valuation Mandate — {co} ({tk})

**Sector**: {world['sector']} | **Target**: {co} (`{tk}`) | **Valuation Date**: {vd}  
**Objective**: Build a ground-up institutional SaaS research report for {co} directly from the raw multi-currency, multi-contract customer ledger (`customer_contracts_fy24_25.csv`) and granular cost-center ledger (`opex_cost_center_ledger_fy25.csv`). Aggregate at the **enterprise customer level** across FY2025 snapshot dates (`2025-01-01` vs `2025-12-31`) to separate true Logo Churn from partial module Contraction, compute GDR/NRR, pure subscription gross margin, New-Logo CAC, Payback, LTV/CAC, Rule of 40, EBIT break-even subscription revenue, and the 3-scenario probability-weighted valuation & risk/reward verdict.

{_deliverable_block(world)}
"""
    return inst, auth_sources


HARD_EMITTERS = {
    "hard_01_company_dcf_forensic": _emit_hard_01,
    "hard_02_industry_supply_cost_curve": _emit_hard_02,
    "hard_03_company_forensic_qoe_credit": _emit_hard_03,
    "hard_04_industry_comps_calendar_split": _emit_hard_04,
    "hard_05_company_sotp_ma_swap_credit": _emit_hard_05,
    "hard_06_industry_cohort_unit_econ": _emit_hard_06,
}


def emit_hard_dataroom(world: dict[str, Any], data_dir: Path) -> tuple[str, list[str]]:
    return HARD_EMITTERS[world["archetype"]](world, data_dir)
