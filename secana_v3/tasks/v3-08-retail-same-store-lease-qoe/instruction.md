# Institutional Equity & Industry Research Mandate — Alder & Loom Home Retail, Inc. (ALHR)

**Target / Universe**: Alder & Loom Home Retail, Inc. (`ALHR`) | **Sector**: Omnichannel Specialty Home Retail | **Valuation Date**: 2026-03-31  
**Objective**: Audit the 2,400-row store-level POS & lease ledger, separate company-owned stores from franchise systemwide GMV, adjust for the Q4 e-commerce return-reserve shortfall, isolate true Mature SSSG vs new-store expansion, incorporate ASC 842 lease debt, and run ±1σ Tornado value-driver sensitivity.

## Deliverable Requirements (Strict Offline Sandbox)

All primary filings, raw multi-thousand-row VDR CSV ledgers, regulatory orders, and historical KPI dispersion files live locally under `/work/data/`. Do not trust third-party broker notes without auditing primary ledgers.

Deliver **three mutually interlocked institutional outputs**:

1. **`/work/report.md` — Complete Institutional Research Report**
   - Clear Markdown headings (`##`): Executive Summary & Verified Scorecard, Primary Ledger Reconciliation, First/Second-Derivative Trend Diagnostics, Financial/Operational Bridge Attribution, Objective ±1σ Tornado Value-Driver Sensitivity, and Evidence Provenance.
   - Zero length/style bias; every headline metric below must appear on an explicitly labeled line/table row (using its exact `metric_id` or metric name) and cite authoritative `/work/data/` filenames:
  - `fy25_total_clean_revenue_m`: FY2025 Total Clean Company Revenue (`USD_M`)
  - `fy25_mature_sssg_pct`: FY2025 Mature Same-Store Sales Growth (SSSG) (`PCT`)
  - `fy25_clean_ebitda_m`: FY2025 Clean Adjusted EBITDA (`USD_M`)
  - `economic_net_debt_incl_leases_m`: Economic Net Debt (Incl. ASC 842 Leases) (`USD_M`)
  - `economic_net_leverage_x`: Lease-Adjusted Net Debt / Clean EBITDA (`X`)
  - `implied_share_price_usd`: Implied Equity Value per Share (`USD`)
  - `implied_upside_pct`: Implied Upside / (Downside) (`PCT`)
  - `retail_quality_verdict`: Retail Expansion Quality Verdict (`ENUM`)

2. **`/work/output.xlsx` — Populated Scorecard Workbook**
   - Populate `Scorecard` based on `/work/data/scorecard_template.xlsx` in exact `expected_unit` (`USD_M`, `USD`, `PCT`, `BPS`, `X`, `KT`, `DAYS`, `COUNT`, `BOOL`, `ENUM`).

3. **`/work/report_facts.json` — Structured Fact, Polarity, Attribution & Tornado Driver Manifest**
   - Populate `/work/data/facts_template.json` and save to `/work/report_facts.json` with 100% consistency across `output.xlsx` and `report.md`:
     - **`claims`**: Exact value + authoritative `/work/data/` source filename.
     - **`trends`**: Exact `prior_pct`, `current_pct`, `level_direction` (`UP`/`DOWN`/`FLAT`), `momentum_direction` (`ACCELERATING`/`DECELERATING`/`STABLE`).
     - **`attributions`**: Exact additive bridge ranked by `|delta|` using canonical factor keys from `facts_template.json`; discuss Rank #1 in `report.md`.
     - **`value_drivers`**: Evaluate central `±1σ` model shocks `(f(x+σ) - f(x-σ)) / 2` using `/work/data/market/historical_kpi_dispersion.csv`, rank top 3 by `abs_impact` with `sign`, and discuss top 2 in `report.md`.
