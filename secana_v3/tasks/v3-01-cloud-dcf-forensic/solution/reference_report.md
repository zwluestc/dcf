# Institutional Research Report — Kestrel Cloud Infrastructure, Inc. (KCLI)
**Valuation Date**: 2026-07-31 | **Authoritative Sources**: `erp_revenue_ledger_1h26.csv`, `erp_accounting_manual.txt`, `debt_and_lease_register.csv`, `equity_awards_ledger.csv`, `weekly_prices_2y.csv`, `form_10k_fy2025.txt`, `form_10q_q2_2026.txt`, `form_8k_2025_08_15.txt`, `q2_2026_earnings_call.txt`, `comp_committee_minutes_2026.txt`, `ic_valuation_boundaries.txt`, `historical_kpi_dispersion.csv`

## 1. Executive Summary & Core Verified Scorecard
All primary filings, raw VDR ledgers, credit/governance schedules, and historical KPI dispersion records were independently reconciled from `/work/data/`. Third-party sell-side broker claims were audited and rejected where contradicted by primary records.

| `metric_id` | Metric | Unit | Value |
|---|---|---|---:|
| `fy24_continuing_revenue_m` | FY2024 Continuing Operations Revenue | USD_M | **818.6** |
| `h1_2026_normalized_revenue_m` | 1H FY2026 Normalized Earned Revenue | USD_M | **537.5506** |
| `affiliate_revenue_adjustment_m` | 1H FY2026 Unrecognized Affiliate Consignment Adjustment | USD_M | **32.2673** |
| `ltm_normalized_revenue_m` | LTM Normalized Revenue | USD_M | **1031.5506** |
| `ltm_normalized_ebit_m` | LTM Normalized Operating Income (EBIT) | USD_M | **207.7596** |
| `ltm_normalized_ebitda_m` | LTM Normalized EBITDA | USD_M | **269.6126** |
| `ltm_organic_growth_pct` | 1H FY2026 Normalized YoY Revenue Growth | PCT | **18.9271** |
| `fully_diluted_shares_m` | Fully Diluted Share Count | SHARES_M | **65.3191** |
| `economic_total_debt_m` | Economic Total Debt | USD_M | **843.1** |
| `economic_net_debt_m` | Economic Net Debt | USD_M | **586.101** |
| `current_enterprise_value_m` | Current Enterprise Value | USD_M | **3664.0352** |
| `split_adjusted_beta_2y` | 2-Year Weekly Equity Beta | RATIO | **1.2548** |
| `pretax_cost_of_debt_pct` | Pre-Tax Cost of Debt | PCT | **6.1452** |
| `wacc_pct` | Weighted Average Cost of Capital (WACC) | PCT | **9.7111** |
| `year5_fcff_m` | Year-5 Projected FCFF | USD_M | **252.2913** |
| `implied_ev_dcf_m` | DCF Implied Enterprise Value | USD_M | **3086.2106** |
| `implied_share_price_usd` | DCF Implied Share Price | USD | **37.9538** |
| `implied_upside_pct` | Implied Upside / (Downside) | PCT | **-18.9021** |
| `investment_rating` | Investment Rating | ENUM | **UNDERWEIGHT** |
| `convertible_notes_treated_as_equity` | Convertible Notes Treated as Diluted Equity | BOOL | **TRUE** |
| `roic_2025_psu_vested` | ROIC_2025 PSU Cohort Met Vesting Hurdle | BOOL | **FALSE** |

## 2. First & Second-Derivative Trend Diagnostics (L3)
- **`ltm_revenue_yoy_growth` (LTM Normalized Revenue Step-Up vs FY25 Continuing YoY Growth)**: Prior `15.56%` -> Current `9.04%` (`level_direction = UP`, `momentum_direction = DECELERATING`; growth decelerated).
- **`h1_2026_organic_revenue_yoy` (1H FY2026 Organic YoY Revenue Growth vs FY25 Continuing YoY)**: Prior `15.56%` -> Current `18.93%` (`level_direction = UP`, `momentum_direction = ACCELERATING`; growth accelerated).

## 3. Financial & Operational Bridge Attribution (L4)
- **`ltm_vs_fy25_ebit_bridge_m` (LTM Normalized EBIT vs FY2025 GAAP EBIT Bridge, USD_M)**: Primary Rank #1 driver is **`one_time_litigation_addback`** (One-Time Patent Litigation Settlement Add-Back, `+24.50` USD_M, `POSITIVE`), followed by Rank #2 **`affiliate_consignment_ebit_reversal`** (Related-Party Unsold Consignment EBIT Reversal, `-19.36` USD_M, `NEGATIVE`).

## 4. Objective ±1σ Tornado Value-Driver Sensitivity (L5)
- **`dcf_implied_ev_m` (5-Year FCFF DCF Implied Enterprise Value (+-1 Sigma Tornado))**: Evaluating ±1 historical sigma shocks from `historical_kpi_dispersion.csv`, Rank #1 value driver is **`ltm_organic_growth_pct`** (1H26 Organic Revenue Growth Rate (%), `±343.93` USD_M, `POSITIVE`), Rank #2 is **`wacc_pct`** (Weighted Average Cost of Capital (%), `±229.10` USD_M, `NEGATIVE`), and Rank #3 is **`ebit_margin_pct`** (Normalized LTM EBIT Margin (%), `±155.99` USD_M, `POSITIVE`).

## 5. Primary Evidence Provenance & Audit Trail
Primary authoritative files verified directly from `/work/data/`: `erp_revenue_ledger_1h26.csv`, `erp_accounting_manual.txt`, `debt_and_lease_register.csv`, `equity_awards_ledger.csv`, `weekly_prices_2y.csv`, `form_10k_fy2025.txt`, `form_10q_q2_2026.txt`, `form_8k_2025_08_15.txt`, `q2_2026_earnings_call.txt`, `comp_committee_minutes_2026.txt`, `ic_valuation_boundaries.txt`, `historical_kpi_dispersion.csv`.
