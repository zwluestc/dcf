# Institutional Research Report — Helios Diversified Systems, Inc. (HDSI) — SOTP & M&A Stress
**Valuation Date**: 2026-06-15 | **Authoritative Sources**: `segment_gl_ledger_fy24_25.csv`, `debt_and_swap_register.csv`, `form_10k_fy2025_notes.txt`, `form_8k_2026_06_12_acquisition.txt`, `ic_sotp_ma_boundaries.txt`, `historical_kpi_dispersion.csv`

## 1. Executive Summary & Core Verified Scorecard
All primary filings, raw VDR ledgers, credit/governance schedules, and historical KPI dispersion records were independently reconciled from `/work/data/`. Third-party sell-side broker claims were audited and rejected where contradicted by primary records.

| `metric_id` | Metric | Unit | Value |
|---|---|---|---:|
| `fy24_recast_cloud_rev_m` | FY2024 Realigned Cloud Platform Revenue | USD_M | **1186.9432** |
| `fy25_consolidated_rev_m` | FY2025 Consolidated External Revenue | USD_M | **3683.7918** |
| `fy25_consolidated_ebit_m` | FY2025 Consolidated GAAP EBIT | USD_M | **675.91** |
| `legacy_drawn_debt_face_m` | Pre-Deal Drawn Debt Principal Face Value | USD_M | **1216.6** |
| `jv_lookthrough_equity_m` | 40% Unconsolidated JV Look-Through Equity Value | USD_M | **597.0** |
| `capitalized_corp_overhead_m` | Capitalized Corporate Overhead EV | USD_M | **-954.5983** |
| `sotp_value_per_share_usd` | Standalone SOTP Intrinsic Value per Share | USD | **171.5351** |
| `conglomerate_discount_pct` | Trading Premium / (Discount) vs SOTP | PCT | **-23.0012** |
| `new_shares_issued_ma_m` | New Acquirer Shares Issued as Stock Consideration | SHARES_M | **1.9685** |
| `goodwill_created_ppa_m` | Goodwill Created in Acquisition PPA | USD_M | **440.0** |
| `standalone_diluted_eps_usd` | Standalone Diluted EPS | USD | **5.8189** |
| `pf_adj_ebitda_m` | Pro-Forma Year-1 Adjusted EBITDA | USD_M | **956.3669** |
| `pf_diluted_eps_usd` | Pro-Forma Year-1 Adjusted Diluted EPS | USD | **5.6822** |
| `eps_accretion_dilution_pct` | Year-1 EPS Accretion / (Dilution) | PCT | **-2.3489** |
| `rate_shock_exposed_debt_m` | Unhedged Floating & 24M Maturing Rate-Exposed Debt | USD_M | **923.5** |
| `stressed_interest_exp_m` | Stressed PF Interest Expense (+250 bps) | USD_M | **156.3701** |
| `stressed_interest_coverage_x` | Stressed PF Interest Coverage Ratio | X | **4.6998** |
| `pf_net_leverage_x` | Pro-Forma Net Leverage Ratio | X | **1.9267** |
| `deal_eps_verdict` | Year-1 M&A EPS Impact Verdict | ENUM | **DILUTIVE** |
| `sotp_verdict` | Standalone SOTP Valuation Verdict | ENUM | **DISCOUNT_OVER_15PCT** |

## 2. First & Second-Derivative Trend Diagnostics (L3)
- **`recast_cloud_revenue_yoy` (Realigned Cloud Platform Segment Revenue YoY Growth)**: Prior `10.50%` -> Current `42.62%` (`level_direction = UP`, `momentum_direction = ACCELERATING`; growth accelerated).
- **`pf_eps_accretion_yoy` (Pro-Forma Year-1 Diluted EPS Impact vs Standalone EPS Trend)**: Prior `9.80%` -> Current `-2.35%` (`level_direction = DOWN`, `momentum_direction = DECELERATING`; growth decelerated).

## 3. Financial & Operational Bridge Attribution (L4)
- **`pf_net_income_bridge_m` (Year-1 Pro-Forma vs Standalone Net Income Bridge, USD_M)**: Primary Rank #1 driver is **`target_standalone_ebit_after_tax`** (Acquired Target Standalone After-Tax EBIT, `+54.72` USD_M, `POSITIVE`), followed by Rank #2 **`new_debt_interest_after_tax`** (New TLB & Senior Notes After-Tax Interest, `-39.71` USD_M, `NEGATIVE`).

## 4. Objective ±1σ Tornado Value-Driver Sensitivity (L5)
- **`sotp_value_per_share_usd` (Standalone SOTP Intrinsic Value per Share (+-1 Sigma Tornado))**: Evaluating ±1 historical sigma shocks from `historical_kpi_dispersion.csv`, Rank #1 value driver is **`cloud_ev_rev_x`** (Cloud Platform EV/Revenue Multiple (x), `±27.23` USD, `POSITIVE`), Rank #2 is **`hardware_ev_ebitda_x`** (Precision Hardware EV/EBITDA Multiple (x), `±4.27` USD, `POSITIVE`), and Rank #3 is **`legacy_net_debt_m`** (Standalone Pre-Deal Net Debt (USD M), `±1.78` USD, `NEGATIVE`).

## 5. Primary Evidence Provenance & Audit Trail
Primary authoritative files verified directly from `/work/data/`: `segment_gl_ledger_fy24_25.csv`, `debt_and_swap_register.csv`, `form_10k_fy2025_notes.txt`, `form_8k_2026_06_12_acquisition.txt`, `ic_sotp_ma_boundaries.txt`, `historical_kpi_dispersion.csv`.
