# Cross-Company Calendarized Comps & Peer Benchmarking Mandate — Cobalt Precision Instruments Inc. (CBPI)

**Role**: Senior Equity Research Analyst  
**Target Company**: Cobalt Precision Instruments Inc. (`CBPI`) — Test & Measurement Instrumentation  
**Valuation Date**: 2026-07-31  
**Mandate**: Produce an institutional Trading Comparables & Competitive Positioning Report for Cobalt Precision Instruments Inc. against the 5 industry peers in `/work/data/peers/`. Handle fiscal-year mismatches via quarterly/interim calendarization, apply proper Average-vs-Spot FX translation for European peers, screen out distorted M&A/buyout outliers per `/work/data/market/comps_policy.txt`, and derive implied valuation ranges for CBPI.

## Deliverable Requirements (Offline — No Internet Access)

All primary disclosures, historical filings, footnote schedules, transcripts, peer materials, and market data are pre-packaged offline under `/work/data/`. Do not attempt network calls.

You must deliver **two mutually consistent institutional research artifacts**:

1. **`/work/report.md` — Institutional Equity Research Report**
   - Write a rigorous, practitioner-grade Company Research Report for **Cobalt Precision Instruments Inc. (CBPI)** as of **2026-07-31**.
   - Structure your report with clear analytical sections: Executive Summary & Rating/Verdict, Financial Reconciliation & Accounting Quality, Business/Operational/Peer Analysis, Valuation & Sensitivity/Credit Assessment, and Key Risks & Catalysts.
   - **Zero Length/Style Bias Notice**: Concise, sharp institutional analysis is graded identically to longer prose. The evaluator grades **factual & analytical Ground Truth accuracy and cross-artifact consistency ONLY**—padding or verbose boilerplate adds zero score and increases contradiction risk.
   - Your report **must explicitly and accurately present** the core headline conclusions (matching `/work/output.xlsx`):
  - `target_ltm_revenue_m`: Target Calendarized LTM Revenue (`USD_M`)
  - `target_ltm_ebitda_m`: Target Calendarized LTM Clean EBITDA (`USD_M`)
  - `peer_median_ev_ebitda_x`: Clean Peer Median EV / LTM EBITDA (`X`)
  - `peer_median_ev_rev_x`: Clean Peer Median EV / LTM Revenue (`X`)
  - `implied_price_ebitda_usd`: Target Implied Share Price (Median EV/EBITDA) (`USD`)
  - `blended_target_price_usd`: Blended 50/50 Comps Implied Target Share Price (`USD`)
  - `blended_upside_pct`: Implied Upside / (Downside) vs Current Share Price (`PCT`)
  - `relative_valuation_verdict`: Relative Valuation Verdict (DISCOUNT_TO_PEERS/PREMIUM_TO_PEERS) (`ENUM`)
  - `excluded_outlier_peer`: Excluded Outlier Peer Exact Company Name (`ENUM`)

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
