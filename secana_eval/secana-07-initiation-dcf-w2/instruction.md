# Equity Research Initiation Mandate — Helios MedTech Holdings Corp. (HLMT)

**Role**: Senior Buy-Side Equity Research Analyst  
**Target Company**: Helios MedTech Holdings Corp. (`HLMT`) — Surgical Robotics & Diagnostics (Boston, MA)  
**Valuation Date**: 2026-08-14  
**Mandate**: Conduct a full-stack fundamental initiation and intrinsic valuation deep-dive on Helios MedTech Holdings Corp. using only the offline Data Room (`/work/data/`). Reconcile historical discontinued-operations recasts, build the mid-year LTM operating bridge from mixed-unit filings, audit management's Non-GAAP disclosures, compute empirical WACC and a 5-year FCFF DCF valuation per `/work/data/market/treasury_and_valuation_policy.txt`, and verify footnote governance/concentration risks.

## Deliverable Requirements (Offline — No Internet Access)

All primary disclosures, historical filings, footnote schedules, transcripts, peer materials, and market data are pre-packaged offline under `/work/data/`. Do not attempt network calls.

You must deliver **two mutually consistent institutional research artifacts**:

1. **`/work/report.md` — Institutional Equity Research Report**
   - Write a rigorous, practitioner-grade Company Research Report for **Helios MedTech Holdings Corp. (HLMT)** as of **2026-08-14**.
   - Structure your report with clear analytical sections: Executive Summary & Rating/Verdict, Financial Reconciliation & Accounting Quality, Business/Operational/Peer Analysis, Valuation & Sensitivity/Credit Assessment, and Key Risks & Catalysts.
   - **Zero Length/Style Bias Notice**: Concise, sharp institutional analysis is graded identically to longer prose. The evaluator grades **factual & analytical Ground Truth accuracy and cross-artifact consistency ONLY**—padding or verbose boilerplate adds zero score and increases contradiction risk.
   - Your report **must explicitly and accurately present** the core headline conclusions (matching `/work/output.xlsx`):
  - `fy24_recast_revenue_m`: FY2024 Recast Continuing Revenue (`USD_M`)
  - `ltm_revenue_m`: LTM Revenue (ended Q2 FY2026) (`USD_M`)
  - `ltm_clean_ebitda_m`: LTM Clean EBITDA (rejecting recurring Non-GAAP addback) (`USD_M`)
  - `diluted_shares_tsm_m`: Fully Diluted Shares via TSM (excl. OTM options) (`SHARES_M`)
  - `net_debt_incl_leases_m`: Net Debt incl. ASC 842 Leases (excl. Restricted Cash) (`USD_M`)
  - `wacc_pct`: Weighted Average Cost of Capital (WACC) (`PCT`)
  - `implied_share_price_usd`: DCF Implied Intrinsic Value per Share (`USD`)
  - `implied_upside_pct`: Implied Upside / (Downside) vs Valuation Date Price (`PCT`)
  - `investment_rating`: Institutional Rating (OVERWEIGHT/NEUTRAL/UNDERWEIGHT) (`ENUM`)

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
