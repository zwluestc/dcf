# M&A Pro-Forma, Capital Allocation & Credit Stress-Test Mandate — Stratos Aerospace Components Inc. (STAC)

**Role**: Senior Equity & Credit Research Analyst  
**Target Company**: Stratos Aerospace Components Inc. (`STAC`) — Precision Avionics & Actuators  
**Announcement / Report Date**: 2026-07-10  
**Mandate**: Deliver an institutional M&A & Capital Allocation Research Report analyzing Stratos Aerospace Components Inc.'s acquisition of Orion Precision Controls Inc.. Perform purchase price allocation, Year-1 adjusted EPS accretion/dilution, pre-deal ROIC (including vs. excluding goodwill/intangibles), buyback-vs-SBC dilution efficiency, and a +250 bps refinancing & floating-rate stress test on the post-deal maturity wall per `/work/data/market/ma_credit_policy.txt`.

## Deliverable Requirements (Offline — No Internet Access)

All primary disclosures, historical filings, footnote schedules, transcripts, peer materials, and market data are pre-packaged offline under `/work/data/`. Do not attempt network calls.

You must deliver **two mutually consistent institutional research artifacts**:

1. **`/work/report.md` — Institutional Equity Research Report**
   - Write a rigorous, practitioner-grade Company Research Report for **Stratos Aerospace Components Inc. (STAC)** as of **2026-07-10**.
   - Structure your report with clear analytical sections: Executive Summary & Rating/Verdict, Financial Reconciliation & Accounting Quality, Business/Operational/Peer Analysis, Valuation & Sensitivity/Credit Assessment, and Key Risks & Catalysts.
   - **Zero Length/Style Bias Notice**: Concise, sharp institutional analysis is graded identically to longer prose. The evaluator grades **factual & analytical Ground Truth accuracy and cross-artifact consistency ONLY**—padding or verbose boilerplate adds zero score and increases contradiction risk.
   - Your report **must explicitly and accurately present** the core headline conclusions (matching `/work/output.xlsx`):
  - `standalone_diluted_eps_usd`: Standalone FY2025 Diluted EPS (`USD`)
  - `goodwill_created_ppa_m`: Goodwill Created in Purchase Price Allocation (`USD_M`)
  - `predeal_roic_incl_gw_pct`: Pre-Deal ROIC Including Goodwill & Intangibles (`PCT`)
  - `sbc_buyback_offset_pct`: Share Repurchases Offset by SBC Issuance (%) (`PCT`)
  - `pf_adj_ebitda_m`: Pro-Forma Year-1 Adjusted EBITDA (incl. Phased Synergies) (`USD_M`)
  - `pf_diluted_eps_usd`: Pro-Forma Year-1 Adjusted Diluted EPS (`USD`)
  - `eps_accretion_dilution_pct`: Year-1 EPS Accretion / (Dilution) (%) (`PCT`)
  - `pf_net_leverage_x`: Pro-Forma Net Debt (Face + Leases - Cash) / PF EBITDA (`X`)
  - `deal_eps_verdict`: Year-1 Deal EPS Verdict (ACCRETIVE/DILUTIVE) (`ENUM`)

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
