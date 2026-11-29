# Full Industry Research Mandate — Global Wet-Process Lithium-Ion Battery Separator Industry

**Sector**: Battery Materials & Specialty Films | **Research Cutoff Date**: 2026-06-30  
**Objective**: Produce a complete institutional Industry Research Report covering bottom-up global demand (by region and battery chemistry), line-by-line effective qualified supply from the 280-line global plant census (reconciling mixed capacity units, yield/ramp factors, and point-in-time customer qualification cutoffs), the volume-weighted USD global cash cost curve (50th & 90th percentile marginal cost and bear-cycle underwater supply share), industry concentration (CR3 & HHI), 3-scenario supply-demand balances, and listed-producer defensive stock selection.

## Deliverable Requirements (Strict Offline Sandbox)

All primary materials, raw VDR CSV ledgers, filings, 8-K archives, transcripts, and credit/governance records are stored locally under `/work/data/`. Do not assume any third-party sell-side note is error-free—verify every figure directly from primary authoritative filings and underlying VDR ledgers.

Deliver **two mutually consistent institutional outputs**:

1. **`/work/report.md` — Complete Institutional Research Report**
   - Organize into clear analytical Markdown sections (`##` headings): Executive Summary & Core Verdict, Primary Data & Ledger Reconciliation, Industry/Operational/Quality-of-Earnings Analysis, Valuation / Credit / Scenario Assessment, and Key Risks & Evidence Provenance.
   - **Zero Length/Style Bias**: Concise institutional prose is scored identically to longer prose. However, **unlabeled bare-number dumps fail completely**: every headline metric below must appear on a clearly labeled line/table row (using its `metric_id` or explicit metric name) with its exact value and unit, and the report must cite the actual `/work/data/` primary filenames supporting your findings (never fabricate filenames):
  - `base_industry_demand_msqm`: Base-Case Global Separator Demand (`MSQM`)
  - `effective_qualified_supply_msqm`: Effective Qualified Global Supply (`MSQM`)
  - `base_supply_demand_balance_msqm`: Base-Case Supply-Demand Balance (`MSQM`)
  - `industry_utilization_pct`: Implied Industry Capacity Utilization (`PCT`)
  - `cr3_market_share_pct`: Industry Top-3 Concentration (CR3) (`PCT`)
  - `p90_marginal_cash_cost_usd`: Industry 90th-Percentile Marginal Cash Cost per sqm (`USD`)
  - `underwater_supply_at_bear_pct`: Share of Effective Supply Underwater at Bear ASP (`PCT`)
  - `market_share_leader`: Global Effective Supply Share Leader (`ENUM`)
  - `most_defensive_listed_pick`: Highest Bear-Cycle Cash Margin Listed Producer (`ENUM`)
  - `market_balance_verdict`: Industry Supply-Demand Regime Verdict (`ENUM`)

2. **`/work/output.xlsx` — Populated Scorecard Workbook**
   - Populate `Scorecard` based on `/work/data/scorecard_template.xlsx` (filling the `value` column in the exact `expected_unit`: `USD_M` = millions plain number; `USD_K` = thousands; `USD` = per-share/per-unit dollars; `MSQM` = million sqm; `SHARES_M` = millions; `PCT` = percentage points without `%`, e.g. `14.25`; `X`/`RATIO`/`DAYS`/`MONTHS`/`COUNT` = plain numeric; `BOOL` = `TRUE`/`FALSE`; `ENUM` = canonical uppercase/company string).
