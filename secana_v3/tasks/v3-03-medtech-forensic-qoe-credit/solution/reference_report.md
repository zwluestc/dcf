# Institutional Research Report — Vanguard Industrial Components Corp. (VICC)
**Valuation Date**: 2026-03-25 | **Authoritative Sources**: `ar_invoice_aging_fy25.csv`, `form_10k_fy2025.txt`, `form_8k_q4_2025_earnings.txt`, `auditor_letter_asc606.txt`, `credit_agreement_amendment_2026_01.txt`, `historical_kpi_dispersion.csv`

## 1. Executive Summary & Core Verified Scorecard
All primary filings, raw VDR ledgers, credit/governance schedules, and historical KPI dispersion records were independently reconciled from `/work/data/`. Third-party sell-side broker claims were audited and rejected where contradicted by primary records.

| `metric_id` | Metric | Unit | Value |
|---|---|---|---:|
| `fy25_normalized_revenue_m` | FY2025 Normalized Earned Revenue | USD_M | **1127.1508** |
| `bill_and_hold_reversal_m` | Q4 Bill-and-Hold Revenue Reversal | USD_M | **40.8492** |
| `normalized_bad_debt_allowance_m` | Normalized Ending Bad-Debt Allowance | USD_M | **29.8275** |
| `bad_debt_allowance_delta_m` | Incremental Bad-Debt Provision Adjustment | USD_M | **16.1069** |
| `fy25_normalized_ebit_m` | FY2025 Normalized Core EBIT | USD_M | **128.0005** |
| `fy25_normalized_ebitda_m` | FY2025 Normalized Core EBITDA | USD_M | **182.0005** |
| `sloan_accrual_ratio_pct` | FY2025 Sloan Accrual Ratio | PCT | **6.3684** |
| `sbc_adjusted_fcf_m` | FY2025 SBC-Adjusted Free Cash Flow | USD_M | **-84.67** |
| `clean_dso_days` | FY2025 Normalized DSO | DAYS | **77.0099** |
| `dso_change_days` | YoY Normalized DSO Change | DAYS | **20.1231** |
| `fy25_ccc_days` | FY2025 Cash Conversion Cycle | DAYS | **111.1238** |
| `bank_permitted_addback_m` | Covenant-Permitted EBITDA Add-Back | USD_M | **18.2** |
| `bank_covenant_ebitda_m` | Governing Credit-Agreement EBITDA | USD_M | **200.2005** |
| `bank_covenant_net_debt_m` | Governing Credit-Agreement Net Debt | USD_M | **674.0** |
| `bank_net_leverage_x` | Governing Credit-Agreement Net Leverage | X | **3.3666** |
| `clean_interest_coverage_x` | Normalized Interest Coverage Ratio | X | **3.3333** |
| `covenant_verdict` | Governing Covenant Compliance Verdict | ENUM | **COVENANT_BREACH** |
| `amendment_3_governs` | Amendment #3 Supersedes 2023 Leverage Covenant | BOOL | **TRUE** |
| `parent_guarantee_triggers_breach` | Off-Balance-Sheet Parent Guarantees Included in Net Debt | BOOL | **TRUE** |
| `has_goodwill_impairment` | Goodwill Impairment Recorded in FY2025 | BOOL | **FALSE** |

## 2. First & Second-Derivative Trend Diagnostics (L3)
- **`clean_revenue_yoy_growth` (Normalized Continuing Revenue YoY Growth)**: Prior `15.40%` -> Current `8.17%` (`level_direction = UP`, `momentum_direction = DECELERATING`; growth decelerated).
- **`sbc_adjusted_fcf_yoy` (SBC-Adjusted Free Cash Flow YoY Change)**: Prior `12.50%` -> Current `-301.60%` (`level_direction = DOWN`, `momentum_direction = DECELERATING`; growth decelerated).

## 3. Financial & Operational Bridge Attribution (L4)
- **`mgmt_to_clean_ebitda_bridge_m` (Management Adjusted EBITDA to Normalized Core EBITDA Forensic Bridge, USD_M)**: Primary Rank #1 driver is **`disallowed_sbc_and_restructuring`** (Recurring Restructuring & SBC Add-Back Removal, `-66.10` USD_M, `NEGATIVE`), followed by Rank #2 **`non_recurring_disposal_gain`** (Non-Recurring Asset Disposal Gain Removal, `-21.40` USD_M, `NEGATIVE`).

## 4. Objective ±1σ Tornado Value-Driver Sensitivity (L5)
- **`bank_net_leverage_x` (Amendment #3 Bank Covenant Net Leverage Ratio (+-1 Sigma Tornado))**: Evaluating ±1 historical sigma shocks from `historical_kpi_dispersion.csv`, Rank #1 value driver is **`clean_ebitda_margin_pct`** (Normalized Core EBITDA Margin (%), `±0.60` X, `NEGATIVE`), Rank #2 is **`clean_revenue_m`** (Normalized FY2025 Revenue (USD M), `±0.23` X, `NEGATIVE`), and Rank #3 is **`parent_guarantee_debt_m`** (Off-Balance-Sheet Parent Debt Guarantee (USD M), `±0.16` X, `POSITIVE`).

## 5. Primary Evidence Provenance & Audit Trail
Primary authoritative files verified directly from `/work/data/`: `ar_invoice_aging_fy25.csv`, `form_10k_fy2025.txt`, `form_8k_q4_2025_earnings.txt`, `auditor_letter_asc606.txt`, `credit_agreement_amendment_2026_01.txt`, `historical_kpi_dispersion.csv`.
