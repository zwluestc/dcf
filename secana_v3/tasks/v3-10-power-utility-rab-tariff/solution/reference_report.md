# Institutional Research Report — Cascadia Grid & Hydro Holdings (CGHH)
**Valuation Date**: 2026-04-30 | **Authoritative Sources**: `grid_capex_hydro_ledger_fy25.csv`, `regulatory_order_2026_04.txt`, `form_10k_fy2025_utility.txt`, `historical_kpi_dispersion.csv`

## 1. Executive Summary & Core Verified Scorecard
All primary filings, raw VDR operational ledgers, regulatory records, and historical dispersion files were reconciled directly from `/work/data/`. Flawed sell-side broker assumptions were audited and rejected.

| `metric_id` | Metric | Unit | Value |
|---|---|---|---:|
| `fy25_allowed_grid_capex_m` | FY2025 Prudence-Approved Grid RAB CapEx | USD_M | **429.3298** |
| `fy25_disallowed_grid_capex_m` | FY2025 Disallowed Cost-Overrun CapEx (Order #2026-04) | USD_M | **70.3634** |
| `fy25_ending_allowed_rab_m` | FY2025 Ending Allowed Regulated Asset Base (RAB) | USD_M | **4384.3298** |
| `fy25_merchant_hydro_gwh` | FY2025 Actual Merchant Hydro Generation | GWH | **3091.194** |
| `fy25_regulated_ebitda_m` | FY2025 Regulated Transmission EBITDA | USD_M | **432.1066** |
| `fy25_actual_hydro_ebitda_m` | FY2025 Actual Merchant Hydro EBITDA | USD_M | **150.0704** |
| `fy25_consolidated_ebitda_m` | FY2025 Consolidated Actual EBITDA | USD_M | **582.177** |
| `fy25_weather_norm_ebitda_m` | FY2025 Weather-Normalized Consolidated EBITDA | USD_M | **587.3066** |
| `consolidated_net_debt_m` | Consolidated Net Debt (Holdco + Project Debt) | USD_M | **2725.0** |
| `ffo_to_net_debt_pct` | Funds From Operations (FFO) / Consolidated Net Debt | PCT | **14.612** |
| `utility_sotp_ev_m` | Regulated Grid + Normalized Hydro Implied EV | USD_M | **5934.2029** |
| `implied_share_price_usd` | Implied Equity Value per Share | USD | **36.4682** |
| `implied_upside_pct` | Implied Upside / (Downside) | PCT | **0.7409** |
| `utility_rating_verdict` | Utility Regulatory Valuation Verdict | ENUM | **NEUTRAL_UTILITY** |
| `prudence_disallowance_material` | Regulatory Order Disallowed > USD 50M CapEx | BOOL | **TRUE** |

## 2. First & Second-Derivative Trend Diagnostics (L3)
- **`regulated_rab_yoy_growth` (Allowed Regulated Asset Base (RAB) YoY Growth)**: Prior `5.40%` -> Current `6.42%` (`level_direction = UP`, `momentum_direction = ACCELERATING`; growth accelerated).
- **`consolidated_ebitda_yoy` (Consolidated GAAP EBITDA YoY Change)**: Prior `14.50%` -> Current `-11.20%` (`level_direction = DOWN`, `momentum_direction = DECELERATING`; growth decelerated).

## 3. Financial & Operational Bridge Attribution (L4)
- **`fy25_vs_fy24_consolidated_ebitda_bridge_m` (FY2025 vs FY2024 Consolidated Utility EBITDA Bridge, USD_M)**: Rank #1 driver is **`merchant_hydro_normalization`** (Merchant Hydro Wet-to-Normal Hydrology Drop, `-77.53` USD_M, `NEGATIVE`), followed by Rank #2 **`regulated_rab_tariff_stepup`** (Allowed Regulated RAB Tariff Return Step-Up, `+18.11` USD_M, `POSITIVE`).

## 4. Objective ±1σ Tornado Value-Driver Sensitivity (L5)
- **`utility_sotp_ev_m` (Regulated Grid + Weather-Normalized Hydro Enterprise Value (+-1 Sigma Tornado))**: Using ±1 historical sigma shocks from `historical_kpi_dispersion.csv`, Rank #1 driver is **`allowed_real_wacc_pct`** (Regulatory Allowed Real WACC (%), `±445.28` USD_M, `POSITIVE`), Rank #2 is **`regulated_rab_capex_m`** (Approved Annual Grid RAB CapEx (USD M), `±208.71` USD_M, `POSITIVE`), and Rank #3 is **`merchant_hydro_price_usd_mwh`** (Normalized Merchant Hydro Power Price (USD/MWh), `±133.12` USD_M, `POSITIVE`).

## 5. Evidence Provenance
Verified primary `/work/data/` sources: `grid_capex_hydro_ledger_fy25.csv`, `regulatory_order_2026_04.txt`, `form_10k_fy2025_utility.txt`, `historical_kpi_dispersion.csv`.
