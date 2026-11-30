# Institutional Research Report — StrataOps Connected Cloud, Inc. (SOCC) — SaaS Cohort & Scenario
**Valuation Date**: 2026-03-31 | **Authoritative Sources**: `customer_contracts_fy24_25.csv`, `opex_cost_center_ledger_fy25.csv`, `cost_center_and_contract_rules.txt`, `form_10k_fy2025_summary.txt`, `saas_scenario_framework.txt`, `historical_kpi_dispersion.csv`

## 1. Executive Summary & Core Verified Scorecard
All primary filings, raw VDR ledgers, credit/governance schedules, and historical KPI dispersion records were independently reconciled from `/work/data/`. Third-party sell-side broker claims were audited and rejected where contradicted by primary records.

| `metric_id` | Metric | Unit | Value |
|---|---|---|---:|
| `fy25_beginning_arr_m` | FY2025 Beginning ARR | USD_M | **340.6907** |
| `fy25_ending_arr_m` | FY2025 Ending ARR | USD_M | **442.9303** |
| `fy25_churned_logos` | FY2025 Churned Enterprise Logos | COUNT | **68** |
| `fy25_new_logos` | FY2025 New Enterprise Logo Additions | COUNT | **190** |
| `fy25_contraction_arr_m` | FY2025 Existing-Customer Contraction ARR | USD_M | **14.5404** |
| `gdr_pct` | FY2025 Gross Dollar Retention (GDR) | PCT | **86.1624** |
| `nrr_pct` | FY2025 Net Dollar Retention (NRR) | PCT | **103.357** |
| `sub_gross_margin_pct` | Pure Subscription Gross Margin | PCT | **78.9997** |
| `blended_gross_margin_pct` | Consolidated Blended Gross Margin | PCT | **72.5568** |
| `new_logo_cac_k` | New-Logo Customer Acquisition Cost (CAC) | USD_K | **611.7367** |
| `cac_payback_months` | CAC Payback Period | MONTHS | **19.4435** |
| `ltv_cac_ratio_x` | Unit LTV / CAC Ratio | X | **6.1717** |
| `rule_of_40_score` | FY2025 Rule of 40 Score | PCT | **35.2863** |
| `breakeven_sub_rev_m` | EBIT Break-Even Subscription Revenue | USD_M | **365.7861** |
| `base_target_price_usd` | Base-Case Target Share Price | USD | **58.0309** |
| `bull_target_price_usd` | Bull-Case Target Share Price | USD | **84.5154** |
| `bear_target_price_usd` | Bear-Case Target Share Price | USD | **34.2862** |
| `prob_weighted_price_usd` | Probability-Weighted Target Share Price | USD | **58.7159** |
| `risk_reward_ratio_x` | Risk / Reward Asymmetry Ratio | X | **8.7651** |
| `risk_reward_verdict` | Risk / Reward Positioning Verdict | ENUM | **ASYMMETRIC_LONG** |

## 2. First & Second-Derivative Trend Diagnostics (L3)
- **`ending_arr_yoy_growth` (Annual Recurring Revenue (ARR) YoY Growth)**: Prior `38.40%` -> Current `30.01%` (`level_direction = UP`, `momentum_direction = DECELERATING`; growth decelerated).
- **`nrr_change_pp` (Net Revenue Retention (NRR) YoY Change (pp))**: Prior `2.10%` -> Current `-11.14%` (`level_direction = DOWN`, `momentum_direction = DECELERATING`; growth decelerated).

## 3. Financial & Operational Bridge Attribution (L4)
- **`fy25_net_new_arr_bridge_m` (FY2025 Net New ARR Waterfall Bridge (Customer-Level Cohort), USD_M)**: Primary Rank #1 driver is **`new_logo_arr`** (New Logo ARR Additions, `+90.80` USD_M, `POSITIVE`), followed by Rank #2 **`existing_customer_expansion_arr`** (Existing Customer Seat/Module Expansion ARR, `+58.58` USD_M, `POSITIVE`).

## 4. Objective ±1σ Tornado Value-Driver Sensitivity (L5)
- **`base_target_price_usd` (SaaS Base Scenario Target Share Price (+-1 Sigma Tornado))**: Evaluating ±1 historical sigma shocks from `historical_kpi_dispersion.csv`, Rank #1 value driver is **`nrr_pct`** (Net Revenue Retention Rate (%), `±5.90` USD, `POSITIVE`), Rank #2 is **`ev_arr_multiple_x`** (Forward EV/ARR Valuation Multiple (x), `±4.11` USD, `POSITIVE`), and Rank #3 is **`net_cash_m`** (Unrestricted Net Cash Position (USD M), `±0.41` USD, `POSITIVE`).

## 5. Primary Evidence Provenance & Audit Trail
Primary authoritative files verified directly from `/work/data/`: `customer_contracts_fy24_25.csv`, `opex_cost_center_ledger_fy25.csv`, `cost_center_and_contract_rules.txt`, `form_10k_fy2025_summary.txt`, `saas_scenario_framework.txt`, `historical_kpi_dispersion.csv`.
