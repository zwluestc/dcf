# Unit Economics, Operating Leverage & Scenario Valuation Mandate — Ironbark Connected Fleet Systems (IBCF)

**Role**: Senior Equity Research Analyst  
**Target Company**: Ironbark Connected Fleet Systems (`IBCF`) — Industrial IoT Fleet Subscriptions  
**Valuation Date**: 2026-03-28  
**Mandate**: Produce a deep-dive Company Research Report on Ironbark Connected Fleet Systems bridging GAAP consolidated financials to SaaS/recurring unit economics. Separate recurring subscription economics from low-margin professional services, isolate New-Logo S&M for CAC/LTV/Payback per Note 6 and `/work/data/market/unit_econ_and_scenario_policy.txt`, calculate Rule of 40 and EBIT break-even revenue, and build the 3-scenario risk/reward valuation framework.

## Deliverable Requirements (Offline — No Internet Access)

All primary disclosures, historical filings, footnote schedules, transcripts, peer materials, and market data are pre-packaged offline under `/work/data/`. Do not attempt network calls.

You must deliver **two mutually consistent institutional research artifacts**:

1. **`/work/report.md` — Institutional Equity Research Report**
   - Write a rigorous, practitioner-grade Company Research Report for **Ironbark Connected Fleet Systems (IBCF)** as of **2026-03-28**.
   - Structure your report with clear analytical sections: Executive Summary & Rating/Verdict, Financial Reconciliation & Accounting Quality, Business/Operational/Peer Analysis, Valuation & Sensitivity/Credit Assessment, and Key Risks & Catalysts.
   - **Zero Length/Style Bias Notice**: Concise, sharp institutional analysis is graded identically to longer prose. The evaluator grades **factual & analytical Ground Truth accuracy and cross-artifact consistency ONLY**—padding or verbose boilerplate adds zero score and increases contradiction risk.
   - Your report **must explicitly and accurately present** the core headline conclusions (matching `/work/output.xlsx`):
  - `fy25_ending_arr_m`: FY2025 Ending Annual Recurring Revenue (ARR) (`USD_M`)
  - `nrr_pct`: FY2025 Net Dollar Retention (NRR) (`PCT`)
  - `sub_gross_margin_pct`: FY2025 Pure Subscription Gross Margin (%) (`PCT`)
  - `new_logo_cac_k`: New-Logo CAC (New-Logo S&M / New Customers) (`USD_K`)
  - `cac_payback_months`: CAC Payback Period (Months, Subscription GM Basis) (`MONTHS`)
  - `rule_of_40_score`: FY2025 Rule of 40 Score (Rev Growth % + FCF Margin %) (`PCT`)
  - `prob_weighted_price_usd`: Probability-Weighted Expected Target Share Price (`USD`)
  - `risk_reward_ratio_x`: Risk/Reward Asymmetry Ratio (Bull Upside % / Bear Downside %) (`X`)
  - `risk_reward_verdict`: Risk/Reward Verdict (ASYMMETRIC_LONG/BALANCED/ASYMMETRIC_SHORT) (`ENUM`)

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
