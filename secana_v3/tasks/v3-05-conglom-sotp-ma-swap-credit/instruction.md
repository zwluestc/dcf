# Complex SOTP, Mixed-Consideration M&A & Interest-Rate Swap Stress Mandate — Helios Diversified Systems, Inc. (HDSI)

**Target**: Helios Diversified Systems, Inc. (`HDSI`) | **Sector**: Diversified Industrial & Cloud Systems | **Valuation Date**: 2026-06-15  
**Objective**: Deliver an institutional restructuring & M&A research report for Helios Diversified Systems, Inc.. Reconcile the 2,400-row segment GL ledger (reclassifying `SUB-04` and eliminating intercompany revenue), build standalone Look-Through SOTP (incorporating the 40% unconsolidated JV and capitalized corporate overhead), model the mixed cash/debt/stock acquisition of Meridian Edge Automation LLC, and execute the +250 bps refinancing & unhedged-floating stress test using the 19-tranche debt and IRS swap register.

## Deliverable Requirements (Strict Offline Sandbox)

All primary materials, raw VDR CSV ledgers, filings, 8-K archives, transcripts, and credit/governance records are stored locally under `/work/data/`. Do not assume any third-party sell-side note is error-free—verify every figure directly from primary authoritative filings and underlying VDR ledgers.

Deliver **three mutually interlocked institutional outputs**:

1. **`/work/report.md` — Complete Institutional Research Report**
   - Organize into clear analytical Markdown sections (`##` headings): Executive Summary & Core Verdict, Primary Data & Ledger Reconciliation, Industry/Operational/Quality-of-Earnings Analysis, Valuation / Credit / Scenario Assessment, and Key Risks & Evidence Provenance.
   - **Zero Length/Style Bias**: Concise institutional prose is scored identically to longer prose. However, **unlabeled bare-number dumps fail completely**: every headline metric below must appear on a clearly labeled line/table row (using its `metric_id` or explicit metric name) with its exact value and unit, and the report must cite the actual `/work/data/` primary filenames supporting your findings (never fabricate filenames):
  - `fy24_recast_cloud_rev_m`: FY2024 Realigned Cloud Platform Revenue (`USD_M`)
  - `jv_lookthrough_equity_m`: 40% Unconsolidated JV Look-Through Equity Value (`USD_M`)
  - `sotp_value_per_share_usd`: Standalone SOTP Intrinsic Value per Share (`USD`)
  - `conglomerate_discount_pct`: Trading Premium / (Discount) vs SOTP (`PCT`)
  - `pf_adj_ebitda_m`: Pro-Forma Year-1 Adjusted EBITDA (`USD_M`)
  - `pf_diluted_eps_usd`: Pro-Forma Year-1 Adjusted Diluted EPS (`USD`)
  - `eps_accretion_dilution_pct`: Year-1 EPS Accretion / (Dilution) (`PCT`)
  - `rate_shock_exposed_debt_m`: Unhedged Floating & 24M Maturing Rate-Exposed Debt (`USD_M`)
  - `deal_eps_verdict`: Year-1 M&A EPS Impact Verdict (`ENUM`)

2. **`/work/output.xlsx` — Populated Scorecard Workbook**
   - Populate `Scorecard` based on `/work/data/scorecard_template.xlsx` (filling the `value` column in the exact `expected_unit`: `USD_M` = millions plain number; `USD_K` = thousands; `USD` = per-share/per-unit dollars; `MSQM` = million sqm; `SHARES_M` = millions; `PCT` = percentage points without `%`, e.g. `14.25`; `X`/`RATIO`/`DAYS`/`MONTHS`/`COUNT` = plain numeric; `BOOL` = `TRUE`/`FALSE`; `ENUM` = canonical uppercase/company string).


3. **`/work/report_facts.json` — Structured Fact, Polarity, Attribution & Tornado Driver Manifest**
   - Populate `/work/data/facts_template.json` and save to `/work/report_facts.json` with 100% strict numerical and directional consistency across `/work/output.xlsx` and `/work/report.md`:
     - **`claims`**: Exact value and authoritative `/work/data/` source filename for every listed reconciliation & headline metric.
     - **`trends` (1st & 2nd Derivative Polarity)**: For each listed trend, report `prior_pct`, `current_pct`, `level_direction` (`UP` / `DOWN` / `FLAT`), and `momentum_direction` (`ACCELERATING` / `DECELERATING` / `STABLE` — explicitly distinguishing positive growth that is decelerating from accelerating growth!).
     - **`attributions` (Accounting / Operational Bridge)**: Compute the exact additive bridge using the canonical factor names in `facts_template.json`, ranking the top drivers by `|delta|` (include signed `delta` and `POSITIVE`/`NEGATIVE` direction) and discuss the #1 driver in `report.md`.
     - **`value_drivers` (Objective `±1σ` Tornado Sensitivity)**: Using the historical 1-sigma variable dispersions in `/work/data/market/historical_kpi_dispersion.csv`, evaluate central `±1σ` model shocks `(f(x+σ) - f(x-σ)) / 2` across all candidate variables, rank the top 3 drivers by `abs_impact` with exact `sign` (`POSITIVE`/`NEGATIVE`), and cover the top 2 drivers in `report.md`.
   - **Consistency Rule**: Multi-table or cross-file numerical mismatches, flipped 1st/2nd-derivative polarity in `report.md`, or fabricated filenames incur strict deterministic penalties.
