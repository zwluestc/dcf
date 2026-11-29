# Institutional Equity Research Mandate — Kestrel Cloud Infrastructure, Inc. (KCLI)

**Target**: Kestrel Cloud Infrastructure, Inc. (`KCLI`) | **Sector**: Enterprise Cloud Infrastructure | **Valuation Date**: 2026-07-31  
**Objective**: Conduct an independent, primary-source equity research initiation and DCF valuation of Kestrel Cloud Infrastructure, Inc.. Reconcile the raw 1H FY2026 ERP revenue ledger, audit related-party and Non-GAAP disclosures across filings and call transcripts, analyze the granular debt/lease/guarantee and equity-award registers, compute a proper split-adjusted empirical WACC and 5-year FCFF DCF valuation, and issue an institutional rating.

## Deliverable Requirements (Strict Offline Sandbox)

All primary materials, raw VDR CSV ledgers, filings, 8-K archives, transcripts, and credit/governance records are stored locally under `/work/data/`. Do not assume any third-party sell-side note is error-free—verify every figure directly from primary authoritative filings and underlying VDR ledgers.

Deliver **two mutually consistent institutional outputs**:

1. **`/work/report.md` — Complete Institutional Research Report**
   - Organize into clear analytical Markdown sections (`##` headings): Executive Summary & Core Verdict, Primary Data & Ledger Reconciliation, Industry/Operational/Quality-of-Earnings Analysis, Valuation / Credit / Scenario Assessment, and Key Risks & Evidence Provenance.
   - **Zero Length/Style Bias**: Concise institutional prose is scored identically to longer prose. However, **unlabeled bare-number dumps fail completely**: every headline metric below must appear on a clearly labeled line/table row (using its `metric_id` or explicit metric name) with its exact value and unit, and the report must cite the actual `/work/data/` primary filenames supporting your findings (never fabricate filenames):
  - `fy24_continuing_revenue_m`: FY2024 Continuing Operations Revenue (`USD_M`)
  - `h1_2026_normalized_revenue_m`: 1H FY2026 Normalized Earned Revenue (`USD_M`)
  - `ltm_normalized_revenue_m`: LTM Normalized Revenue (`USD_M`)
  - `ltm_normalized_ebitda_m`: LTM Normalized EBITDA (`USD_M`)
  - `fully_diluted_shares_m`: Fully Diluted Share Count (`SHARES_M`)
  - `economic_net_debt_m`: Economic Net Debt (`USD_M`)
  - `split_adjusted_beta_2y`: 2-Year Weekly Equity Beta (`RATIO`)
  - `wacc_pct`: Weighted Average Cost of Capital (WACC) (`PCT`)
  - `implied_share_price_usd`: DCF Implied Share Price (`USD`)
  - `implied_upside_pct`: Implied Upside / (Downside) (`PCT`)
  - `investment_rating`: Investment Rating (`ENUM`)

2. **`/work/output.xlsx` — Populated Scorecard Workbook**
   - Populate `Scorecard` based on `/work/data/scorecard_template.xlsx` (filling the `value` column in the exact `expected_unit`: `USD_M` = millions plain number; `USD_K` = thousands; `USD` = per-share/per-unit dollars; `MSQM` = million sqm; `SHARES_M` = millions; `PCT` = percentage points without `%`, e.g. `14.25`; `X`/`RATIO`/`DAYS`/`MONTHS`/`COUNT` = plain numeric; `BOOL` = `TRUE`/`FALSE`; `ENUM` = canonical uppercase/company string).
