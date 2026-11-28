"""Path B: Independent Zero-Private-Input Reference Solver.

Reads ONLY the raw public Data Room under `data_dir` (never imports world.py or
reads gt.json), reconstructs every metric from raw filings/CSVs, and emits:
  - `reference.xlsx` (Scorecard + Supporting_Bridge tabs)
  - `reference_report.md` (concise, zero-fluff institutional company research report)
"""
from __future__ import annotations

import csv
from pathlib import Path
import re
from statistics import median
from typing import Any

from xlsx_io import read_xlsx, write_xlsx


def _num(s: str) -> float:
    cleaned = s.strip().replace(",", "").replace("$", "").replace("%", "").replace("x", "").replace("USD", "").replace("EUR", "").strip()
    if cleaned.startswith("(") and cleaned.endswith(")"):
        return -float(cleaned[1:-1].strip())
    return float(cleaned)


def _table_rows(text: str) -> list[list[str]]:
    out = []
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("|") and s.endswith("|"):
            cells = [c.strip() for c in s.strip("|").split("|")]
            if all(re.fullmatch(r":?-+:?", c) for c in cells):
                continue
            out.append(cells)
    return out


def _find_row(rows: list[list[str]], needle: str, occurrence: int = 0) -> list[str]:
    hits = [r for r in rows if r and needle.lower() in r[0].lower()]
    if len(hits) <= occurrence:
        raise ValueError(f"Row containing {needle!r} (occ={occurrence}) not found")
    return hits[occurrence]


def _find_any_col_value(rows: list[list[str]], needle: str) -> float:
    for r in rows:
        for i in range(0, len(r) - 1, 2):
            if needle.lower() in r[i].lower():
                return _num(r[i + 1])
    raise ValueError(f"Key-value cell {needle!r} not found")


def _regex_num(text: str, pattern: str) -> float:
    m = re.search(pattern, text, re.I | re.S)
    if not m:
        raise ValueError(f"Pattern not found: {pattern}")
    return _num(m.group(1))


def _solve_initiation_dcf(data_dir: Path) -> tuple[dict[str, Any], dict[str, str]]:
    f10k = (data_dir / "filings" / "FY2025_Form_10K.txt").read_text(encoding="utf-8")
    f10q = (data_dir / "filings" / "Q2_FY2026_Form_10Q.txt").read_text(encoding="utf-8")
    f8k = (data_dir / "filings" / "Q2_FY2026_Earnings_Release_8K.txt").read_text(encoding="utf-8")
    pol = (data_dir / "market" / "treasury_and_valuation_policy.txt").read_text(encoding="utf-8")

    co = re.search(r"Registrant:\s*(.+?)\s*\(Ticker:\s*([A-Z]+)\)", f10k).group(1).strip()
    tk = re.search(r"\(Ticker:\s*([A-Z]+)\)", f10k).group(1).strip()
    vd = re.search(r"Valuation Date \(As-Of\):\s*(\d{4}-\d{2}-\d{2})", pol).group(1)

    r10k = _table_rows(f10k)
    rev_row = _find_row(r10k, "Continuing Operations Revenue")
    ebit_row = _find_row(r10k, "Operating Income (GAAP)")
    da_row = _find_row(r10k, "Depreciation & Amortization")
    capex_row = _find_row(r10k, "Capital Expenditures")

    rev24_cont = _num(rev_row[2])
    rev25 = _num(rev_row[3])
    ebit24_cont = _num(ebit_row[2])
    ebit25 = _num(ebit_row[3])
    da25 = _num(da_row[3])
    capex25 = _num(capex_row[2])

    # Debt tranches (drawn only!)
    drawn_tranches = []
    for r in r10k:
        if len(r) >= 4 and r[1].strip().lower() == "drawn":
            drawn_tranches.append((_num(r[2]), _num(r[3]) / 100.0))
    total_drawn = sum(p for p, _ in drawn_tranches)
    kd_pretax = sum(p * rate for p, rate in drawn_tranches) / total_drawn

    has_icfr = "identified a material weakness in internal control" in f10k.lower()
    single_cust = "no single customer exceeded 10%" not in f10k.lower()

    # 10-Q (USD thousands -> divide by 1000)
    r10q = _table_rows(f10q)
    basic_shares_m = _regex_num(f10q, r"there were\s+([0-9,.]+)\s+million shares")
    q_rev = _find_row(r10q, "Revenue")
    q_ebit = _find_row(r10q, "Operating Income (GAAP)")
    q_da = _find_row(r10q, "Depreciation & Amortization")
    q_capex = _find_row(r10q, "Capital Expenditures")

    rev_1h25, rev_1h26 = _num(q_rev[1]) / 1000.0, _num(q_rev[2]) / 1000.0
    ebit_1h25, gaap_ebit_1h26 = _num(q_ebit[1]) / 1000.0, _num(q_ebit[2]) / 1000.0
    da_1h25, da_1h26 = _num(q_da[1]) / 1000.0, _num(q_da[2]) / 1000.0
    capex_1h25, capex_1h26 = _num(q_capex[1]) / 1000.0, _num(q_capex[2]) / 1000.0

    one_time_litig = _regex_num(f10q, r"patent litigation settlement charge of USD\s+([0-9,.]+)\s+thousand") / 1000.0

    ltm_rev = rev25 + rev_1h26 - rev_1h25
    ltm_gaap_ebit = ebit25 + gaap_ebit_1h26 - ebit_1h25
    ltm_clean_ebit = ltm_gaap_ebit + one_time_litig
    ltm_da = da25 + da_1h26 - da_1h25
    ltm_capex = capex25 + capex_1h26 - capex_1h25
    ltm_clean_ebitda = ltm_clean_ebit + ltm_da
    ltm_yoy = (rev_1h26 / rev_1h25) - 1.0

    mgmt_over = _regex_num(f8k, r"adds back USD\s+([0-9,.]+)\s+million of \"Customer Onboarding")

    cash_unr = _find_any_col_value(r10q, "Cash and Cash Equivalents (Unrestricted)") / 1000.0
    st_mkt = _find_any_col_value(r10q, "Short-Term Marketable Securities") / 1000.0
    st_debt = _find_any_col_value(r10q, "Short-Term Debt") / 1000.0
    lt_debt = _find_any_col_value(r10q, "Long-Term Debt") / 1000.0
    op_l_c = _find_any_col_value(r10q, "Current Operating Lease") / 1000.0
    op_l_nc = _find_any_col_value(r10q, "Non-Current Operating Lease") / 1000.0
    fin_l = _find_any_col_value(r10q, "Finance Lease Liabilities") / 1000.0
    minority = _find_any_col_value(r10q, "Noncontrolling (Minority) Interest") / 1000.0

    total_debt_leases = st_debt + lt_debt + op_l_c + op_l_nc + fin_l
    net_debt = total_debt_leases - cash_unr - st_mkt

    # Weekly prices CSV -> share price & empirical OLS beta
    stk, idx = [], []
    with (data_dir / "market" / "weekly_prices_2y.csv").open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            stk.append(float(row["company_close"]))
            idx.append(float(row["index_close"]))
    share_px = stk[-1]
    rs = [(stk[i] / stk[i - 1]) - 1.0 for i in range(1, len(stk))]
    rm = [(idx[i] / idx[i - 1]) - 1.0 for i in range(1, len(idx))]
    ms, mm = sum(rs) / len(rs), sum(rm) / len(rm)
    beta = sum((a - ms) * (b - mm) for a, b in zip(rs, rm)) / sum((b - mm) ** 2 for b in rm)

    # Dilutive securities (TSM)
    rsu_m = _num(_find_row(r10q, "Unvested Restricted Stock Units")[1])
    opt1_r = _find_row(r10q, "Tranche 1")
    opt2_r = _find_row(r10q, "Tranche 2")
    diluted_m = basic_shares_m + rsu_m
    for o_r in (opt1_r, opt2_r):
        osh, strike = _num(o_r[1]), _num(o_r[2])
        if strike < share_px:
            diluted_m += osh * (share_px - strike) / share_px

    mcap = diluted_m * share_px
    cur_ev = mcap + net_debt + minority

    # Policy parameters
    rpol = _table_rows(pol)
    rf = _num(_find_row(rpol, vd)[1]) / 100.0
    erp = _regex_num(pol, r"Equity Risk Premium \(ERP\):\s*([0-9.]+)%") / 100.0
    tax = _regex_num(pol, r"Statutory marginal tax rate\s*=\s*([0-9.]+)%") / 100.0
    g_term = _regex_num(pol, r"Terminal perpetual growth rate `g`\s*=\s*([0-9.]+)%") / 100.0
    nwc_pct = _regex_num(pol, r"delta_Revenue_t \* ([0-9.]+)%") / 100.0

    ke = rf + beta * erp
    kd_at = kd_pretax * (1.0 - tax)
    wacc = (mcap / (mcap + total_debt_leases)) * ke + (total_debt_leases / (mcap + total_debt_leases)) * kd_at

    ebit_m = ltm_clean_ebit / ltm_rev
    da_m = ltm_da / ltm_rev
    cap_m = ltm_capex / ltm_rev
    prev = ltm_rev
    pv_fcff = 0.0
    fcff5 = 0.0
    for t in range(1, 6):
        gt = ltm_yoy + (g_term - ltm_yoy) * (t / 5.0)
        rev_t = prev * (1.0 + gt)
        fcff_t = rev_t * ebit_m * (1.0 - tax) + rev_t * da_m - rev_t * cap_m - (rev_t - prev) * nwc_pct
        pv_fcff += fcff_t / ((1.0 + wacc) ** t)
        fcff5 = fcff_t
        prev = rev_t

    tv = fcff5 * (1.0 + g_term) / (wacc - g_term)
    imp_ev = pv_fcff + tv / ((1.0 + wacc) ** 5)
    imp_px = (imp_ev - net_debt - minority) / diluted_m
    upside = ((imp_px / share_px) - 1.0) * 100.0
    rating = "OVERWEIGHT" if upside >= 15.0 else ("UNDERWEIGHT" if upside <= -15.0 else "NEUTRAL")

    vals = {
        "fy24_recast_revenue_m": rev24_cont,
        "fy24_recast_ebit_m": ebit24_cont,
        "ltm_revenue_m": ltm_rev,
        "ltm_gaap_ebit_m": ltm_gaap_ebit,
        "ltm_clean_ebit_m": ltm_clean_ebit,
        "ltm_clean_ebitda_m": ltm_clean_ebitda,
        "ltm_nongaap_overstatement_m": mgmt_over,
        "ltm_organic_growth_pct": ltm_yoy * 100.0,
        "diluted_shares_tsm_m": diluted_m,
        "net_debt_incl_leases_m": net_debt,
        "current_ev_m": cur_ev,
        "empirical_beta_2y": beta,
        "pretax_cost_of_debt_pct": kd_pretax * 100.0,
        "wacc_pct": wacc * 100.0,
        "fy_year5_fcff_m": fcff5,
        "implied_ev_dcf_m": imp_ev,
        "implied_share_price_usd": imp_px,
        "implied_upside_pct": upside,
        "investment_rating": rating,
        "has_icfr_material_weakness": has_icfr,
        "single_customer_gt_10pct": single_cust,
    }
    return vals, {"company": co, "ticker": tk, "val_date": vd, "share_price": f"{share_px:.2f}"}


def _solve_comps_calendarized(data_dir: Path) -> tuple[dict[str, Any], dict[str, str]]:
    tfile = next((data_dir / "filings").glob("*10K_and_Q2_2026_10Q.txt"))
    ttxt = tfile.read_text(encoding="utf-8")
    co = re.search(r"TARGET COMPANY FILINGS PACK — (.+?)\s*\(([A-Z]+)\)", ttxt).group(1).strip()
    tk = re.search(r"TARGET COMPANY FILINGS PACK — .+?\(([A-Z]+)\)", ttxt).group(1).strip()
    vd = re.search(r"Valuation Date:\s*(\d{4}-\d{2}-\d{2})", ttxt).group(1)

    rt = _table_rows(ttxt)
    rev25 = _num(_find_row(rt, "Revenue", 0)[1])
    ebit25 = _num(_find_row(rt, "GAAP Operating Income", 0)[1])
    da25 = _num(_find_row(rt, "Depreciation & Amortization", 0)[1])
    qrev = _find_row(rt, "Revenue", 1)
    qebit = _find_row(rt, "GAAP Operating Income", 1)
    qda = _find_row(rt, "Depreciation & Amortization", 1)
    t_ltm_rev = rev25 + (_num(qrev[2]) - _num(qrev[1])) / 1000.0
    t_ltm_ebitda = (ebit25 + (_num(qebit[2]) - _num(qebit[1])) / 1000.0) + (da25 + (_num(qda[2]) - _num(qda[1])) / 1000.0)

    t_shares = _regex_num(ttxt, r"Diluted Shares Outstanding:\s*([0-9,.]+)")
    t_px = _regex_num(ttxt, r"Closing Share Price[^:]+:\s*USD\s*([0-9,.]+)")
    t_debt = _regex_num(ttxt, r"Total Funded Debt[^:]+:\s*USD\s*([0-9,.]+)")
    t_leases = _regex_num(ttxt, r"ASC 842 Operating & Finance Lease Liabilities:\s*USD\s*([0-9,.]+)")
    t_cash = _regex_num(ttxt, r"Unrestricted Cash & Marketable Securities:\s*USD\s*([0-9,.]+)")
    t_nd = t_debt + t_leases - t_cash

    fx_avg, fx_spot = 1.0, 1.0
    with (data_dir / "market" / "fx_rates.csv").open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["convention"] == "LTM_AVERAGE_12M_ENDED_2026_06_30":
                fx_avg = float(r["rate_usd_per_1_eur"])
            elif r["convention"] == "SPOT_CLOSE_VALUATION_DATE":
                fx_spot = float(r["rate_usd_per_1_eur"])

    clean_ev_eb, clean_ev_rev, clean_margins = [], [], []
    sep_rev = sep_eb = eur_rev = eur_ev = eur_mult = 0.0
    outlier_name = ""
    for pf in sorted((data_dir / "peers").glob("*.txt")):
        pt = pf.read_text(encoding="utf-8")
        pname = re.search(r"PEER COMPANY FINANCIAL EXTRACT — (.+?)\s*\(P\d\)", pt).group(1).strip()
        fye = re.search(r"Fiscal Year End:\s*([^|]+)", pt).group(1).strip()
        ccy = re.search(r"Reporting & Trading Currency:\s*([A-Z]{3})", pt).group(1).strip()
        is_out = "definitive binding all-cash merger agreement" in pt.lower()
        rp = _table_rows(pt)
        rr = _find_row(rp, "Revenue")
        re_row = _find_row(rp, "Clean EBITDA")
        if len(rr) == 2:
            ltm_r_loc = _num(rr[1])
            ltm_e_loc = _num(re_row[1])
        else:
            ltm_r_loc = _num(rr[1]) + _num(rr[3]) - _num(rr[2])
            ltm_e_loc = _num(re_row[1]) + _num(re_row[3]) - _num(re_row[2])

        sh = _regex_num(pt, r"Fully Diluted Shares Outstanding:\s*([0-9,.]+)")
        px = _regex_num(pt, r"Closing Share Price[^:]+:\s*[A-Z]{3}\s*([0-9,.]+)")
        db = _regex_num(pt, r"Total Funded Debt:\s*[A-Z]{3}\s*([0-9,.]+)")
        ls = _regex_num(pt, r"ASC 842 Lease Liabilities:\s*[A-Z]{3}\s*([0-9,.]+)")
        ca = _regex_num(pt, r"Unrestricted Cash & Equivalents:\s*[A-Z]{3}\s*([0-9,.]+)")
        ev_loc = sh * px + db + ls - ca

        f_is = fx_avg if ccy == "EUR" else 1.0
        f_bs = fx_spot if ccy == "EUR" else 1.0
        ltm_r_usd = ltm_r_loc * f_is
        ltm_e_usd = ltm_e_loc * f_is
        ev_usd = ev_loc * f_bs
        ev_eb = ev_usd / ltm_e_usd
        ev_rv = ev_usd / ltm_r_usd

        if fye == "Sep 30":
            sep_rev, sep_eb = ltm_r_usd, ltm_e_usd
        if ccy == "EUR":
            eur_rev, eur_ev, eur_mult = ltm_r_usd, ev_usd, ev_eb
        if is_out:
            outlier_name = pname
        else:
            clean_ev_eb.append(ev_eb)
            clean_ev_rev.append(ev_rv)
            clean_margins.append((ltm_e_usd / ltm_r_usd * 100.0, pname))

    med_eb = median(clean_ev_eb)
    mean_eb = sum(clean_ev_eb) / len(clean_ev_eb)
    med_rv = median(clean_ev_rev)
    t_cur_ev_eb = (t_shares * t_px + t_nd) / t_ltm_ebitda
    px_eb = (t_ltm_ebitda * med_eb - t_nd) / t_shares
    px_rv = (t_ltm_rev * med_rv - t_nd) / t_shares
    blended = 0.5 * (px_eb + px_rv)
    upside = ((blended / t_px) - 1.0) * 100.0
    verdict = "DISCOUNT_TO_PEERS" if t_cur_ev_eb < med_eb else "PREMIUM_TO_PEERS"
    top_peer = max(clean_margins, key=lambda x: x[0])[1]

    vals = {
        "target_ltm_revenue_m": t_ltm_rev,
        "target_ltm_ebitda_m": t_ltm_ebitda,
        "target_net_debt_m": t_nd,
        "sep_fye_peer_ltm_rev_m": sep_rev,
        "sep_fye_peer_ltm_ebitda_m": sep_eb,
        "eur_peer_ltm_rev_usd_m": eur_rev,
        "eur_peer_ev_usd_m": eur_ev,
        "eur_peer_ev_ebitda_x": eur_mult,
        "clean_peer_count": len(clean_ev_eb),
        "peer_median_ev_ebitda_x": med_eb,
        "peer_mean_ev_ebitda_x": mean_eb,
        "peer_median_ev_rev_x": med_rv,
        "target_current_ev_ebitda_x": t_cur_ev_eb,
        "implied_price_ebitda_usd": px_eb,
        "implied_price_rev_usd": px_rv,
        "blended_target_price_usd": blended,
        "blended_upside_pct": upside,
        "relative_valuation_verdict": verdict,
        "excluded_outlier_peer": outlier_name,
        "highest_ebitda_margin_peer": top_peer,
    }
    return vals, {"company": co, "ticker": tk, "val_date": vd, "share_price": f"{t_px:.2f}"}


def _solve_forensic_qoe(data_dir: Path) -> tuple[dict[str, Any], dict[str, str]]:
    f10k = (data_dir / "filings" / "FY2025_Form_10K_Full.txt").read_text(encoding="utf-8")
    f8k = (data_dir / "filings" / "FY2025_Q4_Earnings_Release_8K.txt").read_text(encoding="utf-8")
    pol = (data_dir / "market" / "forensic_qoe_policy.txt").read_text(encoding="utf-8")

    co = re.search(r"Registrant:\s*(.+?)\s*\(([A-Z]+)\)", f10k).group(1).strip()
    tk = re.search(r"Registrant:\s*.+?\(([A-Z]+)\)", f10k).group(1).strip()
    vd = re.search(r"Report Date:\s*(\d{4}-\d{2}-\d{2})", pol).group(1)

    rows = _table_rows(f10k)
    rev_r = _find_row(rows, "Revenue")
    rev24, rev25 = _num(rev_r[1]), _num(rev_r[2])
    cogs_r = _find_row(rows, "Cost of Goods Sold")
    cogs24, cogs25 = _num(cogs_r[1]), _num(cogs_r[2])
    gaap_ebit25 = _num(_find_row(rows, "Operating Income (GAAP EBIT)")[2])
    int25 = _num(_find_row(rows, "Interest Expense")[2])
    ni25 = _num(_find_row(rows, "GAAP Net Income")[2])
    da25 = _num(_find_row(rows, "Depreciation & Amortization")[2])
    sbc25 = _num(_find_row(rows, "Stock-Based Compensation")[2])

    cash25 = _num(_find_row(rows, "Cash and Cash Equivalents")[2])
    ar_r = _find_row(rows, "Accounts Receivable, Net", 0)
    net_ar24, net_ar25 = _num(ar_r[1]), _num(ar_r[2])
    inv_r = _find_row(rows, "Inventories")
    inv24, inv25 = _num(inv_r[1]), _num(inv_r[2])
    ass_r = _find_row(rows, "Total Assets")
    ass24, ass25 = _num(ass_r[1]), _num(ass_r[2])
    ap_r = _find_row(rows, "Accounts Payable")
    ap24, ap25 = _num(ap_r[1]), _num(ap_r[2])
    debt25 = _num(_find_row(rows, "Total Funded Debt")[2])
    leases25 = _num(_find_row(rows, "Total ASC 842 Lease Liabilities")[2])

    cfo25 = _num(_find_row(rows, "Net Cash Provided by Operating Activities")[1])
    capex25 = _num(_find_row(rows, "Capital Expenditures")[1])

    gar_r = _find_row(rows, "Gross Trade Accounts Receivable")
    gar24, gar25 = _num(gar_r[1]), _num(gar_r[2])
    all_r = _find_row(rows, "Less: Allowance for Doubtful Accounts")
    all24, all25 = _num(all_r[1]), _num(all_r[2])

    allow_rate24 = all24 / gar24
    reserve_rel = gar25 * allow_rate24 - all25
    one_time_gain = _regex_num(f10k, r"non-recurring gain of USD\s+([0-9,.]+)\s+million")
    mgmt_adj_ebitda = _regex_num(f8k, r"Management Adjusted EBITDA of USD\s+([0-9,.]+)\s+million")

    clean_ebit = gaap_ebit25 - one_time_gain - reserve_rel
    clean_ebitda = clean_ebit + da25
    wedge_bps = ((mgmt_adj_ebitda / rev25) - (clean_ebitda / rev25)) * 10000.0
    sloan = ((ni25 - cfo25) / (0.5 * (ass24 + ass25))) * 100.0
    cash_conv = (cfo25 / ni25) * 100.0
    sbc_fcf = cfo25 - capex25 - sbc25

    dso24 = (net_ar24 / rev24) * 365.0
    dso25 = (net_ar25 / rev25) * 365.0
    dso_exp = dso25 - dso24
    dio25 = (inv25 / cogs25) * 365.0
    dpo25 = (ap25 / cogs25) * 365.0
    ccc25 = dso25 + dio25 - dpo25
    d_ar = net_ar25 - net_ar24
    d_inv = inv25 - inv24
    d_ap = ap25 - ap24
    wc_trap = d_ar + d_inv - d_ap

    cov_max = _regex_num(f10k, r"Maximum Consolidated Net Leverage Ratio[^:]+:\s*<=\s*([0-9.]+)x")
    cov_min = _regex_num(f10k, r"Minimum Interest Coverage Ratio[^:]+:\s*>=\s*([0-9.]+)x")
    lev = (debt25 + leases25 - cash25) / clean_ebitda
    icr = clean_ebit / int25
    cov_status = "COVENANT_BREACH" if (lev > cov_max or icr < cov_min) else "COVENANT_COMPLIANT"
    primary_drag = "AR_EXPANSION" if d_ar >= d_inv else "INVENTORY_BUILD"
    has_gw = "zero goodwill impairment charges were recorded" not in f10k.lower()
    has_icfr = "identified a material weakness in icfr" in f10k.lower()

    vals = {
        "fy24_recast_revenue_m": rev24,
        "fy25_gaap_ebit_m": gaap_ebit25,
        "bad_debt_reserve_release_m": reserve_rel,
        "fy25_clean_ebit_m": clean_ebit,
        "fy25_clean_ebitda_m": clean_ebitda,
        "nongaap_margin_wedge_bps": wedge_bps,
        "sloan_accrual_ratio_pct": sloan,
        "cash_conversion_pct": cash_conv,
        "sbc_adjusted_fcf_m": sbc_fcf,
        "fy24_dso_days": dso24,
        "fy25_dso_days": dso25,
        "dso_expansion_days": dso_exp,
        "fy25_ccc_days": ccc25,
        "wc_cash_trap_m": wc_trap,
        "clean_net_leverage_x": lev,
        "clean_interest_coverage_x": icr,
        "covenant_status": cov_status,
        "primary_cash_drag_driver": primary_drag,
        "has_goodwill_impairment": has_gw,
        "has_icfr_material_weakness": has_icfr,
    }
    return vals, {"company": co, "ticker": tk, "val_date": vd}


def _solve_segment_sotp(data_dir: Path) -> tuple[dict[str, Any], dict[str, str]]:
    f10k = (data_dir / "filings" / "FY2025_Form_10K_Segments_and_BalanceSheet.txt").read_text(encoding="utf-8")
    pfile = (data_dir / "peers" / "pure_play_segment_comps.txt").read_text(encoding="utf-8")

    co = re.search(r"Registrant:\s*(.+?)\s*\(([A-Z]+)\)", f10k).group(1).strip()
    tk = re.search(r"Registrant:\s*.+?\(([A-Z]+)\)", f10k).group(1).strip()
    vd = re.search(r"VALUATION DATE\s*(\d{4}-\d{2}-\d{2})", f10k).group(1)

    rows = _table_rows(f10k)
    seg_names = ["Cloud Platform", "Precision Hardware", "Managed Services"]
    r23, r24, r25, e24, e25, d25 = [], [], [], [], [], []
    for sn in seg_names:
        rr = _find_row(rows, sn)
        r23.append(_num(rr[1]))
        r24.append(_num(rr[2]))
        r25.append(_num(rr[3]))
        e24.append(_num(rr[4]))
        e25.append(_num(rr[5]))
        d25.append(_num(rr[6]))

    corp_r = _find_row(rows, "Unallocated Corporate Overhead")
    corp_ebitda = _num(corp_r[5]) + _num(corp_r[6])
    cons_r = _find_row(rows, "Consolidated GAAP Total")
    cons_rev24, cons_rev25 = _num(cons_r[2]), _num(cons_r[3])
    cons_ebit25 = _num(cons_r[5])

    # Parse clean peer baskets
    sections = re.split(r"\n\d\.\s+", pfile)[1:]
    baskets = []
    for sec in sections:
        mults = []
        for r in _table_rows(sec):
            if len(r) >= 3 and r[1].strip().lower() == "clean":
                mults.append(_num(r[2]))
        baskets.append(median(mults))
    m_cloud, m_hw, m_svc = baskets[0], baskets[1], baskets[2]

    ebitda25 = [e + d for e, d in zip(e25, d25)]
    ev_cloud = r25[0] * m_cloud
    ev_hw = ebitda25[1] * m_hw
    ev_svc = ebitda25[2] * m_svc
    gross_ev = ev_cloud + ev_hw + ev_svc
    blended_mult = gross_ev / sum(ebitda25)
    cap_corp = corp_ebitda * blended_mult
    net_sotp_ev = gross_ev + cap_corp

    shares = _regex_num(f10k, r"Fully Diluted Shares Outstanding:\s*([0-9,.]+)")
    cur_px = _regex_num(f10k, r"Current Market Share Price[^:]+:\s*USD\s*([0-9,.]+)")
    debt = _regex_num(f10k, r"Total Funded Debt:\s*USD\s*([0-9,.]+)")
    leases = _regex_num(f10k, r"ASC 842 Operating & Finance Lease Liabilities:\s*USD\s*([0-9,.]+)")
    cash = _regex_num(f10k, r"Unrestricted Cash & Marketable Securities:\s*USD\s*([0-9,.]+)")
    min_int = _regex_num(f10k, r"Noncontrolling \(Minority\) Interest:\s*USD\s*([0-9,.]+)")
    net_debt = debt + leases - cash

    sotp_px = (net_sotp_ev - net_debt - min_int) / shares
    disc_pct = ((cur_px / sotp_px) - 1.0) * 100.0
    verdict = "DISCOUNT_OVER_15PCT" if disc_pct <= -15.0 else ("PREMIUM_OVER_15PCT" if disc_pct >= 15.0 else "FAIRLY_VALUED")

    cloud_cagr = (((r25[0] / r23[0]) ** 0.5) - 1.0) * 100.0
    mdeltas = [((e25[i] / r25[i]) - (e24[i] / r24[i])) * 10000.0 for i in range(3)]
    best_exp = max(range(3), key=lambda i: mdeltas[i])
    revin = [r25[i] - r24[i] for i in range(3)]
    top_gr = max(range(3), key=lambda i: revin[i])
    top_gr_pct = (revin[top_gr] / (cons_rev25 - cons_rev24)) * 100.0

    vals = {
        "fy24_recast_cloud_rev_m": r24[0],
        "fy24_recast_hw_rev_m": r24[1],
        "fy25_consolidated_rev_m": cons_rev25,
        "fy25_consolidated_ebit_m": cons_ebit25,
        "cloud_2y_cagr_pct": cloud_cagr,
        "top_margin_expansion_segment": seg_names[best_exp],
        "top_margin_expansion_bps": mdeltas[best_exp],
        "top_growth_driver_segment": seg_names[top_gr],
        "top_growth_contrib_pct": top_gr_pct,
        "cloud_peer_median_ev_rev_x": m_cloud,
        "hw_peer_median_ev_ebitda_x": m_hw,
        "svc_peer_median_ev_ebitda_x": m_svc,
        "ev_cloud_segment_m": ev_cloud,
        "gross_segments_ev_m": gross_ev,
        "capitalized_corp_overhead_m": cap_corp,
        "net_sotp_ev_m": net_sotp_ev,
        "net_debt_incl_leases_m": net_debt,
        "sotp_value_per_share_usd": sotp_px,
        "conglomerate_discount_pct": disc_pct,
        "sotp_verdict": verdict,
    }
    return vals, {"company": co, "ticker": tk, "val_date": vd, "share_price": f"{cur_px:.2f}"}


def _solve_ma_capital_allocation(data_dir: Path) -> tuple[dict[str, Any], dict[str, str]]:
    f10k = (data_dir / "filings" / "FY2025_Form_10K_Standalone.txt").read_text(encoding="utf-8")
    f8k = (data_dir / "filings" / "Form_8K_Item_201_Acquisition.txt").read_text(encoding="utf-8")

    co = re.search(r"Registrant:\s*(.+?)\s*\(([A-Z]+)\)", f10k).group(1).strip()
    tk = re.search(r"Registrant:\s*.+?\(([A-Z]+)\)", f10k).group(1).strip()
    vd = re.search(r"Announcement Date:\s*(\d{4}-\d{2}-\d{2})", f8k).group(1)

    r10k = _table_rows(f10k)
    acq_rev = _num(_find_row(r10k, "Standalone Revenue")[1])
    acq_ebit = _num(_find_row(r10k, "Standalone GAAP Operating Income")[1])
    acq_da = _num(_find_row(r10k, "Depreciation & Amortization")[1])
    acq_ebitda = acq_ebit + acq_da
    tax = _num(_find_row(r10k, "Statutory / Effective Income Tax Rate")[1]) / 100.0
    cur_px = _num(_find_row(r10k, "Current Share Price")[1])

    cash = _regex_num(f10k, r"Unrestricted Cash & Equivalents:\s*USD\s*([0-9,.]+)")
    gw = _regex_num(f10k, r"Goodwill:\s*USD\s*([0-9,.]+)")
    intang = _regex_num(f10k, r"Identifiable Intangible Assets, Net:\s*USD\s*([0-9,.]+)")
    leases = _regex_num(f10k, r"Total ASC 842 Lease Liabilities:\s*USD\s*([0-9,.]+)")
    equity = _regex_num(f10k, r"Total Stockholders' Equity:\s*USD\s*([0-9,.]+)")
    avg_debt_rate = _regex_num(f10k, r"principal-weighted average interest rate of\s*([0-9.]+)%") / 100.0

    y1 = _num(_find_row(r10k, "Year 1 (2026")[1])
    y2 = _num(_find_row(r10k, "Year 2 (2027")[1])
    debt_face = _num(_find_row(r10k, "Total Principal Face Value")[1])

    sh_beg = _num(_find_row(r10k, "Beginning Diluted Shares")[1])
    sh_rep = abs(_num(_find_row(r10k, "Open-Market Shares Repurchased")[1]))
    buyback_d = _regex_num(f10k, r"total USD\s*([0-9,.]+)M")
    sh_sbc = _num(_find_row(r10k, "Shares Issued under Employee SBC")[1])
    sh_end = _num(_find_row(r10k, "Ending Diluted Shares")[1])

    acq_int = debt_face * avg_debt_rate
    acq_eps = ((acq_ebit - acq_int) * (1.0 - tax)) / sh_end

    nopat = acq_ebit * (1.0 - tax)
    ic_incl = debt_face + leases + equity - cash
    ic_excl = ic_incl - gw - intang
    roic_incl = (nopat / ic_incl) * 100.0
    roic_excl = (nopat / ic_excl) * 100.0

    # Form 8-K TargetCo
    pp = _regex_num(f8k, r"total equity purchase price of USD\s*([0-9,.]+)")
    nba = _regex_num(f8k, r"Acquired Net Identifiable Tangible Book Assets:\s*USD\s*([0-9,.]+)")
    stepup = _regex_num(f8k, r"Identifiable Intangible Assets Fair-Value Step-Up:\s*USD\s*([0-9,.]+)")
    life = _regex_num(f8k, r"straight-line over\s*([0-9]+)\s*years")
    tgt_rev = _regex_num(f8k, r"Revenue:\s*USD\s*([0-9,.]+)")
    tgt_ebitda = _regex_num(f8k, r"EBITDA:\s*USD\s*([0-9,.]+)")
    tgt_da = _regex_num(f8k, r"Depreciation & Amortization:\s*USD\s*([0-9,.]+)")
    tgt_ebit = tgt_ebitda - tgt_da

    cash_used = _regex_num(f8k, r"Balance Sheet Unrestricted Cash Used:\s*USD\s*([0-9,.]+)")
    cash_yld = _regex_num(f8k, r"foregone pre-tax cash yield:\s*([0-9.]+)%") / 100.0
    tlb = _regex_num(f8k, r"New Floating-Rate Term Loan B \(TLB\):\s*USD\s*([0-9,.]+)")
    sofr = _regex_num(f8k, r"SOFR \(([0-9.]+)%\)") / 100.0
    spread = _regex_num(f8k, r"\+\s*([0-9]+)\s*bps") / 10000.0
    notes = _regex_num(f8k, r"New Fixed-Rate Senior Notes:\s*USD\s*([0-9,.]+)")
    notes_rate = _regex_num(f8k, r"fixed coupon\s*([0-9.]+)%") / 100.0
    syn_rr = _regex_num(f8k, r"Run-Rate Cost Synergies:\s*USD\s*([0-9,.]+)")
    syn_ph = _regex_num(f8k, r"with\s*([0-9.]+)%\s*realized in Year 1") / 100.0

    gw_created = pp - nba - stepup
    incr_amort = stepup / life
    y1_syn = syn_rr * syn_ph
    pf_rev = acq_rev + tgt_rev
    pf_ebitda = acq_ebitda + tgt_ebitda + y1_syn
    pf_ebit = acq_ebit + tgt_ebit + y1_syn - incr_amort
    pf_int = acq_int + tlb * (sofr + spread) + notes * notes_rate + cash_used * cash_yld
    pf_eps = ((pf_ebit - pf_int) * (1.0 - tax)) / sh_end
    acc_pct = ((pf_eps / acq_eps) - 1.0) * 100.0
    verdict = "ACCRETIVE" if pf_eps > acq_eps else "DILUTIVE"

    gross_by = (buyback_d / (sh_end * cur_px)) * 100.0
    net_sh_red = ((sh_beg - sh_end) / sh_beg) * 100.0
    sbc_off = (sh_sbc / sh_rep) * 100.0
    mat_24_pct = ((y1 + y2) / debt_face) * 100.0
    pf_nd = (debt_face + tlb + notes + leases) - (cash - cash_used)
    pf_lev = pf_nd / pf_ebitda
    stressed_int = pf_int + (y1 + y2 + tlb) * 0.025
    stressed_icr = pf_ebit / stressed_int

    vals = {
        "standalone_diluted_eps_usd": acq_eps,
        "existing_debt_face_m": debt_face,
        "goodwill_created_ppa_m": gw_created,
        "incr_intang_amort_m": incr_amort,
        "predeal_roic_incl_gw_pct": roic_incl,
        "predeal_roic_excl_gw_pct": roic_excl,
        "gross_buyback_yield_pct": gross_by,
        "net_share_reduction_pct": net_sh_red,
        "sbc_buyback_offset_pct": sbc_off,
        "pf_combined_rev_m": pf_rev,
        "pf_adj_ebitda_m": pf_ebitda,
        "pf_net_interest_m": pf_int,
        "pf_diluted_eps_usd": pf_eps,
        "eps_accretion_dilution_pct": acc_pct,
        "debt_maturing_24m_pct": mat_24_pct,
        "pf_net_leverage_x": pf_lev,
        "stressed_interest_exp_m": stressed_int,
        "stressed_interest_coverage_x": stressed_icr,
        "deal_eps_verdict": verdict,
        "high_refi_wall_gt_20pct": mat_24_pct > 20.0,
    }
    return vals, {"company": co, "ticker": tk, "val_date": vd}


def _solve_turnaround_unit_econ(data_dir: Path) -> tuple[dict[str, Any], dict[str, str]]:
    f10k = (data_dir / "filings" / "FY2025_Form_10K_GAAP.txt").read_text(encoding="utf-8")
    kpi = (data_dir / "filings" / "FY2025_Operational_KPI_Supplement.txt").read_text(encoding="utf-8")
    pol = (data_dir / "market" / "unit_econ_and_scenario_policy.txt").read_text(encoding="utf-8")

    co = re.search(r"Registrant:\s*(.+?)\s*\(([A-Z]+)\)", f10k).group(1).strip()
    tk = re.search(r"Registrant:\s*.+?\(([A-Z]+)\)", f10k).group(1).strip()
    vd = re.search(r"Valuation Date:\s*(\d{4}-\d{2}-\d{2})", pol).group(1)

    r10k = _table_rows(f10k)
    sub_rev25 = _num(_find_row(r10k, "Subscription Revenue")[2])
    svc_rev25 = _num(_find_row(r10k, "Professional Services")[2])
    tot_rev_r = _find_row(r10k, "Total Consolidated Revenue")
    tot_rev24, tot_rev25 = _num(tot_rev_r[1]), _num(tot_rev_r[2])
    sub_cogs25 = _num(_find_row(r10k, "Cost of Subscription Revenue")[2])
    svc_cogs25 = _num(_find_row(r10k, "Cost of Professional Services")[2])
    sm_tot25 = _num(_find_row(r10k, "Sales & Marketing Expense")[2])
    rd25 = _num(_find_row(r10k, "Research & Development")[2])
    ga25 = _num(_find_row(r10k, "General & Administrative")[2])
    eb_r = _find_row(r10k, "Consolidated EBITDA")
    eb24, eb25 = _num(eb_r[1]), _num(eb_r[2])

    cfo25 = _regex_num(f10k, r"Operating Cash Flow \(CFO, FY2025\):\s*USD\s*([0-9,.]+)")
    capex25 = _regex_num(f10k, r"Capital Expenditures \(FY2025\):\s*USD\s*([0-9,.]+)")
    shares = _regex_num(f10k, r"Fully Diluted Shares Outstanding:\s*([0-9,.]+)")
    cur_px = _regex_num(f10k, r"Closing Share Price[^:]+:\s*USD\s*([0-9,.]+)")
    debt = _regex_num(f10k, r"Total Funded Debt:\s*USD\s*([0-9,.]+)")
    leases = _regex_num(f10k, r"ASC 842 Lease Liabilities:\s*USD\s*([0-9,.]+)")
    cash = _regex_num(f10k, r"Unrestricted Cash & Marketable Securities:\s*USD\s*([0-9,.]+)")
    sm_new = _regex_num(f10k, r"New-Logo Customer Acquisition S&M[^:]+:\s*USD\s*([0-9,.]+)")

    rk = _table_rows(kpi)
    beg_arr = _num(_find_row(rk, "Beginning ARR")[1])
    ch_arr = abs(_num(_find_row(rk, "Churned & Contracted ARR")[1]))
    exp_arr = _num(_find_row(rk, "Existing-Customer Expansion ARR")[1])
    new_arr = _num(_find_row(rk, "New-Logo Acquired ARR")[1])
    end_arr = _num(_find_row(rk, "Ending ARR")[1])

    beg_c = _num(_find_row(rk, "Beginning Enterprise Customers")[1])
    ch_c = _num(_find_row(rk, "Churned Customers")[1])
    new_c = _num(_find_row(rk, "New Gross Logo Additions")[1])

    gdr = ((beg_arr - ch_arr) / beg_arr) * 100.0
    nrr = ((beg_arr - ch_arr + exp_arr) / beg_arr) * 100.0
    sub_gm = ((sub_rev25 - sub_cogs25) / sub_rev25) * 100.0
    blend_gm = ((tot_rev25 - sub_cogs25 - svc_cogs25) / tot_rev25) * 100.0
    cac_k = (sm_new * 1000.0) / new_c
    arpu_k = (new_arr * 1000.0) / new_c
    payback = (cac_k / (arpu_k * (sub_gm / 100.0))) * 12.0
    ltv_cac = ((arpu_k * (sub_gm / 100.0)) / (ch_c / beg_c)) / cac_k
    fcf25 = cfo25 - capex25
    r40 = ((tot_rev25 / tot_rev24) - 1.0) * 100.0 + (fcf25 / tot_rev25) * 100.0
    incr_eb_m = ((eb25 - eb24) / (tot_rev25 - tot_rev24)) * 100.0
    be_sub = ((sm_tot25 + rd25 + ga25) - (svc_rev25 - svc_cogs25)) / (sub_gm / 100.0)
    nd = debt + leases - cash

    scen = {}
    for label in ("Base Case", "Bull Case", "Bear Case"):
        m = re.search(
            rf"{label}\*\*\s*\(Probability\s*(\d+)%\):\s*FY26 ARR Growth\s*=\s*\+([0-9.]+)%,\s*Target EV/ARR\s*=\s*([0-9.]+)x",
            pol,
        )
        prob, gr, mult = float(m.group(1)) / 100.0, float(m.group(2)) / 100.0, float(m.group(3))
        px = (end_arr * (1.0 + gr) * mult - nd) / shares
        scen[label.split()[0].lower()] = (prob, px)

    pw_px = sum(p * px for p, px in scen.values())
    bull_up = ((scen["bull"][1] / cur_px) - 1.0) * 100.0
    bear_dn = ((cur_px - scen["bear"][1]) / cur_px) * 100.0
    rr = bull_up / bear_dn
    verdict = "ASYMMETRIC_LONG" if rr >= 2.0 else ("ASYMMETRIC_SHORT" if rr <= 0.75 else "BALANCED")

    vals = {
        "fy25_ending_arr_m": end_arr,
        "fy25_net_new_arr_m": end_arr - beg_arr,
        "gdr_pct": gdr,
        "nrr_pct": nrr,
        "sub_gross_margin_pct": sub_gm,
        "blended_gross_margin_pct": blend_gm,
        "new_logo_cac_k": cac_k,
        "cac_payback_months": payback,
        "ltv_cac_ratio_x": ltv_cac,
        "rule_of_40_score": r40,
        "incremental_ebitda_margin_pct": incr_eb_m,
        "breakeven_sub_rev_m": be_sub,
        "net_debt_incl_leases_m": nd,
        "base_target_price_usd": scen["base"][1],
        "bull_target_price_usd": scen["bull"][1],
        "bear_target_price_usd": scen["bear"][1],
        "prob_weighted_price_usd": pw_px,
        "risk_reward_ratio_x": rr,
        "risk_reward_verdict": verdict,
        "passes_rule_of_40": r40 >= 40.0,
    }
    return vals, {"company": co, "ticker": tk, "val_date": vd, "share_price": f"{cur_px:.2f}"}


def _detect_archetype(data_dir: Path) -> str:
    if (data_dir / "market" / "treasury_and_valuation_policy.txt").exists():
        return "initiation_dcf"
    if (data_dir / "market" / "comps_policy.txt").exists():
        return "comps_calendarized"
    if (data_dir / "market" / "forensic_qoe_policy.txt").exists():
        return "forensic_qoe"
    if (data_dir / "market" / "sotp_policy.txt").exists():
        return "segment_sotp"
    if (data_dir / "market" / "ma_credit_policy.txt").exists():
        return "ma_capital_allocation"
    if (data_dir / "market" / "unit_econ_and_scenario_policy.txt").exists():
        return "turnaround_unit_econ"
    raise ValueError(f"Unable to detect archetype from {data_dir}")


SOLVERS = {
    "initiation_dcf": _solve_initiation_dcf,
    "comps_calendarized": _solve_comps_calendarized,
    "forensic_qoe": _solve_forensic_qoe,
    "segment_sotp": _solve_segment_sotp,
    "ma_capital_allocation": _solve_ma_capital_allocation,
    "turnaround_unit_econ": _solve_turnaround_unit_econ,
}


def _fmt_val(val: Any, unit: str) -> str:
    if isinstance(val, bool):
        return "TRUE" if val else "FALSE"
    if isinstance(val, str):
        return val
    if unit == "COUNT":
        return f"{int(round(val))}"
    if unit == "USD_M":
        return f"USD {val:,.2f} million"
    if unit == "USD_K":
        return f"USD {val:,.2f} thousand"
    if unit == "USD":
        return f"USD {val:,.2f}"
    if unit == "SHARES_M":
        return f"{val:,.2f} million shares"
    if unit == "PCT":
        return f"{val:,.2f}%"
    if unit == "BPS":
        return f"{val:,.1f} bps"
    if unit == "X":
        return f"{val:,.2f}x"
    if unit == "DAYS":
        return f"{val:,.2f} days"
    if unit == "MONTHS":
        return f"{val:,.2f} months"
    return f"{val:,.4f}"


def solve_public_dataroom(data_dir: Path, out_xlsx: Path, out_report: Path) -> dict[str, Any]:
    """Solve task strictly from public data_dir and emit output.xlsx + report.md."""
    arch = _detect_archetype(data_dir)
    values, meta = SOLVERS[arch](data_dir)

    tpl = read_xlsx(data_dir / "scorecard_template.xlsx", recalc_if_needed=False)
    tpl_rows = tpl["Scorecard"]
    out_rows: list[list[Any]] = [tpl_rows[0]]
    by_pillar: dict[str, list[tuple[str, str, str, Any]]] = {}

    for row in tpl_rows[1:]:
        if not row or not row[0]:
            continue
        mid, pillar, desc, unit = str(row[0]), str(row[1]), str(row[2]), str(row[3])
        val = values[mid]
        cell_val: Any = round(val, 4) if isinstance(val, float) else ("TRUE" if val is True else ("FALSE" if val is False else val))
        out_rows.append([mid, pillar, desc, unit, cell_val, "Derived strictly from offline Data Room"])
        by_pillar.setdefault(pillar, []).append((mid, desc, unit, val))

    summary_rows: list[list[Any]] = [
        ["Field", "Value"],
        ["Company", meta["company"]],
        ["Ticker", meta["ticker"]],
        ["Valuation / Report Date", meta["val_date"]],
        ["Research Archetype", arch],
    ]
    write_xlsx(out_xlsx, [("Scorecard", out_rows), ("Cover_Summary", summary_rows)])

    # Emit crisp, zero-fluff institutional research report (~450-650 words)
    sections = [
        f"# Equity Research Report: {meta['company']} ({meta['ticker']})",
        f"**As-Of Date**: {meta['val_date']} | **Research Scope**: `{arch}` | **Source Basis**: Audited Offline Filings & Market Data Room",
        "",
        "## 1. Executive Summary & Core Investment Conclusion",
        f"This report presents an independent, filing-grounded institutional analysis of **{meta['company']} ({meta['ticker']})** as of **{meta['val_date']}**. "
        "All figures reconcile retroactively restated continuing operations, standardized lease/cash definitions (including ASC 842 leases and excluding restricted cash), and audited footnote adjustments while rejecting aggressive recurring Non-GAAP add-backs and superseded preliminary drafts.",
        "",
        "| Metric ID | Key Research Finding | Value |",
        "|---|---|---:|",
    ]
    for row in tpl_rows[1:]:
        mid, _, desc, unit = str(row[0]), str(row[1]), str(row[2]), str(row[3])
        sections.append(f"| `{mid}` | {desc} | **{_fmt_val(values[mid], unit)}** |")

    pillar_titles = {
        "P1_reconciliation": "## 2. Financial Reconciliation, Recasts & Normalization Bridge",
        "P2_forensics_ops": "## 3. Operational Economics, Peer Alignment & Quality-of-Earnings Audit",
        "P3_valuation_credit": "## 4. Valuation, Capital Structure & Credit/Scenario Analysis",
        "P4_diagnostics": "## 5. Key Risks, Diagnostics & Investment Verdict",
    }
    for pkey in ("P1_reconciliation", "P2_forensics_ops", "P3_valuation_credit", "P4_diagnostics"):
        items = by_pillar.get(pkey, [])
        if not items:
            continue
        sections.extend(["", pillar_titles[pkey]])
        for mid, desc, unit, val in items:
            sections.append(f"- **{desc}** (`{mid}`): **{_fmt_val(val, unit)}**.")

    sections.extend([
        "",
        "## 6. Methodology & Verification Notes",
        "Every quantitative and diagnostic conclusion above matches `/work/output.xlsx` identically on a strictly reproducible offline basis with no external assumptions.",
    ])
    out_report.parent.mkdir(parents=True, exist_ok=True)
    out_report.write_text("\n".join(sections) + "\n", encoding="utf-8")
    return values
