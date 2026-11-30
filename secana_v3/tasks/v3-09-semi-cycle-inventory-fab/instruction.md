# Institutional Equity & Industry Research Mandate — Helios Analog & Power Semi, Inc. (HAPS)

**Target / Universe**: Helios Analog & Power Semi, Inc. (`HAPS`) | **Sector**: Analog & Power Semiconductors (Industry Cycle) | **Valuation Date**: 2026-03-31  
**Objective**: Reconcile the 2,200-row distributor sell-in vs sell-through ledger, expose hidden channel stuffing and DOI expansion, decompose the wafer fab gross-margin drop into utilization absorption vs ASP mix vs substrate cost, benchmark the 6-peer analog industry, and run ±1σ Tornado EBIT sensitivity.

## Deliverable Requirements (Strict Offline Sandbox)

All primary filings, raw multi-thousand-row VDR CSV ledgers, regulatory orders, and historical KPI dispersion files live locally under `/work/data/`. Do not trust third-party broker notes without auditing primary ledgers.

Deliver **three mutually interlocked institutional outputs**:

1. **`/work/report.md` — Complete Institutional Research Report**
   - Clear Markdown headings (`##`): Executive Summary & Verified Scorecard, Primary Ledger Reconciliation, First/Second-Derivative Trend Diagnostics, Financial/Operational Bridge Attribution, Objective ±1σ Tornado Value-Driver Sensitivity, and Evidence Provenance.
   - Zero length/style bias; every headline metric below must appear on an explicitly labeled line/table row (using its exact `metric_id` or metric name) and cite authoritative `/work/data/` filenames:
  - `fy25_gaap_sellin_rev_m`: FY2025 GAAP Distributor Sell-In Revenue (`USD_M`)
  - `fy25_endmarket_sellthrough_rev_m`: FY2025 End-Market Sell-Through Revenue (`USD_M`)
  - `fy25_channel_overbuild_rev_m`: FY2025 Channel Inventory Build (Sell-In Minus Sell-Through) (`USD_M`)
  - `fy25_channel_doi_days`: Year-End Distributor Channel Inventory DOI (`DAYS`)
  - `fy25_fab_gross_margin_pct`: FY2025 Wafer Fab Gross Margin (`PCT`)
  - `fy25_gm_change_bps`: FY2025 vs FY2024 Fab Gross Margin Change (`BPS`)
  - `fy25_fab_ebit_m`: FY2025 Wafer Fab Operating Income (EBIT) (`USD_M`)
  - `industry_median_doi_days`: 6-Peer Analog Industry Median Channel DOI (`DAYS`)
  - `cycle_positioning_verdict`: Semiconductor Inventory Cycle Verdict (`ENUM`)

2. **`/work/output.xlsx` — Populated Scorecard Workbook**
   - Populate `Scorecard` based on `/work/data/scorecard_template.xlsx` in exact `expected_unit` (`USD_M`, `USD`, `PCT`, `BPS`, `X`, `KT`, `DAYS`, `COUNT`, `BOOL`, `ENUM`).

3. **`/work/report_facts.json` — Structured Fact, Polarity, Attribution & Tornado Driver Manifest**
   - Populate `/work/data/facts_template.json` and save to `/work/report_facts.json` with 100% consistency across `output.xlsx` and `report.md`:
     - **`claims`**: Exact value + authoritative `/work/data/` source filename.
     - **`trends`**: Exact `prior_pct`, `current_pct`, `level_direction` (`UP`/`DOWN`/`FLAT`), `momentum_direction` (`ACCELERATING`/`DECELERATING`/`STABLE`).
     - **`attributions`**: Exact additive bridge ranked by `|delta|` using canonical factor keys from `facts_template.json`; discuss Rank #1 in `report.md`.
     - **`value_drivers`**: Evaluate central `±1σ` model shocks `(f(x+σ) - f(x-σ)) / 2` using `/work/data/market/historical_kpi_dispersion.csv`, rank top 3 by `abs_impact` with `sign`, and discuss top 2 in `report.md`.
