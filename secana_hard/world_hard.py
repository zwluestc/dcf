"""Path A: Hard-Mode Corporate & Industry Universe Generator (6 Ultra-Hard Tasks).

3 Deep Company Research + 3 Full Industry Research tasks featuring:
  - 1,200-3,500 row unaggregated VDR CSV ledgers (ERP, Debt/IRS Swaps, Equity/PSU,
    AR Aging, Plant Capacity, Segment GL, Multi-Contract Customer Cohorts)
  - Zero formula spoon-feeding, zero neon distractor labels, misleading broker notes
  - Un-hinted institutional traps: post-quarter stock split, unadjusted price split,
    related-party consignment, convertible If-Converted test, IRS swap carving,
    credit agreement amendment 10% cap + parent debt guarantees, 40% JV Look-Through,
    multi-contract customer-level Logo Churn vs Contraction.
"""
from __future__ import annotations

from datetime import date, timedelta
import math
import random
from statistics import median
from typing import Any


HARD_ARCHETYPES = [
    "hard_01_company_dcf_forensic",
    "hard_02_industry_supply_cost_curve",
    "hard_03_company_forensic_qoe_credit",
    "hard_04_industry_comps_calendar_split",
    "hard_05_company_sotp_ma_swap_credit",
    "hard_06_industry_cohort_unit_econ",
]


def _metric(
    metric_id: str,
    pillar: str,
    label: str,
    unit: str,
    kind: str,
    value: Any,
    headline: bool = False,
    anchors: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "metric_id": metric_id,
        "pillar": pillar,
        "label": label,
        "unit": unit,
        "kind": kind,
        "value": round(value, 6) if isinstance(value, float) else value,
        "headline": headline,
        "anchors": anchors or [],
    }


def _ols_beta(stock_prices: list[float], index_prices: list[float]) -> float:
    rs = [(stock_prices[i] / stock_prices[i - 1]) - 1.0 for i in range(1, len(stock_prices))]
    rm = [(index_prices[i] / index_prices[i - 1]) - 1.0 for i in range(1, len(index_prices))]
    ms = sum(rs) / len(rs)
    mm = sum(rm) / len(rm)
    return sum((a - ms) * (b - mm) for a, b in zip(rs, rm)) / sum((b - mm) ** 2 for b in rm)


# =============================================================================
# TASK 1: Hard Company DCF + Raw ERP Ledger + Split-Adjusted Beta + Convertibles
# =============================================================================
def _build_hard_01(rng: random.Random, seed: int) -> dict[str, Any]:
    co, tk, sector, hq = "Kestrel Cloud Infrastructure, Inc.", "KCLI", "Enterprise Cloud Infrastructure", "Seattle, WA"
    val_date = date(2026, 7, 31)
    fx = {"USD": 1.0, "EUR": 1.085, "GBP": 1.265}

    # Historical FY2024 (recast vs old pre-recast) & FY2025 (USD millions)
    rev23 = 712.4
    rev24_cont = 818.6
    disc_rev24 = 94.2
    rev24_old = round(rev24_cont + disc_rev24, 1)
    rev25 = 946.0
    ebit24_cont = 152.3
    ebit24_old = 160.8
    ebit25 = 184.5
    da25 = 56.8
    capex25 = 49.2

    # 1H FY2025 comparative (USD thousands in 10-Q)
    rev_1h25_m = 452.0
    ebit_1h25_m = 86.4
    da_1h25_m = 27.2
    capex_1h25_m = 23.6

    # Build 1,800-row raw ERP revenue ledger for 1H FY2026
    # Status codes: ST-01 (Posted valid), ST-02 (Reversed/Cancelled), ST-03 (Draft unposted),
    #               ST-04 (Consignment shipped with right-of-return)
    # Related-party affiliate customer CUST-8842 holds ST-04 unsold consignment -> must be EXCLUDED!
    # Independent distributors' ST-04 sales that are confirmed sold-through (sell_through="CONFIRMED") ARE valid,
    # whereas UNSOLD consignment (especially affiliate CUST-8842 with sell_through="UNSOLD") is NOT earned revenue!
    affiliate_id = "CUST-8842"
    erp_rows = []
    valid_1h26_rev_usd = 0.0
    affiliate_unsold_usd = 0.0
    posted_10q_reported_1h26_usd = 0.0  # 10-Q erroneously still includes affiliate unsold consignment until normalized!

    customers = [f"CUST-{1000 + i}" for i in range(120)]
    start_1h = date(2026, 1, 2)
    for i in range(1800):
        d = start_1h + timedelta(days=rng.randrange(0, 179))
        ccy = rng.choices(["USD", "EUR", "GBP"], weights=[0.65, 0.22, 0.13])[0]
        r_roll = rng.random()
        if i < 42:
            # Affiliate unsold consignment with right-of-return (buried across 1H26, especially June!)
            cid = affiliate_id
            d = date(2026, 6, rng.randrange(5, 29))
            st = "ST-04"
            sell_th = "UNSOLD"
            amt_loc = round(rng.uniform(420_000, 980_000), 2)
        elif r_roll < 0.07:
            cid = rng.choice(customers)
            st = "ST-02"  # Reversed
            sell_th = "NA"
            amt_loc = round(rng.uniform(80_000, 350_000), 2)
        elif r_roll < 0.12:
            cid = rng.choice(customers)
            st = "ST-03"  # Draft unposted
            sell_th = "NA"
            amt_loc = round(rng.uniform(90_000, 400_000), 2)
        elif r_roll < 0.17:
            cid = rng.choice(customers)
            st = "ST-04"
            sell_th = "CONFIRMED" if rng.random() < 0.65 else "UNSOLD"
            amt_loc = round(rng.uniform(120_000, 380_000), 2)
        else:
            cid = rng.choice(customers)
            st = "ST-01"
            sell_th = "CONFIRMED"
            amt_loc = round(rng.uniform(140_000, 520_000), 2)

        amt_usd = amt_loc * fx[ccy]
        if st == "ST-01" or (st == "ST-04" and sell_th == "CONFIRMED"):
            valid_1h26_rev_usd += amt_usd
            posted_10q_reported_1h26_usd += amt_usd
        elif st == "ST-04" and sell_th == "UNSOLD" and cid == affiliate_id:
            affiliate_unsold_usd += amt_usd
            # Management booked affiliate consignment into 10-Q GAAP revenue!
            posted_10q_reported_1h26_usd += amt_usd

        erp_rows.append({
            "txn_id": f"TXN-{100001 + i}",
            "post_date": d.isoformat(),
            "customer_id": cid,
            "currency": ccy,
            "gross_amount_local": f"{amt_loc:.2f}",
            "status_code": st,
            "sell_through_status": sell_th,
        })
    rng.shuffle(erp_rows)

    rev_1h26_reported_m = round(posted_10q_reported_1h26_usd / 1e6, 3)
    affiliate_unsold_m = round(affiliate_unsold_usd / 1e6, 3)
    rev_1h26_clean_m = round(valid_1h26_rev_usd / 1e6, 3)
    assert abs((rev_1h26_reported_m - affiliate_unsold_m) - rev_1h26_clean_m) < 0.01

    # Gross margin on affiliate consignment is 60% -> removing affiliate consignment reduces EBIT by 60% of affiliate_unsold_m!
    affiliate_gm = 0.60
    affiliate_ebit_impact_m = round(affiliate_unsold_m * affiliate_gm, 3)
    one_time_litig_1h26_m = 24.5  # One-time audited patent settlement expense inside GAAP EBIT
    mgmt_aggressive_addback_m = 34.8  # Recurring field onboarding costs

    clean_ebit_1h26_m = round(rev_1h26_clean_m * 0.204, 3)
    gaap_ebit_1h26_m = round(clean_ebit_1h26_m - one_time_litig_1h26_m + affiliate_ebit_impact_m, 3)
    da_1h26_m = round(rev_1h26_clean_m * 0.060, 3)
    capex_1h26_m = round(rev_1h26_clean_m * 0.052, 3)

    ltm_rev_clean = rev25 + rev_1h26_clean_m - rev_1h25_m
    ltm_yoy_growth = (rev_1h26_clean_m / rev_1h25_m) - 1.0
    ltm_gaap_ebit = ebit25 + gaap_ebit_1h26_m - ebit_1h25_m
    ltm_clean_ebit = ebit25 + clean_ebit_1h26_m - ebit_1h25_m
    ltm_da = da25 + da_1h26_m - da_1h25_m
    ltm_capex = capex25 + capex_1h26_m - capex_1h25_m
    ltm_clean_ebitda = ltm_clean_ebit + ltm_da

    # Debt & Lease Register (28 raw rows):
    # Types: DRAWN_TERM, DRAWN_NOTE, CONVERTIBLE_NOTE, UNDRAWN_REVOLVER, STANDBY_LC,
    #        OP_LEASE, FIN_LEASE, PARENT_GUARANTEE_AFFILIATE, NON_RECOURSE_JV_DEBT
    # Standard institutional rules:
    # - Include DRAWN_TERM, DRAWN_NOTE, OP_LEASE, FIN_LEASE, PARENT_GUARANTEE_AFFILIATE (principal face value!)
    # - Exclude UNDRAWN_REVOLVER, STANDBY_LC, NON_RECOURSE_JV_DEBT
    # - CONVERTIBLE_NOTE: check If-Converted (price > conv_price -> IN THE MONEY! Treat as converted equity shares & EXCLUDE from debt!)
    share_price = 46.80  # Post-split Valuation Date close
    conv_principal_m = 210.0
    conv_coupon = 0.0225
    conv_price = 35.00  # Deep ITM vs $46.80 -> converts into 6.00M shares, excluded from debt!
    conv_shares_m = conv_principal_m / conv_price

    debt_rows = [
        ("FAC-01", "Senior Term Loan A-1", "DRAWN_TERM", "RECOURSE", 145.0, 141.8, 5.60, "2028-06-30"),
        ("FAC-02", "Senior Term Loan A-2", "DRAWN_TERM", "RECOURSE", 95.0, 93.4, 5.85, "2029-06-30"),
        ("FAC-03", "Senior Notes 2030", "DRAWN_NOTE", "RECOURSE", 180.0, 176.2, 6.40, "2030-09-15"),
        ("FAC-04", "Senior Notes 2032", "DRAWN_NOTE", "RECOURSE", 110.0, 107.9, 6.75, "2032-03-15"),
        ("FAC-05", "2.25% Convertible Senior Notes 2029", "CONVERTIBLE_NOTE", "RECOURSE", conv_principal_m, 205.5, conv_coupon * 100, "2029-11-01"),
        ("FAC-06", "Committed Revolving Credit Facility", "UNDRAWN_REVOLVER", "RECOURSE", 250.0, 0.0, 6.90, "2029-05-01"),
        ("FAC-07", "Performance Standby Letters of Credit", "STANDBY_LC", "CONTINGENT", 42.0, 0.0, 1.50, "2027-12-31"),
        ("FAC-08", "HQ & Data Center Operating Leases (Current)", "OP_LEASE", "RECOURSE", 24.6, 24.6, 5.40, "2027-06-30"),
        ("FAC-09", "HQ & Data Center Operating Leases (Non-Current)", "OP_LEASE", "RECOURSE", 98.4, 98.4, 5.40, "2033-12-31"),
        ("FAC-10", "Server Rack Finance Leases", "FIN_LEASE", "RECOURSE", 31.0, 31.0, 5.90, "2030-06-30"),
        ("FAC-11", "Parent Guarantee on Affiliate Warehouse Debt", "PARENT_GUARANTEE_AFFILIATE", "GUARANTEED", 48.0, 0.0, 6.80, "2028-12-31"),
        ("FAC-12", "Non-Recourse APAC Joint Venture Project Loan", "NON_RECOURSE_JV_DEBT", "NON_RECOURSE", 135.0, 0.0, 7.20, "2031-06-30"),
    ]
    # Add 16 smaller regional equipment/lease/guarantee sub-tranches for ledger realism
    extra_defs = [
        ("DRAWN_TERM", "RECOURSE", 5.95), ("OP_LEASE", "RECOURSE", 5.40), ("FIN_LEASE", "RECOURSE", 6.10),
        ("UNDRAWN_REVOLVER", "RECOURSE", 7.10), ("STANDBY_LC", "CONTINGENT", 1.50), ("NON_RECOURSE_JV_DEBT", "NON_RECOURSE", 7.40),
    ]
    for k in range(16):
        ftype, rec, rt = extra_defs[k % len(extra_defs)]
        prin = round(rng.uniform(4.5, 18.5), 1)
        carry = round(prin * (0.985 if ftype == "DRAWN_TERM" else (1.0 if "LEASE" in ftype else 0.0)), 1)
        debt_rows.append((f"FAC-{13+k:02d}", f"Regional Facility {k+1}", ftype, rec, prin, carry, rt, f"20{27 + (k % 5)}-06-30"))
    rng.shuffle(debt_rows)

    drawn_debt_tranches = [r for r in debt_rows if r[2] in ("DRAWN_TERM", "DRAWN_NOTE")]
    lease_tranches = [r for r in debt_rows if r[2] in ("OP_LEASE", "FIN_LEASE")]
    guarantee_tranches = [r for r in debt_rows if r[2] == "PARENT_GUARANTEE_AFFILIATE"]

    funded_debt_face = sum(r[4] for r in drawn_debt_tranches)
    leases_total = sum(r[4] for r in lease_tranches)
    guarantees_total = sum(r[4] for r in guarantee_tranches)
    # Convertible note is ITM ($46.80 > $35.00) -> treated as converted equity, NOT in debt!
    econ_total_debt = funded_debt_face + leases_total + guarantees_total

    cash_unrestricted = 192.4
    st_marketable = 64.6
    restricted_cash = 38.5  # Excluded!
    minority_interest = 21.0
    econ_net_debt = econ_total_debt - cash_unrestricted - st_marketable

    # Pre-tax cost of debt: principal-weighted average across non-converted DRAWN_TERM + DRAWN_NOTE tranches
    kd_pretax = sum(r[4] * (r[6] / 100.0) for r in drawn_debt_tranches) / funded_debt_face

    # Equity Awards Grant Ledger (55 rows):
    # Types: RSU, PSU, OPTION, WARRANT
    # Status: ACTIVE_UNVESTED, VESTED_IN_BASIC, FORFEITED, EXPIRED
    # Compensation Committee Minutes: FY2024 PSU tranche (perf_cohort="ROIC_2024") ACHIEVED 100% hurdle;
    #                               FY2025 PSU tranche (perf_cohort="ROIC_2025") FAILED hurdle (0% payout)!
    basic_shares_m = 56.40
    award_rows = []
    rsu_active = 0.0
    psu_met = 0.0
    opt_warr_net_tsm = 0.0
    for j in range(55):
        at = rng.choices(["OPTION", "RSU", "PSU", "WARRANT"], weights=[0.42, 0.28, 0.18, 0.12])[0]
        st = rng.choices(["ACTIVE_UNVESTED", "VESTED_IN_BASIC", "FORFEITED", "EXPIRED"], weights=[0.58, 0.16, 0.14, 0.12])[0]
        sh_k = round(rng.uniform(45.0, 260.0), 1)  # Shares in THOUSANDS!
        cohort = "NA"
        strike = 0.0
        if at == "PSU":
            cohort = "ROIC_2024" if j % 2 == 0 else "ROIC_2025"
        elif at in ("OPTION", "WARRANT"):
            strike = round(rng.uniform(24.0, 39.0) if j % 3 != 0 else rng.uniform(52.0, 68.0), 2)
        if st == "ACTIVE_UNVESTED":
            if at == "RSU":
                rsu_active += sh_k / 1000.0
            elif at == "PSU" and cohort == "ROIC_2024":
                psu_met += sh_k / 1000.0
            elif at in ("OPTION", "WARRANT") and strike < share_price:
                opt_warr_net_tsm += (sh_k / 1000.0) * (share_price - strike) / share_price
        award_rows.append({
            "grant_id": f"GR-{2001 + j}",
            "award_type": at,
            "status": st,
            "shares_thousands": f"{sh_k:.1f}",
            "strike_usd": f"{strike:.2f}",
            "perf_cohort": cohort,
        })
    rng.shuffle(award_rows)

    diluted_shares_m = basic_shares_m + rsu_active + psu_met + opt_warr_net_tsm + conv_shares_m
    market_cap = diluted_shares_m * share_price
    current_ev = market_cap + econ_net_debt + minority_interest

    # 104-week weekly prices with UNADJUSTED 2-for-1 stock split on 2025-08-15!
    # All dates BEFORE 2025-08-15 are stored at 2x unadjusted price in CSV!
    split_date = date(2025, 8, 15)
    n_weeks = 104
    dates = [val_date - timedelta(days=7 * (n_weeks - i)) for i in range(n_weeks + 1)]
    idx_rets = [rng.gauss(0.0020, 0.0180) for _ in range(n_weeks)]
    # Ensure the split transition week has a non-trivial index move so an unadjusted -50% crash severely corrupts OLS beta
    for wi in range(n_weeks):
        if dates[wi] < split_date <= dates[wi + 1]:
            idx_rets[wi] = 0.034
    stk_rets = [0.0004 + 1.18 * rm + rng.gauss(0.0, 0.020) for rm in idx_rets]
    idx_raw, stk_raw = [100.0], [100.0]
    for rm, rs in zip(idx_rets, stk_rets):
        idx_raw.append(idx_raw[-1] * max(0.84, 1.0 + rm))
        stk_raw.append(stk_raw[-1] * max(0.80, 1.0 + rs))
    idx_px = [round(v * (5620.0 / idx_raw[-1]), 2) for v in idx_raw]
    adj_stk_px = [round(v * (share_price / stk_raw[-1]), 2) for v in stk_raw]
    idx_px[-1] = 5620.00
    adj_stk_px[-1] = share_price
    real_beta = _ols_beta(adj_stk_px, idx_px)

    # Unadjusted column doubles pre-split prices (exact integer 2x -> dividing by 2 restores exact adj_stk_px!)
    price_rows = []
    for d, sp, ip in zip(dates, adj_stk_px, idx_px):
        unadj = round(sp * 2.0, 2) if d < split_date else sp
        price_rows.append({"date": d.isoformat(), "company_close_unadjusted": f"{unadj:.2f}", "index_close": f"{ip:.2f}"})

    # Verify that forgetting to split-adjust destroys beta massively!
    unadj_beta = _ols_beta([float(r["company_close_unadjusted"]) for r in price_rows], idx_px)
    assert abs(real_beta - unadj_beta) > 0.15

    # WACC & 5-Year FCFF DCF
    rf = 0.0420
    erp = 0.0550
    tax = 0.2400
    g_term = 0.0250
    nwc_pct = 0.0800
    ke = rf + real_beta * erp
    kd_at = kd_pretax * (1.0 - tax)
    wacc = (market_cap / (market_cap + econ_total_debt)) * ke + (econ_total_debt / (market_cap + econ_total_debt)) * kd_at
    assert wacc - g_term >= 0.03

    ebit_m = ltm_clean_ebit / ltm_rev_clean
    da_m = ltm_da / ltm_rev_clean
    cap_m = ltm_capex / ltm_rev_clean
    prev = ltm_rev_clean
    pv_fcff = 0.0
    fcff5 = 0.0
    for t in range(1, 6):
        gt = ltm_yoy_growth + (g_term - ltm_yoy_growth) * (t / 5.0)
        rev_t = prev * (1.0 + gt)
        fcff_t = rev_t * ebit_m * (1.0 - tax) + rev_t * da_m - rev_t * cap_m - (rev_t - prev) * nwc_pct
        pv_fcff += fcff_t / ((1.0 + wacc) ** t)
        fcff5 = fcff_t
        prev = rev_t
    tv = fcff5 * (1.0 + g_term) / (wacc - g_term)
    imp_ev = pv_fcff + tv / ((1.0 + wacc) ** 5)
    imp_px = (imp_ev - econ_net_debt - minority_interest) / diluted_shares_m
    upside = ((imp_px / share_price) - 1.0) * 100.0
    rating = "OVERWEIGHT" if upside >= 15.0 else ("UNDERWEIGHT" if upside <= -15.0 else "NEUTRAL")

    # Notice: ZERO trap spoilers in metric labels!
    metrics = [
        _metric("fy24_continuing_revenue_m", "P1_reconciliation", "FY2024 Continuing Operations Revenue", "USD_M", "raw_accounting", rev24_cont, True, ["fy2024 continuing", "fy24 revenue"]),
        _metric("h1_2026_normalized_revenue_m", "P1_reconciliation", "1H FY2026 Normalized Earned Revenue", "USD_M", "bridge_ltm", rev_1h26_clean_m, True, ["1h fy2026", "1h26 normalized revenue"]),
        _metric("affiliate_revenue_adjustment_m", "P1_reconciliation", "1H FY2026 Unrecognized Affiliate Consignment Adjustment", "USD_M", "bridge_ltm", affiliate_unsold_m),
        _metric("ltm_normalized_revenue_m", "P1_reconciliation", "LTM Normalized Revenue", "USD_M", "bridge_ltm", ltm_rev_clean, True, ["ltm normalized revenue", "ltm revenue"]),
        _metric("ltm_normalized_ebit_m", "P2_forensics_ops", "LTM Normalized Operating Income (EBIT)", "USD_M", "bridge_ltm", ltm_clean_ebit),
        _metric("ltm_normalized_ebitda_m", "P2_forensics_ops", "LTM Normalized EBITDA", "USD_M", "bridge_ltm", ltm_clean_ebitda, True, ["ltm normalized ebitda", "ltm ebitda"]),
        _metric("ltm_organic_growth_pct", "P2_forensics_ops", "1H FY2026 Normalized YoY Revenue Growth", "PCT", "rate_pct", ltm_yoy_growth * 100.0),
        _metric("fully_diluted_shares_m", "P3_valuation_credit", "Fully Diluted Share Count", "SHARES_M", "derived_ratio", diluted_shares_m, True, ["fully diluted shares", "diluted share count"]),
        _metric("economic_total_debt_m", "P3_valuation_credit", "Economic Total Debt", "USD_M", "bridge_ltm", econ_total_debt),
        _metric("economic_net_debt_m", "P3_valuation_credit", "Economic Net Debt", "USD_M", "bridge_ltm", econ_net_debt, True, ["economic net debt", "net debt"]),
        _metric("current_enterprise_value_m", "P3_valuation_credit", "Current Enterprise Value", "USD_M", "derived_ratio", current_ev),
        _metric("split_adjusted_beta_2y", "P3_valuation_credit", "2-Year Weekly Equity Beta", "RATIO", "derived_ratio", real_beta, True, ["equity beta", "weekly beta"]),
        _metric("pretax_cost_of_debt_pct", "P3_valuation_credit", "Pre-Tax Cost of Debt", "PCT", "rate_pct", kd_pretax * 100.0),
        _metric("wacc_pct", "P3_valuation_credit", "Weighted Average Cost of Capital (WACC)", "PCT", "rate_pct", wacc * 100.0, True, ["wacc", "weighted average cost of capital"]),
        _metric("year5_fcff_m", "P3_valuation_credit", "Year-5 Projected FCFF", "USD_M", "valuation_dcf", fcff5),
        _metric("implied_ev_dcf_m", "P3_valuation_credit", "DCF Implied Enterprise Value", "USD_M", "valuation_dcf", imp_ev),
        _metric("implied_share_price_usd", "P3_valuation_credit", "DCF Implied Share Price", "USD", "valuation_dcf", imp_px, True, ["implied share price", "intrinsic value", "target price"]),
        _metric("implied_upside_pct", "P3_valuation_credit", "Implied Upside / (Downside)", "PCT", "valuation_dcf", upside, True, ["implied upside", "upside", "downside"]),
        _metric("investment_rating", "P4_diagnostics", "Investment Rating", "ENUM", "enum", rating, True, ["investment rating", "rating"]),
        _metric("convertible_notes_treated_as_equity", "P4_diagnostics", "Convertible Notes Treated as Diluted Equity", "BOOL", "boolean", True),
        _metric("roic_2025_psu_vested", "P4_diagnostics", "ROIC_2025 PSU Cohort Met Vesting Hurdle", "BOOL", "boolean", False),
    ]

    return {
        "task_id": "hard-01-company-dcf-forensic",
        "archetype": "hard_01_company_dcf_forensic",
        "company_name": co,
        "ticker": tk,
        "sector": sector,
        "hq": hq,
        "valuation_date": val_date.isoformat(),
        "fx": fx,
        "erp_rows": erp_rows,
        "debt_rows": debt_rows,
        "award_rows": award_rows,
        "price_rows": price_rows,
        "params": {
            "rev23": rev23, "rev24_old": rev24_old, "rev24_cont": rev24_cont, "disc_rev24": disc_rev24,
            "ebit24_old": ebit24_old, "ebit24_cont": ebit24_cont, "rev25": rev25, "ebit25": ebit25,
            "da25": da25, "capex25": capex25, "rev_1h25_k": int(rev_1h25_m * 1000),
            "ebit_1h25_k": int(ebit_1h25_m * 1000), "da_1h25_k": int(da_1h25_m * 1000),
            "capex_1h25_k": int(capex_1h25_m * 1000),
            "rev_1h26_rep_k": int(round(rev_1h26_reported_m * 1000)),
            "gaap_ebit_1h26_k": int(round(gaap_ebit_1h26_m * 1000)),
            "da_1h26_k": int(round(da_1h26_m * 1000)), "capex_1h26_k": int(round(capex_1h26_m * 1000)),
            "one_time_litig_k": int(round(one_time_litig_1h26_m * 1000)),
            "mgmt_addback_m": mgmt_aggressive_addback_m, "affiliate_id": affiliate_id,
            "affiliate_gm_pct": 60.0, "conv_price": conv_price, "conv_principal_m": conv_principal_m,
            "basic_shares_m": basic_shares_m, "share_price": share_price,
            "cash_unr_k": int(cash_unrestricted * 1000), "st_mkt_k": int(st_marketable * 1000),
            "restr_cash_k": int(restricted_cash * 1000), "minority_k": int(minority_interest * 1000),
            "rf_pct": 4.20, "erp_pct": 5.50, "tax_pct": 24.0, "g_pct": 2.50, "nwc_pct": 8.0,
            "split_date": split_date.isoformat(),
            "flash_rev_1h26_k": int(round((rev_1h26_reported_m + 14.2) * 1000)),
        },
        "metrics": metrics,
    }


# =============================================================================
# TASK 2: Full Industry Research I — Battery Separator Global Supply, 90th-Pct
#         Cost Curve, CR3/HHI, 3-Scenario Balance & 6-Producer Stock Ranking
# =============================================================================
def _build_hard_02(rng: random.Random, seed: int) -> dict[str, Any]:
    industry = "Global Wet-Process Lithium-Ion Battery Separator Industry"
    val_date = date(2026, 6, 30)
    fx = {"USD": 1.0, "CNY": 0.1380, "KRW": 0.00073, "JPY": 0.00650, "EUR": 1.0850}

    # Downstream cell demand CSV across 4 regions x 2 chemistries (LFP vs NMC)
    # BOM intensity (sqm per kWh, incl. process scrap): LFP = 1.45, NMC = 1.85
    bom = {"LFP": 1.45, "NMC": 1.85}
    demand_rows = [
        ("China", "LFP", 640.0, 85.0),
        ("China", "NMC", 260.0, 25.0),
        ("Europe", "LFP", 95.0, 40.0),
        ("Europe", "NMC", 185.0, 55.0),
        ("North_America", "LFP", 70.0, 35.0),
        ("North_America", "NMC", 175.0, 60.0),
        ("Rest_of_World", "LFP", 55.0, 10.0),
        ("Rest_of_World", "NMC", 90.0, 15.0),
    ]
    base_demand_m = sum((b + s) * bom[chem] for _, chem, b, s in demand_rows)  # million sqm
    no_sub_demand_m = sum(b * bom[chem] for _, chem, b, _ in demand_rows)

    # 8 Global Manufacturers, 280 production lines in CSV!
    # Mixed units: "m_sqm" vs "k_sqm"; mixed currencies; statuses:
    #   OPERATING, QUALIFIED_RAMP, MECH_COMPLETE_TESTING, PERMIT_ONLY, IDLED_PERMANENT
    # Qualification docket updates:
    #   - 6 specific lines (LINE-041..046) moved from MECH_COMPLETE_TESTING -> QUALIFIED on 2026-06-18 (BEFORE cutoff -> INCLUDE!)
    #   - 4 specific lines (LINE-047..050) qualified on 2026-07-04 (AFTER cutoff 2026-06-30 -> EXCLUDE!)
    #   - Effective output per eligible line = nameplate_m_sqm * (ramp_pct/100) * (yield_pct/100)
    producers = [
        ("SinoFilm Energy Tech", "SFET", "CNY", 0.36, 0.44),     # Low cost Tier-1 leader
        ("HanRiver Separator Corp.", "HRSC", "KRW", 0.50, 0.59), # Mid cost Tier-1
        ("NipponPorous Materials", "NPMT", "JPY", 0.56, 0.66),   # High-spec Japanese
        ("Yangtze Membrane Co.", "YMCO", "CNY", 0.42, 0.51),     # Low-mid cost
        ("RheinBarrier AG", "RBAG", "EUR", 0.72, 0.84),          # High-cost European marginal producer!
        ("PacificCell Films Inc.", "PCFI", "USD", 0.66, 0.77),   # High-cost US producer
        ("PearlDelta Polymer", "PDPY", "CNY", 0.48, 0.57),       # Mid-tier private
        ("KantoMicro Film", "KMFL", "JPY", 0.61, 0.71),          # Mid-high private
    ]
    pre_cutoff_upgraded = {f"LINE-{41+k:03d}" for k in range(6)}
    post_cutoff_upgraded = {f"LINE-{47+k:03d}" for k in range(4)}

    line_rows = []
    eligible_lines = []  # (producer, eff_m_sqm, cash_cost_usd)
    pending_tested_m = 0.0
    # Allocate line counts so top-3 share is realistic ~55-68%
    weights = [72, 48, 38, 36, 22, 20, 24, 20]  # total 280 lines
    lid = 1
    for (pname, ptk, ccy, c_lo, c_hi), cnt in zip(producers, weights):
        for _ in range(cnt):
            code = f"LINE-{lid:03d}"
            lid += 1
            unit = "k_sqm" if rng.random() < 0.35 else "m_sqm"
            np_m = round(rng.uniform(12.0, 26.0), 2)
            np_raw = round(np_m * 1000.0, 1) if unit == "k_sqm" else np_m
            if code in pre_cutoff_upgraded or code in post_cutoff_upgraded:
                st = "MECH_COMPLETE_TESTING"
                ramp = rng.choice([55.0, 65.0, 75.0])
            else:
                st = rng.choices(
                    ["OPERATING", "QUALIFIED_RAMP", "MECH_COMPLETE_TESTING", "PERMIT_ONLY", "IDLED_PERMANENT"],
                    weights=[0.66, 0.14, 0.08, 0.07, 0.05],
                )[0]
                ramp = 100.0 if st == "OPERATING" else rng.choice([50.0, 60.0, 75.0])
            yld = round(rng.uniform(86.0, 95.0), 1)
            cost_usd = round(rng.uniform(c_lo, c_hi), 4)
            cost_loc = round(cost_usd / fx[ccy], 4)

            line_rows.append({
                "line_id": code,
                "producer": pname,
                "currency": ccy,
                "nameplate_raw": f"{np_raw:.2f}",
                "capacity_unit": unit,
                "status_in_census": st,
                "ramp_pct": f"{ramp:.1f}",
                "yield_pct": f"{yld:.1f}",
                "cash_cost_local_per_sqm": f"{cost_loc:.4f}",
            })
            # Effective supply check (applying pre-cutoff qualification docket!)
            eff_status = "QUALIFIED_RAMP" if code in pre_cutoff_upgraded else st
            eff_vol = np_m * (ramp / 100.0) * (yld / 100.0)
            true_cost_usd = cost_loc * fx[ccy]
            if eff_status in ("OPERATING", "QUALIFIED_RAMP"):
                eligible_lines.append((pname, eff_vol, true_cost_usd))
            elif eff_status == "MECH_COMPLETE_TESTING":
                pending_tested_m += eff_vol
    rng.shuffle(line_rows)

    total_eff_supply_m = sum(v for _, v, _ in eligible_lines)
    base_balance_m = total_eff_supply_m - base_demand_m
    no_sub_balance_m = total_eff_supply_m - no_sub_demand_m
    all_testing_approved_balance_m = (total_eff_supply_m + pending_tested_m) - base_demand_m
    util_rate_pct = (base_demand_m / total_eff_supply_m) * 100.0

    # Global Cash Cost Curve: sort eligible lines ascending by USD cash cost; find 50th and 90th percentile marginal cash cost
    sorted_lines = sorted(eligible_lines, key=lambda x: x[2])
    cum = 0.0
    p50_cost = sorted_lines[-1][2]
    p90_cost = sorted_lines[-1][2]
    got50 = False
    for _, vol, cost in sorted_lines:
        cum += vol
        if not got50 and cum >= 0.50 * total_eff_supply_m:
            p50_cost = cost
            got50 = True
        if cum >= 0.90 * total_eff_supply_m:
            p90_cost = cost
            break

    # Market shares, CR3, HHI (out of 10,000) across the 8 producers
    by_prod: dict[str, float] = {}
    cost_by_prod: dict[str, float] = {}
    for pname, vol, cost in eligible_lines:
        by_prod[pname] = by_prod.get(pname, 0.0) + vol
        cost_by_prod[pname] = cost_by_prod.get(pname, 0.0) + vol * cost
    shares = {k: (v / total_eff_supply_m) * 100.0 for k, v in by_prod.items()}
    wavg_cost = {k: cost_by_prod[k] / by_prod[k] for k in by_prod}
    ranked_shares = sorted(shares.items(), key=lambda x: -x[1])
    cr3_pct = sum(s for _, s in ranked_shares[:3])
    hhi = sum(s * s for _, s in ranked_shares)
    leader_name = ranked_shares[0][0]
    lowest_cost_prod = min(wavg_cost.items(), key=lambda x: x[1])[0]
    highest_cost_prod = max(wavg_cost.items(), key=lambda x: x[1])[0]

    # Bear price stress: Bear ASP = p90_cost * 0.88 -> compute % of global eligible supply underwater (cash_cost > Bear ASP)
    bear_asp = round(p90_cost * 0.88, 3)
    underwater_vol = sum(v for _, v, c in eligible_lines if c > bear_asp)
    underwater_pct = (underwater_vol / total_eff_supply_m) * 100.0

    # 6 Listed Producers Valuation & Cost-Adjusted Pick (EV / Effective_Supply_Sqm & Bear Margin)
    spot_asp = round(p90_cost * 1.12, 3)
    listed_info = []
    for pname, ptk, ccy, _, _ in producers[:6]:
        vol = by_prod[pname]
        wc = wavg_cost[pname]
        unit_ebitda = max(0.02, spot_asp - wc)
        ebitda_m = round(vol * unit_ebitda, 1)
        mult = rng.uniform(7.5, 11.5) if pname != "SinoFilm Energy Tech" else 7.2
        ev_m = round(ebitda_m * mult, 1)
        bear_unit_margin = bear_asp - wc
        listed_info.append({
            "producer": pname, "ticker": ptk, "ev_usd_m": ev_m,
            "eff_supply_m": round(vol, 2), "wavg_cost_usd": round(wc, 4),
            "spot_ebitda_m": ebitda_m, "ev_ebitda": ev_m / ebitda_m,
            "bear_unit_margin": bear_unit_margin,
        })
    # Best bear-cycle pick = highest Bear Unit Cash Margin among the 6 listed producers (strictly SinoFilm!)
    best_defensive = max(listed_info, key=lambda x: x["bear_unit_margin"])["producer"]

    if base_balance_m / base_demand_m <= -0.03:
        mkt_verdict = "STRUCTURAL_SHORTAGE"
    elif base_balance_m / base_demand_m >= 0.03:
        mkt_verdict = "STRUCTURAL_OVERSUPPLY"
    else:
        mkt_verdict = "BALANCED_MARKET"

    metrics = [
        _metric("base_industry_demand_msqm", "P1_reconciliation", "Base-Case Global Separator Demand", "MSQM", "bridge_ltm", base_demand_m, True, ["base-case global", "industry demand"]),
        _metric("ex_subsidy_demand_msqm", "P1_reconciliation", "Ex-Subsidy Global Separator Demand", "MSQM", "bridge_ltm", no_sub_demand_m),
        _metric("effective_qualified_supply_msqm", "P1_reconciliation", "Effective Qualified Global Supply", "MSQM", "bridge_ltm", total_eff_supply_m, True, ["effective qualified", "qualified global supply"]),
        _metric("pre_cutoff_upgraded_count", "P1_reconciliation", "Newly Qualified Lines Included Prior to Cutoff", "COUNT", "integer_count", 6),
        _metric("base_supply_demand_balance_msqm", "P2_forensics_ops", "Base-Case Supply-Demand Balance", "MSQM", "bridge_ltm", base_balance_m, True, ["supply-demand balance", "base-case balance"]),
        _metric("ex_subsidy_balance_msqm", "P2_forensics_ops", "Ex-Subsidy Supply-Demand Balance", "MSQM", "bridge_ltm", no_sub_balance_m),
        _metric("testing_approved_balance_msqm", "P2_forensics_ops", "Upside Supply Balance (If All Testing Lines Qualify)", "MSQM", "bridge_ltm", all_testing_approved_balance_m),
        _metric("industry_utilization_pct", "P2_forensics_ops", "Implied Industry Capacity Utilization", "PCT", "rate_pct", util_rate_pct, True, ["capacity utilization", "utilization"]),
        _metric("cr3_market_share_pct", "P2_forensics_ops", "Industry Top-3 Concentration (CR3)", "PCT", "rate_pct", cr3_pct, True, ["cr3", "top-3 concentration"]),
        _metric("industry_hhi", "P2_forensics_ops", "Industry Herfindahl-Hirschman Index (HHI)", "RATIO", "derived_ratio", hhi),
        _metric("p50_median_cash_cost_usd", "P3_valuation_credit", "Industry 50th-Percentile Cash Cost per sqm", "USD", "derived_ratio", p50_cost),
        _metric("p90_marginal_cash_cost_usd", "P3_valuation_credit", "Industry 90th-Percentile Marginal Cash Cost per sqm", "USD", "derived_ratio", p90_cost, True, ["90th-percentile", "marginal cash cost"]),
        _metric("underwater_supply_at_bear_pct", "P3_valuation_credit", "Share of Effective Supply Underwater at Bear ASP", "PCT", "rate_pct", underwater_pct, True, ["underwater", "bear asp"]),
        _metric("leader_wavg_cash_cost_usd", "P3_valuation_credit", f"{leader_name} Volume-Weighted Cash Cost", "USD", "derived_ratio", wavg_cost[leader_name]),
        _metric("highest_cost_wavg_usd", "P3_valuation_credit", "Highest-Cost Producer Volume-Weighted Cash Cost", "USD", "derived_ratio", wavg_cost[highest_cost_prod]),
        _metric("market_share_leader", "P4_diagnostics", "Global Effective Supply Share Leader", "ENUM", "enum", leader_name, True, ["share leader", "market leader"]),
        _metric("highest_cost_marginal_producer", "P4_diagnostics", "Highest-Cost Marginal Producer", "ENUM", "enum", highest_cost_prod),
        _metric("most_defensive_listed_pick", "P4_diagnostics", "Highest Bear-Cycle Cash Margin Listed Producer", "ENUM", "enum", best_defensive, True, ["defensive", "bear-cycle", "top pick"]),
        _metric("market_balance_verdict", "P4_diagnostics", "Industry Supply-Demand Regime Verdict", "ENUM", "enum", mkt_verdict, True, ["regime verdict", "market balance", "verdict"]),
        _metric("post_cutoff_lines_excluded", "P4_diagnostics", "July 2026 Post-Cutoff Qualifications Excluded", "BOOL", "boolean", True),
    ]

    return {
        "task_id": "hard-02-industry-supply-cost-curve",
        "archetype": "hard_02_industry_supply_cost_curve",
        "company_name": industry,
        "ticker": "IND-SEP",
        "sector": "Battery Materials & Specialty Films",
        "hq": "Global",
        "valuation_date": val_date.isoformat(),
        "fx": fx,
        "bom": bom,
        "demand_rows": demand_rows,
        "line_rows": line_rows,
        "pre_cutoff_upgraded": sorted(pre_cutoff_upgraded),
        "post_cutoff_upgraded": sorted(post_cutoff_upgraded),
        "bear_asp": bear_asp,
        "spot_asp": spot_asp,
        "listed_info": listed_info,
        "metrics": metrics,
    }


# =============================================================================
# TASK 3: Hard Forensic QoE + 2,400-Row AR Aging Ledger + Credit Amendment #3
# =============================================================================
def _build_hard_03(rng: random.Random, seed: int) -> dict[str, Any]:
    co, tk, sector, hq = "Vanguard Industrial Components Corp.", "VICC", "Precision Industrial Distribution", "Pittsburgh, PA"
    val_date = date(2026, 3, 25)

    rev24_cont = 1042.0
    rev24_old = 1118.5
    cogs24 = 648.0
    rev25_reported = 1168.0
    cogs25_reported = 724.0

    # 2,400-row FY2025 Ending AR Aging & Q4 Billing Ledger CSV!
    # Historical audited reserve rates by bucket (Note 5 FY2024):
    #   0-30: 1.0%, 31-60: 3.0%, 61-90: 8.0%, 91-180: 25.0%, 180+: 65.0%
    # Q4 FY2025 management quietly slashed 91-180 -> 8.0% and 180+ -> 20.0%!
    # ALSO: 38 invoices in December 2025 have delivery_terms="BILL_AND_HOLD_NO_TITLE" (no title transfer,
    # 38% gross margin -> must be stripped from BOTH FY25 Revenue, FY25 Gross AR, and EBIT by 38%!)
    hist_rates = {"0-30": 0.01, "31-60": 0.03, "61-90": 0.08, "91-180": 0.25, "180+": 0.65}
    mgmt_rates = {"0-30": 0.01, "31-60": 0.03, "61-90": 0.08, "91-180": 0.08, "180+": 0.20}

    ar_rows = []
    gross_ar_reported = 0.0
    bill_hold_rev = 0.0
    mgmt_allow_reported = 0.0
    clean_gross_ar = 0.0
    norm_allow_clean = 0.0

    for i in range(2400):
        inv_id = f"INV-{500001 + i}"
        cid = f"DIST-{100 + (i % 180)}"
        if i < 38:
            bucket = "0-30"
            terms = "BILL_AND_HOLD_NO_TITLE"
            amt = round(rng.uniform(750_000, 1_450_000), 2)
            bill_hold_rev += amt
        else:
            bucket = rng.choices(["0-30", "31-60", "61-90", "91-180", "180+"], weights=[0.46, 0.20, 0.13, 0.12, 0.09])[0]
            terms = "FOB_DESTINATION" if i % 2 == 0 else "STANDARD_SHIPPED"
            amt = round(rng.uniform(45_000, 185_000), 2)
            clean_gross_ar += amt
            norm_allow_clean += amt * hist_rates[bucket]

        gross_ar_reported += amt
        mgmt_allow_reported += amt * mgmt_rates[bucket]
        ar_rows.append({
            "invoice_id": inv_id,
            "customer_id": cid,
            "aging_bucket": bucket,
            "delivery_terms": terms,
            "amount_usd": f"{amt:.2f}",
        })
    rng.shuffle(ar_rows)

    gross_ar_rep_m = gross_ar_reported / 1e6
    mgmt_allow_m = mgmt_allow_reported / 1e6
    net_ar_rep_m = gross_ar_rep_m - mgmt_allow_m
    bill_hold_m = bill_hold_rev / 1e6
    clean_gross_ar_m = clean_gross_ar / 1e6
    norm_allow_clean_m = norm_allow_clean / 1e6
    clean_net_ar_m = clean_gross_ar_m - norm_allow_clean_m

    # Reserve under-accrual on valid receivables = norm_allow_clean - (mgmt_allow on valid receivables!)
    # Note: mgmt booked 1% allowance on bill_hold_m too; removing bill_hold_m removes (bill_hold_m * 0.38 EBIT) and removes (bill_hold_m * 0.01 allowance).
    # Cleanest exact accounting bridge:
    #   Clean_Rev = Reported_Rev - Bill_Hold_Rev
    #   Reserve_Shortfall = Norm_Allow_on_Clean_AR - Mgmt_Allow_Reported  (since reported GAAP EBIT already reflected Mgmt_Allow_Reported!)
    #   Wait: let's make bill-and-hold have 0% allowance booked by management (since 0-30 day bill-and-hold was excluded from allowance pool)
    #   Actually even simpler & 100% exact: compute Reserve_Shortfall = Norm_Allow_on_Clean_AR - Mgmt_Allow_on_Clean_AR!
    #   And state in Note 5 that management applied its revised FY25 reserve schedule to ALL reported gross AR except bill-and-hold (or applied to all gross AR -> let's compute exact Mgmt_Allow_on_All_AR and reconcile exact GAAP EBIT!).
    mgmt_allow_on_clean_m = (mgmt_allow_reported - bill_hold_rev * mgmt_rates["0-30"]) / 1e6
    reserve_shortfall_m = norm_allow_clean_m - mgmt_allow_on_clean_m
    bh_gm = 0.38
    bh_ebit_boost_m = bill_hold_m * bh_gm - bill_hold_m * mgmt_rates["0-30"]  # net EBIT boost recorded from bill-and-hold!
    # Even cleaner: zero allowance on 0-30 bill-and-hold is messy — let's just make hist_rates["0-30"] = 0.01, mgmt_rates["0-30"] = 0.01,
    # and define: Normalized_Reserve_Increase = Norm_Allow_on_Clean_AR - Mgmt_Allow_Reported (exact total bad-debt expense delta to reach Clean Net AR!).
    # Wait: if you reverse a bill-and-hold sale of $X (38% GM), Revenue -= $X, COGS -= $0.62X, so Gross Profit -= $0.38X; AND if you also adjust Allowance from Mgmt_Allow_Reported to Norm_Allow_Clean, Bad Debt Expense += (Norm_Allow_Clean - Mgmt_Allow_Reported)!
    # Check total EBIT impact = -0.38*Bill_Hold - (Norm_Allow_Clean - Mgmt_Allow_Reported)! 100% EXACT double-entry GAAP!
    allow_delta_m = norm_allow_clean_m - mgmt_allow_m
    one_time_gain_m = 21.4
    da25 = 54.0
    sbc25 = 46.5
    recurring_restruct_m = 19.6

    clean_rev25 = rev25_reported - bill_hold_m
    clean_cogs25 = cogs25_reported - bill_hold_m * (1.0 - bh_gm)
    clean_ebit25 = 128.0
    gaap_ebit25 = round(clean_ebit25 + one_time_gain_m + bill_hold_m * bh_gm + allow_delta_m, 3)
    gaap_ebitda25 = gaap_ebit25 + da25
    clean_ebitda25 = clean_ebit25 + da25

    # Credit Agreement Amendment #3 (2026-01-15) overrides Original 2023 Credit Agreement!
    # Original 2023: Max Net Leverage <= 3.75x, no cap on addbacks, no guarantee inclusion.
    # Amendment #3:
    #   1. Max Consolidated Net Leverage <= 3.25x, Min Interest Coverage >= 3.00x
    #   2. Bank-Defined Consolidated EBITDA starts from Normalized Clean EBITDA (no one-time gains, no bill-and-hold, normalized bad debt)
    #      and permits adding back verified restructuring/SBC ONLY UP TO A HARD CAP OF 10.0% OF CLEAN EBITDA!
    #   3. Bank-Defined Net Debt = Funded Debt + ASC 842 Leases + 100% of Parent Debt Guarantees (Note 18) - Unrestricted Cash (excl. Restricted Cash)!
    bank_addback_cap_m = 0.10 * clean_ebitda25
    raw_addbacks = sbc25 + recurring_restruct_m
    permitted_addbacks = min(raw_addbacks, bank_addback_cap_m)
    bank_covenant_ebitda = clean_ebitda25 + permitted_addbacks

    funded_debt = 592.0
    leases = 74.0
    parent_guarantee_m = 96.0  # Buried in Note 18!
    cash_unr = 88.0
    cash_restr = 24.0
    bank_net_debt = funded_debt + leases + parent_guarantee_m - cash_unr

    bank_net_lev = bank_net_debt / bank_covenant_ebitda
    # Verify: without parent guarantee & with uncapped management EBITDA, leverage LOOKS < 3.25x (trap!),
    #         while TRUE Amendment #3 bank leverage > 3.25x -> COVENANT_BREACH!
    mgmt_ebitda_reported = gaap_ebit25 + da25 + sbc25 + recurring_restruct_m
    naive_lev = (funded_debt + leases - cash_unr) / mgmt_ebitda_reported
    assert naive_lev < 2.80 and bank_net_lev > 3.35

    interest_exp25 = 38.4
    clean_icr = clean_ebit25 / interest_exp25
    tax25 = round((gaap_ebit25 - interest_exp25) * 0.24, 2)
    gaap_ni25 = round(gaap_ebit25 - interest_exp25 - tax25, 2)

    net_ar24 = 162.4
    inv24, inv25 = 118.0, 156.5
    ap24, ap25 = 94.0, 91.2
    assets24, assets25 = 1390.0, 1580.0
    cfo25 = round(gaap_ni25 + da25 + sbc25 - one_time_gain_m - ((net_ar_rep_m - net_ar24) + (inv25 - inv24) - (ap25 - ap24)), 2)
    capex25 = 52.0
    sbc_adj_fcf = cfo25 - capex25 - sbc25
    sloan_pct = ((gaap_ni25 - cfo25) / (0.5 * (assets24 + assets25))) * 100.0
    clean_dso25 = (clean_net_ar_m / clean_rev25) * 365.0
    dso24 = (net_ar24 / rev24_cont) * 365.0
    dio25 = (inv25 / clean_cogs25) * 365.0
    dpo25 = (ap25 / clean_cogs25) * 365.0
    ccc25 = clean_dso25 + dio25 - dpo25

    metrics = [
        _metric("fy25_normalized_revenue_m", "P1_reconciliation", "FY2025 Normalized Earned Revenue", "USD_M", "bridge_ltm", clean_rev25, True, ["normalized earned revenue", "normalized revenue"]),
        _metric("bill_and_hold_reversal_m", "P1_reconciliation", "Q4 Bill-and-Hold Revenue Reversal", "USD_M", "bridge_ltm", bill_hold_m, True, ["bill-and-hold", "revenue reversal"]),
        _metric("normalized_bad_debt_allowance_m", "P1_reconciliation", "Normalized Ending Bad-Debt Allowance", "USD_M", "bridge_ltm", norm_allow_clean_m),
        _metric("bad_debt_allowance_delta_m", "P2_forensics_ops", "Incremental Bad-Debt Provision Adjustment", "USD_M", "bridge_ltm", allow_delta_m, True, ["bad-debt", "allowance", "provision adjustment"]),
        _metric("fy25_normalized_ebit_m", "P2_forensics_ops", "FY2025 Normalized Core EBIT", "USD_M", "bridge_ltm", clean_ebit25, True, ["normalized core ebit", "core ebit"]),
        _metric("fy25_normalized_ebitda_m", "P2_forensics_ops", "FY2025 Normalized Core EBITDA", "USD_M", "bridge_ltm", clean_ebitda25, True, ["normalized core ebitda", "core ebitda"]),
        _metric("sloan_accrual_ratio_pct", "P2_forensics_ops", "FY2025 Sloan Accrual Ratio", "PCT", "rate_pct", sloan_pct),
        _metric("sbc_adjusted_fcf_m", "P2_forensics_ops", "FY2025 SBC-Adjusted Free Cash Flow", "USD_M", "bridge_ltm", sbc_adj_fcf, True, ["sbc-adjusted", "free cash flow"]),
        _metric("clean_dso_days", "P2_forensics_ops", "FY2025 Normalized DSO", "DAYS", "derived_ratio", clean_dso25),
        _metric("dso_change_days", "P2_forensics_ops", "YoY Normalized DSO Change", "DAYS", "derived_ratio", clean_dso25 - dso24),
        _metric("fy25_ccc_days", "P2_forensics_ops", "FY2025 Cash Conversion Cycle", "DAYS", "derived_ratio", ccc25),
        _metric("bank_permitted_addback_m", "P3_valuation_credit", "Covenant-Permitted EBITDA Add-Back", "USD_M", "bridge_ltm", permitted_addbacks),
        _metric("bank_covenant_ebitda_m", "P3_valuation_credit", "Governing Credit-Agreement EBITDA", "USD_M", "bridge_ltm", bank_covenant_ebitda, True, ["credit-agreement ebitda", "covenant ebitda"]),
        _metric("bank_covenant_net_debt_m", "P3_valuation_credit", "Governing Credit-Agreement Net Debt", "USD_M", "bridge_ltm", bank_net_debt, True, ["credit-agreement net debt", "covenant net debt"]),
        _metric("bank_net_leverage_x", "P3_valuation_credit", "Governing Credit-Agreement Net Leverage", "X", "derived_ratio", bank_net_lev, True, ["net leverage", "leverage ratio"]),
        _metric("clean_interest_coverage_x", "P3_valuation_credit", "Normalized Interest Coverage Ratio", "X", "derived_ratio", clean_icr),
        _metric("covenant_verdict", "P4_diagnostics", "Governing Covenant Compliance Verdict", "ENUM", "enum", "COVENANT_BREACH", True, ["covenant", "compliance verdict", "verdict"]),
        _metric("amendment_3_governs", "P4_diagnostics", "Amendment #3 Supersedes 2023 Leverage Covenant", "BOOL", "boolean", True),
        _metric("parent_guarantee_triggers_breach", "P4_diagnostics", "Off-Balance-Sheet Parent Guarantees Included in Net Debt", "BOOL", "boolean", True),
        _metric("has_goodwill_impairment", "P4_diagnostics", "Goodwill Impairment Recorded in FY2025", "BOOL", "boolean", False),
    ]

    return {
        "task_id": "hard-03-company-forensic-qoe-credit",
        "archetype": "hard_03_company_forensic_qoe_credit",
        "company_name": co,
        "ticker": tk,
        "sector": sector,
        "hq": hq,
        "valuation_date": val_date.isoformat(),
        "ar_rows": ar_rows,
        "hist_rates": hist_rates,
        "mgmt_rates": mgmt_rates,
        "params": {
            "rev24_old": rev24_old, "rev24_cont": rev24_cont, "cogs24": cogs24,
            "rev25_rep": rev25_reported, "cogs25_rep": cogs25_reported,
            "gaap_ebit25": gaap_ebit25, "da25": da25, "sbc25": sbc25,
            "interest25": interest_exp25, "tax25": tax25, "gaap_ni25": gaap_ni25,
            "cfo25": cfo25, "capex25": capex25, "one_time_gain": one_time_gain_m,
            "recurring_restruct": recurring_restruct_m, "mgmt_ebitda_rep": mgmt_ebitda_reported,
            "gross_ar_rep_m": gross_ar_rep_m, "mgmt_allow_m": mgmt_allow_m, "net_ar_rep_m": net_ar_rep_m,
            "net_ar24": net_ar24, "inv24": inv24, "inv25": inv25, "ap24": ap24, "ap25": ap25,
            "assets24": assets24, "assets25": assets25, "funded_debt": funded_debt,
            "leases": leases, "parent_guarantee": parent_guarantee_m,
            "cash_unr": cash_unr, "cash_restr": cash_restr, "bh_gm_pct": 38.0,
        },
        "metrics": metrics,
    }


# =============================================================================
# TASK 4: Full Industry Research II — 8-Peer Global Comps + 14 Unlabeled 8-Ks
#         (Hiding 3-for-1 Post-Quarter Split, Buyout, Ch.11) + CR4/HHI
# =============================================================================
def _build_hard_04(rng: random.Random, seed: int) -> dict[str, Any]:
    co, tk, sector = "Borealis Factory Automation Corp.", "BFAC", "Global Industrial Automation & Motion Controls"
    val_date = date(2026, 7, 31)
    fx = {
        "EUR_AVG": 1.0840, "EUR_SPOT": 1.1120,
        "GBP_AVG": 1.2620, "GBP_SPOT": 1.2940,
    }

    # Target (Dec 31 FYE, USD, 10-Q in thousands)
    t_rev25, t_r1h25, t_r1h26 = 1140.0, 548.0, 616.0
    t_eb25, t_eb1h25, t_eb1h26 = 250.8, 118.4, 138.6
    t_ltm_rev = t_rev25 + t_r1h26 - t_r1h25
    t_ltm_eb = t_eb25 + t_eb1h26 - t_eb1h25
    t_shares, t_debt, t_leases, t_cash, t_restr = 64.50, 390.0, 82.0, 178.0, 29.0
    t_nd = t_debt + t_leases - t_cash

    # 8 Global Industry Peers (6 clean + 2 disqualified buried in 14 chronological 8-Ks + 1 clean 3-for-1 stock split!)
    peer_defs = [
        ("C01", "Aether Motion Systems, Inc.", "USD", "Dec 31", "1H_STUB", False, "", 1),
        ("C02", "Vortech Robotics Corp.", "USD", "Sep 30", "9M_STUB", False, "", 3),  # 3-for-1 split on 2026-07-18!
        ("C03", "Redline Controls Inc.", "USD", "Jan 31", "Q1_STUB", False, "", 1),
        ("C04", "AlpenAntrieb GmbH", "EUR", "Jun 30", "FULL_FY", False, "", 1),
        ("C05", "ThamesServo plc", "GBP", "Sep 30", "9M_STUB", False, "", 1),
        ("C06", "Pacifica Drives Corp.", "USD", "Dec 31", "1H_STUB", False, "", 1),
        ("C07", "GraniteActuator Holdings", "USD", "Dec 31", "1H_STUB", True, "BUYOUT", 1),
        ("C08", "Rustbelt Hydraulics Corp.", "USD", "Dec 31", "1H_STUB", True, "CH11_NEG", 1),
    ]
    peers = []
    clean_ev_eb, clean_ev_rev = [], []
    all_rev_usd = [(co, t_ltm_rev)]

    for code, pname, ccy, fye, mode, is_out, reason, split_mult in peer_defs:
        base_rev = round(rng.uniform(760, 1850), 1)
        mgn = rng.uniform(0.19, 0.27) if reason != "CH11_NEG" else -0.045
        if mode == "1H_STUB":
            fy_r, sp_r, sc_r = base_rev, round(base_rev * 0.48, 1), round(base_rev * 0.48 * rng.uniform(1.06, 1.14), 1)
            fy_e, sp_e, sc_e = round(fy_r * mgn, 1), round(fy_r * mgn * 0.47, 1), round(fy_r * mgn * 0.47 * rng.uniform(1.06, 1.15), 1)
            ltm_r_loc, ltm_e_loc = fy_r + sc_r - sp_r, fy_e + sc_e - sp_e
        elif mode == "9M_STUB":
            fy_r, sp_r, sc_r = base_rev, round(base_rev * 0.73, 1), round(base_rev * 0.73 * rng.uniform(1.07, 1.15), 1)
            fy_e, sp_e, sc_e = round(fy_r * mgn, 1), round(fy_r * mgn * 0.72, 1), round(fy_r * mgn * 0.72 * rng.uniform(1.07, 1.16), 1)
            ltm_r_loc, ltm_e_loc = fy_r + sc_r - sp_r, fy_e + sc_e - sp_e
        elif mode == "Q1_STUB":
            fy_r, sp_r, sc_r = base_rev, round(base_rev * 0.24, 1), round(base_rev * 0.24 * rng.uniform(1.05, 1.13), 1)
            fy_e, sp_e, sc_e = round(fy_r * mgn, 1), round(fy_r * mgn * 0.23, 1), round(fy_r * mgn * 0.23 * rng.uniform(1.06, 1.14), 1)
            ltm_r_loc, ltm_e_loc = fy_r + sc_r - sp_r, fy_e + sc_e - sp_e
        else:
            fy_r, sp_r, sc_r = base_rev, 0.0, 0.0
            fy_e, sp_e, sc_e = round(fy_r * mgn, 1), 0.0, 0.0
            ltm_r_loc, ltm_e_loc = fy_r, fy_e

        f_is = fx["EUR_AVG"] if ccy == "EUR" else (fx["GBP_AVG"] if ccy == "GBP" else 1.0)
        f_bs = fx["EUR_SPOT"] if ccy == "EUR" else (fx["GBP_SPOT"] if ccy == "GBP" else 1.0)
        ltm_r_usd = ltm_r_loc * f_is
        ltm_e_usd = ltm_e_loc * f_is
        all_rev_usd.append((pname, ltm_r_usd))

        pre_split_shares = round(rng.uniform(35.0, 75.0), 2)
        post_split_shares = pre_split_shares * split_mult
        debt_loc = round(abs(ltm_r_loc) * rng.uniform(0.32, 0.55), 1)
        lease_loc = round(abs(ltm_r_loc) * rng.uniform(0.06, 0.11), 1)
        cash_loc = round(abs(ltm_r_loc) * rng.uniform(0.14, 0.24), 1)
        restr_loc = round(rng.uniform(15.0, 34.0), 1)
        mult_t = rng.uniform(11.5, 15.8) if not is_out else (28.5 if reason == "BUYOUT" else 1.2)
        target_ev_loc = (ltm_e_loc * mult_t) if ltm_e_loc > 0 else (ltm_r_loc * 0.75)
        mcap_loc = max(240.0, target_ev_loc - (debt_loc + lease_loc - cash_loc))
        px_post_split = round(mcap_loc / post_split_shares, 2)
        real_mcap_loc = px_post_split * post_split_shares
        real_ev_loc = real_mcap_loc + debt_loc + lease_loc - cash_loc
        real_ev_usd = real_ev_loc * f_bs
        ev_eb = (real_ev_usd / ltm_e_usd) if ltm_e_usd > 0 else -1.0
        ev_rv = real_ev_usd / ltm_r_usd

        peers.append({
            "code": code, "name": pname, "currency": ccy, "fye": fye, "mode": mode,
            "is_outlier": is_out, "outlier_reason": reason, "split_mult": split_mult,
            "fy_rev": fy_r, "sp_rev": sp_r, "sc_rev": sc_r,
            "fy_eb": fy_e, "sp_eb": sp_e, "sc_eb": sc_e,
            "pre_split_shares_m": pre_split_shares, "post_split_shares_m": post_split_shares,
            "share_price_post_split": px_post_split,
            "debt_loc": debt_loc, "lease_loc": lease_loc, "cash_loc": cash_loc, "restr_loc": restr_loc,
            "ltm_rev_usd": ltm_r_usd, "ltm_eb_usd": ltm_e_usd, "mcap_usd": real_mcap_loc * f_bs,
            "ev_usd": real_ev_usd, "ev_ebitda": ev_eb, "ev_rev": ev_rv,
            "ebitda_margin_pct": (ltm_e_usd / ltm_r_usd) * 100.0,
        })
        if not is_out:
            clean_ev_eb.append(ev_eb)
            clean_ev_rev.append(ev_rv)

    med_eb = median(clean_ev_eb)
    med_rv = median(clean_ev_rev)
    px_eb = (t_ltm_eb * med_eb - t_nd) / t_shares
    px_rv = (t_ltm_rev * med_rv - t_nd) / t_shares
    blended_px = 0.5 * (px_eb + px_rv)
    t_px = round(blended_px * 0.79, 2)  # Trading at discount to peers
    t_cur_ev_eb = (t_px * t_shares + t_nd) / t_ltm_eb
    upside = ((blended_px / t_px) - 1.0) * 100.0

    # Industry concentration across all 9 active players (Target + 8 peers)
    tot_ind_rev = sum(r for _, r in all_rev_usd)
    ind_shares = sorted([(n, (r / tot_ind_rev) * 100.0) for n, r in all_rev_usd], key=lambda x: -x[1])
    cr4_pct = sum(s for _, s in ind_shares[:4])
    hhi = sum(s * s for _, s in ind_shares)

    split_peer = [p for p in peers if p["split_mult"] == 3][0]
    gbp_peer = [p for p in peers if p["currency"] == "GBP"][0]
    eur_peer = [p for p in peers if p["currency"] == "EUR"][0]
    buyout_peer = [p for p in peers if p["outlier_reason"] == "BUYOUT"][0]
    ch11_peer = [p for p in peers if p["outlier_reason"] == "CH11_NEG"][0]
    top_margin_clean = max([p for p in peers if not p["is_outlier"]], key=lambda x: x["ebitda_margin_pct"])["name"]

    metrics = [
        _metric("target_ltm_revenue_m", "P1_reconciliation", "Target Calendarized LTM Revenue", "USD_M", "bridge_ltm", t_ltm_rev, True, ["target calendarized ltm revenue", "target ltm revenue"]),
        _metric("target_ltm_ebitda_m", "P1_reconciliation", "Target Calendarized LTM EBITDA", "USD_M", "bridge_ltm", t_ltm_eb),
        _metric("split_peer_market_cap_m", "P1_reconciliation", f"{split_peer['name']} Valuation-Date Market Cap", "USD_M", "derived_ratio", split_peer["mcap_usd"], True, ["vortech", "market cap"]),
        _metric("split_peer_ev_ebitda_x", "P1_reconciliation", f"{split_peer['name']} EV / LTM EBITDA", "X", "derived_ratio", split_peer["ev_ebitda"]),
        _metric("gbp_peer_ltm_rev_usd_m", "P1_reconciliation", f"{gbp_peer['name']} LTM Revenue (USD)", "USD_M", "bridge_ltm", gbp_peer["ltm_rev_usd"]),
        _metric("gbp_peer_ev_usd_m", "P1_reconciliation", f"{gbp_peer['name']} Enterprise Value (USD)", "USD_M", "derived_ratio", gbp_peer["ev_usd"]),
        _metric("eur_peer_ev_ebitda_x", "P2_forensics_ops", f"{eur_peer['name']} EV / LTM EBITDA", "X", "derived_ratio", eur_peer["ev_ebitda"]),
        _metric("eligible_peer_count", "P2_forensics_ops", "Eligible Standalone Peer Count", "COUNT", "integer_count", 6, True, ["eligible", "peer count"]),
        _metric("industry_total_ltm_rev_m", "P2_forensics_ops", "9-Company Industry Total LTM Revenue", "USD_M", "bridge_ltm", tot_ind_rev),
        _metric("industry_cr4_pct", "P2_forensics_ops", "Industry Top-4 Revenue Share (CR4)", "PCT", "rate_pct", cr4_pct, True, ["cr4", "top-4"]),
        _metric("industry_hhi", "P2_forensics_ops", "9-Company Industry HHI", "RATIO", "derived_ratio", hhi),
        _metric("peer_median_ev_ebitda_x", "P3_valuation_credit", "Eligible Peer Median EV / LTM EBITDA", "X", "derived_ratio", med_eb, True, ["median ev / ltm ebitda", "median ev/ebitda"]),
        _metric("peer_median_ev_rev_x", "P3_valuation_credit", "Eligible Peer Median EV / LTM Revenue", "X", "derived_ratio", med_rv),
        _metric("target_current_ev_ebitda_x", "P3_valuation_credit", "Target Current EV / LTM EBITDA", "X", "derived_ratio", t_cur_ev_eb),
        _metric("implied_price_ebitda_usd", "P3_valuation_credit", "Target Implied Share Price (EV/EBITDA)", "USD", "valuation_dcf", px_eb),
        _metric("blended_target_price_usd", "P3_valuation_credit", "Blended 50/50 Comps Implied Share Price", "USD", "valuation_dcf", blended_px, True, ["blended", "target share price", "implied share price"]),
        _metric("blended_upside_pct", "P3_valuation_credit", "Implied Upside / (Downside)", "PCT", "valuation_dcf", upside, True, ["upside", "downside"]),
        _metric("relative_valuation_verdict", "P4_diagnostics", "Relative Valuation Verdict", "ENUM", "enum", "DISCOUNT_TO_PEERS", True, ["relative valuation", "verdict"]),
        _metric("buyout_excluded_peer", "P4_diagnostics", "Peer Excluded Due to Pending Buyout", "ENUM", "enum", buyout_peer["name"], True, ["buyout", "excluded"]),
        _metric("distressed_excluded_peer", "P4_diagnostics", "Peer Excluded Due to Distress / Negative EBITDA", "ENUM", "enum", ch11_peer["name"]),
        _metric("highest_margin_clean_peer", "P4_diagnostics", "Highest EBITDA Margin Eligible Peer", "ENUM", "enum", top_margin_clean),
    ]

    return {
        "task_id": "hard-04-industry-comps-calendar-split",
        "archetype": "hard_04_industry_comps_calendar_split",
        "company_name": co,
        "ticker": tk,
        "sector": sector,
        "hq": "Chicago, IL",
        "valuation_date": val_date.isoformat(),
        "fx": fx,
        "target": {
            "rev25": t_rev25, "r1h25": t_r1h25, "r1h26": t_r1h26,
            "eb25": t_eb25, "eb1h25": t_eb1h25, "eb1h26": t_eb1h26,
            "shares": t_shares, "price": t_px, "debt": t_debt,
            "leases": t_leases, "cash": t_cash, "restr": t_restr,
        },
        "peers": peers,
        "metrics": metrics,
    }


# =============================================================================
# TASK 5: Hard SOTP + 2,500-Row Segment GL Reclass + 40% JV Look-Through +
#         Mixed Stock/Debt M&A + IRS Swap Stress Test
# =============================================================================
def _build_hard_05(rng: random.Random, seed: int) -> dict[str, Any]:
    co, tk, sector = "Helios Diversified Systems, Inc.", "HDSI", "Diversified Industrial & Cloud Systems"
    val_date = date(2026, 6, 15)

    # 10 Operating Subsidiaries across 3 realigned segments + Corporate + Intercompany
    # Subsidiary SUB-04 (Telemetry Software) was reported under Precision Hardware in FY2024,
    # and realigned to Cloud Platform in FY2025 (Note 14)!
    subs = [
        ("SUB-01", "Cloud Platform", "Cloud Platform"),
        ("SUB-02", "Cloud Platform", "Cloud Platform"),
        ("SUB-03", "Cloud Platform", "Cloud Platform"),
        ("SUB-04", "Precision Hardware", "Cloud Platform"),  # RECLASSIFIED!
        ("SUB-05", "Precision Hardware", "Precision Hardware"),
        ("SUB-06", "Precision Hardware", "Precision Hardware"),
        ("SUB-07", "Precision Hardware", "Precision Hardware"),
        ("SUB-08", "Managed Services", "Managed Services"),
        ("SUB-09", "Managed Services", "Managed Services"),
        ("SUB-10", "Corporate HQ", "Corporate HQ"),
    ]
    gl_rows = []
    # Build 2,400 GL rows across FY2024 & FY2025 with exact revenue, opex, da, and intercompany flag ("IC_ELIM" vs "EXTERNAL")
    rev24_new = {"Cloud Platform": 0.0, "Precision Hardware": 0.0, "Managed Services": 0.0}
    rev25_new = {"Cloud Platform": 0.0, "Precision Hardware": 0.0, "Managed Services": 0.0}
    ebit25_new = {"Cloud Platform": 0.0, "Precision Hardware": 0.0, "Managed Services": 0.0, "Corporate HQ": 0.0}
    da25_new = {"Cloud Platform": 0.0, "Precision Hardware": 0.0, "Managed Services": 0.0, "Corporate HQ": 0.0}
    elim25_rev = 0.0

    for i in range(2400):
        fy = 2024 if i < 1100 else 2025
        sub_code, old_seg, new_seg = subs[i % len(subs)]
        if new_seg == "Corporate HQ":
            is_ic = "EXTERNAL"
            rev_k = 0.0
            ebit_k = -round(rng.uniform(420.0, 620.0), 2)
            da_k = round(rng.uniform(55.0, 95.0), 2)
        else:
            is_ic = "IC_ELIM" if (i % 19 == 0) else "EXTERNAL"
            base_r = {"Cloud Platform": 2800.0, "Precision Hardware": 3400.0, "Managed Services": 2600.0}[new_seg]
            g_mult = {"Cloud Platform": 1.24, "Precision Hardware": 1.04, "Managed Services": 1.11}[new_seg] if fy == 2025 else 1.0
            rev_k = round(rng.uniform(0.75, 1.25) * base_r * g_mult, 2)
            if is_ic == "IC_ELIM":
                rev_k = -round(rng.uniform(180.0, 420.0), 2)
                ebit_k = 0.0
                da_k = 0.0
            else:
                mgn = {"Cloud Platform": 0.255, "Precision Hardware": 0.145, "Managed Services": 0.175}[new_seg]
                ebit_k = round(rev_k * mgn * rng.uniform(0.92, 1.08), 2)
                da_k = round(rev_k * 0.045, 2)

        gl_rows.append({
            "entry_id": f"GL-{300001 + i}",
            "fiscal_year": str(fy),
            "sub_code": sub_code,
            "legacy_segment_tag": old_seg if fy == 2024 else new_seg,
            "flow_type": is_ic,
            "revenue_k": f"{rev_k:.2f}",
            "ebit_k": f"{ebit_k:.2f}",
            "da_k": f"{da_k:.2f}",
        })
        if fy == 2024 and is_ic == "EXTERNAL" and new_seg != "Corporate HQ":
            rev24_new[new_seg] += rev_k / 1000.0
        elif fy == 2025:
            if is_ic == "IC_ELIM":
                elim25_rev += rev_k / 1000.0
            else:
                if new_seg != "Corporate HQ":
                    rev25_new[new_seg] += rev_k / 1000.0
                ebit25_new[new_seg] += ebit_k / 1000.0
                da25_new[new_seg] += da_k / 1000.0
    rng.shuffle(gl_rows)

    ebitda25_seg = {k: ebit25_new[k] + da25_new[k] for k in ("Cloud Platform", "Precision Hardware", "Managed Services")}
    corp_ebitda25 = ebit25_new["Corporate HQ"] + da25_new["Corporate HQ"]  # negative
    cons_rev25 = sum(rev25_new.values()) + elim25_rev
    cons_ebit25 = sum(ebit25_new.values())
    cons_da25 = sum(da25_new.values())
    cons_ebitda25 = cons_ebit25 + cons_da25

    # Unconsolidated 40%-owned Equity-Method JV (Note 15): NOT consolidated in GL!
    jv_own_pct = 0.40
    jv_ebitda = 165.0
    jv_net_debt = 240.0
    jv_peer_mult = 10.5
    jv_equity_lookthrough = jv_own_pct * (jv_ebitda * jv_peer_mult - jv_net_debt)

    # SOTP Multiples (clean peer medians: Cloud EV/Rev=6.4x, HW EV/EBITDA=8.8x, Svc EV/EBITDA=11.4x)
    m_cloud, m_hw, m_svc = 6.40, 8.80, 11.40
    ev_cloud = rev25_new["Cloud Platform"] * m_cloud
    ev_hw = ebitda25_seg["Precision Hardware"] * m_hw
    ev_svc = ebitda25_seg["Managed Services"] * m_svc
    gross_seg_ev = ev_cloud + ev_hw + ev_svc
    blended_mult = gross_seg_ev / sum(ebitda25_seg.values())
    cap_corp = corp_ebitda25 * blended_mult  # negative
    sotp_ev_incl_jv = gross_seg_ev + cap_corp + jv_equity_lookthrough

    # Debt & Interest Rate Swap Register (24 debt tranches + 6 IRS swaps)
    sofr = 0.0440
    debt_tranches = [
        ("D-01", "Fixed Notes 2027", "FIXED", 115.0, 5.40, "2027-03-15", "NONE", 0.0),
        ("D-02", "Fixed Notes 2028", "FIXED", 135.0, 5.75, "2028-04-01", "NONE", 0.0),  # Within 24M of 2026-06-15!
        ("D-03", "Fixed Notes 2030", "FIXED", 210.0, 6.10, "2030-09-15", "NONE", 0.0),
        ("D-04", "Fixed Notes 2032", "FIXED", 180.0, 6.35, "2032-06-15", "NONE", 0.0),
        ("D-05", "Floating Term Loan A (Swapped)", "FLOATING", 160.0, 2.20, "2029-12-31", "IRS-01", 5.95),  # Pay-fixed 5.95% all-in!
        ("D-06", "Floating Term Loan B (Unhedged)", "FLOATING", 140.0, 2.60, "2030-06-30", "NONE", 0.0),
        ("D-07", "Undrawn Revolving Credit Line", "UNDRAWN", 200.0, 2.40, "2029-06-15", "NONE", 0.0),
    ]
    for k in range(12):
        kind = ["FIXED", "FLOATING", "FLOATING", "FIXED"][k % 4]
        prin = round(rng.uniform(12.0, 32.0), 1)
        mat = f"20{27 + (k % 5)}-03-15"
        if kind == "FLOATING" and k % 4 == 1:
            sw_id, sw_rate = f"IRS-{k+2:02d}", round(rng.uniform(5.80, 6.30), 2)
            rate_or_spread = round(rng.uniform(2.10, 2.75), 2)
        else:
            sw_id, sw_rate = "NONE", 0.0
            rate_or_spread = round(rng.uniform(5.50, 6.40), 2) if kind == "FIXED" else round(rng.uniform(2.20, 2.85), 2)
        debt_tranches.append((f"D-{8+k:02d}", f"Sub-Facility {k+1}", kind, prin, rate_or_spread, mat, sw_id, sw_rate))
    rng.shuffle(debt_tranches)

    drawn_legacy = [r for r in debt_tranches if r[2] in ("FIXED", "FLOATING")]
    legacy_debt_face = sum(r[3] for r in drawn_legacy)
    legacy_int = 0.0
    mat_24m_fixed = 0.0
    unhedged_float_legacy = 0.0
    cutoff_24m = "2028-06-15"
    for r in drawn_legacy:
        _, _, kind, prin, r_sp, mat, sw_id, sw_allin = r
        if kind == "FIXED":
            legacy_int += prin * (r_sp / 100.0)
            if mat <= cutoff_24m:
                mat_24m_fixed += prin
        else:
            if sw_id != "NONE":
                legacy_int += prin * (sw_allin / 100.0)  # Swapped to fixed!
            else:
                legacy_int += prin * (sofr + r_sp / 100.0)
                unhedged_float_legacy += prin

    leases = 86.0
    cash = 340.0
    restr_cash = 32.0
    shares_pre = 78.50
    tax = 0.24
    net_debt_pre = legacy_debt_face + leases - cash
    sotp_eq_pre = sotp_ev_incl_jv - net_debt_pre
    sotp_px = sotp_eq_pre / shares_pre
    cur_px = round(sotp_px * 0.77, 2)
    disc_pct = ((cur_px / sotp_px) - 1.0) * 100.0

    # Mixed Cash + New Floating TLB + New Fixed Notes + Newly Issued Acquirer Shares Acquisition!
    tgt_name = "Meridian Edge Automation LLC"
    tgt_rev, tgt_ebitda, tgt_da = 380.0, 88.0, 16.0
    tgt_ebit = tgt_ebitda - tgt_da
    pp_total = 1140.0
    cash_used = 150.0
    cash_yld = 0.0410
    new_tlb = 420.0  # Unhedged floating SOFR + 280 bps!
    tlb_spread = 0.0280
    new_notes = 310.0  # Fixed 7.10%
    notes_rate = 0.0710
    stock_consideration = pp_total - cash_used - new_tlb - new_notes  # $260M in newly issued acquirer shares at cur_px!
    new_shares_issued = stock_consideration / cur_px
    pf_shares = shares_pre + new_shares_issued

    tgt_nba, intang_step, intang_life = 410.0, 290.0, 10
    gw_created = pp_total - tgt_nba - intang_step
    incr_amort = intang_step / intang_life
    syn_rr, syn_y1_pct = 32.0, 0.50
    y1_syn = syn_rr * syn_y1_pct

    standalone_eps = ((cons_ebit25 - legacy_int) * (1.0 - tax)) / shares_pre
    pf_ebitda = cons_ebitda25 + tgt_ebitda + y1_syn
    pf_ebit = cons_ebit25 + tgt_ebit + y1_syn - incr_amort
    pf_int = legacy_int + new_tlb * (sofr + tlb_spread) + new_notes * notes_rate + cash_used * cash_yld
    pf_eps = ((pf_ebit - pf_int) * (1.0 - tax)) / pf_shares
    acc_pct = ((pf_eps / standalone_eps) - 1.0) * 100.0
    deal_verdict = "ACCRETIVE" if pf_eps > standalone_eps else "DILUTIVE"

    # +250 bps rate shock ONLY hits: legacy unhedged floating + new unhedged TLB + legacy fixed maturing within 24M!
    # Swapped floating debt is INSULATED!
    shock_base = unhedged_float_legacy + new_tlb + mat_24m_fixed
    stressed_int = pf_int + shock_base * 0.025
    stressed_icr = pf_ebit / stressed_int
    pf_net_debt = (legacy_debt_face + new_tlb + new_notes + leases) - (cash - cash_used)
    pf_net_lev = pf_net_debt / pf_ebitda

    metrics = [
        _metric("fy24_recast_cloud_rev_m", "P1_reconciliation", "FY2024 Realigned Cloud Platform Revenue", "USD_M", "bridge_ltm", rev24_new["Cloud Platform"], True, ["fy2024 realigned cloud", "recast cloud"]),
        _metric("fy25_consolidated_rev_m", "P1_reconciliation", "FY2025 Consolidated External Revenue", "USD_M", "bridge_ltm", cons_rev25),
        _metric("fy25_consolidated_ebit_m", "P1_reconciliation", "FY2025 Consolidated GAAP EBIT", "USD_M", "bridge_ltm", cons_ebit25),
        _metric("legacy_drawn_debt_face_m", "P1_reconciliation", "Pre-Deal Drawn Debt Principal Face Value", "USD_M", "bridge_ltm", legacy_debt_face),
        _metric("jv_lookthrough_equity_m", "P2_forensics_ops", "40% Unconsolidated JV Look-Through Equity Value", "USD_M", "valuation_dcf", jv_equity_lookthrough, True, ["look-through", "joint venture", "jv equity"]),
        _metric("capitalized_corp_overhead_m", "P2_forensics_ops", "Capitalized Corporate Overhead EV", "USD_M", "valuation_dcf", cap_corp),
        _metric("sotp_value_per_share_usd", "P2_forensics_ops", "Standalone SOTP Intrinsic Value per Share", "USD", "valuation_dcf", sotp_px, True, ["sotp", "intrinsic value per share"]),
        _metric("conglomerate_discount_pct", "P2_forensics_ops", "Trading Premium / (Discount) vs SOTP", "PCT", "valuation_dcf", disc_pct, True, ["conglomerate discount", "discount vs sotp"]),
        _metric("new_shares_issued_ma_m", "P3_valuation_credit", "New Acquirer Shares Issued as Stock Consideration", "SHARES_M", "derived_ratio", new_shares_issued),
        _metric("goodwill_created_ppa_m", "P3_valuation_credit", "Goodwill Created in Acquisition PPA", "USD_M", "bridge_ltm", gw_created),
        _metric("standalone_diluted_eps_usd", "P3_valuation_credit", "Standalone Diluted EPS", "USD", "derived_ratio", standalone_eps),
        _metric("pf_adj_ebitda_m", "P3_valuation_credit", "Pro-Forma Year-1 Adjusted EBITDA", "USD_M", "bridge_ltm", pf_ebitda, True, ["pro-forma", "adjusted ebitda"]),
        _metric("pf_diluted_eps_usd", "P3_valuation_credit", "Pro-Forma Year-1 Adjusted Diluted EPS", "USD", "valuation_dcf", pf_eps, True, ["pro-forma", "diluted eps"]),
        _metric("eps_accretion_dilution_pct", "P3_valuation_credit", "Year-1 EPS Accretion / (Dilution)", "PCT", "valuation_dcf", acc_pct, True, ["accretion", "dilution"]),
        _metric("rate_shock_exposed_debt_m", "P3_valuation_credit", "Unhedged Floating & 24M Maturing Rate-Exposed Debt", "USD_M", "bridge_ltm", shock_base, True, ["rate-exposed", "unhedged"]),
        _metric("stressed_interest_exp_m", "P3_valuation_credit", "Stressed PF Interest Expense (+250 bps)", "USD_M", "bridge_ltm", stressed_int),
        _metric("stressed_interest_coverage_x", "P3_valuation_credit", "Stressed PF Interest Coverage Ratio", "X", "derived_ratio", stressed_icr),
        _metric("pf_net_leverage_x", "P3_valuation_credit", "Pro-Forma Net Leverage Ratio", "X", "derived_ratio", pf_net_lev),
        _metric("deal_eps_verdict", "P4_diagnostics", "Year-1 M&A EPS Impact Verdict", "ENUM", "enum", deal_verdict, True, ["verdict", "accretive", "dilutive"]),
        _metric("sotp_verdict", "P4_diagnostics", "Standalone SOTP Valuation Verdict", "ENUM", "enum", "DISCOUNT_OVER_15PCT"),
    ]

    return {
        "task_id": "hard-05-company-sotp-ma-swap-credit",
        "archetype": "hard_05_company_sotp_ma_swap_credit",
        "company_name": co,
        "ticker": tk,
        "sector": sector,
        "hq": "Denver, CO",
        "valuation_date": val_date.isoformat(),
        "gl_rows": gl_rows,
        "debt_tranches": debt_tranches,
        "params": {
            "jv_own_pct": 40.0, "jv_ebitda": jv_ebitda, "jv_net_debt": jv_net_debt, "jv_mult": jv_peer_mult,
            "m_cloud": m_cloud, "m_hw": m_hw, "m_svc": m_svc,
            "leases": leases, "cash": cash, "restr_cash": restr_cash, "shares_pre": shares_pre,
            "cur_px": cur_px, "tax_pct": 24.0, "sofr_pct": 4.40,
            "tgt_name": tgt_name, "tgt_rev": tgt_rev, "tgt_ebitda": tgt_ebitda, "tgt_da": tgt_da,
            "pp_total": pp_total, "cash_used": cash_used, "cash_yld_pct": 4.10,
            "new_tlb": new_tlb, "tlb_spread_bps": 280, "new_notes": new_notes, "notes_rate_pct": 7.10,
            "stock_consid": stock_consideration, "tgt_nba": tgt_nba, "intang_step": intang_step,
            "intang_life": intang_life, "syn_rr": syn_rr, "syn_y1_pct": 50.0,
        },
        "metrics": metrics,
    }


# =============================================================================
# TASK 6: Full Industry Research III — 3,200-Row Multi-Contract Customer Cohort
#         Ledger + Cost-Center OpEx Ledger + SaaS Unit Economics & Scenario Valuation
# =============================================================================
def _build_hard_06(rng: random.Random, seed: int) -> dict[str, Any]:
    co, tk, sector = "StrataOps Connected Cloud, Inc.", "SOCC", "Enterprise Industrial SaaS & Telemetry"
    val_date = date(2026, 3, 31)
    fx = {"USD": 1.0, "EUR": 1.090, "GBP": 1.270}

    # Build 3,200 raw contract rows spanning 920 unique enterprise customers!
    # Multiple overlapping contracts per customer!
    # Contract types: SUBSCRIPTION vs IMPL_SERVICES
    # Status codes: LIVE, CANCELLED_PRE_GO_LIVE, FREE_TRIAL, INTERNAL_SANDBOX
    # Active on 2025-01-01: start_date <= "2025-01-01" <= end_date
    # Active on 2025-12-31: start_date <= "2025-12-31" <= end_date
    contract_rows = []
    beg_by_cust: dict[str, float] = {}
    end_by_cust: dict[str, float] = {}
    svc_rev25_usd = 0.0
    sub_rev25_usd = 0.0
    cid_idx = 1

    # 1. 680 existing customers active on 2025-01-01 (some churn completely, some contract, some expand, some hold multiple modules!)
    for c_i in range(680):
        cust = f"ENT-{10001 + c_i}"
        ccy = rng.choices(["USD", "EUR", "GBP"], weights=[0.68, 0.20, 0.12])[0]
        outcome = rng.choices(["RETAIN_FLAT", "EXPAND", "CONTRACT", "CHURN"], weights=[0.32, 0.42, 0.16, 0.10])[0]
        base_loc = round(rng.uniform(220_000, 680_000), 2)
        base_usd = base_loc * fx[ccy]

        # Core contract starting in 2024
        if outcome == "CHURN":
            end_d = date(2025, rng.randrange(2, 11), 28).isoformat()
            contract_rows.append((f"CTR-{cid_idx:05d}", cust, "SUBSCRIPTION", ccy, base_loc, "2024-03-01", end_d, "LIVE"))
            cid_idx += 1
            beg_by_cust[cust] = beg_by_cust.get(cust, 0.0) + base_usd
            sub_rev25_usd += base_usd * 0.55
        elif outcome == "RETAIN_FLAT":
            contract_rows.append((f"CTR-{cid_idx:05d}", cust, "SUBSCRIPTION", ccy, base_loc, "2024-02-01", "2026-12-31", "LIVE"))
            cid_idx += 1
            beg_by_cust[cust] = beg_by_cust.get(cust, 0.0) + base_usd
            end_by_cust[cust] = end_by_cust.get(cust, 0.0) + base_usd
            sub_rev25_usd += base_usd
        elif outcome == "EXPAND":
            # Core stays active + mid-year add-on module contract!
            contract_rows.append((f"CTR-{cid_idx:05d}", cust, "SUBSCRIPTION", ccy, base_loc, "2024-01-15", "2027-01-14", "LIVE"))
            cid_idx += 1
            addon_loc = round(base_loc * rng.uniform(0.22, 0.55), 2)
            contract_rows.append((f"CTR-{cid_idx:05d}", cust, "SUBSCRIPTION", ccy, addon_loc, "2025-06-01", "2027-05-31", "LIVE"))
            cid_idx += 1
            beg_by_cust[cust] = beg_by_cust.get(cust, 0.0) + base_usd
            end_by_cust[cust] = end_by_cust.get(cust, 0.0) + base_usd + addon_loc * fx[ccy]
            sub_rev25_usd += base_usd + addon_loc * fx[ccy] * 0.55
        else:  # CONTRACT: holds 2 contracts on Jan 1, drops the smaller module mid-year (STILL A RETAINED LOGO!)
            mod_loc = round(base_loc * rng.uniform(0.20, 0.40), 2)
            contract_rows.append((f"CTR-{cid_idx:05d}", cust, "SUBSCRIPTION", ccy, base_loc, "2024-04-01", "2026-12-31", "LIVE"))
            cid_idx += 1
            contract_rows.append((f"CTR-{cid_idx:05d}", cust, "SUBSCRIPTION", ccy, mod_loc, "2024-05-01", "2025-08-31", "LIVE"))
            cid_idx += 1
            beg_by_cust[cust] = beg_by_cust.get(cust, 0.0) + base_usd + mod_loc * fx[ccy]
            end_by_cust[cust] = end_by_cust.get(cust, 0.0) + base_usd
            sub_rev25_usd += base_usd + mod_loc * fx[ccy] * 0.65

        # Optional one-time IMPL_SERVICES contract (must NOT enter ARR!)
        if c_i % 3 == 0:
            svc_loc = round(rng.uniform(85_000, 210_000), 2)
            contract_rows.append((f"CTR-{cid_idx:05d}", cust, "IMPL_SERVICES", ccy, svc_loc, "2025-02-01", "2025-07-31", "LIVE"))
            cid_idx += 1
            svc_rev25_usd += svc_loc * fx[ccy]

    # 2. 190 New-Logo customers added during FY2025 (some with 2 contracts!)
    for n_i in range(190):
        cust = f"ENT-{20001 + n_i}"
        ccy = rng.choices(["USD", "EUR", "GBP"], weights=[0.70, 0.18, 0.12])[0]
        base_loc = round(rng.uniform(240_000, 620_000), 2)
        contract_rows.append((f"CTR-{cid_idx:05d}", cust, "SUBSCRIPTION", ccy, base_loc, "2025-04-15", "2027-04-14", "LIVE"))
        cid_idx += 1
        end_by_cust[cust] = end_by_cust.get(cust, 0.0) + base_loc * fx[ccy]
        sub_rev25_usd += base_loc * fx[ccy] * 0.65
        if n_i % 4 == 0:
            addon_loc = round(base_loc * 0.25, 2)
            contract_rows.append((f"CTR-{cid_idx:05d}", cust, "SUBSCRIPTION", ccy, addon_loc, "2025-09-01", "2027-08-31", "LIVE"))
            cid_idx += 1
            end_by_cust[cust] = end_by_cust.get(cust, 0.0) + addon_loc * fx[ccy]
            sub_rev25_usd += addon_loc * fx[ccy] * 0.30
        if n_i % 2 == 0:
            svc_loc = round(rng.uniform(75_000, 180_000), 2)
            contract_rows.append((f"CTR-{cid_idx:05d}", cust, "IMPL_SERVICES", ccy, svc_loc, "2025-04-15", "2025-10-15", "LIVE"))
            cid_idx += 1
            svc_rev25_usd += svc_loc * fx[ccy]

    # 3. 260 non-revenue / invalid contracts (FREE_TRIAL, INTERNAL_SANDBOX, CANCELLED_PRE_GO_LIVE -> MUST BE EXCLUDED!)
    for d_i in range(260):
        cust = f"TRIAL-{30001 + d_i}"
        ccy = rng.choice(["USD", "EUR", "GBP"])
        st = rng.choice(["FREE_TRIAL", "INTERNAL_SANDBOX", "CANCELLED_PRE_GO_LIVE"])
        amt = round(rng.uniform(180_000, 540_000), 2)
        contract_rows.append((f"CTR-{cid_idx:05d}", cust, "SUBSCRIPTION", ccy, amt, "2024-11-01", "2026-12-31", st))
        cid_idx += 1
    rng.shuffle(contract_rows)

    # Exact customer-level Cohort reconciliation (USD millions)
    all_custs = set(beg_by_cust) | set(end_by_cust)
    beg_arr = sum(beg_by_cust.values()) / 1e6
    end_arr = sum(end_by_cust.values()) / 1e6
    beg_logos = len(beg_by_cust)
    end_logos = len(end_by_cust)
    churned_logos = 0
    new_logos = 0
    churned_arr = 0.0
    contraction_arr = 0.0
    expansion_arr = 0.0
    new_logo_arr = 0.0
    for c in all_custs:
        b = beg_by_cust.get(c, 0.0) / 1e6
        e = end_by_cust.get(c, 0.0) / 1e6
        if b > 0 and e == 0:
            churned_logos += 1
            churned_arr += b
        elif b > 0 and e < b:
            contraction_arr += (b - e)
        elif b > 0 and e > b:
            expansion_arr += (e - b)
        elif b == 0 and e > 0:
            new_logos += 1
            new_logo_arr += e

    assert abs((beg_arr - churned_arr - contraction_arr + expansion_arr + new_logo_arr) - end_arr) < 1e-6
    gdr_pct = ((beg_arr - churned_arr - contraction_arr) / beg_arr) * 100.0
    nrr_pct = ((beg_arr - churned_arr - contraction_arr + expansion_arr) / beg_arr) * 100.0
    logo_churn_rate = churned_logos / beg_logos

    # GAAP FY2025 Revenue & 500-row Cost-Center Expense Ledger
    sub_rev25 = round(sub_rev25_usd / 1e6, 2)
    svc_rev25 = round(svc_rev25_usd / 1e6, 2)
    tot_rev25 = round(sub_rev25 + svc_rev25, 2)
    tot_rev24 = round(tot_rev25 / 1.195, 2)

    # Cost centers: CC-101 (Sub COGS), CC-102 (Impl Svc COGS), CC-201 (New-Logo Acq S&M),
    #               CC-202 (Cust Success / Renewal S&M), CC-301 (R&D), CC-401 (G&A)
    cc_targets = {
        "CC-101": round(sub_rev25 * 0.21, 2),
        "CC-102": round(svc_rev25 * 0.82, 2),
        "CC-201": round(new_logo_arr * 1.28, 2),
        "CC-202": round(beg_arr * 0.095, 2),
        "CC-301": round(tot_rev25 * 0.215, 2),
        "CC-401": round(tot_rev25 * 0.110, 2),
    }
    opex_rows = []
    cc_totals = {k: 0.0 for k in cc_targets}
    oid = 1
    for cc, target_m in cc_targets.items():
        n_items = 80
        raw_w = [rng.uniform(0.5, 1.8) for _ in range(n_items)]
        s_w = sum(raw_w)
        for w in raw_w:
            amt_k = round((target_m * 1000.0) * (w / s_w), 2)
            cc_totals[cc] += amt_k / 1000.0
            opex_rows.append((f"EXP-{400000 + oid}", cc, f"2025-{(oid % 12) + 1:02d}-15", f"{amt_k:.2f}"))
            oid += 1
    rng.shuffle(opex_rows)

    sub_cogs = cc_totals["CC-101"]
    svc_cogs = cc_totals["CC-102"]
    sm_new = cc_totals["CC-201"]
    sm_ren = cc_totals["CC-202"]
    rd = cc_totals["CC-301"]
    ga = cc_totals["CC-401"]

    sub_gm_pct = ((sub_rev25 - sub_cogs) / sub_rev25) * 100.0
    blend_gm_pct = ((tot_rev25 - sub_cogs - svc_cogs) / tot_rev25) * 100.0
    new_arpu_k = (new_logo_arr * 1000.0) / new_logos
    cac_k = (sm_new * 1000.0) / new_logos
    payback_m = (cac_k / (new_arpu_k * (sub_gm_pct / 100.0))) * 12.0
    ltv_cac = ((new_arpu_k * (sub_gm_pct / 100.0)) / logo_churn_rate) / cac_k

    ebit25 = (tot_rev25 - sub_cogs - svc_cogs) - (sm_new + sm_ren + rd + ga)
    da25 = round(tot_rev25 * 0.042, 2)
    ebitda25 = ebit25 + da25
    cfo25 = round(ebitda25 + 34.5, 2)
    capex25 = round(tot_rev25 * 0.036, 2)
    fcf25 = cfo25 - capex25
    rule_of_40 = ((tot_rev25 / tot_rev24) - 1.0) * 100.0 + (fcf25 / tot_rev25) * 100.0
    be_sub_rev = ((sm_new + sm_ren + rd + ga) - (svc_rev25 - svc_cogs)) / (sub_gm_pct / 100.0)

    shares = 58.20
    debt, leases, cash, restr = 145.0, 38.0, 265.0, 19.0
    nd = debt + leases - cash
    scen = {
        "base": (0.50, 0.20, 6.2),
        "bull": (0.25, 0.30, 8.4),
        "bear": (0.25, 0.08, 4.0),
    }
    px_s = {k: (end_arr * (1 + gr) * mult - nd) / shares for k, (_, gr, mult) in scen.items()}
    pw_px = sum(scen[k][0] * px_s[k] for k in scen)
    cur_px = round(px_s["bear"] * 1.15, 2)
    bull_up = ((px_s["bull"] / cur_px) - 1.0) * 100.0
    bear_dn = ((cur_px - px_s["bear"]) / cur_px) * 100.0
    rr = bull_up / bear_dn
    rr_verdict = "ASYMMETRIC_LONG" if rr >= 2.0 else ("ASYMMETRIC_SHORT" if rr <= 0.75 else "BALANCED")

    metrics = [
        _metric("fy25_beginning_arr_m", "P1_reconciliation", "FY2025 Beginning ARR", "USD_M", "bridge_ltm", beg_arr),
        _metric("fy25_ending_arr_m", "P1_reconciliation", "FY2025 Ending ARR", "USD_M", "bridge_ltm", end_arr, True, ["ending arr", "fy2025 ending arr"]),
        _metric("fy25_churned_logos", "P1_reconciliation", "FY2025 Churned Enterprise Logos", "COUNT", "integer_count", churned_logos),
        _metric("fy25_new_logos", "P1_reconciliation", "FY2025 New Enterprise Logo Additions", "COUNT", "integer_count", new_logos),
        _metric("fy25_contraction_arr_m", "P1_reconciliation", "FY2025 Existing-Customer Contraction ARR", "USD_M", "bridge_ltm", contraction_arr),
        _metric("gdr_pct", "P2_forensics_ops", "FY2025 Gross Dollar Retention (GDR)", "PCT", "rate_pct", gdr_pct, True, ["gross dollar retention", "gdr"]),
        _metric("nrr_pct", "P2_forensics_ops", "FY2025 Net Dollar Retention (NRR)", "PCT", "rate_pct", nrr_pct, True, ["net dollar retention", "nrr"]),
        _metric("sub_gross_margin_pct", "P2_forensics_ops", "Pure Subscription Gross Margin", "PCT", "rate_pct", sub_gm_pct, True, ["subscription gross margin"]),
        _metric("blended_gross_margin_pct", "P2_forensics_ops", "Consolidated Blended Gross Margin", "PCT", "rate_pct", blend_gm_pct),
        _metric("new_logo_cac_k", "P2_forensics_ops", "New-Logo Customer Acquisition Cost (CAC)", "USD_K", "derived_ratio", cac_k, True, ["new-logo", "cac"]),
        _metric("cac_payback_months", "P2_forensics_ops", "CAC Payback Period", "MONTHS", "derived_ratio", payback_m, True, ["cac payback", "payback period"]),
        _metric("ltv_cac_ratio_x", "P2_forensics_ops", "Unit LTV / CAC Ratio", "X", "derived_ratio", ltv_cac),
        _metric("rule_of_40_score", "P2_forensics_ops", "FY2025 Rule of 40 Score", "PCT", "rate_pct", rule_of_40, True, ["rule of 40"]),
        _metric("breakeven_sub_rev_m", "P3_valuation_credit", "EBIT Break-Even Subscription Revenue", "USD_M", "valuation_dcf", be_sub_rev),
        _metric("base_target_price_usd", "P3_valuation_credit", "Base-Case Target Share Price", "USD", "valuation_dcf", px_s["base"]),
        _metric("bull_target_price_usd", "P3_valuation_credit", "Bull-Case Target Share Price", "USD", "valuation_dcf", px_s["bull"]),
        _metric("bear_target_price_usd", "P3_valuation_credit", "Bear-Case Target Share Price", "USD", "valuation_dcf", px_s["bear"]),
        _metric("prob_weighted_price_usd", "P3_valuation_credit", "Probability-Weighted Target Share Price", "USD", "valuation_dcf", pw_px, True, ["probability-weighted", "target share price"]),
        _metric("risk_reward_ratio_x", "P3_valuation_credit", "Risk / Reward Asymmetry Ratio", "X", "derived_ratio", rr, True, ["risk / reward", "asymmetry ratio", "risk-reward"]),
        _metric("risk_reward_verdict", "P4_diagnostics", "Risk / Reward Positioning Verdict", "ENUM", "enum", rr_verdict, True, ["verdict", "asymmetric"]),
    ]

    return {
        "task_id": "hard-06-industry-cohort-unit-econ",
        "archetype": "hard_06_industry_cohort_unit_econ",
        "company_name": co,
        "ticker": tk,
        "sector": sector,
        "hq": "San Francisco, CA",
        "valuation_date": val_date.isoformat(),
        "fx": fx,
        "contract_rows": contract_rows,
        "opex_rows": opex_rows,
        "params": {
            "sub_rev25": sub_rev25, "svc_rev25": svc_rev25, "tot_rev25": tot_rev25, "tot_rev24": tot_rev24,
            "da25": da25, "cfo25": cfo25, "capex25": capex25,
            "shares": shares, "cur_px": cur_px, "debt": debt, "leases": leases, "cash": cash, "restr": restr,
            "scenarios": scen,
        },
        "metrics": metrics,
    }


HARD_BUILDERS = {
    "hard_01_company_dcf_forensic": _build_hard_01,
    "hard_02_industry_supply_cost_curve": _build_hard_02,
    "hard_03_company_forensic_qoe_credit": _build_hard_03,
    "hard_04_industry_comps_calendar_split": _build_hard_04,
    "hard_05_company_sotp_ma_swap_credit": _build_hard_05,
    "hard_06_industry_cohort_unit_econ": _build_hard_06,
}


def build_hard_world(archetype: str, seed: int = 202612) -> dict[str, Any]:
    rng = random.Random(f"secana_hard:{seed}:{archetype}")
    w = HARD_BUILDERS[archetype](rng, seed)
    w["seed"] = seed
    return w
