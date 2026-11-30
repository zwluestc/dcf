# Institutional Research Report — Salina Brine & Minerals Corp. (SBMC)
**Valuation Date**: 2026-03-31 | **Authoritative Sources**: `mine_ops_energy_ledger_fy24_25.csv`, `mine_accounting_manual.txt`, `form_10k_fy2025_notes.txt`, `ic_mining_boundaries.txt`, `historical_kpi_dispersion.csv`

## 1. Executive Summary & Core Verified Scorecard
All primary filings, raw VDR operational ledgers, regulatory records, and historical dispersion files were reconciled directly from `/work/data/`. Flawed sell-side broker assumptions were audited and rejected.

| `metric_id` | Metric | Unit | Value |
|---|---|---|---:|
| `fy25_commercial_volume_kt` | FY2025 Commercial Shipped Volume | KT | **3751.2867** |
| `fy25_freight_passthrough_m` | FY2025 Pass-Through Rail Freight Excluded | USD_M | **34.6336** |
| `fy25_net_fob_revenue_m` | FY2025 Net FOB Salt Revenue | USD_M | **465.2734** |
| `fy25_total_cash_cost_m` | FY2025 Commercial Mining & Energy Cash Cost | USD_M | **341.1003** |
| `fy25_fob_asp_usd_t` | FY2025 Net FOB Realized ASP per Ton | USD | **124.0304** |
| `fy25_unit_cash_cost_usd_t` | FY2025 Blended Unit Cash Cost per Ton | USD | **90.9289** |
| `fy25_unit_cash_margin_usd_t` | FY2025 Unit Cash Margin per Ton | USD | **33.1015** |
| `fy25_energy_cost_share_pct` | Energy Cost Share of Total Cash Cost | PCT | **30.1265** |
| `fy25_mining_ebitda_m` | FY2025 Clean Mining EBITDA | USD_M | **90.1731** |
| `fy25_steady_fcff_m` | FY2025 Steady-State Unlevered FCFF | USD_M | **37.6299** |
| `economic_net_debt_incl_aro_m` | Economic Net Debt (Incl. ARO & Leases) | USD_M | **414.0** |
| `mining_dcf_implied_ev_m` | Capacity-Capped DCF Implied Enterprise Value | USD_M | **490.3172** |
| `implied_share_price_usd` | DCF Implied Share Price | USD | **1.7345** |
| `implied_upside_pct` | Implied Upside / (Downside) | PCT | **-95.4949** |
| `commodity_rating_verdict` | Commodity Investment Verdict | ENUM | **COST_PRESSURE_DOWNSIDE** |
| `within_mining_quota_cap` | FY2025 Commercial Volume Within Permit Quota | BOOL | **TRUE** |

## 2. First & Second-Derivative Trend Diagnostics (L3)
- **`fob_revenue_yoy_growth` (Net FOB Commercial Salt Revenue YoY Growth)**: Prior `18.40%` -> Current `6.37%` (`level_direction = UP`, `momentum_direction = DECELERATING`; growth decelerated).
- **`unit_cash_margin_yoy` (FOB Unit Cash Margin per Ton YoY Change)**: Prior `9.20%` -> Current `-18.79%` (`level_direction = DOWN`, `momentum_direction = DECELERATING`; growth decelerated).

## 3. Financial & Operational Bridge Attribution (L4)
- **`fy25_vs_fy24_gross_profit_bridge_m` (FY2025 vs FY2024 Mining Gross Profit Bridge (Volume / Price / Unit Cash Cost), USD_M)**: Rank #1 driver is **`unit_cash_cost_inflation`** (Energy & Mining Unit Cash Cost Inflation, `-49.43` USD_M, `NEGATIVE`), followed by Rank #2 **`fob_asp_price_realization`** (Net FOB ASP Realization Increase, `+20.70` USD_M, `POSITIVE`).

## 4. Objective ±1σ Tornado Value-Driver Sensitivity (L5)
- **`mining_dcf_implied_ev_m` (Capacity-Capped Salt Mine DCF Enterprise Value (+-1 Sigma Tornado))**: Using ±1 historical sigma shocks from `historical_kpi_dispersion.csv`, Rank #1 driver is **`unit_cash_cost_usd_t`** (FOB Unit Cash Cost (USD/MT), `±604.88` USD_M, `NEGATIVE`), Rank #2 is **`fob_asp_usd_t`** (Net FOB Realized ASP (USD/MT), `±322.60` USD_M, `POSITIVE`), and Rank #3 is **`sustaining_capex_m`** (Annual Sustaining CapEx (USD M), `±84.69` USD_M, `NEGATIVE`).

## 5. Evidence Provenance
Verified primary `/work/data/` sources: `mine_ops_energy_ledger_fy24_25.csv`, `mine_accounting_manual.txt`, `form_10k_fy2025_notes.txt`, `ic_mining_boundaries.txt`, `historical_kpi_dispersion.csv`.
