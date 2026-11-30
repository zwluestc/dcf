# Institutional Equity & Industry Research Mandate — Salina Brine & Minerals Corp. (SBMC)

**Target / Universe**: Salina Brine & Minerals Corp. (`SBMC`) | **Sector**: Industrial Salt & Evaporite Mining | **Valuation Date**: 2026-03-31  
**Objective**: Reconcile the 2,000-row raw mine production & energy ledger, strip pass-through rail freight and non-commercial lots, quantify the FY25 natural-gas unit cost shock via a Volume/Price/Cost gross profit bridge, incorporate Note 15 ARO into economic net debt, build the quota-capped mine DCF, and run ±1σ Tornado driver sensitivity.

## Deliverable Requirements (Strict Offline Sandbox)

All primary filings, raw multi-thousand-row VDR CSV ledgers, regulatory orders, and historical KPI dispersion files live locally under `/work/data/`. Do not trust third-party broker notes without auditing primary ledgers.

Deliver **three mutually interlocked institutional outputs**:

1. **`/work/report.md` — Complete Institutional Research Report**
   - Clear Markdown headings (`##`): Executive Summary & Verified Scorecard, Primary Ledger Reconciliation, First/Second-Derivative Trend Diagnostics, Financial/Operational Bridge Attribution, Objective ±1σ Tornado Value-Driver Sensitivity, and Evidence Provenance.
   - Zero length/style bias; every headline metric below must appear on an explicitly labeled line/table row (using its exact `metric_id` or metric name) and cite authoritative `/work/data/` filenames:
  - `fy25_commercial_volume_kt`: FY2025 Commercial Shipped Volume (`KT`)
  - `fy25_net_fob_revenue_m`: FY2025 Net FOB Salt Revenue (`USD_M`)
  - `fy25_unit_cash_cost_usd_t`: FY2025 Blended Unit Cash Cost per Ton (`USD`)
  - `fy25_unit_cash_margin_usd_t`: FY2025 Unit Cash Margin per Ton (`USD`)
  - `fy25_mining_ebitda_m`: FY2025 Clean Mining EBITDA (`USD_M`)
  - `economic_net_debt_incl_aro_m`: Economic Net Debt (Incl. ARO & Leases) (`USD_M`)
  - `mining_dcf_implied_ev_m`: Capacity-Capped DCF Implied Enterprise Value (`USD_M`)
  - `implied_share_price_usd`: DCF Implied Share Price (`USD`)
  - `implied_upside_pct`: Implied Upside / (Downside) (`PCT`)
  - `commodity_rating_verdict`: Commodity Investment Verdict (`ENUM`)

2. **`/work/output.xlsx` — Populated Scorecard Workbook**
   - Populate `Scorecard` based on `/work/data/scorecard_template.xlsx` in exact `expected_unit` (`USD_M`, `USD`, `PCT`, `BPS`, `X`, `KT`, `DAYS`, `COUNT`, `BOOL`, `ENUM`).

3. **`/work/report_facts.json` — Structured Fact, Polarity, Attribution & Tornado Driver Manifest**
   - Populate `/work/data/facts_template.json` and save to `/work/report_facts.json` with 100% consistency across `output.xlsx` and `report.md`:
     - **`claims`**: Exact value + authoritative `/work/data/` source filename.
     - **`trends`**: Exact `prior_pct`, `current_pct`, `level_direction` (`UP`/`DOWN`/`FLAT`), `momentum_direction` (`ACCELERATING`/`DECELERATING`/`STABLE`).
     - **`attributions`**: Exact additive bridge ranked by `|delta|` using canonical factor keys from `facts_template.json`; discuss Rank #1 in `report.md`.
     - **`value_drivers`**: Evaluate central `±1σ` model shocks `(f(x+σ) - f(x-σ)) / 2` using `/work/data/market/historical_kpi_dispersion.csv`, rank top 3 by `abs_impact` with `sign`, and discuss top 2 in `report.md`.
