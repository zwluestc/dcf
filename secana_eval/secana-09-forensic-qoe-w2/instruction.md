# Forensic Quality-of-Earnings & Accounting Diagnostic Mandate — Crestline Medical Devices Inc. (CLMD)

**Role**: Senior Forensic Equity Research Analyst  
**Target Company**: Crestline Medical Devices Inc. (`CLMD`) — Orthopedic Implants & Consumables  
**Report Date**: 2026-04-10  
**Mandate**: Deliver a forensic Company Research Report auditing the earnings quality, working capital dynamics, GAAP-vs-Non-GAAP divergence, and true bank covenant headroom of Crestline Medical Devices Inc.. Strip out one-time gains and credit-allowance reserve releases per `/work/data/market/forensic_qoe_policy.txt`, reconcile FY2024 recasts, quantify cash flow conversion and SBC-adjusted FCF, and evaluate footnote governance/impairment red flags.

## Deliverable Requirements (Offline — No Internet Access)

All primary disclosures, historical filings, footnote schedules, transcripts, peer materials, and market data are pre-packaged offline under `/work/data/`. Do not attempt network calls.

You must deliver **two mutually consistent institutional research artifacts**:

1. **`/work/report.md` — Institutional Equity Research Report**
   - Write a rigorous, practitioner-grade Company Research Report for **Crestline Medical Devices Inc. (CLMD)** as of **2026-04-10**.
   - Structure your report with clear analytical sections: Executive Summary & Rating/Verdict, Financial Reconciliation & Accounting Quality, Business/Operational/Peer Analysis, Valuation & Sensitivity/Credit Assessment, and Key Risks & Catalysts.
   - **Zero Length/Style Bias Notice**: Concise, sharp institutional analysis is graded identically to longer prose. The evaluator grades **factual & analytical Ground Truth accuracy and cross-artifact consistency ONLY**—padding or verbose boilerplate adds zero score and increases contradiction risk.
   - Your report **must explicitly and accurately present** the core headline conclusions (matching `/work/output.xlsx`):
  - `bad_debt_reserve_release_m`: Implied EBIT Boost from Bad-Debt Allowance Rate Cut (`USD_M`)
  - `fy25_clean_ebit_m`: FY2025 Normalized Core EBIT (excl. one-time gain & reserve release) (`USD_M`)
  - `fy25_clean_ebitda_m`: FY2025 Normalized Clean Cash EBITDA (`USD_M`)
  - `nongaap_margin_wedge_bps`: Management Non-GAAP vs Clean EBITDA Margin Spread (`BPS`)
  - `sloan_accrual_ratio_pct`: FY2025 Sloan Accrual Ratio ((NI - CFO) / Avg Assets) (`PCT`)
  - `sbc_adjusted_fcf_m`: FY2025 SBC-Adjusted Free Cash Flow (CFO - CapEx - SBC) (`USD_M`)
  - `dso_expansion_days`: YoY DSO Expansion (FY25 minus FY24) (`DAYS`)
  - `clean_net_leverage_x`: Net Debt (incl. Leases, excl. Restricted Cash) / Clean EBITDA (`X`)
  - `covenant_status`: Bank Covenant Compliance on Clean Basis (COVENANT_BREACH/COVENANT_COMPLIANT) (`ENUM`)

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
