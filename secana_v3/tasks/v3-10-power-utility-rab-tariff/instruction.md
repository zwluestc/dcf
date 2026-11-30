# Institutional Equity & Industry Research Mandate — Cascadia Grid & Hydro Holdings (CGHH)

**Target / Universe**: Cascadia Grid & Hydro Holdings (`CGHH`) | **Sector**: Regulated Electric Grid & Hydropower Utility | **Valuation Date**: 2026-04-30  
**Objective**: Reconcile the 1,800-row regulated grid CapEx & merchant hydro generation ledger, enforce Regulatory Order #2026-04 prudence disallowances (`PRJ-138`..`PRJ-145`) and allowed real WACC, weather-normalize merchant hydro vs FY24 wet-year windfall, compute FFO/Net Debt, and run ±1σ Tornado regulated EV sensitivity.

## Deliverable Requirements (Strict Offline Sandbox)

All primary filings, raw multi-thousand-row VDR CSV ledgers, regulatory orders, and historical KPI dispersion files live locally under `/work/data/`. Do not trust third-party broker notes without auditing primary ledgers.

Deliver **three mutually interlocked institutional outputs**:

1. **`/work/report.md` — Complete Institutional Research Report**
   - Clear Markdown headings (`##`): Executive Summary & Verified Scorecard, Primary Ledger Reconciliation, First/Second-Derivative Trend Diagnostics, Financial/Operational Bridge Attribution, Objective ±1σ Tornado Value-Driver Sensitivity, and Evidence Provenance.
   - Zero length/style bias; every headline metric below must appear on an explicitly labeled line/table row (using its exact `metric_id` or metric name) and cite authoritative `/work/data/` filenames:
  - `fy25_allowed_grid_capex_m`: FY2025 Prudence-Approved Grid RAB CapEx (`USD_M`)
  - `fy25_disallowed_grid_capex_m`: FY2025 Disallowed Cost-Overrun CapEx (Order #2026-04) (`USD_M`)
  - `fy25_ending_allowed_rab_m`: FY2025 Ending Allowed Regulated Asset Base (RAB) (`USD_M`)
  - `fy25_consolidated_ebitda_m`: FY2025 Consolidated Actual EBITDA (`USD_M`)
  - `fy25_weather_norm_ebitda_m`: FY2025 Weather-Normalized Consolidated EBITDA (`USD_M`)
  - `ffo_to_net_debt_pct`: Funds From Operations (FFO) / Consolidated Net Debt (`PCT`)
  - `utility_sotp_ev_m`: Regulated Grid + Normalized Hydro Implied EV (`USD_M`)
  - `implied_share_price_usd`: Implied Equity Value per Share (`USD`)
  - `implied_upside_pct`: Implied Upside / (Downside) (`PCT`)
  - `utility_rating_verdict`: Utility Regulatory Valuation Verdict (`ENUM`)

2. **`/work/output.xlsx` — Populated Scorecard Workbook**
   - Populate `Scorecard` based on `/work/data/scorecard_template.xlsx` in exact `expected_unit` (`USD_M`, `USD`, `PCT`, `BPS`, `X`, `KT`, `DAYS`, `COUNT`, `BOOL`, `ENUM`).

3. **`/work/report_facts.json` — Structured Fact, Polarity, Attribution & Tornado Driver Manifest**
   - Populate `/work/data/facts_template.json` and save to `/work/report_facts.json` with 100% consistency across `output.xlsx` and `report.md`:
     - **`claims`**: Exact value + authoritative `/work/data/` source filename.
     - **`trends`**: Exact `prior_pct`, `current_pct`, `level_direction` (`UP`/`DOWN`/`FLAT`), `momentum_direction` (`ACCELERATING`/`DECELERATING`/`STABLE`).
     - **`attributions`**: Exact additive bridge ranked by `|delta|` using canonical factor keys from `facts_template.json`; discuss Rank #1 in `report.md`.
     - **`value_drivers`**: Evaluate central `±1σ` model shocks `(f(x+σ) - f(x-σ)) / 2` using `/work/data/market/historical_kpi_dispersion.csv`, rank top 3 by `abs_impact` with `sign`, and discuss top 2 in `report.md`.
