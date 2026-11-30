# Institutional Research Report — Alder & Loom Home Retail, Inc. (ALHR)
**Valuation Date**: 2026-03-31 | **Authoritative Sources**: `store_pos_lease_ledger_fy24_25.csv`, `form_10k_fy2025.txt`, `auditor_memo_returns.txt`, `ic_retail_boundaries.txt`, `historical_kpi_dispersion.csv`

## 1. Executive Summary & Core Verified Scorecard
All primary filings, raw VDR operational ledgers, regulatory records, and historical dispersion files were reconciled directly from `/work/data/`. Flawed sell-side broker assumptions were audited and rejected.

| `metric_id` | Metric | Unit | Value |
|---|---|---|---:|
| `fy25_company_gross_store_sales_m` | FY2025 Company-Owned Gross Store Sales | USD_M | **1057.8789** |
| `fy25_franchise_royalty_rev_m` | FY2025 Franchise Royalty Revenue | USD_M | **16.4273** |
| `fy25_return_reserve_rev_adj_m` | FY2025 E-Commerce Return Reserve Revenue Deduction | USD_M | **13.7524** |
| `fy25_total_clean_revenue_m` | FY2025 Total Clean Company Revenue | USD_M | **1060.5538** |
| `fy25_mature_sssg_pct` | FY2025 Mature Same-Store Sales Growth (SSSG) | PCT | **-3.0505** |
| `fy25_clean_merch_gm_pct` | FY2025 Clean Merchandise Gross Margin | PCT | **50.7832** |
| `fy25_clean_ebitda_m` | FY2025 Clean Adjusted EBITDA | USD_M | **102.4555** |
| `fy25_clean_ebitdar_m` | FY2025 Clean EBITDAR (Pre-Rent) | USD_M | **239.5254** |
| `economic_net_debt_incl_leases_m` | Economic Net Debt (Incl. ASC 842 Leases) | USD_M | **409.0** |
| `economic_net_leverage_x` | Lease-Adjusted Net Debt / Clean EBITDA | X | **3.992** |
| `retail_implied_ev_m` | Peer-Multiple Implied Enterprise Value | USD_M | **870.8719** |
| `implied_share_price_usd` | Implied Equity Value per Share | USD | **8.8822** |
| `implied_upside_pct` | Implied Upside / (Downside) | PCT | **-72.0687** |
| `retail_quality_verdict` | Retail Expansion Quality Verdict | ENUM | **EXPANSION_MASKED_DECLINE** |
| `mature_sssg_negative` | Mature Same-Store Sales Growth Is Negative | BOOL | **TRUE** |

## 2. First & Second-Derivative Trend Diagnostics (L3)
- **`total_company_rev_yoy` (Total Clean Company Revenue YoY Growth)**: Prior `17.60%` -> Current `12.06%` (`level_direction = UP`, `momentum_direction = DECELERATING`; growth decelerated).
- **`mature_sssg_yoy` (Mature Same-Store Sales Growth (SSSG))**: Prior `4.20%` -> Current `-3.05%` (`level_direction = DOWN`, `momentum_direction = DECELERATING`; growth decelerated).

## 3. Financial & Operational Bridge Attribution (L4)
- **`fy25_company_store_rev_bridge_m` (FY2025 vs FY2024 Company-Owned Store Sales Bridge, USD_M)**: Rank #1 driver is **`new_store_opening_revenue`** (FY2025 New Store Cohort Openings, `+208.19` USD_M, `POSITIVE`), followed by Rank #2 **`closed_store_sales_drag`** (Closed Store Cohort Revenue Attrition, `-54.11` USD_M, `NEGATIVE`).

## 4. Objective ±1σ Tornado Value-Driver Sensitivity (L5)
- **`retail_implied_ev_m` (Specialty Retail Peer-Multiple Implied Enterprise Value (+-1 Sigma Tornado))**: Using ±1 historical sigma shocks from `historical_kpi_dispersion.csv`, Rank #1 driver is **`mature_sssg_pct`** (Mature Same-Store Sales Growth (%), `±215.03` USD_M, `POSITIVE`), Rank #2 is **`merchandise_gm_pct`** (Clean Merchandise Gross Margin (%), `±137.56` USD_M, `POSITIVE`), and Rank #3 is **`store_opex_and_rent_m`** (Store Rent & Labor OpEx (USD M), `±97.75` USD_M, `NEGATIVE`).

## 5. Evidence Provenance
Verified primary `/work/data/` sources: `store_pos_lease_ledger_fy24_25.csv`, `form_10k_fy2025.txt`, `auditor_memo_returns.txt`, `ic_retail_boundaries.txt`, `historical_kpi_dispersion.csv`.
