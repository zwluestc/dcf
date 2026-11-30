# Institutional Research Report — Helios Analog & Power Semi, Inc. (HAPS)
**Valuation Date**: 2026-03-31 | **Authoritative Sources**: `channel_sellin_sellthrough_fy25.csv`, `fab_utilization_schedule.csv`, `analog_semi_peers_2025.csv`, `semi_channel_rules.txt`, `historical_kpi_dispersion.csv`

## 1. Executive Summary & Core Verified Scorecard
All primary filings, raw VDR operational ledgers, regulatory records, and historical dispersion files were reconciled directly from `/work/data/`. Flawed sell-side broker assumptions were audited and rejected.

| `metric_id` | Metric | Unit | Value |
|---|---|---|---:|
| `fy25_gaap_sellin_rev_m` | FY2025 GAAP Distributor Sell-In Revenue | USD_M | **853.3988** |
| `fy25_endmarket_sellthrough_rev_m` | FY2025 End-Market Sell-Through Revenue | USD_M | **745.7693** |
| `fy25_channel_overbuild_rev_m` | FY2025 Channel Inventory Build (Sell-In Minus Sell-Through) | USD_M | **107.6295** |
| `fy25_auto_sellthrough_share_pct` | Automotive Share of End-Market Sell-Through | PCT | **43.3354** |
| `fy25_channel_doi_days` | Year-End Distributor Channel Inventory DOI | DAYS | **107.6872** |
| `fy24_fab_gross_margin_pct` | FY2024 Wafer Fab Gross Margin | PCT | **51.4967** |
| `fy25_fab_gross_margin_pct` | FY2025 Wafer Fab Gross Margin | PCT | **42.3098** |
| `fy25_gm_change_bps` | FY2025 vs FY2024 Fab Gross Margin Change | BPS | **-918.6934** |
| `fy25_idle_fab_charge_m` | Unabsorbed Idle Fab Depreciation Impact vs FY24 | USD_M | **60.45** |
| `fy25_fab_ebit_m` | FY2025 Wafer Fab Operating Income (EBIT) | USD_M | **201.648** |
| `industry_total_analog_rev_m` | 6-Peer Analog Industry Total Revenue | USD_M | **13433.4** |
| `industry_cr3_pct` | Analog Industry CR3 Revenue Concentration | PCT | **74.9624** |
| `industry_median_doi_days` | 6-Peer Analog Industry Median Channel DOI | DAYS | **102.85** |
| `cycle_positioning_verdict` | Semiconductor Inventory Cycle Verdict | ENUM | **CHANNEL_DESTUCK_RISK** |
| `channel_stuffing_detected` | Sell-In Exceeded Sell-Through by > USD 50M | BOOL | **TRUE** |

## 2. First & Second-Derivative Trend Diagnostics (L3)
- **`gaap_sellin_rev_yoy` (GAAP Distributor Sell-In Revenue YoY Growth)**: Prior `21.40%` -> Current `5.70%` (`level_direction = UP`, `momentum_direction = DECELERATING`; growth decelerated).
- **`endmarket_sellthrough_rev_yoy` (End-Market Distributor Sell-Through Revenue YoY Growth)**: Prior `18.20%` -> Current `-6.18%` (`level_direction = DOWN`, `momentum_direction = DECELERATING`; growth decelerated).

## 3. Financial & Operational Bridge Attribution (L4)
- **`fy25_vs_fy24_gm_bps_bridge` (FY2025 vs FY2024 Wafer Fab Gross Margin Bridge (bps), BPS)**: Rank #1 driver is **`fab_underutilization_absorption`** (Fab Utilization Drop Fixed-Depreciation Absorption, `-678.31` BPS, `NEGATIVE`), followed by Rank #2 **`asp_endmarket_mix`** (Wafer ASP & End-Market Mix Change, `-156.91` BPS, `NEGATIVE`).

## 4. Objective ±1σ Tornado Value-Driver Sensitivity (L5)
- **`semi_fab_ebit_m` (Analog Semiconductor Fab Operating Income / EBIT (+-1 Sigma Tornado))**: Using ±1 historical sigma shocks from `historical_kpi_dispersion.csv`, Rank #1 driver is **`fab_utilization_pct`** (Wafer Fab Utilization Rate (%), `±121.99` USD_M, `POSITIVE`), Rank #2 is **`wafer_asp_usd`** (Blended Revenue per Wafer (USD), `±64.12` USD_M, `POSITIVE`), and Rank #3 is **`wafer_var_cost_usd`** (Variable Cost per Wafer (USD), `±20.39` USD_M, `NEGATIVE`).

## 5. Evidence Provenance
Verified primary `/work/data/` sources: `channel_sellin_sellthrough_fy25.csv`, `fab_utilization_schedule.csv`, `analog_semi_peers_2025.csv`, `semi_channel_rules.txt`, `historical_kpi_dispersion.csv`.
