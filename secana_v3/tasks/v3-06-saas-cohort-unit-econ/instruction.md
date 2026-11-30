# Enterprise SaaS Cohort Unit Economics & Scenario Valuation Mandate — StrataOps Connected Cloud, Inc. (SOCC)

**Sector**: Enterprise Industrial SaaS & Telemetry | **Target**: StrataOps Connected Cloud, Inc. (`SOCC`) | **Valuation Date**: 2026-03-31  
**Objective**: Build a ground-up institutional SaaS research report for StrataOps Connected Cloud, Inc. directly from the raw multi-currency, multi-contract customer ledger (`customer_contracts_fy24_25.csv`) and granular cost-center ledger (`opex_cost_center_ledger_fy25.csv`). Aggregate at the **enterprise customer level** across FY2025 snapshot dates (`2025-01-01` vs `2025-12-31`) to separate true Logo Churn from partial module Contraction, compute GDR/NRR, pure subscription gross margin, New-Logo CAC, Payback, LTV/CAC, Rule of 40, EBIT break-even subscription revenue, and the 3-scenario probability-weighted valuation & risk/reward verdict.

## Deliverable Requirements (Strict Offline Sandbox)

All primary materials, raw VDR CSV ledgers, filings, 8-K archives, transcripts, and credit/governance records are stored locally under `/work/data/`. Do not assume any third-party sell-side note is error-free—verify every figure directly from primary authoritative filings and underlying VDR ledgers.

Deliver **three mutually interlocked institutional outputs**:

1. **`/work/report.md` — Complete Institutional Research Report**
   - Organize into clear analytical Markdown sections (`##` headings): Executive Summary & Core Verdict, Primary Data & Ledger Reconciliation, Industry/Operational/Quality-of-Earnings Analysis, Valuation / Credit / Scenario Assessment, and Key Risks & Evidence Provenance.
   - **Zero Length/Style Bias**: Concise institutional prose is scored identically to longer prose. However, **unlabeled bare-number dumps fail completely**: every headline metric below must appear on a clearly labeled line/table row (using its `metric_id` or explicit metric name) with its exact value and unit, and the report must cite the actual `/work/data/` primary filenames supporting your findings (never fabricate filenames):
  - `fy25_ending_arr_m`: FY2025 Ending ARR (`USD_M`)
  - `gdr_pct`: FY2025 Gross Dollar Retention (GDR) (`PCT`)
  - `nrr_pct`: FY2025 Net Dollar Retention (NRR) (`PCT`)
  - `sub_gross_margin_pct`: Pure Subscription Gross Margin (`PCT`)
  - `new_logo_cac_k`: New-Logo Customer Acquisition Cost (CAC) (`USD_K`)
  - `cac_payback_months`: CAC Payback Period (`MONTHS`)
  - `rule_of_40_score`: FY2025 Rule of 40 Score (`PCT`)
  - `prob_weighted_price_usd`: Probability-Weighted Target Share Price (`USD`)
  - `risk_reward_ratio_x`: Risk / Reward Asymmetry Ratio (`X`)
  - `risk_reward_verdict`: Risk / Reward Positioning Verdict (`ENUM`)

2. **`/work/output.xlsx` — Populated Scorecard Workbook**
   - Populate `Scorecard` based on `/work/data/scorecard_template.xlsx` (filling the `value` column in the exact `expected_unit`: `USD_M` = millions plain number; `USD_K` = thousands; `USD` = per-share/per-unit dollars; `MSQM` = million sqm; `SHARES_M` = millions; `PCT` = percentage points without `%`, e.g. `14.25`; `X`/`RATIO`/`DAYS`/`MONTHS`/`COUNT` = plain numeric; `BOOL` = `TRUE`/`FALSE`; `ENUM` = canonical uppercase/company string).


3. **`/work/report_facts.json` — Structured Fact, Polarity, Attribution & Tornado Driver Manifest**
   - Populate `/work/data/facts_template.json` and save to `/work/report_facts.json` with 100% strict numerical and directional consistency across `/work/output.xlsx` and `/work/report.md`:
     - **`claims`**: Exact value and authoritative `/work/data/` source filename for every listed reconciliation & headline metric.
     - **`trends` (1st & 2nd Derivative Polarity)**: For each listed trend, report `prior_pct`, `current_pct`, `level_direction` (`UP` / `DOWN` / `FLAT`), and `momentum_direction` (`ACCELERATING` / `DECELERATING` / `STABLE` — explicitly distinguishing positive growth that is decelerating from accelerating growth!).
     - **`attributions` (Accounting / Operational Bridge)**: Compute the exact additive bridge using the canonical factor names in `facts_template.json`, ranking the top drivers by `|delta|` (include signed `delta` and `POSITIVE`/`NEGATIVE` direction) and discuss the #1 driver in `report.md`.
     - **`value_drivers` (Objective `±1σ` Tornado Sensitivity)**: Using the historical 1-sigma variable dispersions in `/work/data/market/historical_kpi_dispersion.csv`, evaluate central `±1σ` model shocks `(f(x+σ) - f(x-σ)) / 2` across all candidate variables, rank the top 3 drivers by `abs_impact` with exact `sign` (`POSITIVE`/`NEGATIVE`), and cover the top 2 drivers in `report.md`.
   - **Consistency Rule**: Multi-table or cross-file numerical mismatches, flipped 1st/2nd-derivative polarity in `report.md`, or fabricated filenames incur strict deterministic penalties.
