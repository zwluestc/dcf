# Institutional Research Report — Borealis Factory Automation Corp. (BFAC) — Global Industry Comps
**Valuation Date**: 2026-07-31 | **Authoritative Sources**: `BFAC_filings_pack.txt`, `fx_rates_2026.csv`, `ic_comps_boundaries.txt`, `8k_04_2026_05_26.txt`, `8k_07_2026_06_15.txt`, `8k_11_2026_07_14.txt`, `historical_kpi_dispersion.csv`

## 1. Executive Summary & Core Verified Scorecard
All primary filings, raw VDR ledgers, credit/governance schedules, and historical KPI dispersion records were independently reconciled from `/work/data/`. Third-party sell-side broker claims were audited and rejected where contradicted by primary records.

| `metric_id` | Metric | Unit | Value |
|---|---|---|---:|
| `target_ltm_revenue_m` | Target Calendarized LTM Revenue | USD_M | **1208.0** |
| `target_ltm_ebitda_m` | Target Calendarized LTM EBITDA | USD_M | **271.0** |
| `split_peer_market_cap_m` | Vortech Robotics Corp. Valuation-Date Market Cap | USD_M | **4860.2703** |
| `split_peer_ev_ebitda_x` | Vortech Robotics Corp. EV / LTM EBITDA | X | **15.7252** |
| `gbp_peer_ltm_rev_usd_m` | ThamesServo plc LTM Revenue (USD) | USD_M | **1134.1594** |
| `gbp_peer_ev_usd_m` | ThamesServo plc Enterprise Value (USD) | USD_M | **4236.7339** |
| `eur_peer_ev_ebitda_x` | AlpenAntrieb GmbH EV / LTM EBITDA | X | **14.0402** |
| `eligible_peer_count` | Eligible Standalone Peer Count | COUNT | **6** |
| `industry_total_ltm_rev_m` | 9-Company Industry Total LTM Revenue | USD_M | **12569.727** |
| `industry_cr4_pct` | Industry Top-4 Revenue Share (CR4) | PCT | **52.4395** |
| `industry_hhi` | 9-Company Industry HHI | RATIO | **1146.1486** |
| `peer_median_ev_ebitda_x` | Eligible Peer Median EV / LTM EBITDA | X | **13.8944** |
| `peer_median_ev_rev_x` | Eligible Peer Median EV / LTM Revenue | X | **3.0374** |
| `target_current_ev_ebitda_x` | Target Current EV / LTM EBITDA | X | **11.0645** |
| `implied_price_ebitda_usd` | Target Implied Share Price (EV/EBITDA) | USD | **53.8201** |
| `blended_target_price_usd` | Blended 50/50 Comps Implied Share Price | USD | **53.0745** |
| `blended_upside_pct` | Implied Upside / (Downside) | PCT | **26.5787** |
| `relative_valuation_verdict` | Relative Valuation Verdict | ENUM | **DISCOUNT_TO_PEERS** |
| `buyout_excluded_peer` | Peer Excluded Due to Pending Buyout | ENUM | **GraniteActuator Holdings** |
| `distressed_excluded_peer` | Peer Excluded Due to Distress / Negative EBITDA | ENUM | **Rustbelt Hydraulics Corp.** |
| `highest_margin_clean_peer` | Highest EBITDA Margin Eligible Peer | ENUM | **Pacifica Drives Corp.** |

## 2. First & Second-Derivative Trend Diagnostics (L3)
- **`target_ltm_revenue_step_yoy` (Target LTM Revenue Step-Up vs FY2025 YoY Growth)**: Prior `14.80%` -> Current `5.96%` (`level_direction = UP`, `momentum_direction = DECELERATING`; growth decelerated).
- **`peer_median_ev_ebitda_yoy` (Clean Peer Median EV/EBITDA Multiple YoY Change)**: Prior `8.40%` -> Current `-14.23%` (`level_direction = DOWN`, `momentum_direction = DECELERATING`; growth decelerated).

## 3. Financial & Operational Bridge Attribution (L4)
- **`target_implied_ev_rerating_bridge_m` (Target Implied EV (Peer Median) vs FY2025 Base EV Bridge, USD_M)**: Primary Rank #1 driver is **`peer_multiple_rerating`** (Peer EV/EBITDA Multiple Re-Rating on FY25 Base, `+709.75` USD_M, `POSITIVE`), followed by Rank #2 **`ltm_ebitda_expansion`** (LTM EBITDA Expansion at Current Multiple, `+223.50` USD_M, `POSITIVE`).

## 4. Objective ±1σ Tornado Value-Driver Sensitivity (L5)
- **`blended_target_price_usd` (Blended 50/50 Relative Valuation Target Price (+-1 Sigma Tornado))**: Evaluating ±1 historical sigma shocks from `historical_kpi_dispersion.csv`, Rank #1 value driver is **`peer_median_ev_ebitda_x`** (Clean Peer Median EV/EBITDA (x), `±5.99` USD, `POSITIVE`), Rank #2 is **`peer_median_ev_rev_x`** (Clean Peer Median EV/Revenue (x), `±3.93` USD, `POSITIVE`), and Rank #3 is **`target_ebitda_margin_pct`** (Target LTM EBITDA Margin (%), `±2.21` USD, `POSITIVE`).

## 5. Primary Evidence Provenance & Audit Trail
Primary authoritative files verified directly from `/work/data/`: `BFAC_filings_pack.txt`, `fx_rates_2026.csv`, `ic_comps_boundaries.txt`, `8k_04_2026_05_26.txt`, `8k_07_2026_06_15.txt`, `8k_11_2026_07_14.txt`, `historical_kpi_dispersion.csv`.
