# Forensic Quality-of-Earnings & Credit Covenant Audit — Vanguard Industrial Components Corp. (VICC)

**Target**: Vanguard Industrial Components Corp. (`VICC`) | **Sector**: Precision Industrial Distribution | **Report Date**: 2026-03-25  
**Objective**: Audit Vanguard Industrial Components Corp.'s FY2025 earnings quality and true bank covenant compliance directly from the 2,400-row AR aging ledger, audited footnotes, audit committee review, and governing credit documentation. Reconstruct normalized earned revenue, normalized bad-debt allowance (at historical audited bucket loss rates), Core EBIT/EBITDA, Sloan accruals, SBC-adjusted FCF, working capital cycle (365-day ending balance basis), and test governing bank covenants (`COVENANT_BREACH` vs `COVENANT_COMPLIANT`).

## Deliverable Requirements (Strict Offline Sandbox)

All primary materials, raw VDR CSV ledgers, filings, 8-K archives, transcripts, and credit/governance records are stored locally under `/work/data/`. Do not assume any third-party sell-side note is error-free—verify every figure directly from primary authoritative filings and underlying VDR ledgers.

Deliver **three mutually interlocked institutional outputs**:

1. **`/work/report.md` — Complete Institutional Research Report**
   - Organize into clear analytical Markdown sections (`##` headings): Executive Summary & Core Verdict, Primary Data & Ledger Reconciliation, Industry/Operational/Quality-of-Earnings Analysis, Valuation / Credit / Scenario Assessment, and Key Risks & Evidence Provenance.
   - **Zero Length/Style Bias**: Concise institutional prose is scored identically to longer prose. However, **unlabeled bare-number dumps fail completely**: every headline metric below must appear on a clearly labeled line/table row (using its `metric_id` or explicit metric name) with its exact value and unit, and the report must cite the actual `/work/data/` primary filenames supporting your findings (never fabricate filenames):
  - `fy25_normalized_revenue_m`: FY2025 Normalized Earned Revenue (`USD_M`)
  - `bill_and_hold_reversal_m`: Q4 Bill-and-Hold Revenue Reversal (`USD_M`)
  - `bad_debt_allowance_delta_m`: Incremental Bad-Debt Provision Adjustment (`USD_M`)
  - `fy25_normalized_ebit_m`: FY2025 Normalized Core EBIT (`USD_M`)
  - `fy25_normalized_ebitda_m`: FY2025 Normalized Core EBITDA (`USD_M`)
  - `sbc_adjusted_fcf_m`: FY2025 SBC-Adjusted Free Cash Flow (`USD_M`)
  - `bank_covenant_ebitda_m`: Governing Credit-Agreement EBITDA (`USD_M`)
  - `bank_covenant_net_debt_m`: Governing Credit-Agreement Net Debt (`USD_M`)
  - `bank_net_leverage_x`: Governing Credit-Agreement Net Leverage (`X`)
  - `covenant_verdict`: Governing Covenant Compliance Verdict (`ENUM`)

2. **`/work/output.xlsx` — Populated Scorecard Workbook**
   - Populate `Scorecard` based on `/work/data/scorecard_template.xlsx` (filling the `value` column in the exact `expected_unit`: `USD_M` = millions plain number; `USD_K` = thousands; `USD` = per-share/per-unit dollars; `MSQM` = million sqm; `SHARES_M` = millions; `PCT` = percentage points without `%`, e.g. `14.25`; `X`/`RATIO`/`DAYS`/`MONTHS`/`COUNT` = plain numeric; `BOOL` = `TRUE`/`FALSE`; `ENUM` = canonical uppercase/company string).


3. **`/work/report_facts.json` — Structured Fact, Polarity, Attribution & Tornado Driver Manifest**
   - Populate `/work/data/facts_template.json` and save to `/work/report_facts.json` with 100% strict numerical and directional consistency across `/work/output.xlsx` and `/work/report.md`:
     - **`claims`**: Exact value and authoritative `/work/data/` source filename for every listed reconciliation & headline metric.
     - **`trends` (1st & 2nd Derivative Polarity)**: For each listed trend, report `prior_pct`, `current_pct`, `level_direction` (`UP` / `DOWN` / `FLAT`), and `momentum_direction` (`ACCELERATING` / `DECELERATING` / `STABLE` — explicitly distinguishing positive growth that is decelerating from accelerating growth!).
     - **`attributions` (Accounting / Operational Bridge)**: Compute the exact additive bridge using the canonical factor names in `facts_template.json`, ranking the top drivers by `|delta|` (include signed `delta` and `POSITIVE`/`NEGATIVE` direction) and discuss the #1 driver in `report.md`.
     - **`value_drivers` (Objective `±1σ` Tornado Sensitivity)**: Using the historical 1-sigma variable dispersions in `/work/data/market/historical_kpi_dispersion.csv`, evaluate central `±1σ` model shocks `(f(x+σ) - f(x-σ)) / 2` across all candidate variables, rank the top 3 drivers by `abs_impact` with exact `sign` (`POSITIVE`/`NEGATIVE`), and cover the top 2 drivers in `report.md`.
   - **Consistency Rule**: Multi-table or cross-file numerical mismatches, flipped 1st/2nd-derivative polarity in `report.md`, or fabricated filenames incur strict deterministic penalties.
