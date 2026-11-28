# Multi-Segment Disaggregation & Sum-of-the-Parts (SOTP) Valuation Mandate — Solstice Diversified Technologies (SDTC)

**Role**: Senior Equity Research Analyst  
**Target Company**: Solstice Diversified Technologies (`SDTC`) — Multi-Segment Industrial Tech  
**Valuation Date**: 2026-04-15  
**Mandate**: Deliver a Sum-of-the-Parts Company Research Report for Solstice Diversified Technologies. Reconcile the FY2025 segment realignment against prior disclosures, evaluate segment growth/margin leadership, value each division using screened pure-play peer multiples, properly capitalize unallocated corporate overhead per `/work/data/market/sotp_policy.txt`, and quantify the conglomerate discount or premium.

## Deliverable Requirements (Offline — No Internet Access)

All primary disclosures, historical filings, footnote schedules, transcripts, peer materials, and market data are pre-packaged offline under `/work/data/`. Do not attempt network calls.

You must deliver **two mutually consistent institutional research artifacts**:

1. **`/work/report.md` — Institutional Equity Research Report**
   - Write a rigorous, practitioner-grade Company Research Report for **Solstice Diversified Technologies (SDTC)** as of **2026-04-15**.
   - Structure your report with clear analytical sections: Executive Summary & Rating/Verdict, Financial Reconciliation & Accounting Quality, Business/Operational/Peer Analysis, Valuation & Sensitivity/Credit Assessment, and Key Risks & Catalysts.
   - **Zero Length/Style Bias Notice**: Concise, sharp institutional analysis is graded identically to longer prose. The evaluator grades **factual & analytical Ground Truth accuracy and cross-artifact consistency ONLY**—padding or verbose boilerplate adds zero score and increases contradiction risk.
   - Your report **must explicitly and accurately present** the core headline conclusions (matching `/work/output.xlsx`):
  - `fy24_recast_cloud_rev_m`: FY2024 Recast Cloud Platform Segment Revenue (`USD_M`)
  - `cloud_2y_cagr_pct`: Cloud Platform 2-Year Revenue CAGR (FY23-FY25) (`PCT`)
  - `top_margin_expansion_segment`: Segment with Highest YoY Operating Margin Expansion (`ENUM`)
  - `gross_segments_ev_m`: Gross Sum-of-Segments Enterprise Value (pre-Corporate) (`USD_M`)
  - `capitalized_corp_overhead_m`: Capitalized Unallocated Corporate Overhead EV (negative) (`USD_M`)
  - `sotp_value_per_share_usd`: Implied SOTP Equity Value per Share (`USD`)
  - `conglomerate_discount_pct`: Current Trading Premium/(Discount) vs SOTP (%) (`PCT`)
  - `sotp_verdict`: SOTP Valuation Verdict (DISCOUNT_OVER_15PCT/FAIRLY_VALUED/PREMIUM_OVER_15PCT) (`ENUM`)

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
