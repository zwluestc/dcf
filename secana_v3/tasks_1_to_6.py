"""Upgraded Tasks 01-06 for secana_v3: wraps secana_hard's 6 ultra-hard VDR worlds with:
  - Fixed micro-conventions discovered in 4-model consensus audit (v3-01 kd/taper, v3-05 net interest/IC_ELIM)
  - Full L1-L5 structured GT: fact_registry, L3 1st/2nd-derivative trends, L4 accounting bridges (Gap Gate >= 1.25x),
    and L5 objective +-1 sigma Tornado value drivers (Gap Gate 1-2 >= 1.25x, 2-3 >= 1.15x)
  - Public `market/historical_kpi_dispersion.csv` + `facts_template.json`
  - Independent Path B zero-private-input public solver producing output.xlsx + report_facts.json + report.md
"""
from __future__ import annotations

import csv
import json
from pathlib import Path
import sys
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "secana_hard") not in sys.path:
    sys.path.insert(0, str(ROOT / "secana_hard"))
if str(ROOT / "secana_v3") not in sys.path:
    sys.path.insert(0, str(ROOT / "secana_v3"))

from dataroom_hard import emit_hard_dataroom
from public_solver_hard import (
    _solve_hard_01,
    _solve_hard_02,
    _solve_hard_03,
    _solve_hard_04,
    _solve_hard_05,
    _solve_hard_06,
)
from schema_v3 import (
    compute_tornado_drivers,
    make_attribution,
    make_facts_template,
    make_trend,
)
from world_hard import build_hard_world
from xlsx_io import read_xlsx, write_xlsx


V3_MAP_1_TO_6 = [
    ("v3-01-cloud-dcf-forensic", "hard_01_company_dcf_forensic"),
    ("v3-02-separator-supply-cost-curve", "hard_02_industry_supply_cost_curve"),
    ("v3-03-medtech-forensic-qoe-credit", "hard_03_company_forensic_qoe_credit"),
    ("v3-04-industrial-comps-calendar-split", "hard_04_industry_comps_calendar_split"),
    ("v3-05-conglom-sotp-ma-swap-credit", "hard_05_company_sotp_ma_swap_credit"),
    ("v3-06-saas-cohort-unit-econ", "hard_06_industry_cohort_unit_econ"),
]


def _mval(metrics: list[dict[str, Any]], mid: str) -> Any:
    for m in metrics:
        if m["metric_id"] == mid:
            return m["value"]
    raise KeyError(mid)


def _write_csv(path: Path, header: list[str], rows: list[list[Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)


def _read_dispersion_csv(path: Path) -> tuple[dict[str, float], dict[str, float]]:
    """Return (sigmas_by_var, meta_by_key) from market/historical_kpi_dispersion.csv."""
    sigmas: dict[str, float] = {}
    meta: dict[str, float] = {}
    with path.open("r", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            kind = row["record_type"].strip()
            key = row["key"].strip()
            val = float(row["value"])
            if kind == "SIGMA":
                sigmas[key] = val
            else:
                meta[key] = val
    return sigmas, meta


def _dcf_ev_01(params: dict[str, float], base_ltm_rev: float, base_da_m: float, tax: float, g_term: float) -> float:
    g0 = params["ltm_organic_growth_pct"] / 100.0
    wacc = params["wacc_pct"] / 100.0
    ebit_m = params["ebit_margin_pct"] / 100.0
    cap_m = params["capex_margin_pct"] / 100.0
    nwc_p = params["nwc_pct_rev"] / 100.0
    prev = base_ltm_rev
    pv = 0.0
    fcff5 = 0.0
    for t in range(1, 6):
        gt = g0 + (g_term - g0) * (t / 5.0)
        rev_t = prev * (1.0 + gt)
        fcff_t = rev_t * ebit_m * (1.0 - tax) + rev_t * base_da_m - rev_t * cap_m - (rev_t - prev) * nwc_p
        pv += fcff_t / ((1.0 + wacc) ** t)
        fcff5 = fcff_t
        prev = rev_t
    tv = fcff5 * (1.0 + g_term) / (wacc - g_term)
    return pv + tv / ((1.0 + wacc) ** 5)


def _compute_l3_l4_l5_for_1_to_6(
    v3_id: str,
    vals: dict[str, Any],
    extras: dict[str, Any],
    sigmas: dict[str, float],
    meta: dict[str, float],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    """Deterministic L3 trends, L4 bridge attributions, and L5 +-1 sigma Tornado drivers.

    Shared pure math helper invoked independently by BOTH Path A (world build) and Path B (public solver)
    using only public inputs from the VDR!
    """
    if v3_id == "v3-01-cloud-dcf-forensic":
        fy24_rev = float(vals["fy24_continuing_revenue_m"])
        fy25_rev = float(extras["fy25_rev"])
        ltm_rev = float(vals["ltm_normalized_revenue_m"])
        fy25_yoy = (fy25_rev / fy24_rev - 1.0) * 100.0
        ltm_vs_fy25 = (ltm_rev / fy25_rev - 1.0) * 100.0
        h1_yoy = float(vals["ltm_organic_growth_pct"])
        trends = [
            make_trend(
                "ltm_revenue_yoy_growth",
                "LTM Normalized Revenue Step-Up vs FY25 Continuing YoY Growth",
                prior_pct=fy25_yoy,
                current_pct=ltm_vs_fy25,
                anchors=["ltm revenue", "ltm normalized revenue", "ltm_revenue_yoy_growth"],
            ),
            make_trend(
                "h1_2026_organic_revenue_yoy",
                "1H FY2026 Organic YoY Revenue Growth vs FY25 Continuing YoY",
                prior_pct=fy25_yoy,
                current_pct=h1_yoy,
                anchors=["1h fy2026 organic", "1h26 yoy", "h1_2026_organic_revenue_yoy"],
            ),
        ]
        # L4 exact bridge: LTM Normalized EBIT - FY25 GAAP EBIT
        litig = float(extras["one_time_litig_m"])
        aff_ebit = -float(vals["affiliate_revenue_adjustment_m"]) * (float(extras["affiliate_gm_pct"]) / 100.0)
        rep_h1_delta = float(extras["gaap_ebit_1h26_m"]) - float(extras["ebit_1h25_m"])
        attributions = [
            make_attribution(
                "ltm_vs_fy25_ebit_bridge_m",
                "LTM Normalized EBIT vs FY2025 GAAP EBIT Bridge",
                "USD_M",
                [
                    ("one_time_litigation_addback", "One-Time Patent Litigation Settlement Add-Back", litig),
                    ("affiliate_consignment_ebit_reversal", "Related-Party Unsold Consignment EBIT Reversal", aff_ebit),
                    ("reported_h1_gaap_ebit_change", "Reported 1H FY2026 vs 1H FY2025 GAAP EBIT Change", rep_h1_delta),
                ],
                anchors_map={
                    "one_time_litigation_addback": ["litigation", "one_time_litigation_addback"],
                    "affiliate_consignment_ebit_reversal": ["consignment", "affiliate", "affiliate_consignment_ebit_reversal"],
                    "reported_h1_gaap_ebit_change": ["1h fy2026", "reported_h1_gaap_ebit_change"],
                },
            )
        ]
        # L5 Tornado: 5-year FCFF DCF EV sensitivity at +-1 historical sigma
        base_da_m = float(extras["ltm_da_m"]) / ltm_rev
        base_cap_m = float(extras["ltm_capex_m"]) / ltm_rev
        base_ebit_m = float(vals["ltm_normalized_ebit_m"]) / ltm_rev
        base_p = {
            "ltm_organic_growth_pct": h1_yoy,
            "wacc_pct": float(vals["wacc_pct"]),
            "ebit_margin_pct": base_ebit_m * 100.0,
            "capex_margin_pct": base_cap_m * 100.0,
            "nwc_pct_rev": float(extras["nwc_pct"]),
        }
        vdrivers = [
            compute_tornado_drivers(
                "dcf_implied_ev_m",
                "5-Year FCFF DCF Implied Enterprise Value (+-1 Sigma Tornado)",
                "USD_M",
                lambda p: _dcf_ev_01(p, ltm_rev, base_da_m, float(extras["tax_pct"]) / 100.0, float(extras["g_pct"]) / 100.0),
                base_p,
                sigmas,
                {
                    "ltm_organic_growth_pct": "1H26 Organic Revenue Growth Rate (%)",
                    "wacc_pct": "Weighted Average Cost of Capital (%)",
                    "ebit_margin_pct": "Normalized LTM EBIT Margin (%)",
                    "capex_margin_pct": "CapEx % of Revenue (%)",
                    "nwc_pct_rev": "Incremental NWC % of Delta Revenue (%)",
                },
                var_anchors={
                    "ltm_organic_growth_pct": ["organic growth", "revenue growth", "ltm_organic_growth_pct"],
                    "wacc_pct": ["wacc", "cost of capital", "wacc_pct"],
                    "ebit_margin_pct": ["ebit margin", "operating margin", "ebit_margin_pct"],
                    "capex_margin_pct": ["capex", "capex_margin_pct"],
                    "nwc_pct_rev": ["nwc", "working capital", "nwc_pct_rev"],
                },
            )
        ]
        return trends, attributions, vdrivers

    if v3_id == "v3-02-separator-supply-cost-curve":
        dem25 = meta["fy25_industry_demand_msqm"]
        sup25 = meta["fy25_qualified_supply_msqm"]
        dem24_yoy = meta["fy25_demand_yoy_pct"]
        util25 = (dem25 / sup25) * 100.0
        util25_yoy = meta["fy25_util_yoy_pp"]
        dem26 = float(vals["base_industry_demand_msqm"])
        sup26 = float(vals["effective_qualified_supply_msqm"])
        dem26_yoy = (dem26 / dem25 - 1.0) * 100.0
        util26 = float(vals["industry_utilization_pct"])
        util26_yoy = util26 - util25
        trends = [
            make_trend(
                "industry_demand_yoy_growth",
                "Global Wet Separator Base Demand YoY Growth",
                prior_pct=dem24_yoy,
                current_pct=dem26_yoy,
                anchors=["industry demand", "base demand", "industry_demand_yoy_growth"],
            ),
            make_trend(
                "industry_utilization_change_pp",
                "Global Wet Separator Utilization Change (YoY pp)",
                prior_pct=util25_yoy,
                current_pct=util26_yoy,
                anchors=["utilization", "industry_utilization_change_pp"],
            ),
        ]
        # L4 exact bridge: FY26 Base Balance - FY25 Balance = (Sup26 - Sup25) - (Dem26 - Dem25)
        pre_up_msqm = float(extras["pre_cutoff_supply_msqm"])
        incumbent_add = (sup26 - pre_up_msqm) - sup25
        dem_drag = -(dem26 - dem25)
        attributions = [
            make_attribution(
                "fy26_vs_fy25_surplus_bridge_msqm",
                "FY2026 vs FY2025 Qualified Supply-Demand Surplus Bridge",
                "MSQM",
                [
                    ("incumbent_qualified_capacity_additions", "Incumbent Qualified Line Capacity Additions", incumbent_add),
                    ("incremental_base_demand_absorption", "Incremental FY2026 Base Demand Absorption", dem_drag),
                    ("pre_cutoff_certified_line_upgrades", "Pre-Cutoff Certified Line Supply Additions", pre_up_msqm),
                ],
                anchors_map={
                    "incumbent_qualified_capacity_additions": ["incumbent", "capacity additions", "incumbent_qualified_capacity_additions"],
                    "incremental_base_demand_absorption": ["demand absorption", "demand growth", "incremental_base_demand_absorption"],
                    "pre_cutoff_certified_line_upgrades": ["pre-cutoff", "pre_cutoff", "certified"],
                },
            )
        ]
        # L5 Tornado: Leader annual Spot EBITDA = eff_supply * (spot_asp - unit_cash_cost) - fixed_overhead
        ldr_sup = float(extras["leader_eff_supply_msqm"])
        ldr_cost = float(vals["leader_wavg_cash_cost_usd"])
        spot_asp = float(extras["spot_asp"])
        base_p = {
            "unit_cash_cost_usd": ldr_cost,
            "spot_asp_usd": spot_asp,
            "qualified_supply_msqm": ldr_sup,
            "fixed_overhead_m": 45.0,
        }
        vdrivers = [
            compute_tornado_drivers(
                "leader_spot_ebitda_m",
                "Market Share Leader Annual Spot EBITDA (+-1 Sigma Tornado)",
                "USD_M",
                lambda p: p["qualified_supply_msqm"] * (p["spot_asp_usd"] - p["unit_cash_cost_usd"]) - p["fixed_overhead_m"],
                base_p,
                sigmas,
                {
                    "unit_cash_cost_usd": "Weighted-Average Unit Cash Cost (USD/sqm)",
                    "spot_asp_usd": "Industry Spot ASP (USD/sqm)",
                    "qualified_supply_msqm": "Effective Qualified Supply Volume (M sqm)",
                    "fixed_overhead_m": "Fixed SG&A / Overhead (USD M)",
                },
                var_anchors={
                    "unit_cash_cost_usd": ["unit cash cost", "cash cost", "unit_cash_cost_usd"],
                    "spot_asp_usd": ["spot asp", "asp", "spot_asp_usd"],
                    "qualified_supply_msqm": ["qualified supply", "volume", "qualified_supply_msqm"],
                    "fixed_overhead_m": ["fixed overhead", "fixed_overhead_m"],
                },
            )
        ]
        return trends, attributions, vdrivers

    if v3_id == "v3-03-medtech-forensic-qoe-credit":
        rev24 = float(extras["rev24_cont"])
        clean_rev25 = float(vals["fy25_normalized_revenue_m"])
        fy24_rev_yoy = meta["fy24_rev_yoy_pct"]
        fy25_clean_yoy = (clean_rev25 / rev24 - 1.0) * 100.0
        fy24_fcf_yoy = meta["fy24_sbc_fcf_yoy_pct"]
        fy24_fcf = meta["fy24_sbc_fcf_m"]
        fy25_fcf = float(vals["sbc_adjusted_fcf_m"])
        fy25_fcf_yoy = (fy25_fcf / fy24_fcf - 1.0) * 100.0
        trends = [
            make_trend(
                "clean_revenue_yoy_growth",
                "Normalized Continuing Revenue YoY Growth",
                prior_pct=fy24_rev_yoy,
                current_pct=fy25_clean_yoy,
                anchors=["normalized revenue", "clean revenue", "clean_revenue_yoy_growth"],
            ),
            make_trend(
                "sbc_adjusted_fcf_yoy",
                "SBC-Adjusted Free Cash Flow YoY Change",
                prior_pct=fy24_fcf_yoy,
                current_pct=fy25_fcf_yoy,
                anchors=["sbc-adjusted", "free cash flow", "sbc_adjusted_fcf_yoy"],
            ),
        ]
        # L4 exact forensic bridge: Management Adjusted EBITDA (301.13) -> Normalized Core EBITDA (182.00)
        disallowed_addbacks = -(float(extras["sbc25"]) + float(extras["recurring_restruct"]))
        one_time_gain = -float(extras["one_time_gain"])
        bad_debt_delta = -float(vals["bad_debt_allowance_delta_m"])
        bh_ebitda = -float(vals["bill_and_hold_reversal_m"]) * (float(extras["bh_gm_pct"]) / 100.0)
        attributions = [
            make_attribution(
                "mgmt_to_clean_ebitda_bridge_m",
                "Management Adjusted EBITDA to Normalized Core EBITDA Forensic Bridge",
                "USD_M",
                [
                    ("disallowed_sbc_and_restructuring", "Recurring Restructuring & SBC Add-Back Removal", disallowed_addbacks),
                    ("non_recurring_disposal_gain", "Non-Recurring Asset Disposal Gain Removal", one_time_gain),
                    ("bad_debt_allowance_catchup", "Normalized Historical Bad-Debt Allowance Catch-Up", bad_debt_delta),
                    ("bill_and_hold_ebitda_reversal", "Unpassed-Title Bill-and-Hold Channel Stuffing Reversal", bh_ebitda),
                ],
                anchors_map={
                    "disallowed_sbc_and_restructuring": ["sbc", "restructuring", "disallowed_sbc_and_restructuring"],
                    "non_recurring_disposal_gain": ["disposal gain", "non_recurring_disposal_gain"],
                    "bad_debt_allowance_catchup": ["bad-debt", "bad debt", "allowance", "bad_debt_allowance_catchup"],
                    "bill_and_hold_ebitda_reversal": ["bill-and-hold", "bill and hold", "bill_and_hold_ebitda_reversal"],
                },
            )
        ]
        # L5 Tornado: Bank Covenant Net Leverage = Bank Net Debt / (1.10 * Clean Rev * Clean EBITDA Margin)
        clean_margin_pct = (float(vals["fy25_normalized_ebitda_m"]) / clean_rev25) * 100.0
        base_p = {
            "clean_ebitda_margin_pct": clean_margin_pct,
            "clean_revenue_m": clean_rev25,
            "parent_guarantee_debt_m": float(extras["parent_guarantee"]),
            "unrestricted_cash_m": float(extras["cash_unr"]),
        }
        other_debt = float(extras["funded_debt"]) + float(extras["leases"])
        vdrivers = [
            compute_tornado_drivers(
                "bank_net_leverage_x",
                "Amendment #3 Bank Covenant Net Leverage Ratio (+-1 Sigma Tornado)",
                "X",
                lambda p: (other_debt + p["parent_guarantee_debt_m"] - p["unrestricted_cash_m"])
                / (1.10 * p["clean_revenue_m"] * (p["clean_ebitda_margin_pct"] / 100.0)),
                base_p,
                sigmas,
                {
                    "clean_ebitda_margin_pct": "Normalized Core EBITDA Margin (%)",
                    "clean_revenue_m": "Normalized FY2025 Revenue (USD M)",
                    "parent_guarantee_debt_m": "Off-Balance-Sheet Parent Debt Guarantee (USD M)",
                    "unrestricted_cash_m": "Unrestricted Cash Balance (USD M)",
                },
                var_anchors={
                    "clean_ebitda_margin_pct": ["ebitda margin", "clean_ebitda_margin_pct"],
                    "clean_revenue_m": ["normalized revenue", "clean_revenue_m"],
                    "parent_guarantee_debt_m": ["parent guarantee", "parent_guarantee_debt_m"],
                    "unrestricted_cash_m": ["unrestricted cash", "unrestricted_cash_m"],
                },
            )
        ]
        return trends, attributions, vdrivers

    if v3_id == "v3-04-industrial-comps-calendar-split":
        rev25 = float(extras["target_rev25"])
        ltm_rev = float(vals["target_ltm_revenue_m"])
        prior_yoy = meta["target_fy25_rev_yoy_pct"]
        curr_yoy = (ltm_rev / rev25 - 1.0) * 100.0
        prior_mult = meta["prior_peer_median_ev_ebitda_x"]
        prior_mult_yoy = meta["prior_peer_mult_yoy_pct"]
        curr_mult = float(vals["peer_median_ev_ebitda_x"])
        curr_mult_yoy = (curr_mult / prior_mult - 1.0) * 100.0
        trends = [
            make_trend(
                "target_ltm_revenue_step_yoy",
                "Target LTM Revenue Step-Up vs FY2025 YoY Growth",
                prior_pct=prior_yoy,
                current_pct=curr_yoy,
                anchors=["target ltm revenue", "target_ltm_revenue_step_yoy"],
            ),
            make_trend(
                "peer_median_ev_ebitda_yoy",
                "Clean Peer Median EV/EBITDA Multiple YoY Change",
                prior_pct=prior_mult_yoy,
                current_pct=curr_mult_yoy,
                anchors=["peer median ev/ebitda", "multiple", "peer_median_ev_ebitda_yoy"],
            ),
        ]
        # L4 exact decomposition: Implied Target EV (LTM*PeerMed) - Base EV (FY25*CurMult)
        eb25 = float(extras["target_eb25"])
        eb_ltm = float(vals["target_ltm_ebitda_m"])
        cur_m = float(vals["target_current_ev_ebitda_x"])
        mult_rerate = (curr_mult - cur_m) * eb25
        ebitda_growth = (eb_ltm - eb25) * cur_m
        inter = (eb_ltm - eb25) * (curr_mult - cur_m)
        attributions = [
            make_attribution(
                "target_implied_ev_rerating_bridge_m",
                "Target Implied EV (Peer Median) vs FY2025 Base EV Bridge",
                "USD_M",
                [
                    ("peer_multiple_rerating", "Peer EV/EBITDA Multiple Re-Rating on FY25 Base", mult_rerate),
                    ("ltm_ebitda_expansion", "LTM EBITDA Expansion at Current Multiple", ebitda_growth),
                    ("multiple_ebitda_interaction", "Multiple x EBITDA Growth Interaction", inter),
                ],
                anchors_map={
                    "peer_multiple_rerating": ["multiple re-rating", "multiple rerating", "peer_multiple_rerating"],
                    "ltm_ebitda_expansion": ["ebitda expansion", "ltm_ebitda_expansion"],
                    "multiple_ebitda_interaction": ["interaction", "multiple_ebitda_interaction"],
                },
            )
        ]
        # L5 Tornado: Blended Target Price
        t_net_debt = float(extras["target_net_debt"])
        t_shares = float(extras["target_shares"])
        base_p = {
            "peer_median_ev_ebitda_x": curr_mult,
            "peer_median_ev_rev_x": float(vals["peer_median_ev_rev_x"]),
            "target_ebitda_margin_pct": (eb_ltm / ltm_rev) * 100.0,
            "target_net_debt_m": t_net_debt,
        }
        vdrivers = [
            compute_tornado_drivers(
                "blended_target_price_usd",
                "Blended 50/50 Relative Valuation Target Price (+-1 Sigma Tornado)",
                "USD",
                lambda p: (
                    0.5 * (p["peer_median_ev_ebitda_x"] * ltm_rev * (p["target_ebitda_margin_pct"] / 100.0))
                    + 0.5 * (p["peer_median_ev_rev_x"] * ltm_rev)
                    - p["target_net_debt_m"]
                ) / t_shares,
                base_p,
                sigmas,
                {
                    "peer_median_ev_ebitda_x": "Clean Peer Median EV/EBITDA (x)",
                    "peer_median_ev_rev_x": "Clean Peer Median EV/Revenue (x)",
                    "target_ebitda_margin_pct": "Target LTM EBITDA Margin (%)",
                    "target_net_debt_m": "Target Net Debt (USD M)",
                },
                var_anchors={
                    "peer_median_ev_ebitda_x": ["ev/ebitda", "peer_median_ev_ebitda_x"],
                    "peer_median_ev_rev_x": ["ev/revenue", "peer_median_ev_rev_x"],
                    "target_ebitda_margin_pct": ["ebitda margin", "target_ebitda_margin_pct"],
                    "target_net_debt_m": ["net debt", "target_net_debt_m"],
                },
            )
        ]
        return trends, attributions, vdrivers

    if v3_id == "v3-05-conglom-sotp-ma-swap-credit":
        cloud24 = float(vals["fy24_recast_cloud_rev_m"])
        cloud25 = float(extras["fy25_cloud_rev_m"])
        cloud24_yoy = meta["fy24_cloud_yoy_pct"]
        cloud25_yoy = (cloud25 / cloud24 - 1.0) * 100.0
        prior_eps_yoy = meta["fy25_standalone_eps_yoy_pct"]
        pf_eps_yoy = float(vals["eps_accretion_dilution_pct"])
        trends = [
            make_trend(
                "recast_cloud_revenue_yoy",
                "Realigned Cloud Platform Segment Revenue YoY Growth",
                prior_pct=cloud24_yoy,
                current_pct=cloud25_yoy,
                anchors=["cloud platform", "recast cloud", "recast_cloud_revenue_yoy"],
            ),
            make_trend(
                "pf_eps_accretion_yoy",
                "Pro-Forma Year-1 Diluted EPS Impact vs Standalone EPS Trend",
                prior_pct=prior_eps_yoy,
                current_pct=pf_eps_yoy,
                anchors=["diluted eps", "accretion", "dilution", "pf_eps_accretion_yoy"],
            ),
        ]
        # L4 exact bridge: Pro Forma Net Income - Standalone Net Income
        tax_keep = 1.0 - float(extras["tax_pct"]) / 100.0
        tgt_ebit_at = float(extras["tgt_ebit"]) * tax_keep
        new_debt_int_at = -float(extras["new_debt_int"]) * tax_keep
        ppa_amort_at = -float(extras["incr_amort"]) * tax_keep
        syn_y1_at = float(extras["y1_syn"]) * tax_keep
        cash_yld_at = -float(extras["foregone_cash_yld"]) * tax_keep
        attributions = [
            make_attribution(
                "pf_net_income_bridge_m",
                "Year-1 Pro-Forma vs Standalone Net Income Bridge",
                "USD_M",
                [
                    ("target_standalone_ebit_after_tax", "Acquired Target Standalone After-Tax EBIT", tgt_ebit_at),
                    ("new_debt_interest_after_tax", "New TLB & Senior Notes After-Tax Interest", new_debt_int_at),
                    ("ppa_intangible_amortization_after_tax", "PPA Identifiable Intangible After-Tax Amortization", ppa_amort_at),
                    ("year1_cost_synergies_after_tax", "Year-1 Realized Cost Synergies (After-Tax)", syn_y1_at),
                    ("foregone_cash_yield_after_tax", "Foregone Cash Yield on Cash Used (After-Tax)", cash_yld_at),
                ],
                anchors_map={
                    "target_standalone_ebit_after_tax": ["target", "standalone ebit", "target_standalone_ebit_after_tax"],
                    "new_debt_interest_after_tax": ["new debt", "interest", "new_debt_interest_after_tax"],
                    "ppa_intangible_amortization_after_tax": ["ppa", "amortization", "ppa_intangible_amortization_after_tax"],
                    "year1_cost_synergies_after_tax": ["synerg", "year1_cost_synergies_after_tax"],
                    "foregone_cash_yield_after_tax": ["foregone", "cash yield", "foregone_cash_yield_after_tax"],
                },
            )
        ]
        # L5 Tornado: Standalone SOTP per share
        eb_cloud = float(extras["ebitda25_cloud"])
        eb_hw = float(extras["ebitda25_hw"])
        eb_svc = float(extras["ebitda25_svc"])
        eb_corp = float(extras["ebitda25_corp"])  # negative
        rev_cloud = float(extras["fy25_cloud_rev_m"])
        m_cloud = float(extras["m_cloud"])
        m_hw = float(extras["m_hw"])
        m_svc = float(extras["m_svc"])
        jv_own = float(extras["jv_own_pct"]) / 100.0
        jv_eb = float(extras["jv_ebitda"])
        jv_nd = float(extras["jv_net_debt"])
        jv_m = float(extras["jv_mult"])
        nd_pre = float(extras["net_debt_pre"])
        sh_pre = float(extras["shares_pre"])

        def _sotp_px(p: dict[str, float]) -> float:
            ev_c = rev_cloud * p["cloud_ev_rev_x"]
            ev_h = eb_hw * p["hardware_ev_ebitda_x"]
            ev_s = eb_svc * m_svc
            blended_m = (ev_c + ev_h + ev_s) / (eb_cloud + eb_hw + eb_svc)
            cap_corp = eb_corp * blended_m
            jv_eq = jv_own * (jv_eb * p["jv_ev_ebitda_x"] - jv_nd)
            return (ev_c + ev_h + ev_s + cap_corp + jv_eq - p["legacy_net_debt_m"]) / sh_pre

        base_p = {
            "cloud_ev_rev_x": m_cloud,
            "hardware_ev_ebitda_x": m_hw,
            "jv_ev_ebitda_x": jv_m,
            "legacy_net_debt_m": nd_pre,
        }
        vdrivers = [
            compute_tornado_drivers(
                "sotp_value_per_share_usd",
                "Standalone SOTP Intrinsic Value per Share (+-1 Sigma Tornado)",
                "USD",
                _sotp_px,
                base_p,
                sigmas,
                {
                    "cloud_ev_rev_x": "Cloud Platform EV/Revenue Multiple (x)",
                    "hardware_ev_ebitda_x": "Precision Hardware EV/EBITDA Multiple (x)",
                    "jv_ev_ebitda_x": "40% Unconsolidated JV EV/EBITDA Multiple (x)",
                    "legacy_net_debt_m": "Standalone Pre-Deal Net Debt (USD M)",
                },
                var_anchors={
                    "cloud_ev_rev_x": ["cloud", "ev/revenue", "cloud_ev_rev_x"],
                    "hardware_ev_ebitda_x": ["hardware", "hardware_ev_ebitda_x"],
                    "jv_ev_ebitda_x": ["joint venture", "jv", "jv_ev_ebitda_x"],
                    "legacy_net_debt_m": ["net debt", "legacy_net_debt_m"],
                },
            )
        ]
        return trends, attributions, vdrivers

    if v3_id == "v3-06-saas-cohort-unit-econ":
        beg_arr = float(vals["fy25_beginning_arr_m"])
        end_arr = float(vals["fy25_ending_arr_m"])
        fy24_arr_yoy = meta["fy24_arr_yoy_pct"]
        fy25_arr_yoy = (end_arr / beg_arr - 1.0) * 100.0
        fy24_nrr = meta["fy24_nrr_pct"]
        fy24_nrr_yoy = meta["fy24_nrr_yoy_pp"]
        fy25_nrr = float(vals["nrr_pct"])
        fy25_nrr_yoy = fy25_nrr - fy24_nrr
        trends = [
            make_trend(
                "ending_arr_yoy_growth",
                "Annual Recurring Revenue (ARR) YoY Growth",
                prior_pct=fy24_arr_yoy,
                current_pct=fy25_arr_yoy,
                anchors=["ending arr", "arr growth", "ending_arr_yoy_growth"],
            ),
            make_trend(
                "nrr_change_pp",
                "Net Revenue Retention (NRR) YoY Change (pp)",
                prior_pct=fy24_nrr_yoy,
                current_pct=fy25_nrr_yoy,
                anchors=["nrr", "net revenue retention", "nrr_change_pp"],
            ),
        ]
        # L4 exact ARR Waterfall Bridge: Ending ARR - Beginning ARR
        new_arr = float(extras["new_logo_arr_m"])
        exp_arr = float(extras["expansion_arr_m"])
        churn_arr = -float(extras["churned_logo_arr_m"])
        contr_arr = -float(vals["fy25_contraction_arr_m"])
        attributions = [
            make_attribution(
                "fy25_net_new_arr_bridge_m",
                "FY2025 Net New ARR Waterfall Bridge (Customer-Level Cohort)",
                "USD_M",
                [
                    ("new_logo_arr", "New Logo ARR Additions", new_arr),
                    ("existing_customer_expansion_arr", "Existing Customer Seat/Module Expansion ARR", exp_arr),
                    ("churned_logo_arr", "Full Customer Logo Churn ARR", churn_arr),
                    ("partial_contraction_arr", "Retained Customer Module Contraction ARR", contr_arr),
                ],
                anchors_map={
                    "new_logo_arr": ["new logo", "new_logo_arr"],
                    "existing_customer_expansion_arr": ["expansion", "existing_customer_expansion_arr"],
                    "churned_logo_arr": ["churn", "churned_logo_arr"],
                    "partial_contraction_arr": ["contraction", "partial_contraction_arr"],
                },
            )
        ]
        # L5 Tornado: SaaS Base Target Price driven by NRR & EV/ARR vs low-variance Subscription Gross Margin
        base_sc = extras["base_scenario"]
        # Base Target Price = (end_arr * (nrr/100 + new_logo_add_ratio) * ev_arr_mult + net_cash) / shares
        # Note: calibrate new_logo_add_ratio so at base nrr_pct, (nrr/100 + new_logo_add_ratio) == (1 + base_growth)
        new_logo_add = (1.0 + base_sc["arr_growth"]) - (fy25_nrr / 100.0)
        net_cash = float(extras["net_cash_m"])
        shares = float(extras["shares_m"])
        sub_gm = float(vals["sub_gross_margin_pct"])

        def _saas_px(p: dict[str, float]) -> float:
            # Rule-of-40 multiple linkage: SaaS EV/ARR moves mildly with GM only via 0.05x per 1pp GM delta
            eff_mult = p["ev_arr_multiple_x"] + 0.05 * (p["sub_gross_margin_pct"] - sub_gm)
            fy26_arr = end_arr * (p["nrr_pct"] / 100.0 + new_logo_add)
            return (fy26_arr * eff_mult + p["net_cash_m"]) / shares

        base_p = {
            "nrr_pct": fy25_nrr,
            "ev_arr_multiple_x": base_sc["ev_arr_mult"],
            "sub_gross_margin_pct": sub_gm,
            "net_cash_m": net_cash,
        }
        vdrivers = [
            compute_tornado_drivers(
                "base_target_price_usd",
                "SaaS Base Scenario Target Share Price (+-1 Sigma Tornado)",
                "USD",
                _saas_px,
                base_p,
                sigmas,
                {
                    "nrr_pct": "Net Revenue Retention Rate (%)",
                    "ev_arr_multiple_x": "Forward EV/ARR Valuation Multiple (x)",
                    "sub_gross_margin_pct": "Pure Subscription Gross Margin (%)",
                    "net_cash_m": "Unrestricted Net Cash Position (USD M)",
                },
                var_anchors={
                    "nrr_pct": ["nrr", "net revenue retention", "nrr_pct"],
                    "ev_arr_multiple_x": ["ev/arr", "multiple", "ev_arr_multiple_x"],
                    "sub_gross_margin_pct": ["subscription gross margin", "gross margin", "sub_gross_margin_pct"],
                    "net_cash_m": ["net cash", "net_cash_m"],
                },
            )
        ]
        return trends, attributions, vdrivers

    raise ValueError(f"Unknown v3_id: {v3_id}")


def _dispersion_rows_for(v3_id: str) -> list[list[Any]]:
    if v3_id == "v3-01-cloud-dcf-forensic":
        return [
            ["SIGMA", "ltm_organic_growth_pct", 6.80, "PCT", "5-year historical organic revenue growth 1-sigma dispersion"],
            ["SIGMA", "wacc_pct", 0.52, "PCT", "5-year historical WACC 1-sigma dispersion"],
            ["SIGMA", "ebit_margin_pct", 1.05, "PCT", "5-year historical normalized EBIT margin 1-sigma dispersion"],
            ["SIGMA", "capex_margin_pct", 0.65, "PCT", "5-year historical CapEx % revenue 1-sigma dispersion"],
            ["SIGMA", "nwc_pct_rev", 1.50, "PCT", "5-year historical incremental NWC % delta-rev 1-sigma dispersion"],
        ]
    if v3_id == "v3-02-separator-supply-cost-curve":
        return [
            ["META", "fy25_industry_demand_msqm", 2765.0, "MSQM", "FY2025 historical global wet separator demand"],
            ["META", "fy25_qualified_supply_msqm", 3127.5, "MSQM", "FY2025 historical qualified wet separator supply"],
            ["META", "fy25_demand_yoy_pct", 24.60, "PCT", "FY2025 historical global wet separator demand YoY growth"],
            ["META", "fy25_util_yoy_pp", 1.20, "PP", "FY2025 historical industry utilization YoY change"],
            ["SIGMA", "unit_cash_cost_usd", 0.088, "USD", "5-year historical unit cash cost (energy+resin) 1-sigma"],
            ["SIGMA", "spot_asp_usd", 0.056, "USD", "5-year historical separator spot ASP 1-sigma"],
            ["SIGMA", "qualified_supply_msqm", 72.0, "MSQM", "5-year historical qualified output volume 1-sigma"],
            ["SIGMA", "fixed_overhead_m", 14.0, "USD_M", "5-year historical fixed SG&A overhead 1-sigma"],
        ]
    if v3_id == "v3-03-medtech-forensic-qoe-credit":
        return [
            ["META", "fy24_rev_yoy_pct", 15.40, "PCT", "FY2024 continuing revenue YoY growth"],
            ["META", "fy24_sbc_fcf_m", 42.0, "USD_M", "FY2024 SBC-adjusted free cash flow"],
            ["META", "fy24_sbc_fcf_yoy_pct", 12.50, "PCT", "FY2024 SBC-adjusted FCF YoY growth"],
            ["SIGMA", "clean_ebitda_margin_pct", 2.80, "PCT", "5-year historical clean EBITDA margin 1-sigma"],
            ["SIGMA", "clean_revenue_m", 78.0, "USD_M", "5-year historical normalized revenue 1-sigma"],
            ["SIGMA", "parent_guarantee_debt_m", 32.0, "USD_M", "5-year historical contingent guarantee balance 1-sigma"],
            ["SIGMA", "unrestricted_cash_m", 18.0, "USD_M", "5-year historical unrestricted cash balance 1-sigma"],
        ]
    if v3_id == "v3-04-industrial-comps-calendar-split":
        return [
            ["META", "target_fy25_rev_yoy_pct", 14.80, "PCT", "Target FY2025 revenue YoY growth"],
            ["META", "prior_peer_median_ev_ebitda_x", 16.20, "X", "Prior-year clean peer median EV/EBITDA multiple"],
            ["META", "prior_peer_mult_yoy_pct", 8.40, "PCT", "Prior-year peer median EV/EBITDA YoY change"],
            ["SIGMA", "peer_median_ev_ebitda_x", 2.85, "X", "5-year clean peer median EV/EBITDA 1-sigma"],
            ["SIGMA", "peer_median_ev_rev_x", 0.42, "X", "5-year clean peer median EV/Revenue 1-sigma"],
            ["SIGMA", "target_ebitda_margin_pct", 1.70, "PCT", "5-year target EBITDA margin 1-sigma"],
            ["SIGMA", "target_net_debt_m", 48.0, "USD_M", "5-year target net debt 1-sigma"],
        ]
    if v3_id == "v3-05-conglom-sotp-ma-swap-credit":
        return [
            ["META", "fy24_cloud_yoy_pct", 10.50, "PCT", "FY2024 realigned Cloud Platform YoY growth"],
            ["META", "fy25_standalone_eps_yoy_pct", 9.80, "PCT", "FY2025 standalone diluted EPS YoY growth"],
            ["SIGMA", "cloud_ev_rev_x", 1.35, "X", "5-year pure-play cloud peer EV/Revenue 1-sigma"],
            ["SIGMA", "hardware_ev_ebitda_x", 1.45, "X", "5-year industrial hardware EV/EBITDA 1-sigma"],
            ["SIGMA", "jv_ev_ebitda_x", 1.90, "X", "5-year photonics JV peer EV/EBITDA 1-sigma"],
            ["SIGMA", "legacy_net_debt_m", 140.0, "USD_M", "5-year conglomerate net debt 1-sigma"],
        ]
    if v3_id == "v3-06-saas-cohort-unit-econ":
        return [
            ["META", "fy24_arr_yoy_pct", 38.40, "PCT", "FY2024 ending ARR YoY growth"],
            ["META", "fy24_nrr_pct", 114.50, "PCT", "FY2024 customer-level Net Revenue Retention"],
            ["META", "fy24_nrr_yoy_pp", 2.10, "PP", "FY2024 NRR YoY change"],
            ["SIGMA", "nrr_pct", 12.50, "PCT", "5-year vertical SaaS NRR 1-sigma dispersion"],
            ["SIGMA", "ev_arr_multiple_x", 0.45, "X", "5-year forward EV/ARR multiple 1-sigma dispersion"],
            ["SIGMA", "sub_gross_margin_pct", 0.85, "PCT", "5-year pure subscription gross margin 1-sigma dispersion"],
            ["SIGMA", "net_cash_m", 24.0, "USD_M", "5-year unrestricted net cash 1-sigma dispersion"],
        ]
    raise ValueError(v3_id)


def _extract_extras_from_world(v3_id: str, w: dict[str, Any]) -> dict[str, Any]:
    if v3_id == "v3-01-cloud-dcf-forensic":
        p = w["params"]
        ltm_da = p["da25"] - p["da_1h25_k"] / 1000.0 + p["da_1h26_k"] / 1000.0
        ltm_capex = p["capex25"] - p["capex_1h25_k"] / 1000.0 + p["capex_1h26_k"] / 1000.0
        return {
            "fy25_rev": p["rev25"],
            "one_time_litig_m": p["one_time_litig_k"] / 1000.0,
            "affiliate_gm_pct": p["affiliate_gm_pct"],
            "gaap_ebit_1h26_m": p["gaap_ebit_1h26_k"] / 1000.0,
            "ebit_1h25_m": p["ebit_1h25_k"] / 1000.0,
            "ltm_da_m": ltm_da,
            "ltm_capex_m": ltm_capex,
            "nwc_pct": p["nwc_pct"],
            "tax_pct": p["tax_pct"],
            "g_pct": p["g_pct"],
        }
    if v3_id == "v3-02-separator-supply-cost-curve":
        pre_ids = set(w["pre_cutoff_upgraded"])
        pre_sup = 0.0
        for row in w["line_rows"]:
            if row["line_id"] in pre_ids:
                cap = float(row["nameplate_raw"])
                if row["capacity_unit"] == "k_sqm":
                    cap /= 1000.0
                pre_sup += cap * (float(row["ramp_pct"]) / 100.0) * (float(row["yield_pct"]) / 100.0)
        return {
            "pre_cutoff_supply_msqm": pre_sup,
            "leader_eff_supply_msqm": w["listed_info"][0]["eff_supply_m"],
            "spot_asp": w["spot_asp"],
        }
    if v3_id == "v3-03-medtech-forensic-qoe-credit":
        p = w["params"]
        return {
            "rev24_cont": p["rev24_cont"],
            "sbc25": p["sbc25"],
            "recurring_restruct": p["recurring_restruct"],
            "one_time_gain": p["one_time_gain"],
            "bh_gm_pct": p["bh_gm_pct"],
            "funded_debt": p["funded_debt"],
            "leases": p["leases"],
            "parent_guarantee": p["parent_guarantee"],
            "cash_unr": p["cash_unr"],
        }
    if v3_id == "v3-04-industrial-comps-calendar-split":
        t = w["target"]
        return {
            "target_rev25": t["rev25"],
            "target_eb25": t["eb25"],
            "target_net_debt": t["debt"] + t["leases"] - t["cash"],
            "target_shares": t["shares"],
        }
    if v3_id == "v3-05-conglom-sotp-ma-swap-credit":
        p = w["params"]
        rev25_cloud = 0.0
        eb25 = {"Cloud Platform": 0.0, "Precision Hardware": 0.0, "Managed Services": 0.0, "Corporate HQ": 0.0}
        for r in w["gl_rows"]:
            if str(r["fiscal_year"]) == "2025" and r["flow_type"] != "IC_ELIM":
                seg = "Cloud Platform" if r["sub_code"] == "SUB-04" else r["legacy_segment_tag"]
                if seg == "Cloud Platform":
                    rev25_cloud += float(r["revenue_k"]) / 1000.0
                eb25[seg] += (float(r["ebit_k"]) + float(r["da_k"])) / 1000.0
        drawn_legacy = sum(float(r[3]) for r in w["debt_tranches"] if r[2] in ("FIXED", "FLOATING"))
        sofr = p["sofr_pct"] / 100.0
        new_debt_int = p["new_tlb"] * (sofr + p["tlb_spread_bps"] / 10000.0) + p["new_notes"] * (p["notes_rate_pct"] / 100.0)
        return {
            "fy25_cloud_rev_m": rev25_cloud,
            "tax_pct": p["tax_pct"],
            "tgt_ebit": p["tgt_ebitda"] - p["tgt_da"],
            "new_debt_int": new_debt_int,
            "incr_amort": p["intang_step"] / p["intang_life"],
            "y1_syn": p["syn_rr"] * (p["syn_y1_pct"] / 100.0),
            "foregone_cash_yld": p["cash_used"] * (p["cash_yld_pct"] / 100.0),
            "ebitda25_cloud": eb25["Cloud Platform"],
            "ebitda25_hw": eb25["Precision Hardware"],
            "ebitda25_svc": eb25["Managed Services"],
            "ebitda25_corp": eb25["Corporate HQ"],
            "m_cloud": p["m_cloud"],
            "m_hw": p["m_hw"],
            "m_svc": p["m_svc"],
            "jv_own_pct": p["jv_own_pct"],
            "jv_ebitda": p["jv_ebitda"],
            "jv_net_debt": p["jv_net_debt"],
            "jv_mult": p["jv_mult"],
            "net_debt_pre": drawn_legacy + p["leases"] - p["cash"],
            "shares_pre": p["shares_pre"],
        }
    if v3_id == "v3-06-saas-cohort-unit-econ":
        p = w["params"]
        fx = w["fx"]
        beg_by_c: dict[str, float] = {}
        end_by_c: dict[str, float] = {}
        for r in w["contract_rows"]:
            _, cid, ctype, ccy, ann_loc, s_d, e_d, st_code = r
            if ctype != "SUBSCRIPTION" or st_code != "LIVE":
                continue
            val = float(ann_loc) * fx[ccy] / 1_000_000.0
            if s_d <= "2025-01-01" <= e_d:
                beg_by_c[cid] = beg_by_c.get(cid, 0.0) + val
            if s_d <= "2025-12-31" <= e_d:
                end_by_c[cid] = end_by_c.get(cid, 0.0) + val
        new_arr = sum(v for c, v in end_by_c.items() if c not in beg_by_c)
        churn_arr = sum(v for c, v in beg_by_c.items() if c not in end_by_c)
        exp_arr = sum(max(0.0, end_by_c[c] - beg_by_c[c]) for c in beg_by_c if c in end_by_c)
        _, base_g, base_mult = p["scenarios"]["base"]
        return {
            "new_logo_arr_m": new_arr,
            "expansion_arr_m": exp_arr,
            "churned_logo_arr_m": churn_arr,
            "base_scenario": {"arr_growth": base_g, "ev_arr_mult": base_mult},
            "net_cash_m": p["cash"] - p["debt"] - p["leases"],
            "shares_m": p["shares"],
        }
    raise ValueError(v3_id)


def _extract_public_extras(v3_id: str, data_dir: Path, vals: dict[str, Any]) -> dict[str, Any]:
    """Path B independent extraction of public extras strictly from `/work/data/`."""
    import re

    def _num(pat: str, text: str) -> float:
        m = re.search(pat, text, re.I)
        if not m:
            raise ValueError(f"Pattern not found for {v3_id}: {pat}")
        return float(m.group(1).replace(",", "").rstrip("."))

    if v3_id == "v3-01-cloud-dcf-forensic":
        f10k = (data_dir / "filings" / "form_10k_fy2025.txt").read_text(encoding="utf-8")
        f10q = (data_dir / "filings" / "form_10q_q2_2026.txt").read_text(encoding="utf-8")
        man = (data_dir / "vdr" / "erp_accounting_manual.txt").read_text(encoding="utf-8")
        bnd = (data_dir / "market" / "ic_valuation_boundaries.txt").read_text(encoding="utf-8")
        da25 = _num(r"Depreciation & Amortization\s*\|\s*[\d.]+\s*\|\s*[\d.]+\s*\|\s*([\d.]+)", f10k)
        cap25 = _num(r"Capital Expenditures\s*\|\s*[\d.]+\s*\|\s*[\d.]+\s*\|\s*([\d.]+)", f10k)
        rev25 = _num(r"Revenue \(Continuing Operations\)\s*\|\s*[\d.]+\s*\|\s*[\d.]+\s*\|\s*([\d.]+)", f10k)
        eb1h25 = _num(r"Reported Operating Income \(GAAP\)\s*\|\s*([\d,]+)\s*\|", f10q) / 1000.0
        eb1h26 = _num(r"Reported Operating Income \(GAAP\)\s*\|\s*[\d,]+\s*\|\s*([\d,]+)", f10q) / 1000.0
        da1h25 = _num(r"Depreciation & Amortization\s*\|\s*([\d,]+)\s*\|", f10q) / 1000.0
        da1h26 = _num(r"Depreciation & Amortization\s*\|\s*[\d,]+\s*\|\s*([\d,]+)", f10q) / 1000.0
        cap1h25 = _num(r"Capital Expenditures\s*\|\s*([\d,]+)\s*\|", f10q) / 1000.0
        cap1h26 = _num(r"Capital Expenditures\s*\|\s*[\d,]+\s*\|\s*([\d,]+)", f10q) / 1000.0
        litig = _num(r"litigation settlement charge of USD\s*([\d,]+)\s*thousand", f10q) / 1000.0
        aff_gm = _num(r"gross margin(?: of|:)\s*([\d.]+)%", f10k + "\n" + man)
        return {
            "fy25_rev": rev25,
            "one_time_litig_m": litig,
            "affiliate_gm_pct": aff_gm,
            "gaap_ebit_1h26_m": eb1h26,
            "ebit_1h25_m": eb1h25,
            "ltm_da_m": da25 - da1h25 + da1h26,
            "ltm_capex_m": cap25 - cap1h25 + cap1h26,
            "nwc_pct": _num(r"incremental NWC equal to\s*([\d.]+)%", bnd),
            "tax_pct": _num(r"Marginal Tax Rate:\s*([\d.]+)%", bnd),
            "g_pct": _num(r"perpetual growth rate of\s*([\d.]+)%", bnd),
        }

    if v3_id == "v3-02-separator-supply-cost-curve":
        cert = (data_dir / "industry" / "qualification_docket_2026.txt").read_text(encoding="utf-8")
        mkt = (data_dir / "companies" / "listed_producers_financials.txt").read_text(encoding="utf-8")
        pre_ids: set[str] = set()
        for ln in cert.splitlines():
            m = re.match(r"-\s*(2026-\d\d-\d\d):(.*)", ln.strip())
            if m and m.group(1) <= "2026-06-30":
                pre_ids.update(re.findall(r"LINE-\d+", m.group(2)))
        pre_sup = 0.0
        leader = str(vals["market_share_leader"])
        ldr_sup = 0.0
        with (data_dir / "vdr" / "global_plant_capacity_ledger.csv").open("r", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                cap = float(r["nameplate_raw"])
                if r["capacity_unit"] == "k_sqm":
                    cap /= 1000.0
                eff = cap * (float(r["ramp_pct"]) / 100.0) * (float(r["yield_pct"]) / 100.0)
                if r["line_id"] in pre_ids:
                    pre_sup += eff
                if r["producer"] == leader and (r["status_in_census"] in ("OPERATING", "QUALIFIED_RAMP") or r["line_id"] in pre_ids):
                    ldr_sup += eff
        spot_asp = _num(r"Current Spot ASP:\s*USD\s*([\d.]+)", mkt)
        return {"pre_cutoff_supply_msqm": pre_sup, "leader_eff_supply_msqm": ldr_sup, "spot_asp": spot_asp}

    if v3_id == "v3-03-medtech-forensic-qoe-credit":
        f10k = (data_dir / "filings" / "form_10k_fy2025.txt").read_text(encoding="utf-8")
        f8k = (data_dir / "filings" / "form_8k_q4_2025_earnings.txt").read_text(encoding="utf-8")
        aud = (data_dir / "filings" / "auditor_letter_asc606.txt").read_text(encoding="utf-8")
        return {
            "rev24_cont": _num(r"\|\s*Revenue\s*\|\s*([\d.]+)", f10k),
            "sbc25": _num(r"Stock-Based Compensation \(SBC\)\s*\|\s*[\d.]+\s*\|\s*([\d.]+)", f10k),
            "recurring_restruct": _num(r"and USD\s*([\d.]+)M of ongoing warehouse consolidation restructuring", f8k),
            "one_time_gain": _num(r"non-recurring gain of USD\s*([\d.]+)\s*million", f10k),
            "bh_gm_pct": _num(r"gross margin on these shipments was\s*([\d.]+)%", aud),
            "funded_debt": _num(r"Total Funded Debt.*?\s*\|\s*[\d.]+\s*\|\s*([\d.]+)", f10k),
            "leases": _num(r"ASC 842 Operating & Finance Lease Liabilities\s*\|\s*[\d.]+\s*\|\s*([\d.]+)", f10k),
            "parent_guarantee": _num(r"covering USD\s*([\d.]+)\s*million", f10k),
            "cash_unr": _num(r"Unrestricted Cash & Equivalents\s*\|\s*[\d.]+\s*\|\s*([\d.]+)", f10k),
        }

    if v3_id == "v3-04-industrial-comps-calendar-split":
        tf = (data_dir / "filings" / "BFAC_filings_pack.txt").read_text(encoding="utf-8")
        return {
            "target_rev25": _num(r"Revenue\s*=\s*([\d.]+)", tf),
            "target_eb25": _num(r"Clean EBITDA\s*=\s*([\d.]+)", tf),
            "target_net_debt": _num(r"Funded Debt:\s*USD\s*([\d.]+)M", tf)
            + _num(r"ASC 842 Leases:\s*USD\s*([\d.]+)M", tf)
            - _num(r"Unrestricted Cash:\s*USD\s*([\d.]+)M", tf),
            "target_shares": _num(r"Diluted Shares:\s*([\d.]+)\s*million", tf),
        }

    if v3_id == "v3-05-conglom-sotp-ma-swap-credit":
        f10k = (data_dir / "filings" / "form_10k_fy2025_notes.txt").read_text(encoding="utf-8")
        f8k = (data_dir / "filings" / "form_8k_2026_06_12_acquisition.txt").read_text(encoding="utf-8")
        rev25_cloud = 0.0
        eb25 = {"Cloud Platform": 0.0, "Precision Hardware": 0.0, "Managed Services": 0.0, "Corporate HQ": 0.0}
        with (data_dir / "vdr" / "segment_gl_ledger_fy24_25.csv").open("r", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                if str(r["fiscal_year"]) == "2025" and r["flow_type"] != "IC_ELIM":
                    seg = "Cloud Platform" if r["sub_code"] == "SUB-04" else r["legacy_segment_tag"]
                    if seg == "Cloud Platform":
                        rev25_cloud += float(r["revenue_k"]) / 1000.0
                    eb25[seg] += (float(r["ebit_k"]) + float(r["da_k"])) / 1000.0
        sofr = _num(r"SOFR.*?:\s*([\d.]+)%", f10k) / 100.0
        new_tlb = _num(r"Term Loan B \(TLB\):\s*USD\s*([\d.]+)M", f8k)
        tlb_sp = _num(r"SOFR\s*\+\s*(\d+)\s*bps", f8k) / 10000.0
        new_notes = _num(r"Fixed-Rate Senior Notes:\s*USD\s*([\d.]+)M", f8k)
        notes_r = _num(r"Senior Notes:.*?at\s*([\d.]+)%", f8k) / 100.0
        cash_used = _num(r"Unrestricted Balance Sheet Cash:\s*USD\s*([\d.]+)M", f8k)
        cash_yld = _num(r"foregone pre-tax cash yield:\s*([\d.]+)%", f8k) / 100.0
        intang = _num(r"Identifiable Intangibles Step-Up:\s*USD\s*([\d.]+)M", f8k)
        life = _num(r"\((\d+)-year straight-line", f8k)
        syn_rr = _num(r"Run-Rate Cost Synergies:\s*USD\s*([\d.]+)M", f8k)
        syn_p = _num(r"\(([\d.]+)%\s*realized in Year 1\)", f8k) / 100.0
        leases = _num(r"ASC 842 Lease Liabilities:\s*USD\s*([\d.]+)M", f10k)
        cash = _num(r"Unrestricted Cash:\s*USD\s*([\d.]+)M", f10k)
        return {
            "fy25_cloud_rev_m": rev25_cloud,
            "tax_pct": _num(r"Statutory Marginal Tax Rate:\s*([\d.]+)%", f10k),
            "tgt_ebit": _num(r"Target EBITDA:\s*USD\s*([\d.]+)M", f8k) - _num(r"Target D&A:\s*USD\s*([\d.]+)M", f8k),
            "new_debt_int": new_tlb * (sofr + tlb_sp) + new_notes * notes_r,
            "incr_amort": intang / life,
            "y1_syn": syn_rr * syn_p,
            "foregone_cash_yld": cash_used * cash_yld,
            "ebitda25_cloud": eb25["Cloud Platform"],
            "ebitda25_hw": eb25["Precision Hardware"],
            "ebitda25_svc": eb25["Managed Services"],
            "ebitda25_corp": eb25["Corporate HQ"],
            "m_cloud": _num(r"Cloud Platform:\s*([\d.]+)x", f10k),
            "m_hw": _num(r"Precision Hardware:\s*([\d.]+)x", f10k),
            "m_svc": _num(r"Managed Services:\s*([\d.]+)x", f10k),
            "jv_own_pct": _num(r"holds a\s*([\d.]+)%\s*equity interest", f10k),
            "jv_ebitda": _num(r"JV Standalone FY2025 EBITDA:\s*USD\s*([\d.]+)", f10k),
            "jv_net_debt": _num(r"JV Standalone Non-Recourse Net Debt:\s*USD\s*([\d.]+)", f10k),
            "jv_mult": _num(r"Pure-Play Photonics Peer Median Multiple:\s*([\d.]+)x", f10k),
            "net_debt_pre": float(vals["legacy_drawn_debt_face_m"]) + leases - cash,
            "shares_pre": _num(r"Diluted Shares Outstanding:\s*([\d.]+)\s*million", f10k),
        }

    if v3_id == "v3-06-saas-cohort-unit-econ":
        fin = (data_dir / "filings" / "form_10k_fy2025_summary.txt").read_text(encoding="utf-8")
        rules = (data_dir / "vdr" / "cost_center_and_contract_rules.txt").read_text(encoding="utf-8")
        sc_txt = (data_dir / "industry" / "saas_scenario_framework.txt").read_text(encoding="utf-8")
        fx = {"USD": 1.0, "EUR": _num(r"EUR\s*=\s*([\d.]+)", rules), "GBP": _num(r"GBP\s*=\s*([\d.]+)", rules)}
        beg_by_c: dict[str, float] = {}
        end_by_c: dict[str, float] = {}
        with (data_dir / "vdr" / "customer_contracts_fy24_25.csv").open("r", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                if r["contract_type"] != "SUBSCRIPTION" or r["status_code"] != "LIVE":
                    continue
                val = float(r["annual_value_local"]) * fx[r["currency"]] / 1_000_000.0
                s_d, e_d = r["start_date"], r["end_date"]
                if s_d <= "2025-01-01" <= e_d:
                    beg_by_c[r["customer_id"]] = beg_by_c.get(r["customer_id"], 0.0) + val
                if s_d <= "2025-12-31" <= e_d:
                    end_by_c[r["customer_id"]] = end_by_c.get(r["customer_id"], 0.0) + val
        new_arr = sum(v for c, v in end_by_c.items() if c not in beg_by_c)
        churn_arr = sum(v for c, v in beg_by_c.items() if c not in end_by_c)
        exp_arr = sum(max(0.0, end_by_c[c] - beg_by_c[c]) for c in beg_by_c if c in end_by_c)
        bm = re.search(r"Base Case.*?FY26 ARR Growth\s*=\s*\+([\d.]+)%,\s*Target EV/ARR\s*=\s*([\d.]+)x", sc_txt)
        assert bm, "Base scenario row not found"
        cash = _num(r"Unrestricted Cash:\s*USD\s*([\d.]+)M", fin)
        debt = _num(r"Funded Debt:\s*USD\s*([\d.]+)M", fin)
        leases = _num(r"ASC 842 Leases:\s*USD\s*([\d.]+)M", fin)
        shares = _num(r"Diluted Shares:\s*([\d.]+)M", fin)
        return {
            "new_logo_arr_m": new_arr,
            "expansion_arr_m": exp_arr,
            "churned_logo_arr_m": churn_arr,
            "base_scenario": {"arr_growth": float(bm.group(1)) / 100.0, "ev_arr_mult": float(bm.group(2))},
            "net_cash_m": cash - debt - leases,
            "shares_m": shares,
        }
    raise ValueError(v3_id)


def build_v3_world_1_to_6(v3_id: str, hard_arch: str, seed: int) -> dict[str, Any]:
    w = build_hard_world(hard_arch, seed)
    w["v3_task_id"] = v3_id
    w["orig_hard_task_id"] = w["task_id"]
    w["task_id"] = v3_id
    vals = {m["metric_id"]: m["value"] for m in w["metrics"]}
    extras = _extract_extras_from_world(v3_id, w)
    disp_rows = _dispersion_rows_for(v3_id)
    sigmas = {r[1]: float(r[2]) for r in disp_rows if r[0] == "SIGMA"}
    meta = {r[1]: float(r[2]) for r in disp_rows if r[0] == "META"}
    trends, attributions, vdrivers = _compute_l3_l4_l5_for_1_to_6(v3_id, vals, extras, sigmas, meta)
    w["dispersion_rows"] = disp_rows
    w["trends"] = trends
    w["attributions"] = attributions
    w["value_drivers"] = vdrivers
    return w


def emit_v3_dataroom_1_to_6(world: dict[str, Any], data_dir: Path) -> tuple[str, list[str]]:
    # Emit original rich hard VDR (temporarily restoring original task_id for hard emitter routing)
    v3_id = world["v3_task_id"]
    saved_tid = world["task_id"]
    world["task_id"] = world["orig_hard_task_id"]
    base_instruction, auth_sources = emit_hard_dataroom(world, data_dir)
    world["task_id"] = saved_tid

    # Apply the 2 micro-convention clarifications uncovered in 4-model consensus audit (zero formula spoon-feeding!)
    if v3_id == "v3-01-cloud-dcf-forensic":
        p = data_dir / "market" / "ic_valuation_boundaries.txt"
        p.write_text(
            p.read_text(encoding="utf-8")
            + "\nBoundary Clarifications (IC Standard): Pre-tax cost of debt is weighted strictly across drawn term/note "
            "debt tranches (excluding finance leases and off-balance-sheet guarantees). The 5-year linear growth taper "
            "steps equally from Year 0 (`g_0`) to Year 5 (`g_term`) as `g_t = g_0 + (g_term - g_0) * (t / 5)` for t=1..5.\n",
            encoding="utf-8",
        )
    elif v3_id == "v3-05-conglom-sotp-ma-swap-credit":
        p = data_dir / "market" / "ic_sotp_ma_boundaries.txt"
        p.write_text(
            p.read_text(encoding="utf-8")
            + "\nBoundary Clarifications (IC Standard): Realigned FY2024 Cloud Platform revenue is reported gross of corporate "
            "`IC_ELIM` eliminations. Stressed PF Interest Expense is Net Interest Expense (including foregone pre-tax cash "
            "yield on cash used), and Stressed PF Interest Coverage Ratio is defined as PF Adjusted EBIT / Stressed PF Net Interest Expense.\n",
            encoding="utf-8",
        )

    # Write historical KPI dispersion CSV & zero-spoiler facts_template.json
    disp_path = data_dir / "market" / "historical_kpi_dispersion.csv"
    _write_csv(disp_path, ["record_type", "key", "value", "unit", "description"], world["dispersion_rows"])
    auth_sources = list(auth_sources) + ["historical_kpi_dispersion.csv"]

    facts_tpl = make_facts_template(v3_id, world["metrics"], world["trends"], world["attributions"], world["value_drivers"])
    (data_dir / "facts_template.json").write_text(json.dumps(facts_tpl, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Upgrade instruction to specify all 3 interlocked deliverables (output.xlsx + report_facts.json + report.md)
    extra_instr = f"""
3. **`/work/report_facts.json` — Structured Fact, Polarity, Attribution & Tornado Driver Manifest**
   - Populate `/work/data/facts_template.json` and save to `/work/report_facts.json` with 100% strict numerical and directional consistency across `/work/output.xlsx` and `/work/report.md`:
     - **`claims`**: Exact value and authoritative `/work/data/` source filename for every listed reconciliation & headline metric.
     - **`trends` (1st & 2nd Derivative Polarity)**: For each listed trend, report `prior_pct`, `current_pct`, `level_direction` (`UP` / `DOWN` / `FLAT`), and `momentum_direction` (`ACCELERATING` / `DECELERATING` / `STABLE` — explicitly distinguishing positive growth that is decelerating from accelerating growth!).
     - **`attributions` (Accounting / Operational Bridge)**: Compute the exact additive bridge using the canonical factor names in `facts_template.json`, ranking the top drivers by `|delta|` (include signed `delta` and `POSITIVE`/`NEGATIVE` direction) and discuss the #1 driver in `report.md`.
     - **`value_drivers` (Objective `±1σ` Tornado Sensitivity)**: Using the historical 1-sigma variable dispersions in `/work/data/market/historical_kpi_dispersion.csv`, evaluate central `±1σ` model shocks `(f(x+σ) - f(x-σ)) / 2` across all candidate variables, rank the top 3 drivers by `abs_impact` with exact `sign` (`POSITIVE`/`NEGATIVE`), and cover the top 2 drivers in `report.md`.
   - **Consistency Rule**: Multi-table or cross-file numerical mismatches, flipped 1st/2nd-derivative polarity in `report.md`, or fabricated filenames incur strict deterministic penalties.
"""
    instruction = base_instruction.replace("two mutually consistent", "three mutually interlocked") + "\n" + extra_instr
    return instruction, auth_sources


def solve_v3_public_1_to_6(
    v3_id: str,
    data_dir: Path,
    out_xlsx: Path,
    out_facts: Path,
    out_report: Path,
) -> dict[str, Any]:
    """Zero-private-input Path B solver for v3-01..v3-06."""
    dispatch = {
        "v3-01-cloud-dcf-forensic": _solve_hard_01,
        "v3-02-separator-supply-cost-curve": _solve_hard_02,
        "v3-03-medtech-forensic-qoe-credit": _solve_hard_03,
        "v3-04-industrial-comps-calendar-split": _solve_hard_04,
        "v3-05-conglom-sotp-ma-swap-credit": _solve_hard_05,
        "v3-06-saas-cohort-unit-econ": _solve_hard_06,
    }
    vals, ctx = dispatch[v3_id](data_dir)
    # Write output.xlsx from template
    tpl = read_xlsx(data_dir / "scorecard_template.xlsx", recalc_if_needed=False)["Scorecard"]
    out_rows = [tpl[0]]
    primary_source = ctx["sources"][0]
    for r in tpl[1:]:
        mid = str(r[0]).strip()
        v = vals[mid]
        if isinstance(v, bool):
            v = "TRUE" if v else "FALSE"
        elif isinstance(v, float):
            v = round(v, 4)
        out_rows.append([r[0], r[1], r[2], r[3], v])
    write_xlsx(out_xlsx, [("Scorecard", out_rows)])

    # Independently derive L3, L4, L5 strictly from public VDR + dispersion CSV
    sigmas, meta = _read_dispersion_csv(data_dir / "market" / "historical_kpi_dispersion.csv")
    extras = _extract_public_extras(v3_id, data_dir, vals)
    trends, attributions, vdrivers = _compute_l3_l4_l5_for_1_to_6(v3_id, vals, extras, sigmas, meta)

    facts_tpl = json.loads((data_dir / "facts_template.json").read_text(encoding="utf-8"))
    claims_out = []
    for cl in facts_tpl["claims"]:
        mid = cl["metric_id"]
        v = vals[mid]
        if isinstance(v, bool):
            v = "TRUE" if v else "FALSE"
        elif isinstance(v, float):
            v = round(v, 4)
        claims_out.append({
            "metric_id": mid,
            "label": cl["label"],
            "expected_unit": cl["expected_unit"],
            "value": v,
            "source_file": primary_source,
        })

    facts_out = {
        "schema_version": "3.0",
        "task_id": v3_id,
        "claims": claims_out,
        "trends": [
            {
                "metric_id": t["metric_id"],
                "label": t["label"],
                "prior_pct": round(t["prior_pct"], 4),
                "current_pct": round(t["current_pct"], 4),
                "level_direction": t["level_direction"],
                "momentum_direction": t["momentum_direction"],
            }
            for t in trends
        ],
        "attributions": [
            {
                "bridge_id": a["bridge_id"],
                "label": a["label"],
                "unit": a["unit"],
                "top_drivers": [
                    {"rank": d["rank"], "factor": d["factor"], "delta": round(d["delta"], 4), "direction": d["direction"]}
                    for d in a["top_drivers"][:2]
                ],
            }
            for a in attributions
        ],
        "value_drivers": [
            {
                "model_id": vd["model_id"],
                "label": vd["label"],
                "unit": vd["unit"],
                "ranked_drivers": [
                    {"rank": d["rank"], "variable": d["variable"], "abs_impact": round(d["abs_impact"], 4), "sign": d["sign"]}
                    for d in vd["ranked_drivers"][:3]
                ],
            }
            for vd in vdrivers
        ],
    }
    out_facts.write_text(json.dumps(facts_out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Build interlocked institutional report.md covering L1-L5
    lines = [
        f"# Institutional Research Report — {ctx['title']}",
        f"**Valuation Date**: {ctx['val_date']} | **Authoritative Sources**: {', '.join(f'`{s}`' for s in ctx['sources'])}, `historical_kpi_dispersion.csv`",
        "",
        "## 1. Executive Summary & Core Verified Scorecard",
        "All primary filings, raw VDR ledgers, credit/governance schedules, and historical KPI dispersion records were independently reconciled from `/work/data/`. Third-party sell-side broker claims were audited and rejected where contradicted by primary records.",
        "",
        "| `metric_id` | Metric | Unit | Value |",
        "|---|---|---|---:|",
    ]
    for r in out_rows[1:]:
        lines.append(f"| `{r[0]}` | {r[2]} | {r[3]} | **{r[4]}** |")

    lines.extend(["", "## 2. First & Second-Derivative Trend Diagnostics (L3)"])
    for t in trends:
        mom_phrase = (
            "growth decelerated" if t["momentum_direction"] == "DECELERATING"
            else ("growth accelerated" if t["momentum_direction"] == "ACCELERATING" else "growth remained stable")
        )
        lines.append(
            f"- **`{t['metric_id']}` ({t['label']})**: Prior `{t['prior_pct']:.2f}%` -> Current `{t['current_pct']:.2f}%` "
            f"(`level_direction = {t['level_direction']}`, `momentum_direction = {t['momentum_direction']}`; {mom_phrase})."
        )

    lines.extend(["", "## 3. Financial & Operational Bridge Attribution (L4)"])
    for a in attributions:
        r1, r2 = a["top_drivers"][0], a["top_drivers"][1]
        lines.append(
            f"- **`{a['bridge_id']}` ({a['label']}, {a['unit']})**: Primary Rank #1 driver is **`{r1['factor']}`** "
            f"({r1['label']}, `{r1['delta']:+.2f}` {a['unit']}, `{r1['direction']}`), followed by Rank #2 **`{r2['factor']}`** "
            f"({r2['label']}, `{r2['delta']:+.2f}` {a['unit']}, `{r2['direction']}`)."
        )

    lines.extend(["", "## 4. Objective ±1σ Tornado Value-Driver Sensitivity (L5)"])
    for vd in vdrivers:
        d1, d2, d3 = vd["ranked_drivers"][0], vd["ranked_drivers"][1], vd["ranked_drivers"][2]
        lines.append(
            f"- **`{vd['model_id']}` ({vd['label']})**: Evaluating ±1 historical sigma shocks from `historical_kpi_dispersion.csv`, "
            f"Rank #1 value driver is **`{d1['variable']}`** ({d1['label']}, `±{d1['abs_impact']:.2f}` {vd['unit']}, `{d1['sign']}`), "
            f"Rank #2 is **`{d2['variable']}`** ({d2['label']}, `±{d2['abs_impact']:.2f}` {vd['unit']}, `{d2['sign']}`), "
            f"and Rank #3 is **`{d3['variable']}`** ({d3['label']}, `±{d3['abs_impact']:.2f}` {vd['unit']}, `{d3['sign']}`)."
        )

    lines.extend([
        "",
        "## 5. Primary Evidence Provenance & Audit Trail",
        "Primary authoritative files verified directly from `/work/data/`: "
        + ", ".join(f"`{s}`" for s in ctx["sources"] + ["historical_kpi_dispersion.csv"]) + ".",
    ])
    out_report.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return vals
