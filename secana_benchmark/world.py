"""Path A: Procedural Corporate Universe & Ground-Truth Financial DAG Engine.

Generates zero-contamination, accounting-consistent corporate universes across
6 institutional Company Research archetypes with deterministic Ground Truth (GT).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta
import hashlib
import math
import random
from statistics import median
from typing import Any


ARCHETYPES = [
    "initiation_dcf",
    "comps_calendarized",
    "forensic_qoe",
    "segment_sotp",
    "ma_capital_allocation",
    "turnaround_unit_econ",
]

COMPANY_POOLS = {
    "initiation_dcf": [
        ("Vektor Cloud Systems, Inc.", "VKTR", "Enterprise Infrastructure Software", "Austin, TX"),
        ("Helios MedTech Holdings Corp.", "HLMT", "Surgical Robotics & Diagnostics", "Boston, MA"),
        ("Aurelia Grid Automation Inc.", "AUGA", "Industrial Power Controls", "Chicago, IL"),
    ],
    "comps_calendarized": [
        ("Northstar Logistics Tech Corp.", "NSLT", "Supply Chain Software & Telemetry", "Seattle, WA"),
        ("Cobalt Precision Instruments Inc.", "CBPI", "Test & Measurement Instrumentation", "San Jose, CA"),
        ("Veridian Specialty Chemicals Corp.", "VRSC", "Electronic Materials", "Wilmington, DE"),
    ],
    "forensic_qoe": [
        ("Meridian Industrial Supply Corp.", "MRIS", "Industrial Distribution", "Cleveland, OH"),
        ("Crestline Medical Devices Inc.", "CLMD", "Orthopedic Implants & Consumables", "Minneapolis, MN"),
        ("Borealis Building Products Inc.", "BLBP", "Commercial HVAC & Controls", "Dallas, TX"),
    ],
    "segment_sotp": [
        ("Solstice Diversified Technologies", "SDTC", "Multi-Segment Industrial Tech", "Denver, CO"),
        ("Kestrel Photonics & Systems Corp.", "KPSC", "Optical & Automated Systems", "Raleigh, NC"),
        ("Redwood Cyber & Services Group", "RWCY", "Enterprise Security & Infrastructure", "Reston, VA"),
    ],
    "ma_capital_allocation": [
        ("Atlas Flow Control Holdings", "AFCH", "Fluid Handling & Flow Systems", "Houston, TX"),
        ("Stratos Aerospace Components Inc.", "STAC", "Precision Avionics & Actuators", "Phoenix, AZ"),
        ("Granite Packaging Solutions Corp.", "GPSC", "Specialty Fiber & Rigid Packaging", "Atlanta, GA"),
    ],
    "turnaround_unit_econ": [
        ("PulseMetric Workflow Corp.", "PMWF", "B2B Workflow SaaS", "San Francisco, CA"),
        ("Ironbark Connected Fleet Systems", "IBCF", "Industrial IoT Fleet Subscriptions", "Detroit, MI"),
        ("Clearpath Revenue Analytics Inc.", "CPRA", "Vertical Analytics SaaS", "New York, NY"),
    ],
}

PEER_NAMES = [
    "QuarryPeak Systems Corp.",
    "Silverline Automation Inc.",
    "Harborview Analytics Group",
    "Brampton Precision plc",
    "Redcliff Legacy Holdings",
    "SummitCore Technologies",
    "Alderbrook Instrumentation",
    "NordicSensor AG",
    "Pinecrest Distressed Corp.",
    "CinderBlock Controls Inc.",
    "Loomis Cloud Corp.",
    "BeaconEdge Industrial",
    "Westgate Managed Tech",
    "Trident Optical Works",
    "Mariner Enterprise Data",
]


def _round2(x: float) -> float:
    return round(float(x), 2)


def _round4(x: float) -> float:
    return round(float(x), 4)


def _metric(
    metric_id: str,
    pillar: str,
    label: str,
    unit: str,
    kind: str,
    value: Any,
    headline: bool = False,
) -> dict[str, Any]:
    """Build a standardized GT metric specification.

    kind in:
      - raw_accounting: rel_tol=0.15%, abs_tol=0.05
      - bridge_ltm:     rel_tol=0.30%, abs_tol=0.08
      - derived_ratio:  rel_tol=0.50%, abs_tol=0.05
      - valuation_dcf:  rel_tol=1.00%, abs_tol=0.10
      - rate_pct:       abs_tol=0.06 (6 bps in percentage-point units, e.g. 12.50 = 12.50%)
      - rate_bps:       abs_tol=3.0  (3 bps)
      - integer_count:  abs_tol=0.5
      - boolean:        exact True/False
      - enum:           exact case-insensitive string
    """
    return {
        "metric_id": metric_id,
        "pillar": pillar,
        "label": label,
        "unit": unit,
        "kind": kind,
        "value": round(value, 6) if isinstance(value, float) else value,
        "headline": headline,
    }


def _ols_beta(stock_prices: list[float], index_prices: list[float]) -> float:
    rs = [(stock_prices[i] / stock_prices[i - 1]) - 1.0 for i in range(1, len(stock_prices))]
    rm = [(index_prices[i] / index_prices[i - 1]) - 1.0 for i in range(1, len(index_prices))]
    mean_s = sum(rs) / len(rs)
    mean_m = sum(rm) / len(rm)
    cov = sum((a - mean_s) * (b - mean_m) for a, b in zip(rs, rm))
    var = sum((b - mean_m) ** 2 for b in rm)
    return cov / var


def _gen_weekly_prices(
    rng: random.Random,
    end_date: date,
    n_weeks: int,
    target_beta: float,
    end_stock_price: float,
    end_index_level: float,
) -> tuple[list[dict[str, Any]], float]:
    """Generate 105 weekly Friday closes (104 weekly returns) ending on end_date."""
    # Generate weekly index returns and stock returns forward, then scale so final close matches exact targets.
    idx_rets = [rng.gauss(0.0022, 0.0185) for _ in range(n_weeks)]
    stk_rets = [0.0005 + target_beta * rm + rng.gauss(0.0, 0.022) for rm in idx_rets]
    idx_raw = [100.0]
    stk_raw = [100.0]
    for rm, rs in zip(idx_rets, stk_rets):
        idx_raw.append(idx_raw[-1] * max(0.82, 1.0 + rm))
        stk_raw.append(stk_raw[-1] * max(0.78, 1.0 + rs))
    idx_scale = end_index_level / idx_raw[-1]
    stk_scale = end_stock_price / stk_raw[-1]
    idx_prices = [round(v * idx_scale, 2) for v in idx_raw]
    stk_prices = [round(v * stk_scale, 2) for v in stk_raw]
    idx_prices[-1] = round(end_index_level, 2)
    stk_prices[-1] = round(end_stock_price, 2)

    dates = [end_date - timedelta(days=7 * (n_weeks - i)) for i in range(n_weeks + 1)]
    rows = [
        {"date": d.isoformat(), "company_close": s, "index_close": m}
        for d, s, m in zip(dates, stk_prices, idx_prices)
    ]
    realized_beta = _ols_beta(stk_prices, idx_prices)
    return rows, realized_beta


def _build_initiation_dcf(rng: random.Random, seed: int, wave: int) -> dict[str, Any]:
    name, ticker, sector, hq = COMPANY_POOLS["initiation_dcf"][wave % len(COMPANY_POOLS["initiation_dcf"])]
    val_date = date(2026, 7, 31) if wave % 2 == 0 else date(2026, 8, 14)
    regime = (wave + int(hashlib.sha256(f"{seed}:dcf".encode()).hexdigest()[:2], 16)) % 2

    # Historical FY2023, FY2024 (recast vs old pre-recast), FY2025 (USD millions)
    rev23 = round(rng.uniform(620, 880), 1)
    rev24_cont = round(rev23 * rng.uniform(1.09, 1.15), 1)
    disc_rev24 = round(rng.uniform(68, 118), 1)
    rev24_old = round(rev24_cont + disc_rev24, 1)  # FY2024 10-K pre-recast
    rev25 = round(rev24_cont * rng.uniform(1.10, 1.17), 1)

    ebit_margin24 = rng.uniform(0.165, 0.215)
    ebit24_cont = round(rev24_cont * ebit_margin24, 1)
    disc_ebit24 = round(disc_rev24 * rng.uniform(0.05, 0.11), 1)
    ebit24_old = round(ebit24_cont + disc_ebit24, 1)
    ebit25 = round(rev25 * (ebit_margin24 + rng.uniform(0.005, 0.02)), 1)
    da25 = round(rev25 * rng.uniform(0.048, 0.068), 1)
    capex25 = round(rev25 * rng.uniform(0.042, 0.062), 1)
    sbc25 = round(rev25 * rng.uniform(0.032, 0.055), 1)

    # Half-year stubs (stored in 10-Q in USD THOUSANDS -> exact integer thousands for clean precision)
    rev_1h25_m = round(rev25 * rng.uniform(0.46, 0.49), 1)
    rev_1h26_m = round(rev_1h25_m * rng.uniform(1.10, 1.18), 1)
    ltm_rev = round(rev25 + rev_1h26_m - rev_1h25_m, 2)
    ltm_yoy_growth = (rev_1h26_m / rev_1h25_m) - 1.0  # Explicit 1H YoY organic growth

    ebit_1h25_m = round(ebit25 * rng.uniform(0.45, 0.49), 1)
    # Include an audited one-time litigation settlement charge in 1H26 GAAP EBIT
    one_time_litig_1h26 = round(rng.uniform(14.0, 26.0), 1)
    clean_ebit_1h26_m = round(rev_1h26_m * (ebit25 / rev25 + rng.uniform(0.004, 0.015)), 1)
    gaap_ebit_1h26_m = round(clean_ebit_1h26_m - one_time_litig_1h26, 1)

    da_1h25_m = round(da25 * 0.48, 1)
    da_1h26_m = round(da_1h25_m * (rev_1h26_m / rev_1h25_m), 1)
    capex_1h25_m = round(capex25 * 0.47, 1)
    capex_1h26_m = round(capex_1h25_m * (rev_1h26_m / rev_1h25_m), 1)

    ltm_gaap_ebit = round(ebit25 + gaap_ebit_1h26_m - ebit_1h25_m, 2)
    ltm_clean_ebit = round(ltm_gaap_ebit + one_time_litig_1h26, 2)
    ltm_da = round(da25 + da_1h26_m - da_1h25_m, 2)
    ltm_capex = round(capex25 + capex_1h26_m - capex_1h25_m, 2)
    ltm_clean_ebitda = round(ltm_clean_ebit + ltm_da, 2)

    # Management aggressive Non-GAAP addback trap (recurring onboarding costs)
    mgmt_aggressive_addback = round(rng.uniform(22.0, 38.0), 1)
    mgmt_nongaap_ebitda = round(ltm_clean_ebitda + mgmt_aggressive_addback, 2)

    # Balance Sheet as of Q2 FY2026 (USD millions; 10-Q reports in thousands)
    cash_unrestricted = round(rng.uniform(145.0, 260.0), 1)
    st_marketable = round(rng.uniform(40.0, 95.0), 1)
    restricted_cash = round(rng.uniform(22.0, 48.0), 1)  # Must NOT be deducted from EV!

    # Debt schedule tranches (drawn) + undrawn revolver (trap!)
    tranche_a_prin = round(rng.uniform(160.0, 240.0), 1)
    tranche_a_rate = round(rng.uniform(0.052, 0.062), 4)
    tranche_b_prin = round(rng.uniform(220.0, 340.0), 1)
    tranche_b_rate = round(rng.uniform(0.061, 0.072), 4)
    undrawn_revolver = round(rng.uniform(150.0, 250.0), 1)
    revolver_rate = round(rng.uniform(0.068, 0.078), 4)
    st_debt = round(rng.uniform(25.0, 50.0), 1)
    lt_debt = round(tranche_a_prin + tranche_b_prin - st_debt, 1)
    total_funded_debt = round(st_debt + lt_debt, 1)
    assert abs(total_funded_debt - (tranche_a_prin + tranche_b_prin)) < 1e-6

    op_lease_curr = round(rng.uniform(14.0, 24.0), 1)
    op_lease_noncurr = round(rng.uniform(62.0, 108.0), 1)
    fin_lease_total = round(rng.uniform(18.0, 34.0), 1)
    total_leases = round(op_lease_curr + op_lease_noncurr + fin_lease_total, 1)
    minority_interest = round(rng.uniform(12.0, 28.0), 1)

    total_debt_incl_leases = round(total_funded_debt + total_leases, 2)
    net_debt_incl_leases = round(total_debt_incl_leases - cash_unrestricted - st_marketable, 2)

    # Balance sheet accounting tie-out for Q2 FY2026
    ar_q2 = round(ltm_rev * rng.uniform(0.14, 0.18), 1)
    other_curr_assets = round(rng.uniform(45.0, 80.0), 1)
    ppe_net = round(rng.uniform(280.0, 420.0), 1)
    rou_assets = round(op_lease_curr + op_lease_noncurr - rng.uniform(3.0, 8.0), 1)
    goodwill = round(rng.uniform(180.0, 310.0), 1)
    total_assets = round(
        cash_unrestricted + st_marketable + restricted_cash + ar_q2 + other_curr_assets + ppe_net + rou_assets + goodwill,
        1,
    )
    ap_accrued = round(rng.uniform(115.0, 175.0), 1)
    other_lt_liab = round(rng.uniform(35.0, 65.0), 1)
    total_liabilities = round(total_funded_debt + total_leases + ap_accrued + other_lt_liab, 1)
    common_equity = round(total_assets - total_liabilities - minority_interest, 1)
    assert common_equity > 150.0
    assert abs(total_assets - (total_liabilities + minority_interest + common_equity)) < 1e-6

    # Diluted share count (TSM)
    basic_shares_m = round(rng.uniform(48.0, 74.0), 2)
    rsu_shares_m = round(rng.uniform(1.6, 3.2), 2)
    opt_itm_shares_m = round(rng.uniform(2.2, 4.0), 2)
    opt_otm_shares_m = round(rng.uniform(1.5, 3.0), 2)

    # Valuation parameters & macro
    rf = round(rng.uniform(0.0395, 0.0445), 4)
    erp = 0.0550
    tax_rate = 0.2400
    terminal_g = 0.0250
    nwc_pct_rev = 0.0800
    target_beta_seed = rng.uniform(0.95, 1.35)

    # First estimate intrinsic value to set realistic market share price according to regime
    kd_pretax = (tranche_a_prin * tranche_a_rate + tranche_b_prin * tranche_b_rate) / total_funded_debt
    kd_aftertax = kd_pretax * (1.0 - tax_rate)

    # Choose initial stock price so regime 0 -> UNDERWEIGHT (overpriced), regime 1 -> OVERWEIGHT (undervalued)
    prelim_wacc = 0.092
    prelim_fcff1 = (ltm_clean_ebit * (1 - tax_rate) + ltm_da - ltm_capex) * 1.10
    prelim_ev = prelim_fcff1 * 4.2 + (prelim_fcff1 * 1.35 * (1 + terminal_g) / (prelim_wacc - terminal_g)) / (
        (1 + prelim_wacc) ** 5
    )
    prelim_eq = max(400.0, prelim_ev - net_debt_incl_leases - minority_interest)
    prelim_px = prelim_eq / (basic_shares_m + rsu_shares_m + 0.5 * opt_itm_shares_m)
    share_price = round(prelim_px * (0.74 if regime == 1 else 1.28), 2)
    opt_itm_strike = round(share_price * rng.uniform(0.55, 0.72), 2)
    opt_otm_strike = round(share_price * rng.uniform(1.25, 1.48), 2)

    # Generate 2-year weekly prices and exact OLS beta
    price_rows, emp_beta = _gen_weekly_prices(rng, val_date, 104, target_beta_seed, share_price, 5480.0 + wave * 135.0)
    assert 0.55 <= emp_beta <= 1.85

    # Exact TSM diluted shares (millions)
    itm_net_shares = opt_itm_shares_m * (share_price - opt_itm_strike) / share_price
    diluted_shares_m = basic_shares_m + rsu_shares_m + itm_net_shares
    market_cap = diluted_shares_m * share_price
    enterprise_value = market_cap + net_debt_incl_leases + minority_interest

    # Exact WACC (using Market Cap and Total Debt incl. Leases)
    ke = rf + emp_beta * erp
    cap_total = market_cap + total_debt_incl_leases
    wacc = (market_cap / cap_total) * ke + (total_debt_incl_leases / cap_total) * kd_aftertax
    assert wacc - terminal_g >= 0.025

    # 5-Year FCFF DCF (Year-end discounting, explicit linear growth taper from LTM 1H YoY growth to terminal_g)
    ebit_margin_ltm = ltm_clean_ebit / ltm_rev
    da_pct_ltm = ltm_da / ltm_rev
    capex_pct_ltm = ltm_capex / ltm_rev
    g0 = ltm_yoy_growth
    fcffs = []
    revs = []
    prev_rev = ltm_rev
    pv_fcff_sum = 0.0
    for t in range(1, 6):
        gt = g0 + (terminal_g - g0) * (t / 5.0)
        rev_t = prev_rev * (1.0 + gt)
        ebit_t = rev_t * ebit_margin_ltm
        nopat_t = ebit_t * (1.0 - tax_rate)
        da_t = rev_t * da_pct_ltm
        capex_t = rev_t * capex_pct_ltm
        dnwc_t = (rev_t - prev_rev) * nwc_pct_rev
        fcff_t = nopat_t + da_t - capex_t - dnwc_t
        pv_fcff_sum += fcff_t / ((1.0 + wacc) ** t)
        fcffs.append(fcff_t)
        revs.append(rev_t)
        prev_rev = rev_t

    terminal_val = fcffs[-1] * (1.0 + terminal_g) / (wacc - terminal_g)
    pv_tv = terminal_val / ((1.0 + wacc) ** 5)
    implied_ev = pv_fcff_sum + pv_tv
    implied_eq = implied_ev - net_debt_incl_leases - minority_interest
    implied_share_px = implied_eq / diluted_shares_m
    upside_pct = ((implied_share_px / share_price) - 1.0) * 100.0
    if upside_pct >= 15.0:
        rating = "OVERWEIGHT"
    elif upside_pct <= -15.0:
        rating = "UNDERWEIGHT"
    else:
        rating = "NEUTRAL"
    assert implied_share_px > 0 and 0.45 <= pv_tv / implied_ev <= 0.88

    # Balanced positive/negative footnote diagnostics
    has_icfr_weakness = bool(wave % 2 == 1)
    top_customer_pct = round(rng.uniform(12.4, 17.8), 1) if wave % 2 == 0 else round(rng.uniform(5.2, 8.1), 1)
    single_cust_gt_10 = top_customer_pct > 10.0

    # Superseded draft numbers (clean plausible numbers, NO decimal fingerprint!)
    draft_rev_1h26_m = round(rev_1h26_m + rng.choice([-18.5, 16.0, 21.5]), 1)
    draft_ebit_1h26_m = round(gaap_ebit_1h26_m + rng.choice([-6.2, 7.5]), 1)

    metrics = [
        _metric("fy24_recast_revenue_m", "P1_reconciliation", "FY2024 Recast Continuing Revenue", "USD_M", "raw_accounting", rev24_cont, headline=True),
        _metric("fy24_recast_ebit_m", "P1_reconciliation", "FY2024 Recast Continuing Operating Income", "USD_M", "raw_accounting", ebit24_cont),
        _metric("ltm_revenue_m", "P1_reconciliation", "LTM Revenue (ended Q2 FY2026)", "USD_M", "bridge_ltm", ltm_rev, headline=True),
        _metric("ltm_gaap_ebit_m", "P1_reconciliation", "LTM GAAP Operating Income", "USD_M", "bridge_ltm", ltm_gaap_ebit),
        _metric("ltm_clean_ebit_m", "P2_forensics_ops", "LTM Clean Operating Income (excl. one-time litigation)", "USD_M", "bridge_ltm", ltm_clean_ebit),
        _metric("ltm_clean_ebitda_m", "P2_forensics_ops", "LTM Clean EBITDA (rejecting recurring Non-GAAP addback)", "USD_M", "bridge_ltm", ltm_clean_ebitda, headline=True),
        _metric("ltm_nongaap_overstatement_m", "P2_forensics_ops", "Management Non-GAAP EBITDA Overstatement vs Clean EBITDA", "USD_M", "raw_accounting", mgmt_aggressive_addback),
        _metric("ltm_organic_growth_pct", "P2_forensics_ops", "1H FY2026 YoY Revenue Growth Rate", "PCT", "rate_pct", ltm_yoy_growth * 100.0),
        _metric("diluted_shares_tsm_m", "P3_valuation_credit", "Fully Diluted Shares via TSM (excl. OTM options)", "SHARES_M", "derived_ratio", diluted_shares_m, headline=True),
        _metric("net_debt_incl_leases_m", "P3_valuation_credit", "Net Debt incl. ASC 842 Leases (excl. Restricted Cash)", "USD_M", "bridge_ltm", net_debt_incl_leases, headline=True),
        _metric("current_ev_m", "P3_valuation_credit", "Current Enterprise Value (at Valuation Date)", "USD_M", "derived_ratio", enterprise_value),
        _metric("empirical_beta_2y", "P3_valuation_credit", "2-Year Weekly Empirical OLS Equity Beta", "RATIO", "derived_ratio", emp_beta),
        _metric("pretax_cost_of_debt_pct", "P3_valuation_credit", "Weighted-Average Pre-Tax Cost of Drawn Debt", "PCT", "rate_pct", kd_pretax * 100.0),
        _metric("wacc_pct", "P3_valuation_credit", "Weighted Average Cost of Capital (WACC)", "PCT", "rate_pct", wacc * 100.0, headline=True),
        _metric("fy_year5_fcff_m", "P3_valuation_credit", "Year-5 Projected Unlevered Free Cash Flow (FCFF)", "USD_M", "valuation_dcf", fcffs[-1]),
        _metric("implied_ev_dcf_m", "P3_valuation_credit", "DCF Implied Enterprise Value", "USD_M", "valuation_dcf", implied_ev),
        _metric("implied_share_price_usd", "P3_valuation_credit", "DCF Implied Intrinsic Value per Share", "USD", "valuation_dcf", implied_share_px, headline=True),
        _metric("implied_upside_pct", "P3_valuation_credit", "Implied Upside / (Downside) vs Valuation Date Price", "PCT", "valuation_dcf", upside_pct, headline=True),
        _metric("investment_rating", "P4_diagnostics", "Institutional Rating (OVERWEIGHT/NEUTRAL/UNDERWEIGHT)", "ENUM", "enum", rating, headline=True),
        _metric("has_icfr_material_weakness", "P4_diagnostics", "Material Weakness in ICFR Disclosed in Item 9A", "BOOL", "boolean", has_icfr_weakness),
        _metric("single_customer_gt_10pct", "P4_diagnostics", "Single Customer Exceeds 10% of Revenue", "BOOL", "boolean", single_cust_gt_10),
    ]

    return {
        "archetype": "initiation_dcf",
        "company_name": name,
        "ticker": ticker,
        "sector": sector,
        "hq": hq,
        "valuation_date": val_date.isoformat(),
        "currency": "USD",
        "financials": {
            "rev23": rev23,
            "rev24_old": rev24_old,
            "rev24_cont": rev24_cont,
            "disc_rev24": disc_rev24,
            "ebit24_old": ebit24_old,
            "ebit24_cont": ebit24_cont,
            "disc_ebit24": disc_ebit24,
            "rev25": rev25,
            "ebit25": ebit25,
            "da25": da25,
            "capex25": capex25,
            "sbc25": sbc25,
            "rev_1h25_k": int(round(rev_1h25_m * 1000)),
            "rev_1h26_k": int(round(rev_1h26_m * 1000)),
            "ebit_1h25_k": int(round(ebit_1h25_m * 1000)),
            "gaap_ebit_1h26_k": int(round(gaap_ebit_1h26_m * 1000)),
            "one_time_litig_1h26_k": int(round(one_time_litig_1h26 * 1000)),
            "da_1h25_k": int(round(da_1h25_m * 1000)),
            "da_1h26_k": int(round(da_1h26_m * 1000)),
            "capex_1h25_k": int(round(capex_1h25_m * 1000)),
            "capex_1h26_k": int(round(capex_1h26_m * 1000)),
            "mgmt_aggressive_addback_m": mgmt_aggressive_addback,
            "mgmt_nongaap_ebitda_m": mgmt_nongaap_ebitda,
            "draft_rev_1h26_k": int(round(draft_rev_1h26_m * 1000)),
            "draft_ebit_1h26_k": int(round(draft_ebit_1h26_m * 1000)),
            "cash_unrestricted_k": int(round(cash_unrestricted * 1000)),
            "st_marketable_k": int(round(st_marketable * 1000)),
            "restricted_cash_k": int(round(restricted_cash * 1000)),
            "ar_q2_k": int(round(ar_q2 * 1000)),
            "other_curr_assets_k": int(round(other_curr_assets * 1000)),
            "ppe_net_k": int(round(ppe_net * 1000)),
            "rou_assets_k": int(round(rou_assets * 1000)),
            "goodwill_k": int(round(goodwill * 1000)),
            "total_assets_k": int(round(total_assets * 1000)),
            "ap_accrued_k": int(round(ap_accrued * 1000)),
            "st_debt_k": int(round(st_debt * 1000)),
            "lt_debt_k": int(round(lt_debt * 1000)),
            "op_lease_curr_k": int(round(op_lease_curr * 1000)),
            "op_lease_noncurr_k": int(round(op_lease_noncurr * 1000)),
            "fin_lease_total_k": int(round(fin_lease_total * 1000)),
            "other_lt_liab_k": int(round(other_lt_liab * 1000)),
            "total_liabilities_k": int(round(total_liabilities * 1000)),
            "minority_interest_k": int(round(minority_interest * 1000)),
            "common_equity_k": int(round(common_equity * 1000)),
            "tranche_a_prin_m": tranche_a_prin,
            "tranche_a_rate_pct": round(tranche_a_rate * 100, 2),
            "tranche_b_prin_m": tranche_b_prin,
            "tranche_b_rate_pct": round(tranche_b_rate * 100, 2),
            "undrawn_revolver_m": undrawn_revolver,
            "revolver_rate_pct": round(revolver_rate * 100, 2),
            "basic_shares_m": basic_shares_m,
            "rsu_shares_m": rsu_shares_m,
            "opt_itm_shares_m": opt_itm_shares_m,
            "opt_itm_strike": opt_itm_strike,
            "opt_otm_shares_m": opt_otm_shares_m,
            "opt_otm_strike": opt_otm_strike,
            "share_price": share_price,
            "rf_pct": round(rf * 100, 2),
            "erp_pct": round(erp * 100, 2),
            "tax_rate_pct": round(tax_rate * 100, 2),
            "terminal_g_pct": round(terminal_g * 100, 2),
            "nwc_pct_rev": round(nwc_pct_rev * 100, 2),
            "has_icfr_weakness": has_icfr_weakness,
            "top_customer_pct": top_customer_pct,
        },
        "market_prices": price_rows,
        "metrics": metrics,
    }


def _build_comps_calendarized(rng: random.Random, seed: int, wave: int) -> dict[str, Any]:
    name, ticker, sector, hq = COMPANY_POOLS["comps_calendarized"][wave % len(COMPANY_POOLS["comps_calendarized"])]
    val_date = date(2026, 7, 31) if wave % 2 == 0 else date(2026, 8, 21)
    regime = (wave + int(hashlib.sha256(f"{seed}:comps".encode()).hexdigest()[:2], 16)) % 2

    eur_usd_spot = round(rng.uniform(1.075, 1.135), 4)
    eur_usd_avg = round(eur_usd_spot + rng.uniform(-0.032, 0.028), 4)
    if abs(eur_usd_avg - eur_usd_spot) < 0.012:
        eur_usd_avg = round(eur_usd_spot + 0.022, 4)

    # Target (Dec 31 FYE, LTM ended 2026-06-30)
    t_rev25 = round(rng.uniform(820, 1240), 1)
    t_rev_1h25 = round(t_rev25 * 0.48, 1)
    t_rev_1h26 = round(t_rev_1h25 * rng.uniform(1.08, 1.16), 1)
    t_ltm_rev = round(t_rev25 + t_rev_1h26 - t_rev_1h25, 2)

    t_ebit25 = round(t_rev25 * rng.uniform(0.16, 0.21), 1)
    t_ebit_1h25 = round(t_ebit25 * 0.47, 1)
    t_ebit_1h26 = round(t_rev_1h26 * (t_ebit25 / t_rev25 + 0.008), 1)
    t_da25 = round(t_rev25 * 0.055, 1)
    t_da_1h25 = round(t_da25 * 0.48, 1)
    t_da_1h26 = round(t_da_1h25 * (t_rev_1h26 / t_rev_1h25), 1)
    t_ltm_ebitda = round((t_ebit25 + t_ebit_1h26 - t_ebit_1h25) + (t_da25 + t_da_1h26 - t_da_1h25), 2)

    t_shares = round(rng.uniform(55.0, 82.0), 2)
    t_debt = round(rng.uniform(280.0, 440.0), 1)
    t_leases = round(rng.uniform(58.0, 96.0), 1)
    t_cash = round(rng.uniform(140.0, 230.0), 1)
    t_restricted = round(rng.uniform(18.0, 36.0), 1)
    t_net_debt = round(t_debt + t_leases - t_cash, 2)

    peer_names = rng.sample(PEER_NAMES, 5)
    # 4 clean peers with mismatched FYEs + 1 distressed/takeout outlier
    peer_specs = [
        ("P1", peer_names[0], "USD", "Dec 31", "1H_STUB", False),
        ("P2", peer_names[1], "USD", "Sep 30", "9M_STUB", False),
        ("P3", peer_names[2], "USD", "Jan 31", "Q1_STUB", False),
        ("P4", peer_names[3], "EUR", "Jun 30", "FULL_FY", False),
        ("P5", peer_names[4], "USD", "Dec 31", "1H_STUB", True),
    ]
    peers_data = []
    clean_ev_ebitda = []
    clean_ev_rev = []
    clean_margins = []

    for code, pname, ccy, fye, mode, is_outlier in peer_specs:
        base_rev = round(rng.uniform(700, 1650), 1)
        margin = rng.uniform(0.18, 0.28) if not is_outlier else rng.uniform(0.06, 0.10)
        if mode == "1H_STUB":
            fy_rev = base_rev
            s_prev = round(fy_rev * 0.48, 1)
            s_curr = round(s_prev * rng.uniform(1.06, 1.15), 1)
            fy_eb = round(fy_rev * margin, 1)
            eb_prev = round(fy_eb * 0.47, 1)
            eb_curr = round(eb_prev * rng.uniform(1.07, 1.16), 1)
            ltm_rev_loc = round(fy_rev + s_curr - s_prev, 2)
            ltm_eb_loc = round(fy_eb + eb_curr - eb_prev, 2)
            stub_info = {"fy_label": "FY2025", "stub_label": "6M ended Jun 30", "fy_rev": fy_rev, "stub_curr_rev": s_curr, "stub_prev_rev": s_prev, "fy_ebitda": fy_eb, "stub_curr_ebitda": eb_curr, "stub_prev_ebitda": eb_prev}
        elif mode == "9M_STUB":
            fy_rev = base_rev
            s_prev = round(fy_rev * 0.73, 1)
            s_curr = round(s_prev * rng.uniform(1.07, 1.16), 1)
            fy_eb = round(fy_rev * margin, 1)
            eb_prev = round(fy_eb * 0.72, 1)
            eb_curr = round(eb_prev * rng.uniform(1.08, 1.17), 1)
            ltm_rev_loc = round(fy_rev + s_curr - s_prev, 2)
            ltm_eb_loc = round(fy_eb + eb_curr - eb_prev, 2)
            stub_info = {"fy_label": "FY2025 (ended Sep 30, 2025)", "stub_label": "9M ended Jun 30", "fy_rev": fy_rev, "stub_curr_rev": s_curr, "stub_prev_rev": s_prev, "fy_ebitda": fy_eb, "stub_curr_ebitda": eb_curr, "stub_prev_ebitda": eb_prev}
        elif mode == "Q1_STUB":
            fy_rev = base_rev
            s_prev = round(fy_rev * 0.24, 1)
            s_curr = round(s_prev * rng.uniform(1.05, 1.14), 1)
            fy_eb = round(fy_rev * margin, 1)
            eb_prev = round(fy_eb * 0.23, 1)
            eb_curr = round(eb_prev * rng.uniform(1.06, 1.16), 1)
            ltm_rev_loc = round(fy_rev + s_curr - s_prev, 2)
            ltm_eb_loc = round(fy_eb + eb_curr - eb_prev, 2)
            stub_info = {"fy_label": "FY2026 (ended Jan 31, 2026)", "stub_label": "Q1 (3M ended Apr 30)", "fy_rev": fy_rev, "stub_curr_rev": s_curr, "stub_prev_rev": s_prev, "fy_ebitda": fy_eb, "stub_curr_ebitda": eb_curr, "stub_prev_ebitda": eb_prev}
        else:  # FULL_FY EUR Jun 30
            fy_rev = base_rev
            fy_eb = round(fy_rev * margin, 1)
            ltm_rev_loc = fy_rev
            ltm_eb_loc = fy_eb
            stub_info = {"fy_label": "FY2026 (ended Jun 30, 2026)", "stub_label": "NONE", "fy_rev": fy_rev, "stub_curr_rev": 0.0, "stub_prev_rev": 0.0, "fy_ebitda": fy_eb, "stub_curr_ebitda": 0.0, "stub_prev_ebitda": 0.0}

        fx_is = eur_usd_avg if ccy == "EUR" else 1.0
        fx_bs = eur_usd_spot if ccy == "EUR" else 1.0
        ltm_rev_usd = ltm_rev_loc * fx_is
        ltm_eb_usd = ltm_eb_loc * fx_is

        mult_target = rng.uniform(11.0, 16.5) if not is_outlier else rng.uniform(26.0, 32.0)
        p_shares = round(rng.uniform(40.0, 95.0), 2)
        p_debt_loc = round(ltm_eb_loc * rng.uniform(1.2, 2.5), 1)
        p_lease_loc = round(ltm_eb_loc * rng.uniform(0.3, 0.6), 1)
        p_cash_loc = round(ltm_eb_loc * rng.uniform(0.5, 1.1), 1)
        p_restr_loc = round(rng.uniform(12.0, 28.0), 1)
        desired_ev_loc = ltm_eb_loc * mult_target
        p_mcap_loc = max(250.0, desired_ev_loc - (p_debt_loc + p_lease_loc - p_cash_loc))
        p_px_loc = round(p_mcap_loc / p_shares, 2)
        real_mcap_loc = p_px_loc * p_shares
        real_ev_loc = real_mcap_loc + p_debt_loc + p_lease_loc - p_cash_loc
        real_ev_usd = real_ev_loc * fx_bs
        ev_eb = real_ev_usd / ltm_eb_usd
        ev_rev = real_ev_usd / ltm_rev_usd
        eb_margin_pct = (ltm_eb_usd / ltm_rev_usd) * 100.0

        peers_data.append({
            "code": code,
            "name": pname,
            "currency": ccy,
            "fye": fye,
            "calendar_mode": mode,
            "is_outlier": is_outlier,
            "outlier_reason": "Pending binding all-cash buyout announced 2026-06-10 (deal arb distorted)" if is_outlier else "",
            "stub": stub_info,
            "shares_m": p_shares,
            "share_price_local": p_px_loc,
            "debt_local": p_debt_loc,
            "leases_local": p_lease_loc,
            "cash_local": p_cash_loc,
            "restricted_cash_local": p_restr_loc,
            "ltm_rev_usd": ltm_rev_usd,
            "ltm_ebitda_usd": ltm_eb_usd,
            "ev_usd": real_ev_usd,
            "ev_ebitda": ev_eb,
            "ev_rev": ev_rev,
            "ebitda_margin_pct": eb_margin_pct,
        })
        if not is_outlier:
            clean_ev_ebitda.append(ev_eb)
            clean_ev_rev.append(ev_rev)
            clean_margins.append((eb_margin_pct, pname))

    med_ev_ebitda = median(clean_ev_ebitda)
    med_ev_rev = median(clean_ev_rev)
    sorted_eb = sorted(clean_ev_ebitda)
    p75_ev_ebitda = 0.25 * sorted_eb[2] + 0.75 * sorted_eb[3]  # linear interpolation (4 elements: idx 2.25 -> wait use standard inclusive!)
    # Pin unambiguous exact formula: average of top 2 multiples vs standard linear quantile? Even cleaner: mean of clean peer EV/EBITDA!
    mean_ev_ebitda = sum(clean_ev_ebitda) / len(clean_ev_ebitda)

    implied_ev_ebitda = t_ltm_ebitda * med_ev_ebitda
    implied_px_ebitda = (implied_ev_ebitda - t_net_debt) / t_shares
    implied_ev_rev = t_ltm_rev * med_ev_rev
    implied_px_rev = (implied_ev_rev - t_net_debt) / t_shares
    blended_px = 0.5 * (implied_px_ebitda + implied_px_rev)

    # Set target's current share price according to regime (discount vs premium)
    t_share_px = round(blended_px * (0.78 if regime == 1 else 1.24), 2)
    t_ev_current = t_share_px * t_shares + t_net_debt
    t_cur_ev_ebitda = t_ev_current / t_ltm_ebitda
    upside_pct = ((blended_px / t_share_px) - 1.0) * 100.0
    rel_verdict = "DISCOUNT_TO_PEERS" if t_cur_ev_ebitda < med_ev_ebitda else "PREMIUM_TO_PEERS"
    top_margin_peer = max(clean_margins, key=lambda x: x[0])[1]
    eur_peer = [p for p in peers_data if p["currency"] == "EUR"][0]
    sep_peer = [p for p in peers_data if p["calendar_mode"] == "9M_STUB"][0]
    outlier_peer = [p for p in peers_data if p["is_outlier"]][0]

    metrics = [
        _metric("target_ltm_revenue_m", "P1_reconciliation", "Target Calendarized LTM Revenue", "USD_M", "bridge_ltm", t_ltm_rev, headline=True),
        _metric("target_ltm_ebitda_m", "P1_reconciliation", "Target Calendarized LTM Clean EBITDA", "USD_M", "bridge_ltm", t_ltm_ebitda, headline=True),
        _metric("target_net_debt_m", "P1_reconciliation", "Target Net Debt incl. ASC 842 Leases (excl. Restricted Cash)", "USD_M", "bridge_ltm", t_net_debt),
        _metric("sep_fye_peer_ltm_rev_m", "P1_reconciliation", f"{sep_peer['name']} Calendarized LTM Revenue (9M Stub)", "USD_M", "bridge_ltm", sep_peer["ltm_rev_usd"]),
        _metric("sep_fye_peer_ltm_ebitda_m", "P1_reconciliation", f"{sep_peer['name']} Calendarized LTM EBITDA (9M Stub)", "USD_M", "bridge_ltm", sep_peer["ltm_ebitda_usd"]),
        _metric("eur_peer_ltm_rev_usd_m", "P2_forensics_ops", f"{eur_peer['name']} LTM Revenue in USD (at Avg FX)", "USD_M", "bridge_ltm", eur_peer["ltm_rev_usd"]),
        _metric("eur_peer_ev_usd_m", "P2_forensics_ops", f"{eur_peer['name']} Enterprise Value in USD (at Spot FX)", "USD_M", "derived_ratio", eur_peer["ev_usd"]),
        _metric("eur_peer_ev_ebitda_x", "P2_forensics_ops", f"{eur_peer['name']} EV / LTM EBITDA Multiple", "X", "derived_ratio", eur_peer["ev_ebitda"]),
        _metric("clean_peer_count", "P2_forensics_ops", "Number of Eligible Clean Peers Included", "COUNT", "integer_count", 4),
        _metric("peer_median_ev_ebitda_x", "P3_valuation_credit", "Clean Peer Median EV / LTM EBITDA", "X", "derived_ratio", med_ev_ebitda, headline=True),
        _metric("peer_mean_ev_ebitda_x", "P3_valuation_credit", "Clean Peer Mean EV / LTM EBITDA", "X", "derived_ratio", mean_ev_ebitda),
        _metric("peer_median_ev_rev_x", "P3_valuation_credit", "Clean Peer Median EV / LTM Revenue", "X", "derived_ratio", med_ev_rev, headline=True),
        _metric("target_current_ev_ebitda_x", "P3_valuation_credit", "Target Current Trading EV / LTM EBITDA", "X", "derived_ratio", t_cur_ev_ebitda),
        _metric("implied_price_ebitda_usd", "P3_valuation_credit", "Target Implied Share Price (Median EV/EBITDA)", "USD", "valuation_dcf", implied_px_ebitda, headline=True),
        _metric("implied_price_rev_usd", "P3_valuation_credit", "Target Implied Share Price (Median EV/Revenue)", "USD", "valuation_dcf", implied_px_rev),
        _metric("blended_target_price_usd", "P3_valuation_credit", "Blended 50/50 Comps Implied Target Share Price", "USD", "valuation_dcf", blended_px, headline=True),
        _metric("blended_upside_pct", "P3_valuation_credit", "Implied Upside / (Downside) vs Current Share Price", "PCT", "valuation_dcf", upside_pct, headline=True),
        _metric("relative_valuation_verdict", "P4_diagnostics", "Relative Valuation Verdict (DISCOUNT_TO_PEERS/PREMIUM_TO_PEERS)", "ENUM", "enum", rel_verdict, headline=True),
        _metric("excluded_outlier_peer", "P4_diagnostics", "Excluded Outlier Peer Exact Company Name", "ENUM", "enum", outlier_peer["name"], headline=True),
        _metric("highest_ebitda_margin_peer", "P4_diagnostics", "Highest LTM EBITDA Margin Clean Peer Name", "ENUM", "enum", top_margin_peer),
    ]

    return {
        "archetype": "comps_calendarized",
        "company_name": name,
        "ticker": ticker,
        "sector": sector,
        "hq": hq,
        "valuation_date": val_date.isoformat(),
        "currency": "USD",
        "fx": {"eur_usd_spot": eur_usd_spot, "eur_usd_avg": eur_usd_avg},
        "target": {
            "rev25": t_rev25, "rev_1h25": t_rev_1h25, "rev_1h26": t_rev_1h26,
            "ebit25": t_ebit25, "ebit_1h25": t_ebit_1h25, "ebit_1h26": t_ebit_1h26,
            "da25": t_da25, "da_1h25": t_da_1h25, "da_1h26": t_da_1h26,
            "shares_m": t_shares, "share_price": t_share_px,
            "debt": t_debt, "leases": t_leases, "cash": t_cash, "restricted_cash": t_restricted,
        },
        "peers": peers_data,
        "metrics": metrics,
    }


def _build_forensic_qoe(rng: random.Random, seed: int, wave: int) -> dict[str, Any]:
    name, ticker, sector, hq = COMPANY_POOLS["forensic_qoe"][wave % len(COMPANY_POOLS["forensic_qoe"])]
    val_date = date(2026, 3, 20) if wave % 2 == 0 else date(2026, 4, 10)
    regime = (wave + int(hashlib.sha256(f"{seed}:qoe".encode()).hexdigest()[:2], 16)) % 2

    rev23 = round(rng.uniform(760, 1020), 1)
    rev24_cont = round(rev23 * rng.uniform(1.06, 1.11), 1)
    rev24_old = round(rev24_cont + rng.uniform(35.0, 62.0), 1)  # Recast in FY25 10-K
    rev25 = round(rev24_cont * rng.uniform(1.07, 1.13), 1)

    cogs24 = round(rev24_cont * rng.uniform(0.58, 0.64), 1)
    cogs25 = round(rev25 * rng.uniform(0.58, 0.65), 1)

    # Embedded accounting quality distortions in FY25
    # 1. Bad debt allowance rate dropped (reserve release inflates FY25 GAAP EBIT)
    gross_ar24 = round(rev24_cont * rng.uniform(0.145, 0.165), 1)
    allow_pct24 = round(rng.uniform(0.042, 0.052), 4)
    allow24 = round(gross_ar24 * allow_pct24, 2)
    net_ar24 = round(gross_ar24 - allow24, 2)

    gross_ar25 = round(rev25 * rng.uniform(0.205, 0.245), 1)  # Sharp DSO spike!
    allow_pct25 = round(allow_pct24 - rng.uniform(0.018, 0.025), 4)
    allow25 = round(gross_ar25 * allow_pct25, 2)
    net_ar25 = round(gross_ar25 - allow25, 2)
    # Reserve release benefit = what allowance WOULD have been at FY24 rate minus actual FY25 allowance
    reserve_release_benefit = round(gross_ar25 * allow_pct24 - allow25, 2)

    # 2. One-time asset sale / legal settlement gain recorded inside operating income
    one_time_gain25 = round(rng.uniform(16.0, 28.0), 1)

    da25 = round(rev25 * rng.uniform(0.044, 0.058), 1)
    sbc25 = round(rev25 * rng.uniform(0.036, 0.052), 1)
    clean_ebit25 = round(rev25 * rng.uniform(0.115, 0.145), 1)
    gaap_ebit25 = round(clean_ebit25 + one_time_gain25 + reserve_release_benefit, 2)
    clean_ebitda25 = round(clean_ebit25 + da25, 2)

    # Management Non-GAAP EBITDA: starts from GAAP EBIT (keeps one-time gain & reserve release!), adds D&A, SBC, and recurring restructuring
    recurring_restruct25 = round(rng.uniform(14.0, 24.0), 1)
    mgmt_adj_ebitda25 = round(gaap_ebit25 + da25 + sbc25 + recurring_restruct25, 2)
    nongaap_margin_wedge_bps = ((mgmt_adj_ebitda25 / rev25) - (clean_ebitda25 / rev25)) * 10000.0

    # Working capital & Cash Flow Statement
    inv24 = round(cogs24 * rng.uniform(0.18, 0.22), 1)
    inv25 = round(cogs25 * rng.uniform(0.22, 0.27), 1)
    ap24 = round(cogs24 * rng.uniform(0.14, 0.17), 1)
    ap25 = round(cogs25 * rng.uniform(0.13, 0.16), 1)

    d_ar = round(net_ar25 - net_ar24, 2)
    d_inv = round(inv25 - inv24, 2)
    d_ap = round(ap25 - ap24, 2)
    wc_cash_trap = round(d_ar + d_inv - d_ap, 2)  # Positive = cash outflow trapped in WC

    interest_exp25 = round(rng.uniform(28.0, 44.0), 1)
    tax_rate = 0.23
    pretax25 = round(gaap_ebit25 - interest_exp25, 2)
    tax25 = round(pretax25 * tax_rate, 2)
    gaap_ni25 = round(pretax25 - tax25, 2)

    cfo25 = round(gaap_ni25 + da25 + sbc25 - one_time_gain25 - wc_cash_trap, 2)
    capex25 = round(rev25 * rng.uniform(0.038, 0.052), 1)
    fcf25 = round(cfo25 - capex25, 2)
    sbc_adj_fcf25 = round(fcf25 - sbc25, 2)

    # Balance Sheet totals for Sloan Accrual Ratio
    assets24 = round(rev24_cont * rng.uniform(1.25, 1.45), 1)
    assets25 = round(assets24 + rng.uniform(95.0, 185.0), 1)
    avg_assets = 0.5 * (assets24 + assets25)
    sloan_accrual_pct = ((gaap_ni25 - cfo25) / avg_assets) * 100.0
    cash_conv_pct = (cfo25 / gaap_ni25) * 100.0

    # Working capital days (365-day ending balance convention explicitly stated)
    dso24 = (net_ar24 / rev24_cont) * 365.0
    dso25 = (net_ar25 / rev25) * 365.0
    dso_expansion = dso25 - dso24
    dio25 = (inv25 / cogs25) * 365.0
    dpo25 = (ap25 / cogs25) * 365.0
    ccc25 = dso25 + dio25 - dpo25

    # Debt & Covenants (regime controls breach vs compliant on Clean EBITDA basis!)
    cash25 = round(rng.uniform(65.0, 115.0), 1)
    restricted_cash25 = round(rng.uniform(15.0, 28.0), 1)
    cov_max_lev = 3.50
    cov_min_icr = 3.00
    target_lev = rng.uniform(3.75, 4.25) if regime == 0 else rng.uniform(2.65, 3.15)
    net_debt25 = round(clean_ebitda25 * target_lev, 1)
    leases25 = round(rng.uniform(48.0, 82.0), 1)
    funded_debt25 = round(net_debt25 + cash25 - leases25, 1)
    actual_lev = (funded_debt25 + leases25 - cash25) / clean_ebitda25
    actual_icr = clean_ebit25 / interest_exp25
    # Ensure interest coverage does not accidentally flip compliant case into breach
    if regime == 1 and actual_icr <= cov_min_icr + 0.25:
        interest_exp25 = round(clean_ebit25 / (cov_min_icr + 0.8), 1)
        pretax25 = round(gaap_ebit25 - interest_exp25, 2)
        tax25 = round(pretax25 * tax_rate, 2)
        gaap_ni25 = round(pretax25 - tax25, 2)
        cfo25 = round(gaap_ni25 + da25 + sbc25 - one_time_gain25 - wc_cash_trap, 2)
        fcf25 = round(cfo25 - capex25, 2)
        sbc_adj_fcf25 = round(fcf25 - sbc25, 2)
        sloan_accrual_pct = ((gaap_ni25 - cfo25) / avg_assets) * 100.0
        cash_conv_pct = (cfo25 / gaap_ni25) * 100.0
        actual_icr = clean_ebit25 / interest_exp25
    covenant_status = "COVENANT_BREACH" if (actual_lev > cov_max_lev or actual_icr < cov_min_icr) else "COVENANT_COMPLIANT"

    # Note: on Management's inflated Adjusted EBITDA, leverage LOOKS compliant even in breach regime!
    mgmt_lev = (funded_debt25 + leases25 - cash25) / mgmt_adj_ebitda25
    assert (regime == 0 and mgmt_lev < cov_max_lev) or regime == 1

    # Primary cash drag driver
    primary_drag = "AR_EXPANSION" if d_ar >= d_inv else "INVENTORY_BUILD"
    has_goodwill_impairment = bool(wave % 2 == 1)
    has_auditor_change = bool(wave % 2 == 0)
    has_icfr_weakness = False if wave % 2 == 0 else True

    metrics = [
        _metric("fy24_recast_revenue_m", "P1_reconciliation", "FY2024 Recast Continuing Revenue", "USD_M", "raw_accounting", rev24_cont),
        _metric("fy25_gaap_ebit_m", "P1_reconciliation", "FY2025 Reported GAAP Operating Income", "USD_M", "raw_accounting", gaap_ebit25),
        _metric("bad_debt_reserve_release_m", "P2_forensics_ops", "Implied EBIT Boost from Bad-Debt Allowance Rate Cut", "USD_M", "bridge_ltm", reserve_release_benefit, headline=True),
        _metric("fy25_clean_ebit_m", "P2_forensics_ops", "FY2025 Normalized Core EBIT (excl. one-time gain & reserve release)", "USD_M", "bridge_ltm", clean_ebit25, headline=True),
        _metric("fy25_clean_ebitda_m", "P2_forensics_ops", "FY2025 Normalized Clean Cash EBITDA", "USD_M", "bridge_ltm", clean_ebitda25, headline=True),
        _metric("nongaap_margin_wedge_bps", "P2_forensics_ops", "Management Non-GAAP vs Clean EBITDA Margin Spread", "BPS", "rate_bps", nongaap_margin_wedge_bps, headline=True),
        _metric("sloan_accrual_ratio_pct", "P2_forensics_ops", "FY2025 Sloan Accrual Ratio ((NI - CFO) / Avg Assets)", "PCT", "rate_pct", sloan_accrual_pct, headline=True),
        _metric("cash_conversion_pct", "P2_forensics_ops", "FY2025 Operating Cash Conversion (CFO / GAAP Net Income)", "PCT", "rate_pct", cash_conv_pct),
        _metric("sbc_adjusted_fcf_m", "P2_forensics_ops", "FY2025 SBC-Adjusted Free Cash Flow (CFO - CapEx - SBC)", "USD_M", "bridge_ltm", sbc_adj_fcf25, headline=True),
        _metric("fy24_dso_days", "P1_reconciliation", "FY2024 Days Sales Outstanding (Ending Net AR / Recast Rev * 365)", "DAYS", "derived_ratio", dso24),
        _metric("fy25_dso_days", "P1_reconciliation", "FY2025 Days Sales Outstanding (Ending Net AR / Rev * 365)", "DAYS", "derived_ratio", dso25),
        _metric("dso_expansion_days", "P2_forensics_ops", "YoY DSO Expansion (FY25 minus FY24)", "DAYS", "derived_ratio", dso_expansion, headline=True),
        _metric("fy25_ccc_days", "P2_forensics_ops", "FY2025 Cash Conversion Cycle (DSO + DIO - DPO)", "DAYS", "derived_ratio", ccc25),
        _metric("wc_cash_trap_m", "P2_forensics_ops", "FY2025 Net Cash Trapped in Working Capital (dAR + dInv - dAP)", "USD_M", "bridge_ltm", wc_cash_trap),
        _metric("clean_net_leverage_x", "P3_valuation_credit", "Net Debt (incl. Leases, excl. Restricted Cash) / Clean EBITDA", "X", "derived_ratio", actual_lev, headline=True),
        _metric("clean_interest_coverage_x", "P3_valuation_credit", "Clean EBIT / Interest Expense Coverage Ratio", "X", "derived_ratio", actual_icr),
        _metric("covenant_status", "P4_diagnostics", "Bank Covenant Compliance on Clean Basis (COVENANT_BREACH/COVENANT_COMPLIANT)", "ENUM", "enum", covenant_status, headline=True),
        _metric("primary_cash_drag_driver", "P4_diagnostics", "Primary Working Capital Cash Drag (AR_EXPANSION/INVENTORY_BUILD)", "ENUM", "enum", primary_drag),
        _metric("has_goodwill_impairment", "P4_diagnostics", "Goodwill Impairment Charge Recorded in FY2025", "BOOL", "boolean", has_goodwill_impairment),
        _metric("has_icfr_material_weakness", "P4_diagnostics", "Material Weakness in ICFR Disclosed in FY2025", "BOOL", "boolean", has_icfr_weakness),
    ]

    return {
        "archetype": "forensic_qoe",
        "company_name": name,
        "ticker": ticker,
        "sector": sector,
        "hq": hq,
        "valuation_date": val_date.isoformat(),
        "currency": "USD",
        "financials": {
            "rev23": rev23, "rev24_old": rev24_old, "rev24_cont": rev24_cont, "rev25": rev25,
            "cogs24": cogs24, "cogs25": cogs25,
            "gross_ar24": gross_ar24, "allow24": allow24, "net_ar24": net_ar24,
            "gross_ar25": gross_ar25, "allow25": allow25, "net_ar25": net_ar25,
            "allow_pct24": allow_pct24, "allow_pct25": allow_pct25,
            "inv24": inv24, "inv25": inv25, "ap24": ap24, "ap25": ap25,
            "one_time_gain25": one_time_gain25, "da25": da25, "sbc25": sbc25,
            "recurring_restruct25": recurring_restruct25,
            "gaap_ebit25": gaap_ebit25, "mgmt_adj_ebitda25": mgmt_adj_ebitda25,
            "interest_exp25": interest_exp25, "tax25": tax25, "gaap_ni25": gaap_ni25,
            "cfo25": cfo25, "capex25": capex25,
            "assets24": assets24, "assets25": assets25,
            "cash25": cash25, "restricted_cash25": restricted_cash25,
            "funded_debt25": funded_debt25, "leases25": leases25,
            "cov_max_lev": cov_max_lev, "cov_min_icr": cov_min_icr,
            "has_goodwill_impairment": has_goodwill_impairment,
            "has_auditor_change": has_auditor_change,
            "has_icfr_weakness": has_icfr_weakness,
        },
        "metrics": metrics,
    }


def _build_segment_sotp(rng: random.Random, seed: int, wave: int) -> dict[str, Any]:
    name, ticker, sector, hq = COMPANY_POOLS["segment_sotp"][wave % len(COMPANY_POOLS["segment_sotp"])]
    val_date = date(2026, 4, 15) if wave % 2 == 0 else date(2026, 5, 12)
    regime = (wave + int(hashlib.sha256(f"{seed}:sotp".encode()).hexdigest()[:2], 16)) % 2

    seg_names = ["Cloud Platform", "Precision Hardware", "Managed Services"]
    # Recast FY2023, FY2024, FY2025 segment revenues & EBIT & D&A
    rev23 = [round(rng.uniform(210, 290), 1), round(rng.uniform(420, 560), 1), round(rng.uniform(250, 340), 1)]
    g24 = [rng.uniform(0.18, 0.26), rng.uniform(0.03, 0.07), rng.uniform(0.07, 0.12)]
    g25 = [rng.uniform(0.20, 0.28), rng.uniform(0.02, 0.06), rng.uniform(0.08, 0.13)]
    rev24 = [round(r * (1 + g), 1) for r, g in zip(rev23, g24)]
    rev25 = [round(r * (1 + g), 1) for r, g in zip(rev24, g25)]

    # Segment reorganization in FY25: legacy unit transferred from Precision Hardware -> Cloud Platform!
    transfer_rev24 = round(rng.uniform(32.0, 54.0), 1)
    transfer_ebit24 = round(transfer_rev24 * rng.uniform(0.14, 0.20), 1)
    rev24_old_filing = [round(rev24[0] - transfer_rev24, 1), round(rev24[1] + transfer_rev24, 1), rev24[2]]

    m24 = [rng.uniform(0.21, 0.26), rng.uniform(0.13, 0.17), rng.uniform(0.15, 0.19)]
    # Force distinct clear margin-expansion winner
    expand_idx = 0 if wave % 2 == 0 else 2
    m25 = [
        m24[0] + (rng.uniform(0.032, 0.048) if expand_idx == 0 else rng.uniform(0.005, 0.014)),
        m24[1] + rng.uniform(-0.012, 0.004),
        m24[2] + (rng.uniform(0.034, 0.048) if expand_idx == 2 else rng.uniform(0.006, 0.014)),
    ]
    ebit24 = [round(r * m, 1) for r, m in zip(rev24, m24)]
    ebit24_old_filing = [round(ebit24[0] - transfer_ebit24, 1), round(ebit24[1] + transfer_ebit24, 1), ebit24[2]]
    ebit25 = [round(r * m, 1) for r, m in zip(rev25, m25)]
    da25 = [round(rev25[0] * 0.045, 1), round(rev25[1] * 0.062, 1), round(rev25[2] * 0.038, 1)]
    ebitda25 = [round(e + d, 1) for e, d in zip(ebit25, da25)]

    elim_rev24 = -round(rng.uniform(18.0, 32.0), 1)
    elim_rev25 = -round(rng.uniform(22.0, 38.0), 1)
    corp_ebit24 = -round(rng.uniform(44.0, 62.0), 1)
    corp_ebit25 = -round(rng.uniform(48.0, 68.0), 1)
    corp_da25 = round(rng.uniform(6.0, 10.0), 1)
    corp_ebitda25 = round(corp_ebit25 + corp_da25, 1)  # negative

    cons_rev24 = round(sum(rev24) + elim_rev24, 1)
    cons_rev25 = round(sum(rev25) + elim_rev25, 1)
    cons_ebit24 = round(sum(ebit24) + corp_ebit24, 1)
    cons_ebit25 = round(sum(ebit25) + corp_ebit25, 1)

    # Pure-play peer multiples (4 clean + 1 flagged outlier per segment)
    cloud_mults = sorted([round(rng.uniform(5.2, 8.4), 2) for _ in range(4)])
    cloud_outlier = round(rng.uniform(15.5, 19.8), 2)
    hw_mults = sorted([round(rng.uniform(7.5, 10.8), 2) for _ in range(4)])
    hw_outlier = round(rng.uniform(18.5, 22.0), 2)
    svc_mults = sorted([round(rng.uniform(10.2, 13.8), 2) for _ in range(4)])
    svc_outlier = round(rng.uniform(22.0, 27.5), 2)

    med_cloud_ev_rev = median(cloud_mults)
    med_hw_ev_ebitda = median(hw_mults)
    med_svc_ev_ebitda = median(svc_mults)

    ev_cloud = rev25[0] * med_cloud_ev_rev
    ev_hw = ebitda25[1] * med_hw_ev_ebitda
    ev_svc = ebitda25[2] * med_svc_ev_ebitda
    gross_seg_ev = ev_cloud + ev_hw + ev_svc
    gross_seg_ebitda = sum(ebitda25)
    blended_ebitda_mult = gross_seg_ev / gross_seg_ebitda
    # Capitalize corporate overhead at EBITDA-weighted blended segment multiple (negative EV impact)
    corp_overhead_ev = corp_ebitda25 * blended_ebitda_mult  # negative
    net_sotp_ev = gross_seg_ev + corp_overhead_ev

    debt25 = round(rng.uniform(340.0, 520.0), 1)
    leases25 = round(rng.uniform(65.0, 110.0), 1)
    cash25 = round(rng.uniform(160.0, 260.0), 1)
    restricted_cash25 = round(rng.uniform(20.0, 38.0), 1)
    minority25 = round(rng.uniform(18.0, 36.0), 1)
    net_debt25 = round(debt25 + leases25 - cash25, 1)
    shares_m = round(rng.uniform(60.0, 90.0), 2)

    sotp_eq = net_sotp_ev - net_debt25 - minority25
    sotp_px = sotp_eq / shares_m
    cur_px = round(sotp_px * (0.76 if regime == 1 else 1.21), 2)
    discount_pct = ((cur_px / sotp_px) - 1.0) * 100.0  # negative = trading at discount to SOTP
    if discount_pct <= -15.0:
        verdict = "DISCOUNT_OVER_15PCT"
    elif discount_pct >= 15.0:
        verdict = "PREMIUM_OVER_15PCT"
    else:
        verdict = "FAIRLY_VALUED"

    cloud_cagr_2y = (((rev25[0] / rev23[0]) ** 0.5) - 1.0) * 100.0
    margin_deltas_bps = [((ebit25[i] / rev25[i]) - (ebit24[i] / rev24[i])) * 10000.0 for i in range(3)]
    best_exp_i = max(range(3), key=lambda i: margin_deltas_bps[i])
    rev_inc = [rev25[i] - rev24[i] for i in range(3)]
    top_growth_i = max(range(3), key=lambda i: rev_inc[i])
    top_growth_contrib_pct = (rev_inc[top_growth_i] / (cons_rev25 - cons_rev24)) * 100.0

    metrics = [
        _metric("fy24_recast_cloud_rev_m", "P1_reconciliation", "FY2024 Recast Cloud Platform Segment Revenue", "USD_M", "raw_accounting", rev24[0], headline=True),
        _metric("fy24_recast_hw_rev_m", "P1_reconciliation", "FY2024 Recast Precision Hardware Segment Revenue", "USD_M", "raw_accounting", rev24[1]),
        _metric("fy25_consolidated_rev_m", "P1_reconciliation", "FY2025 Consolidated Revenue (after Eliminations)", "USD_M", "raw_accounting", cons_rev25),
        _metric("fy25_consolidated_ebit_m", "P1_reconciliation", "FY2025 Consolidated GAAP EBIT (after Corporate Overhead)", "USD_M", "raw_accounting", cons_ebit25),
        _metric("cloud_2y_cagr_pct", "P2_forensics_ops", "Cloud Platform 2-Year Revenue CAGR (FY23-FY25)", "PCT", "rate_pct", cloud_cagr_2y, headline=True),
        _metric("top_margin_expansion_segment", "P2_forensics_ops", "Segment with Highest YoY Operating Margin Expansion", "ENUM", "enum", seg_names[best_exp_i], headline=True),
        _metric("top_margin_expansion_bps", "P2_forensics_ops", "YoY Operating Margin Expansion of Top Segment", "BPS", "rate_bps", margin_deltas_bps[best_exp_i]),
        _metric("top_growth_driver_segment", "P2_forensics_ops", "Segment Contributing Most Incremental Revenue in FY25", "ENUM", "enum", seg_names[top_growth_i]),
        _metric("top_growth_contrib_pct", "P2_forensics_ops", "Top Segment Share of Consolidated Incremental Revenue", "PCT", "rate_pct", top_growth_contrib_pct),
        _metric("cloud_peer_median_ev_rev_x", "P3_valuation_credit", "Clean Pure-Play Cloud Peer Median EV/Revenue", "X", "derived_ratio", med_cloud_ev_rev),
        _metric("hw_peer_median_ev_ebitda_x", "P3_valuation_credit", "Clean Pure-Play Hardware Peer Median EV/EBITDA", "X", "derived_ratio", med_hw_ev_ebitda),
        _metric("svc_peer_median_ev_ebitda_x", "P3_valuation_credit", "Clean Pure-Play Services Peer Median EV/EBITDA", "X", "derived_ratio", med_svc_ev_ebitda),
        _metric("ev_cloud_segment_m", "P3_valuation_credit", "Implied Cloud Platform Segment Enterprise Value", "USD_M", "valuation_dcf", ev_cloud),
        _metric("gross_segments_ev_m", "P3_valuation_credit", "Gross Sum-of-Segments Enterprise Value (pre-Corporate)", "USD_M", "valuation_dcf", gross_seg_ev, headline=True),
        _metric("capitalized_corp_overhead_m", "P3_valuation_credit", "Capitalized Unallocated Corporate Overhead EV (negative)", "USD_M", "valuation_dcf", corp_overhead_ev, headline=True),
        _metric("net_sotp_ev_m", "P3_valuation_credit", "Net SOTP Enterprise Value", "USD_M", "valuation_dcf", net_sotp_ev),
        _metric("net_debt_incl_leases_m", "P3_valuation_credit", "Net Debt incl. ASC 842 Leases (excl. Restricted Cash)", "USD_M", "bridge_ltm", net_debt25),
        _metric("sotp_value_per_share_usd", "P3_valuation_credit", "Implied SOTP Equity Value per Share", "USD", "valuation_dcf", sotp_px, headline=True),
        _metric("conglomerate_discount_pct", "P3_valuation_credit", "Current Trading Premium/(Discount) vs SOTP (%)", "PCT", "valuation_dcf", discount_pct, headline=True),
        _metric("sotp_verdict", "P4_diagnostics", "SOTP Valuation Verdict (DISCOUNT_OVER_15PCT/FAIRLY_VALUED/PREMIUM_OVER_15PCT)", "ENUM", "enum", verdict, headline=True),
    ]

    return {
        "archetype": "segment_sotp",
        "company_name": name,
        "ticker": ticker,
        "sector": sector,
        "hq": hq,
        "valuation_date": val_date.isoformat(),
        "currency": "USD",
        "segments": {
            "names": seg_names,
            "rev23": rev23, "rev24": rev24, "rev25": rev25,
            "rev24_old_filing": rev24_old_filing,
            "ebit24": ebit24, "ebit25": ebit25,
            "ebit24_old_filing": ebit24_old_filing,
            "da25": da25, "ebitda25": ebitda25,
            "transfer_rev24": transfer_rev24, "transfer_ebit24": transfer_ebit24,
            "elim_rev24": elim_rev24, "elim_rev25": elim_rev25,
            "corp_ebit24": corp_ebit24, "corp_ebit25": corp_ebit25, "corp_da25": corp_da25,
            "cons_rev24": cons_rev24, "cons_rev25": cons_rev25,
            "cons_ebit24": cons_ebit24, "cons_ebit25": cons_ebit25,
        },
        "peers": {
            "cloud_clean": cloud_mults, "cloud_outlier": cloud_outlier,
            "hw_clean": hw_mults, "hw_outlier": hw_outlier,
            "svc_clean": svc_mults, "svc_outlier": svc_outlier,
        },
        "capital": {
            "debt25": debt25, "leases25": leases25, "cash25": cash25,
            "restricted_cash25": restricted_cash25, "minority25": minority25,
            "shares_m": shares_m, "share_price": cur_px,
        },
        "metrics": metrics,
    }


def _build_ma_capital_allocation(rng: random.Random, seed: int, wave: int) -> dict[str, Any]:
    name, ticker, sector, hq = COMPANY_POOLS["ma_capital_allocation"][wave % len(COMPANY_POOLS["ma_capital_allocation"])]
    val_date = date(2026, 6, 15) if wave % 2 == 0 else date(2026, 7, 10)
    regime = (wave + int(hashlib.sha256(f"{seed}:ma".encode()).hexdigest()[:2], 16)) % 2

    # Standalone Acquirer FY2025
    acq_rev = round(rng.uniform(1450, 2100), 1)
    acq_ebit = round(acq_rev * rng.uniform(0.16, 0.21), 1)
    acq_da = round(acq_rev * 0.048, 1)
    acq_ebitda = round(acq_ebit + acq_da, 1)
    acq_tax_rate = 0.24
    acq_shares_begin = round(rng.uniform(82.0, 112.0), 2)
    acq_repurchased_shares = round(rng.uniform(3.4, 5.4), 2)
    acq_sbc_issued_shares = round(acq_repurchased_shares * rng.uniform(0.35, 0.72), 2)
    acq_shares_end = round(acq_shares_begin - acq_repurchased_shares + acq_sbc_issued_shares, 2)
    acq_avg_buyback_px = round(rng.uniform(46.0, 68.0), 2)
    acq_buyback_dollars = round(acq_repurchased_shares * acq_avg_buyback_px, 1)
    acq_cur_px = round(acq_avg_buyback_px * rng.uniform(1.02, 1.12), 2)

    # Pre-deal Balance Sheet & Debt Maturity Waterfall (face value vs unamortized issuance discount!)
    mat_y1 = round(rng.uniform(90.0, 145.0), 1)
    mat_y2 = round(rng.uniform(115.0, 185.0), 1)
    mat_y3 = round(rng.uniform(150.0, 220.0), 1)
    mat_y4 = round(rng.uniform(160.0, 240.0), 1)
    mat_y5 = round(rng.uniform(180.0, 260.0), 1)
    mat_after = round(rng.uniform(220.0, 340.0), 1)
    acq_debt_face = round(mat_y1 + mat_y2 + mat_y3 + mat_y4 + mat_y5 + mat_after, 1)
    unamort_disc = round(rng.uniform(14.0, 24.0), 1)
    acq_debt_carrying = round(acq_debt_face - unamort_disc, 1)
    acq_leases = round(rng.uniform(75.0, 120.0), 1)
    acq_cash = round(rng.uniform(320.0, 480.0), 1)
    acq_restricted = round(rng.uniform(25.0, 42.0), 1)
    acq_goodwill = round(rng.uniform(420.0, 680.0), 1)
    acq_intang = round(rng.uniform(160.0, 260.0), 1)
    acq_equity = round(rng.uniform(1050.0, 1450.0), 1)

    acq_avg_debt_rate = round(rng.uniform(0.052, 0.060), 4)
    acq_floating_share = 0.35
    acq_int_exp = round(acq_debt_face * acq_avg_debt_rate, 2)
    acq_ni = round((acq_ebit - acq_int_exp) * (1.0 - acq_tax_rate), 2)
    acq_eps = acq_ni / acq_shares_end

    # Pre-deal ROIC (NOPAT / Invested Capital = Total Debt Face + Leases + Equity - Unrestricted Cash)
    nopat = acq_ebit * (1.0 - acq_tax_rate)
    inv_cap_incl_gw = acq_debt_face + acq_leases + acq_equity - acq_cash
    inv_cap_excl_gw = inv_cap_incl_gw - acq_goodwill - acq_intang
    roic_incl_gw = (nopat / inv_cap_incl_gw) * 100.0
    roic_excl_gw = (nopat / inv_cap_excl_gw) * 100.0

    # TargetCo Acquisition (Form 8-K Item 2.01 — debt & cash funded)
    tgt_name = "Vanguard Fluidics LLC" if wave % 2 == 0 else "Orion Precision Controls Inc."
    tgt_rev = round(acq_rev * rng.uniform(0.24, 0.34), 1)
    tgt_ebitda_margin = rng.uniform(0.23, 0.28) if regime == 1 else rng.uniform(0.14, 0.175)
    tgt_ebitda = round(tgt_rev * tgt_ebitda_margin, 1)
    tgt_da = round(tgt_rev * 0.042, 1)
    tgt_ebit = round(tgt_ebitda - tgt_da, 1)

    purchase_mult = rng.uniform(9.2, 10.4) if regime == 1 else rng.uniform(14.5, 16.5)
    purchase_price_eq = round(tgt_ebitda * purchase_mult, 1)
    tgt_net_book_assets = round(purchase_price_eq * rng.uniform(0.32, 0.42), 1)
    intang_stepup = round(purchase_price_eq * rng.uniform(0.24, 0.30), 1)
    intang_life_yrs = 10
    incr_amort = intang_stepup / intang_life_yrs
    goodwill_created = round(purchase_price_eq - tgt_net_book_assets - intang_stepup, 1)

    cash_used = round(min(acq_cash * 0.45, purchase_price_eq * 0.22), 1)
    new_debt_total = round(purchase_price_eq - cash_used, 1)
    new_tlb_float = round(new_debt_total * 0.60, 1)
    new_notes_fixed = round(new_debt_total - new_tlb_float, 1)
    sofr = 0.0440
    tlb_spread = 0.0260
    tlb_rate = sofr + tlb_spread  # 7.00%
    notes_rate = 0.0680 if regime == 1 else 0.0760
    foregone_cash_yield = 0.0400

    runrate_synergies = round(tgt_rev * (rng.uniform(0.045, 0.060) if regime == 1 else rng.uniform(0.015, 0.022)), 1)
    y1_synergy_phase = 0.60
    y1_synergies = runrate_synergies * y1_synergy_phase
    y1_integration_costs = round(runrate_synergies * 0.55, 1)  # One-time, excluded from Adjusted PF EBITDA & Adjusted PF EPS!

    # Pro-Forma Year-1 Combined (Adjusted for run-rate / phased synergies, excl. one-time integration costs, incl. intang amort!)
    pf_rev = acq_rev + tgt_rev
    pf_adj_ebitda = acq_ebitda + tgt_ebitda + y1_synergies
    pf_ebit = acq_ebit + tgt_ebit + y1_synergies - incr_amort
    new_debt_interest = new_tlb_float * tlb_rate + new_notes_fixed * notes_rate
    foregone_interest_inc = cash_used * foregone_cash_yield
    pf_net_int_exp = acq_int_exp + new_debt_interest + foregone_interest_inc
    pf_ni = (pf_ebit - pf_net_int_exp) * (1.0 - acq_tax_rate)
    pf_eps = pf_ni / acq_shares_end
    eps_accretion_pct = ((pf_eps / acq_eps) - 1.0) * 100.0
    # Deal terms influence the outcome. Classify actual pro-forma EPS even
    # when a draw lands within two percentage points of standalone EPS.
    deal_verdict = "ACCRETIVE" if eps_accretion_pct > 0 else "DILUTIVE"

    # Buyback vs SBC efficiency
    gross_buyback_yield_pct = (acq_buyback_dollars / (acq_shares_end * acq_cur_px)) * 100.0
    net_share_reduction_pct = ((acq_shares_begin - acq_shares_end) / acq_shares_begin) * 100.0
    sbc_offset_pct = (acq_sbc_issued_shares / acq_repurchased_shares) * 100.0

    # Debt maturity wall & +250 bps refinancing/floating stress test
    pf_total_debt_face = acq_debt_face + new_debt_total
    pf_cash = acq_cash - cash_used
    pf_net_debt = pf_total_debt_face + acq_leases - pf_cash
    pf_net_leverage = pf_net_debt / pf_adj_ebitda
    # Existing debt maturing in 24M (Y1+Y2) as % of existing debt face value
    mat_24m_pct = ((mat_y1 + mat_y2) / acq_debt_face) * 100.0
    # Stress test: +250 bps applied to (new floating TLB + existing floating debt + existing fixed debt maturing in 24M? Pin unambiguously:
    # Apply +250 bps shock to ALL floating-rate debt (existing floating share of legacy debt + new TLB) plus all legacy debt maturing within 24 months that is fixed-rate!)
    # Even cleaner & 100% unambiguous: Legacy debt is 100% fixed rate; New TLB is 100% floating rate!
    # So +250 bps shock hits: (Legacy Y1+Y2 maturing debt) + (New Floating TLB)! Zero overlap!
    shock_bps = 0.0250
    shocked_debt_base = mat_y1 + mat_y2 + new_tlb_float
    stressed_int_exp = pf_net_int_exp + shocked_debt_base * shock_bps
    stressed_icr = pf_ebit / stressed_int_exp

    metrics = [
        _metric("standalone_diluted_eps_usd", "P1_reconciliation", "Standalone FY2025 Diluted EPS", "USD", "derived_ratio", acq_eps, headline=True),
        _metric("existing_debt_face_m", "P1_reconciliation", "Pre-Deal Total Debt Principal Face Value (Note 7)", "USD_M", "raw_accounting", acq_debt_face),
        _metric("goodwill_created_ppa_m", "P1_reconciliation", "Goodwill Created in Purchase Price Allocation", "USD_M", "bridge_ltm", goodwill_created, headline=True),
        _metric("incr_intang_amort_m", "P1_reconciliation", "Annual Incremental Intangible Amortization", "USD_M", "bridge_ltm", incr_amort),
        _metric("predeal_roic_incl_gw_pct", "P2_forensics_ops", "Pre-Deal ROIC Including Goodwill & Intangibles", "PCT", "rate_pct", roic_incl_gw, headline=True),
        _metric("predeal_roic_excl_gw_pct", "P2_forensics_ops", "Pre-Deal ROIC Excluding Goodwill & Intangibles", "PCT", "rate_pct", roic_excl_gw),
        _metric("gross_buyback_yield_pct", "P2_forensics_ops", "FY2025 Gross Share Buyback Yield", "PCT", "rate_pct", gross_buyback_yield_pct),
        _metric("net_share_reduction_pct", "P2_forensics_ops", "FY2025 Net Share Count Reduction (%)", "PCT", "rate_pct", net_share_reduction_pct),
        _metric("sbc_buyback_offset_pct", "P2_forensics_ops", "Share Repurchases Offset by SBC Issuance (%)", "PCT", "rate_pct", sbc_offset_pct, headline=True),
        _metric("pf_combined_rev_m", "P3_valuation_credit", "Pro-Forma Combined Revenue", "USD_M", "bridge_ltm", pf_rev),
        _metric("pf_adj_ebitda_m", "P3_valuation_credit", "Pro-Forma Year-1 Adjusted EBITDA (incl. Phased Synergies)", "USD_M", "bridge_ltm", pf_adj_ebitda, headline=True),
        _metric("pf_net_interest_m", "P3_valuation_credit", "Pro-Forma Net Interest Expense (incl. Foregone Cash Yield)", "USD_M", "bridge_ltm", pf_net_int_exp),
        _metric("pf_diluted_eps_usd", "P3_valuation_credit", "Pro-Forma Year-1 Adjusted Diluted EPS", "USD", "valuation_dcf", pf_eps, headline=True),
        _metric("eps_accretion_dilution_pct", "P3_valuation_credit", "Year-1 EPS Accretion / (Dilution) (%)", "PCT", "valuation_dcf", eps_accretion_pct, headline=True),
        _metric("debt_maturing_24m_pct", "P3_valuation_credit", "Legacy Debt Principal Maturing Within 24 Months (%)", "PCT", "rate_pct", mat_24m_pct),
        _metric("pf_net_leverage_x", "P3_valuation_credit", "Pro-Forma Net Debt (Face + Leases - Cash) / PF EBITDA", "X", "derived_ratio", pf_net_leverage, headline=True),
        _metric("stressed_interest_exp_m", "P3_valuation_credit", "Stressed PF Interest Expense (+250 bps Refi & Floating Shock)", "USD_M", "bridge_ltm", stressed_int_exp),
        _metric("stressed_interest_coverage_x", "P3_valuation_credit", "Stressed PF EBIT / Interest Coverage Ratio", "X", "derived_ratio", stressed_icr),
        _metric("deal_eps_verdict", "P4_diagnostics", "Year-1 Deal EPS Verdict (ACCRETIVE/DILUTIVE)", "ENUM", "enum", deal_verdict, headline=True),
        _metric("high_refi_wall_gt_20pct", "P4_diagnostics", "Legacy 24-Month Maturity Wall Exceeds 20% of Legacy Principal", "BOOL", "boolean", mat_24m_pct > 20.0),
    ]

    return {
        "archetype": "ma_capital_allocation",
        "company_name": name,
        "ticker": ticker,
        "sector": sector,
        "hq": hq,
        "valuation_date": val_date.isoformat(),
        "currency": "USD",
        "acquirer": {
            "rev": acq_rev, "ebit": acq_ebit, "da": acq_da, "ebitda": acq_ebitda,
            "tax_rate_pct": round(acq_tax_rate * 100, 2),
            "shares_begin_m": acq_shares_begin, "repurchased_m": acq_repurchased_shares,
            "sbc_issued_m": acq_sbc_issued_shares, "shares_end_m": acq_shares_end,
            "avg_buyback_px": acq_avg_buyback_px, "buyback_dollars_m": acq_buyback_dollars,
            "share_price": acq_cur_px,
            "maturities": [mat_y1, mat_y2, mat_y3, mat_y4, mat_y5, mat_after],
            "debt_face": acq_debt_face, "unamort_disc": unamort_disc, "debt_carrying": acq_debt_carrying,
            "avg_debt_rate_pct": round(acq_avg_debt_rate * 100, 2),
            "leases": acq_leases, "cash": acq_cash, "restricted_cash": acq_restricted,
            "goodwill": acq_goodwill, "intang": acq_intang, "equity": acq_equity,
        },
        "target": {
            "name": tgt_name, "rev": tgt_rev, "ebitda": tgt_ebitda, "da": tgt_da, "ebit": tgt_ebit,
            "purchase_price_eq": purchase_price_eq, "net_book_assets": tgt_net_book_assets,
            "intang_stepup": intang_stepup, "intang_life_yrs": intang_life_yrs,
            "cash_used": cash_used, "new_tlb_float": new_tlb_float, "new_notes_fixed": new_notes_fixed,
            "sofr_pct": round(sofr * 100, 2), "tlb_spread_bps": int(round(tlb_spread * 10000)),
            "notes_rate_pct": round(notes_rate * 100, 2), "foregone_cash_yield_pct": round(foregone_cash_yield * 100, 2),
            "runrate_synergies": runrate_synergies, "y1_synergy_phase_pct": round(y1_synergy_phase * 100, 1),
            "y1_integration_costs": y1_integration_costs,
        },
        "metrics": metrics,
    }


def _build_turnaround_unit_econ(rng: random.Random, seed: int, wave: int) -> dict[str, Any]:
    name, ticker, sector, hq = COMPANY_POOLS["turnaround_unit_econ"][wave % len(COMPANY_POOLS["turnaround_unit_econ"])]
    val_date = date(2026, 3, 28) if wave % 2 == 0 else date(2026, 4, 22)
    regime = (wave + int(hashlib.sha256(f"{seed}:unit".encode()).hexdigest()[:2], 16)) % 2

    # SaaS / Recurring Install-Base Model (FY2024 -> FY2025 -> FY2026 Scenario Projections)
    begin_arr25 = round(rng.uniform(360.0, 520.0), 1)
    begin_cust25 = int(rng.randrange(1400, 2200, 20))
    churned_cust25 = int(round(begin_cust25 * rng.uniform(0.065, 0.105)))
    new_cust25 = int(round(begin_cust25 * rng.uniform(0.18, 0.26)))
    end_cust25 = begin_cust25 - churned_cust25 + new_cust25
    logo_churn_rate = churned_cust25 / begin_cust25

    churned_arr25 = round(begin_arr25 * rng.uniform(0.060, 0.095), 1)
    expansion_arr25 = round(begin_arr25 * rng.uniform(0.135, 0.215), 1)
    new_logo_arr25 = round(begin_arr25 * rng.uniform(0.145, 0.215), 1)
    end_arr25 = round(begin_arr25 - churned_arr25 + expansion_arr25 + new_logo_arr25, 1)
    net_new_arr25 = round(end_arr25 - begin_arr25, 1)

    gdr_pct = ((begin_arr25 - churned_arr25) / begin_arr25) * 100.0
    nrr_pct = ((begin_arr25 - churned_arr25 + expansion_arr25) / begin_arr25) * 100.0

    # GAAP Revenue splits Subscription vs Low-Margin Professional Services (trap!)
    sub_rev24 = round(begin_arr25 * rng.uniform(0.91, 0.96), 1)
    svc_rev24 = round(sub_rev24 * rng.uniform(0.14, 0.20), 1)
    tot_rev24 = round(sub_rev24 + svc_rev24, 1)

    sub_rev25 = round(0.5 * (begin_arr25 + end_arr25) * rng.uniform(0.98, 1.01), 1)
    svc_rev25 = round(sub_rev25 * rng.uniform(0.12, 0.17), 1)
    tot_rev25 = round(sub_rev25 + svc_rev25, 1)

    sub_cogs25 = round(sub_rev25 * rng.uniform(0.18, 0.24), 1)
    svc_cogs25 = round(svc_rev25 * rng.uniform(0.76, 0.86), 1)  # Low margin services!
    sub_gm_pct = ((sub_rev25 - sub_cogs25) / sub_rev25) * 100.0
    blended_gm_pct = ((tot_rev25 - sub_cogs25 - svc_cogs25) / tot_rev25) * 100.0

    # S&M split: New-Logo Acquisition S&M vs Customer Success/Renewal S&M (trap!)
    sm_new_logo25 = round(new_logo_arr25 * rng.uniform(1.15, 1.55), 1)
    sm_renewal25 = round(begin_arr25 * rng.uniform(0.08, 0.12), 1)
    sm_total25 = round(sm_new_logo25 + sm_renewal25, 1)
    rd25 = round(tot_rev25 * rng.uniform(0.19, 0.24), 1)
    ga25 = round(tot_rev25 * rng.uniform(0.10, 0.13), 1)

    ebit25 = round((tot_rev25 - sub_cogs25 - svc_cogs25) - sm_total25 - rd25 - ga25, 2)
    da25 = round(tot_rev25 * 0.042, 1)
    ebitda25 = round(ebit25 + da25, 2)
    ebitda24 = round(tot_rev24 * ((ebitda25 / tot_rev25) - rng.uniform(0.025, 0.055)), 2)
    incr_ebitda_margin_pct = ((ebitda25 - ebitda24) / (tot_rev25 - tot_rev24)) * 100.0

    cfo25 = round(ebitda25 + rng.uniform(18.0, 38.0), 1)
    capex25 = round(tot_rev25 * 0.035, 1)
    fcf25 = round(cfo25 - capex25, 1)
    rev_growth25_pct = ((tot_rev25 / tot_rev24) - 1.0) * 100.0
    fcf_margin25_pct = (fcf25 / tot_rev25) * 100.0
    rule_of_40 = rev_growth25_pct + fcf_margin25_pct

    # Unit economics (in USD thousands for CAC & ARPU)
    new_logo_arpu_k = (new_logo_arr25 * 1000.0) / new_cust25  # USD thousands / customer / year
    cac_k = (sm_new_logo25 * 1000.0) / new_cust25             # USD thousands / new logo
    sub_gm_dec = sub_gm_pct / 100.0
    cac_payback_months = (cac_k / (new_logo_arpu_k * sub_gm_dec)) * 12.0
    ltv_k = (new_logo_arpu_k * sub_gm_dec) / logo_churn_rate
    ltv_cac = ltv_k / cac_k

    # 3-Scenario FY2026 Projection & Valuation (Base 50%, Bull 25%, Bear 25%)
    # Explicit institutional scenario drivers: FY26 Ending ARR = end_arr25 * (NRR_scen + New_Logo_Growth_scen)
    # Valuation: EV = FY26 Ending ARR * Target EV/ARR Multiple; EqV = EV - Net Debt
    shares_m = round(rng.uniform(42.0, 68.0), 2)
    debt25 = round(rng.uniform(120.0, 210.0), 1)
    leases25 = round(rng.uniform(28.0, 48.0), 1)
    cash25 = round(rng.uniform(180.0, 290.0), 1)
    restricted_cash25 = round(rng.uniform(12.0, 22.0), 1)
    net_debt25 = round(debt25 + leases25 - cash25, 1)  # often net cash!

    scen = {
        "base": {"prob": 0.50, "arr_growth": 0.20, "ev_arr_mult": 6.5},
        "bull": {"prob": 0.25, "arr_growth": 0.30, "ev_arr_mult": 8.5},
        "bear": {"prob": 0.25, "arr_growth": 0.08, "ev_arr_mult": 4.2},
    }
    px_scen = {}
    for k, s in scen.items():
        arr26 = end_arr25 * (1.0 + s["arr_growth"])
        ev26 = arr26 * s["ev_arr_mult"]
        px_scen[k] = (ev26 - net_debt25) / shares_m

    pw_target_px = sum(scen[k]["prob"] * px_scen[k] for k in ("base", "bull", "bear"))
    # Set current share price to produce clear Asymmetric Long (regime 1) vs Asymmetric Short (regime 0)
    cur_px = round(px_scen["bear"] * 1.18 if regime == 1 else px_scen["bull"] * 0.88, 2)
    bull_upside_pct = ((px_scen["bull"] / cur_px) - 1.0) * 100.0
    bear_downside_pct = ((cur_px - px_scen["bear"]) / cur_px) * 100.0  # positive magnitude of downside
    assert bull_upside_pct > 0 and bear_downside_pct > 0
    rr_ratio = bull_upside_pct / bear_downside_pct
    if rr_ratio >= 2.0:
        rr_verdict = "ASYMMETRIC_LONG"
    elif rr_ratio <= 0.75:
        rr_verdict = "ASYMMETRIC_SHORT"
    else:
        rr_verdict = "BALANCED"

    # Break-even Subscription Revenue where Operating Income (EBIT) = 0 holding Fixed OpEx + Services GP constant
    svc_gp25 = svc_rev25 - svc_cogs25
    fixed_opex25 = sm_total25 + rd25 + ga25
    breakeven_sub_rev = (fixed_opex25 - svc_gp25) / sub_gm_dec

    metrics = [
        _metric("fy25_ending_arr_m", "P1_reconciliation", "FY2025 Ending Annual Recurring Revenue (ARR)", "USD_M", "bridge_ltm", end_arr25, headline=True),
        _metric("fy25_net_new_arr_m", "P1_reconciliation", "FY2025 Net New ARR", "USD_M", "bridge_ltm", net_new_arr25),
        _metric("gdr_pct", "P2_forensics_ops", "FY2025 Gross Dollar Retention (GDR)", "PCT", "rate_pct", gdr_pct),
        _metric("nrr_pct", "P2_forensics_ops", "FY2025 Net Dollar Retention (NRR)", "PCT", "rate_pct", nrr_pct, headline=True),
        _metric("sub_gross_margin_pct", "P2_forensics_ops", "FY2025 Pure Subscription Gross Margin (%)", "PCT", "rate_pct", sub_gm_pct, headline=True),
        _metric("blended_gross_margin_pct", "P1_reconciliation", "FY2025 Blended Consolidated Gross Margin (%)", "PCT", "rate_pct", blended_gm_pct),
        _metric("new_logo_cac_k", "P2_forensics_ops", "New-Logo CAC (New-Logo S&M / New Customers)", "USD_K", "derived_ratio", cac_k, headline=True),
        _metric("cac_payback_months", "P2_forensics_ops", "CAC Payback Period (Months, Subscription GM Basis)", "MONTHS", "derived_ratio", cac_payback_months, headline=True),
        _metric("ltv_cac_ratio_x", "P2_forensics_ops", "Unit LTV / CAC Ratio (Logo Churn Basis)", "X", "derived_ratio", ltv_cac),
        _metric("rule_of_40_score", "P2_forensics_ops", "FY2025 Rule of 40 Score (Rev Growth % + FCF Margin %)", "PCT", "rate_pct", rule_of_40, headline=True),
        _metric("incremental_ebitda_margin_pct", "P2_forensics_ops", "FY2025 Incremental EBITDA Margin (Operating Leverage)", "PCT", "rate_pct", incr_ebitda_margin_pct),
        _metric("breakeven_sub_rev_m", "P3_valuation_credit", "EBIT Break-Even Subscription Revenue (holding Services GP & OpEx fixed)", "USD_M", "valuation_dcf", breakeven_sub_rev),
        _metric("net_debt_incl_leases_m", "P1_reconciliation", "Net Debt / (Net Cash) incl. Leases, excl. Restricted Cash", "USD_M", "bridge_ltm", net_debt25),
        _metric("base_target_price_usd", "P3_valuation_credit", "Base-Case Implied Target Share Price", "USD", "valuation_dcf", px_scen["base"]),
        _metric("bull_target_price_usd", "P3_valuation_credit", "Bull-Case Implied Target Share Price", "USD", "valuation_dcf", px_scen["bull"]),
        _metric("bear_target_price_usd", "P3_valuation_credit", "Bear-Case Implied Target Share Price", "USD", "valuation_dcf", px_scen["bear"]),
        _metric("prob_weighted_price_usd", "P3_valuation_credit", "Probability-Weighted Expected Target Share Price", "USD", "valuation_dcf", pw_target_px, headline=True),
        _metric("risk_reward_ratio_x", "P3_valuation_credit", "Risk/Reward Asymmetry Ratio (Bull Upside % / Bear Downside %)", "X", "derived_ratio", rr_ratio, headline=True),
        _metric("risk_reward_verdict", "P4_diagnostics", "Risk/Reward Verdict (ASYMMETRIC_LONG/BALANCED/ASYMMETRIC_SHORT)", "ENUM", "enum", rr_verdict, headline=True),
        _metric("passes_rule_of_40", "P4_diagnostics", "Company Meets or Exceeds Rule of 40 Threshold (>= 40%)", "BOOL", "boolean", rule_of_40 >= 40.0),
    ]

    return {
        "archetype": "turnaround_unit_econ",
        "company_name": name,
        "ticker": ticker,
        "sector": sector,
        "hq": hq,
        "valuation_date": val_date.isoformat(),
        "currency": "USD",
        "ops": {
            "begin_arr25": begin_arr25, "churned_arr25": churned_arr25,
            "expansion_arr25": expansion_arr25, "new_logo_arr25": new_logo_arr25, "end_arr25": end_arr25,
            "begin_cust25": begin_cust25, "churned_cust25": churned_cust25,
            "new_cust25": new_cust25, "end_cust25": end_cust25,
            "sub_rev24": sub_rev24, "svc_rev24": svc_rev24, "tot_rev24": tot_rev24,
            "sub_rev25": sub_rev25, "svc_rev25": svc_rev25, "tot_rev25": tot_rev25,
            "sub_cogs25": sub_cogs25, "svc_cogs25": svc_cogs25,
            "sm_new_logo25": sm_new_logo25, "sm_renewal25": sm_renewal25, "sm_total25": sm_total25,
            "rd25": rd25, "ga25": ga25, "ebit25": ebit25, "da25": da25,
            "ebitda24": ebitda24, "ebitda25": ebitda25, "cfo25": cfo25, "capex25": capex25,
            "shares_m": shares_m, "debt25": debt25, "leases25": leases25,
            "cash25": cash25, "restricted_cash25": restricted_cash25, "share_price": cur_px,
            "scenarios": scen,
        },
        "metrics": metrics,
    }


BUILDERS = {
    "initiation_dcf": _build_initiation_dcf,
    "comps_calendarized": _build_comps_calendarized,
    "forensic_qoe": _build_forensic_qoe,
    "segment_sotp": _build_segment_sotp,
    "ma_capital_allocation": _build_ma_capital_allocation,
    "turnaround_unit_econ": _build_turnaround_unit_econ,
}


def build_world(archetype: str, seed: int, wave: int, index: int) -> dict[str, Any]:
    rng = random.Random(f"secana:{seed}:{archetype}:{wave}")
    world = BUILDERS[archetype](rng, seed, wave)
    slug = f"secana-{index:02d}-{archetype.replace('_', '-')}-w{wave + 1}"
    world["task_id"] = slug
    world["seed"] = seed
    world["wave"] = wave + 1
    return world
