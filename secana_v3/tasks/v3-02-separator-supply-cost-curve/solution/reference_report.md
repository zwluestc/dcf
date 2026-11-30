# Institutional Research Report — Global Wet-Process Battery Separator Industry
**Valuation Date**: 2026-06-30 | **Authoritative Sources**: `global_plant_capacity_ledger.csv`, `downstream_ev_demand_model.csv`, `fx_rates_2026.csv`, `chemistry_bom_spec.txt`, `qualification_docket_2026.txt`, `listed_producers_financials.txt`, `historical_kpi_dispersion.csv`

## 1. Executive Summary & Core Verified Scorecard
All primary filings, raw VDR ledgers, credit/governance schedules, and historical KPI dispersion records were independently reconciled from `/work/data/`. Third-party sell-side broker claims were audited and rejected where contradicted by primary records.

| `metric_id` | Metric | Unit | Value |
|---|---|---|---:|
| `base_industry_demand_msqm` | Base-Case Global Separator Demand | MSQM | **3093.75** |
| `ex_subsidy_demand_msqm` | Ex-Subsidy Global Separator Demand | MSQM | **2560.5** |
| `effective_qualified_supply_msqm` | Effective Qualified Global Supply | MSQM | **3835.037** |
| `pre_cutoff_upgraded_count` | Newly Qualified Lines Included Prior to Cutoff | COUNT | **6** |
| `base_supply_demand_balance_msqm` | Base-Case Supply-Demand Balance | MSQM | **741.287** |
| `ex_subsidy_balance_msqm` | Ex-Subsidy Supply-Demand Balance | MSQM | **1274.537** |
| `testing_approved_balance_msqm` | Upside Supply Balance (If All Testing Lines Qualify) | MSQM | **1007.7008** |
| `industry_utilization_pct` | Implied Industry Capacity Utilization | PCT | **80.6707** |
| `cr3_market_share_pct` | Industry Top-3 Concentration (CR3) | PCT | **54.1887** |
| `industry_hhi` | Industry Herfindahl-Hirschman Index (HHI) | RATIO | **1490.1941** |
| `p50_median_cash_cost_usd` | Industry 50th-Percentile Cash Cost per sqm | USD | **0.5294** |
| `p90_marginal_cash_cost_usd` | Industry 90th-Percentile Marginal Cash Cost per sqm | USD | **0.7437** |
| `underwater_supply_at_bear_pct` | Share of Effective Supply Underwater at Bear ASP | PCT | **22.907** |
| `leader_wavg_cash_cost_usd` | SinoFilm Energy Tech Volume-Weighted Cash Cost | USD | **0.396** |
| `highest_cost_wavg_usd` | Highest-Cost Producer Volume-Weighted Cash Cost | USD | **0.7754** |
| `market_share_leader` | Global Effective Supply Share Leader | ENUM | **SinoFilm Energy Tech** |
| `highest_cost_marginal_producer` | Highest-Cost Marginal Producer | ENUM | **RheinBarrier AG** |
| `most_defensive_listed_pick` | Highest Bear-Cycle Cash Margin Listed Producer | ENUM | **SinoFilm Energy Tech** |
| `market_balance_verdict` | Industry Supply-Demand Regime Verdict | ENUM | **STRUCTURAL_OVERSUPPLY** |
| `post_cutoff_lines_excluded` | July 2026 Post-Cutoff Qualifications Excluded | BOOL | **TRUE** |

## 2. First & Second-Derivative Trend Diagnostics (L3)
- **`industry_demand_yoy_growth` (Global Wet Separator Base Demand YoY Growth)**: Prior `24.60%` -> Current `11.89%` (`level_direction = UP`, `momentum_direction = DECELERATING`; growth decelerated).
- **`industry_utilization_change_pp` (Global Wet Separator Utilization Change (YoY pp))**: Prior `1.20%` -> Current `-7.74%` (`level_direction = DOWN`, `momentum_direction = DECELERATING`; growth decelerated).

## 3. Financial & Operational Bridge Attribution (L4)
- **`fy26_vs_fy25_surplus_bridge_msqm` (FY2026 vs FY2025 Qualified Supply-Demand Surplus Bridge, MSQM)**: Primary Rank #1 driver is **`incumbent_qualified_capacity_additions`** (Incumbent Qualified Line Capacity Additions, `+641.85` MSQM, `POSITIVE`), followed by Rank #2 **`incremental_base_demand_absorption`** (Incremental FY2026 Base Demand Absorption, `-328.75` MSQM, `NEGATIVE`).

## 4. Objective ±1σ Tornado Value-Driver Sensitivity (L5)
- **`leader_spot_ebitda_m` (Market Share Leader Annual Spot EBITDA (+-1 Sigma Tornado))**: Evaluating ±1 historical sigma shocks from `historical_kpi_dispersion.csv`, Rank #1 value driver is **`unit_cash_cost_usd`** (Weighted-Average Unit Cash Cost (USD/sqm), `±83.22` USD_M, `NEGATIVE`), Rank #2 is **`spot_asp_usd`** (Industry Spot ASP (USD/sqm), `±52.96` USD_M, `POSITIVE`), and Rank #3 is **`qualified_supply_msqm`** (Effective Qualified Supply Volume (M sqm), `±31.47` USD_M, `POSITIVE`).

## 5. Primary Evidence Provenance & Audit Trail
Primary authoritative files verified directly from `/work/data/`: `global_plant_capacity_ledger.csv`, `downstream_ev_demand_model.csv`, `fx_rates_2026.csv`, `chemistry_bom_spec.txt`, `qualification_docket_2026.txt`, `listed_producers_financials.txt`, `historical_kpi_dispersion.csv`.
