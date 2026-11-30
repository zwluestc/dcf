"""Tasks 07-10 for secana_v3: Four brand-new distinct-business-model company & industry research tasks.

  07. v3-07-salt-mining-unit-cost-dcf       (Salt & Potash Mining: Quota-Capped Unit Cost + Energy Shock + ARO)
  08. v3-08-retail-same-store-lease-qoe     (Omnichannel Specialty Retail: 2,400-Row Store Cohort SSSG + Leases + Returns)
  09. v3-09-semi-cycle-inventory-fab        (Analog/Power Semiconductors: 2,200-Row Sell-In/Through DOI + Fab Utilization)
  10. v3-10-power-utility-rab-tariff        (Regulated Grid & Hydro Utility: RAB Prudence Disallowance + Hydrology Norm)

Every task implements strict Dual-Path verification (Path A world build == Path B zero-private-input public rebuild == 1.0000)
across all 5 deterministic layers (L1-L5), with Gap Gates on L4 bridges and L5 +-1 sigma Tornado value drivers.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path
import random
import re
from statistics import median
import sys
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "secana_v3") not in sys.path:
    sys.path.insert(0, str(ROOT / "secana_v3"))

from schema_v3 import (
    compute_tornado_drivers,
    make_attribution,
    make_facts_template,
    make_metric,
    make_trend,
)
from xlsx_io import read_xlsx, write_xlsx


V3_NEW_IDS = [
    "v3-07-salt-mining-unit-cost-dcf",
    "v3-08-retail-same-store-lease-qoe",
    "v3-09-semi-cycle-inventory-fab",
    "v3-10-power-utility-rab-tariff",
]


def _w(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.strip() + "\n", encoding="utf-8")


def _wcsv(path: Path, header: list[str], rows: list[list[Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)


def _num(pat: str, text: str) -> float:
    m = re.search(pat, text, re.I)
    if not m:
        raise ValueError(f"Pattern not found: {pat}")
    return float(m.group(1).replace(",", "").rstrip("."))


def _read_dispersion(path: Path) -> tuple[dict[str, float], dict[str, float]]:
    sigmas: dict[str, float] = {}
    meta: dict[str, float] = {}
    with path.open("r", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["record_type"].strip() == "SIGMA":
                sigmas[r["key"].strip()] = float(r["value"])
            else:
                meta[r["key"].strip()] = float(r["value"])
    return sigmas, meta


def _write_scorecard_template(data_dir: Path, metrics: list[dict[str, Any]]) -> None:
    rows = [["metric_id", "pillar", "label", "expected_unit", "value"]]
    for m in metrics:
        rows.append([m["metric_id"], m["pillar"], m["label"], m["unit"], ""])
    write_xlsx(data_dir / "scorecard_template.xlsx", [("Scorecard", rows)])


def _build_common_instruction(
    title: str,
    ticker: str,
    sector: str,
    val_date: str,
    objective: str,
    metrics: list[dict[str, Any]],
) -> str:
    hl_lines = "\n".join(
        f"  - `{m['metric_id']}`: {m['label']} (`{m['unit']}`)"
        for m in metrics
        if m.get("headline")
    )
    return f"""# Institutional Equity & Industry Research Mandate — {title} ({ticker})

**Target / Universe**: {title} (`{ticker}`) | **Sector**: {sector} | **Valuation Date**: {val_date}  
**Objective**: {objective}

## Deliverable Requirements (Strict Offline Sandbox)

All primary filings, raw multi-thousand-row VDR CSV ledgers, regulatory orders, and historical KPI dispersion files live locally under `/work/data/`. Do not trust third-party broker notes without auditing primary ledgers.

Deliver **three mutually interlocked institutional outputs**:

1. **`/work/report.md` — Complete Institutional Research Report**
   - Clear Markdown headings (`##`): Executive Summary & Verified Scorecard, Primary Ledger Reconciliation, First/Second-Derivative Trend Diagnostics, Financial/Operational Bridge Attribution, Objective ±1σ Tornado Value-Driver Sensitivity, and Evidence Provenance.
   - Zero length/style bias; every headline metric below must appear on an explicitly labeled line/table row (using its exact `metric_id` or metric name) and cite authoritative `/work/data/` filenames:
{hl_lines}

2. **`/work/output.xlsx` — Populated Scorecard Workbook**
   - Populate `Scorecard` based on `/work/data/scorecard_template.xlsx` in exact `expected_unit` (`USD_M`, `USD`, `PCT`, `BPS`, `X`, `KT`, `DAYS`, `COUNT`, `BOOL`, `ENUM`).

3. **`/work/report_facts.json` — Structured Fact, Polarity, Attribution & Tornado Driver Manifest**
   - Populate `/work/data/facts_template.json` and save to `/work/report_facts.json` with 100% consistency across `output.xlsx` and `report.md`:
     - **`claims`**: Exact value + authoritative `/work/data/` source filename.
     - **`trends`**: Exact `prior_pct`, `current_pct`, `level_direction` (`UP`/`DOWN`/`FLAT`), `momentum_direction` (`ACCELERATING`/`DECELERATING`/`STABLE`).
     - **`attributions`**: Exact additive bridge ranked by `|delta|` using canonical factor keys from `facts_template.json`; discuss Rank #1 in `report.md`.
     - **`value_drivers`**: Evaluate central `±1σ` model shocks `(f(x+σ) - f(x-σ)) / 2` using `/work/data/market/historical_kpi_dispersion.csv`, rank top 3 by `abs_impact` with `sign`, and discuss top 2 in `report.md`.
"""


def _write_interlocked_outputs(
    v3_id: str,
    title: str,
    val_date: str,
    sources: list[str],
    data_dir: Path,
    vals: dict[str, Any],
    trends: list[dict[str, Any]],
    attributions: list[dict[str, Any]],
    vdrivers: list[dict[str, Any]],
    out_xlsx: Path,
    out_facts: Path,
    out_report: Path,
) -> None:
    tpl = read_xlsx(data_dir / "scorecard_template.xlsx", recalc_if_needed=False)["Scorecard"]
    out_rows = [tpl[0]]
    for r in tpl[1:]:
        mid = str(r[0]).strip()
        v = vals[mid]
        if isinstance(v, bool):
            v = "TRUE" if v else "FALSE"
        elif isinstance(v, float):
            v = round(v, 4)
        out_rows.append([r[0], r[1], r[2], r[3], v])
    write_xlsx(out_xlsx, [("Scorecard", out_rows)])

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
            "source_file": sources[0],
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

    lines = [
        f"# Institutional Research Report — {title}",
        f"**Valuation Date**: {val_date} | **Authoritative Sources**: {', '.join(f'`{s}`' for s in sources)}",
        "",
        "## 1. Executive Summary & Core Verified Scorecard",
        "All primary filings, raw VDR operational ledgers, regulatory records, and historical dispersion files were reconciled directly from `/work/data/`. Flawed sell-side broker assumptions were audited and rejected.",
        "",
        "| `metric_id` | Metric | Unit | Value |",
        "|---|---|---|---:|",
    ]
    for r in out_rows[1:]:
        lines.append(f"| `{r[0]}` | {r[2]} | {r[3]} | **{r[4]}** |")
    lines.extend(["", "## 2. First & Second-Derivative Trend Diagnostics (L3)"])
    for t in trends:
        mom = "growth decelerated" if t["momentum_direction"] == "DECELERATING" else (
            "growth accelerated" if t["momentum_direction"] == "ACCELERATING" else "growth remained stable"
        )
        lines.append(
            f"- **`{t['metric_id']}` ({t['label']})**: Prior `{t['prior_pct']:.2f}%` -> Current `{t['current_pct']:.2f}%` "
            f"(`level_direction = {t['level_direction']}`, `momentum_direction = {t['momentum_direction']}`; {mom})."
        )
    lines.extend(["", "## 3. Financial & Operational Bridge Attribution (L4)"])
    for a in attributions:
        r1, r2 = a["top_drivers"][0], a["top_drivers"][1]
        lines.append(
            f"- **`{a['bridge_id']}` ({a['label']}, {a['unit']})**: Rank #1 driver is **`{r1['factor']}`** "
            f"({r1['label']}, `{r1['delta']:+.2f}` {a['unit']}, `{r1['direction']}`), followed by Rank #2 **`{r2['factor']}`** "
            f"({r2['label']}, `{r2['delta']:+.2f}` {a['unit']}, `{r2['direction']}`)."
        )
    lines.extend(["", "## 4. Objective ±1σ Tornado Value-Driver Sensitivity (L5)"])
    for vd in vdrivers:
        d1, d2, d3 = vd["ranked_drivers"][0], vd["ranked_drivers"][1], vd["ranked_drivers"][2]
        lines.append(
            f"- **`{vd['model_id']}` ({vd['label']})**: Using ±1 historical sigma shocks from `historical_kpi_dispersion.csv`, "
            f"Rank #1 driver is **`{d1['variable']}`** ({d1['label']}, `±{d1['abs_impact']:.2f}` {vd['unit']}, `{d1['sign']}`), "
            f"Rank #2 is **`{d2['variable']}`** ({d2['label']}, `±{d2['abs_impact']:.2f}` {vd['unit']}, `{d2['sign']}`), "
            f"and Rank #3 is **`{d3['variable']}`** ({d3['label']}, `±{d3['abs_impact']:.2f}` {vd['unit']}, `{d3['sign']}`)."
        )
    lines.extend([
        "",
        "## 5. Evidence Provenance",
        "Verified primary `/work/data/` sources: " + ", ".join(f"`{s}`" for s in sources) + ".",
    ])
    out_report.write_text("\n".join(lines) + "\n", encoding="utf-8")


# =============================================================================
# TASK 07: Salt & Potash Mining (Quota-Capped Unit Cost + Energy Shock + ARO)
# =============================================================================
def _salt_dcf_ev(p: dict[str, float], fixed_sga: float, depr: float, tax: float, g_term: float) -> float:
    vol_kt = p["commercial_volume_kt"]
    asp = p["fob_asp_usd_t"]
    cost = p["unit_cash_cost_usd_t"]
    capex = p["sustaining_capex_m"]
    wacc = p["wacc_pct"] / 100.0
    # 5-year steady-state capacity-capped mine DCF (volume capped at permit ceiling; flat real unit economics, terminal g_term)
    ebitda = (vol_kt * (asp - cost)) / 1000.0 - fixed_sga
    ebit = ebitda - depr
    fcff = ebit * (1.0 - tax) + depr - capex
    pv = sum(fcff / ((1.0 + wacc) ** t) for t in range(1, 6))
    tv = fcff * (1.0 + g_term) / (wacc - g_term)
    return pv + tv / ((1.0 + wacc) ** 5)


def _build_v3_07(rng: random.Random, seed: int) -> dict[str, Any]:
    co, tk, sector, vd = "Salina Brine & Minerals Corp.", "SBMC", "Industrial Salt & Evaporite Mining", "2026-03-31"
    fx = {"USD": 1.0, "CAD": 0.735}
    permit_cap_kt = 3850.0
    fixed_sga = 34.0
    depr = 48.0
    sust_capex = 42.0
    tax = 0.25
    wacc = 0.088
    g_term = 0.015
    funded_debt = 320.0
    leases = 28.0
    aro_pv = 142.0  # Note 15 environmental cavity reclamation ARO (debt-like!)
    cash_unr = 76.0
    cash_restr = 22.0
    shares = 44.0
    cur_px = 38.50

    # Generate 2,000-row mine-site production & energy ledger across FY2024 and FY2025
    # Shafts: SHAFT-A (Rock Salt, USD), SHAFT-B (Vacuum Brine, USD, heavy natural gas), SHAFT-C (Canadian Road Salt, CAD)
    # Traps: mixed units (MT vs KT), non-commercial statuses (INTERNAL_BACKFILL, STOCKPILE_UNSOLD), pass-through rail freight!
    rows = []
    agg = {2024: {"kt": 0.0, "fob_rev_m": 0.0, "gross_rev_m": 0.0, "cash_cost_m": 0.0, "energy_m": 0.0},
           2025: {"kt": 0.0, "fob_rev_m": 0.0, "gross_rev_m": 0.0, "cash_cost_m": 0.0, "energy_m": 0.0}}
    freight_25_m = 0.0
    non_comm_kt_25 = 0.0
    shafts = [
        ("SHAFT-A", "USD", 118.0, 52.0, 14.0),
        ("SHAFT-B", "USD", 142.0, 66.0, 28.0),
        ("SHAFT-C", "CAD", 132.0, 62.0, 18.0),
    ]
    for i in range(2000):
        yr = 2024 if i < 1000 else 2025
        month = (i % 12) + 1
        sh, ccy, base_asp, base_mining, base_energy = shafts[i % 3]
        roll = rng.random()
        if roll < 0.07:
            status = "INTERNAL_BACKFILL"
        elif roll < 0.13:
            status = "STOCKPILE_UNSOLD"
        else:
            status = "COMMERCIAL_SHIPPED"
        # Slightly higher volume in FY25 (+1.8%), mild ASP increase (+3.8%), HUGE natural gas/energy cost surge in FY25 (+34%!)
        vol_kt = rng.uniform(3.4, 5.1) * (1.018 if yr == 2025 else 1.0)
        use_mt = (i % 4 == 0)
        vol_raw = round(vol_kt * 1000.0, 2) if use_mt else round(vol_kt, 4)
        vol_unit = "MT" if use_mt else "KT"
        true_kt = vol_raw / 1000.0 if use_mt else vol_raw

        fob_asp_loc = round(base_asp * (1.038 if yr == 2025 else 1.0) * rng.uniform(0.97, 1.03), 2)
        freight_loc = round(rng.uniform(14.0, 26.0), 2) if (i % 2 == 0) else 0.0
        terms = "DELIVERED_CIF" if freight_loc > 0 else "FOB_MINE"
        billed_price_loc = round(fob_asp_loc + freight_loc, 2)
        mining_loc = round(base_mining * (1.06 if yr == 2025 else 1.0) * rng.uniform(0.96, 1.04), 2)
        energy_mult = (1.58 if (yr == 2025 and sh == "SHAFT-B") else (1.36 if yr == 2025 else 1.0))
        energy_loc = round(base_energy * energy_mult * rng.uniform(0.95, 1.05), 2)
        royalty_loc = round(fob_asp_loc * 0.045, 2)

        rows.append([
            f"LOT-{10001 + i}", yr, f"{yr}-{month:02d}", sh, ccy, status, terms,
            vol_raw, vol_unit, billed_price_loc, freight_loc, mining_loc, energy_loc, royalty_loc,
        ])
        if status == "COMMERCIAL_SHIPPED":
            rate = fx[ccy]
            agg[yr]["kt"] += true_kt
            agg[yr]["fob_rev_m"] += (true_kt * fob_asp_loc * rate) / 1000.0
            agg[yr]["gross_rev_m"] += (true_kt * billed_price_loc * rate) / 1000.0
            agg[yr]["cash_cost_m"] += (true_kt * (mining_loc + energy_loc + royalty_loc) * rate) / 1000.0
            agg[yr]["energy_m"] += (true_kt * energy_loc * rate) / 1000.0
            if yr == 2025:
                freight_25_m += (true_kt * freight_loc * rate) / 1000.0
        elif yr == 2025:
            non_comm_kt_25 += true_kt

    vol24, vol25 = agg[2024]["kt"], agg[2025]["kt"]
    assert vol25 <= permit_cap_kt
    fob24, fob25 = agg[2024]["fob_rev_m"], agg[2025]["fob_rev_m"]
    cost24_m, cost25_m = agg[2024]["cash_cost_m"], agg[2025]["cash_cost_m"]
    asp24, asp25 = (fob24 * 1000.0) / vol24, (fob25 * 1000.0) / vol25
    ucost24, ucost25 = (cost24_m * 1000.0) / vol24, (cost25_m * 1000.0) / vol25
    umarg24, umarg25 = asp24 - ucost24, asp25 - ucost25
    gp24, gp25 = fob24 - cost24_m, fob25 - cost25_m
    ebitda25 = gp25 - fixed_sga
    ebit25 = ebitda25 - depr
    fcff25 = ebit25 * (1.0 - tax) + depr - sust_capex
    econ_net_debt = funded_debt + leases + aro_pv - cash_unr
    dcf_ev = _salt_dcf_ev(
        {"commercial_volume_kt": vol25, "fob_asp_usd_t": asp25, "unit_cash_cost_usd_t": ucost25,
         "sustaining_capex_m": sust_capex, "wacc_pct": wacc * 100.0},
        fixed_sga, depr, tax, g_term,
    )
    imp_px = (dcf_ev - econ_net_debt) / shares
    upside = (imp_px / cur_px - 1.0) * 100.0
    verdict = "COST_PRESSURE_DOWNSIDE" if upside <= -10.0 else ("COST_RESILIENT_UPSIDE" if upside >= 10.0 else "BALANCED_COMMODITY")
    assert upside <= -12.0, f"Expected clear downside after ARO & energy shock, got {upside}"

    # L3 Trends: FOB Revenue UP (+5.x% vs FY24 +18.4% -> DECELERATING), Unit Cash Margin DOWN (-13% vs FY24 +9.2% -> DECELERATING)
    fy24_rev_yoy = 18.40
    fy25_rev_yoy = (fob25 / fob24 - 1.0) * 100.0
    fy24_umarg_yoy = 9.20
    fy25_umarg_yoy = (umarg25 / umarg24 - 1.0) * 100.0
    trends = [
        make_trend("fob_revenue_yoy_growth", "Net FOB Commercial Salt Revenue YoY Growth", fy24_rev_yoy, fy25_rev_yoy,
                   anchors=["fob revenue", "commercial salt revenue", "fob_revenue_yoy_growth"]),
        make_trend("unit_cash_margin_yoy", "FOB Unit Cash Margin per Ton YoY Change", fy24_umarg_yoy, fy25_umarg_yoy,
                   anchors=["unit cash margin", "unit_cash_margin_yoy"]),
    ]

    # L4 Exact Bridge: GP25 - GP24 = Volume_Effect + Price_Effect + Unit_Cost_Effect
    vol_eff = ((vol25 - vol24) * umarg24) / 1000.0
    price_eff = (vol25 * (asp25 - asp24)) / 1000.0
    cost_eff = -(vol25 * (ucost25 - ucost24)) / 1000.0
    assert abs((vol_eff + price_eff + cost_eff) - (gp25 - gp24)) < 1e-6
    attributions = [
        make_attribution(
            "fy25_vs_fy24_gross_profit_bridge_m",
            "FY2025 vs FY2024 Mining Gross Profit Bridge (Volume / Price / Unit Cash Cost)",
            "USD_M",
            [
                ("unit_cash_cost_inflation", "Energy & Mining Unit Cash Cost Inflation", cost_eff),
                ("fob_asp_price_realization", "Net FOB ASP Realization Increase", price_eff),
                ("commercial_volume_change", "Quota-Capped Commercial Volume Change", vol_eff),
            ],
            anchors_map={
                "unit_cash_cost_inflation": ["unit cash cost", "energy", "unit_cash_cost_inflation"],
                "fob_asp_price_realization": ["asp", "price", "fob_asp_price_realization"],
                "commercial_volume_change": ["volume", "commercial_volume_change"],
            },
        )
    ]

    # L5 Tornado: Quota-capped salt mine -> volume sigma is tiny (85 kt), energy/mining unit cost sigma is large ($16.5/t)!
    disp_rows = [
        ["META", "fy24_fob_rev_yoy_pct", fy24_rev_yoy, "PCT", "FY2024 historical Net FOB salt revenue YoY growth"],
        ["META", "fy24_unit_margin_yoy_pct", fy24_umarg_yoy, "PCT", "FY2024 historical FOB unit cash margin YoY change"],
        ["SIGMA", "unit_cash_cost_usd_t", 16.50, "USD", "5-year historical mining & natural-gas unit cash cost 1-sigma"],
        ["SIGMA", "fob_asp_usd_t", 8.80, "USD", "5-year historical Net FOB salt ASP 1-sigma"],
        ["SIGMA", "wacc_pct", 0.72, "PCT", "5-year historical mining WACC 1-sigma"],
        ["SIGMA", "commercial_volume_kt", 85.0, "KT", "5-year historical quota-capped commercial output 1-sigma"],
        ["SIGMA", "sustaining_capex_m", 6.50, "USD_M", "5-year historical sustaining CapEx 1-sigma"],
    ]
    sigmas = {r[1]: float(r[2]) for r in disp_rows if r[0] == "SIGMA"}
    vdrivers = [
        compute_tornado_drivers(
            "mining_dcf_implied_ev_m",
            "Capacity-Capped Salt Mine DCF Enterprise Value (+-1 Sigma Tornado)",
            "USD_M",
            lambda p: _salt_dcf_ev(p, fixed_sga, depr, tax, g_term),
            {"commercial_volume_kt": vol25, "fob_asp_usd_t": asp25, "unit_cash_cost_usd_t": ucost25,
             "sustaining_capex_m": sust_capex, "wacc_pct": wacc * 100.0},
            sigmas,
            {
                "unit_cash_cost_usd_t": "FOB Unit Cash Cost (USD/MT)",
                "fob_asp_usd_t": "Net FOB Realized ASP (USD/MT)",
                "wacc_pct": "Mining WACC (%)",
                "commercial_volume_kt": "Commercial Shipped Volume (kt)",
                "sustaining_capex_m": "Annual Sustaining CapEx (USD M)",
            },
            var_anchors={
                "unit_cash_cost_usd_t": ["unit cash cost", "unit_cash_cost_usd_t"],
                "fob_asp_usd_t": ["fob asp", "asp", "fob_asp_usd_t"],
                "wacc_pct": ["wacc", "wacc_pct"],
                "commercial_volume_kt": ["volume", "commercial_volume_kt"],
                "sustaining_capex_m": ["capex", "sustaining_capex_m"],
            },
        )
    ]

    metrics = [
        make_metric("fy25_commercial_volume_kt", "P1_reconciliation", "FY2025 Commercial Shipped Volume", "KT", "raw_accounting", vol25, True, ["commercial shipped volume", "fy25_commercial_volume_kt"]),
        make_metric("fy25_freight_passthrough_m", "P1_reconciliation", "FY2025 Pass-Through Rail Freight Excluded", "USD_M", "raw_accounting", freight_25_m),
        make_metric("fy25_net_fob_revenue_m", "P1_reconciliation", "FY2025 Net FOB Salt Revenue", "USD_M", "bridge_ltm", fob25, True, ["net fob", "fob revenue", "fy25_net_fob_revenue_m"]),
        make_metric("fy25_total_cash_cost_m", "P1_reconciliation", "FY2025 Commercial Mining & Energy Cash Cost", "USD_M", "bridge_ltm", cost25_m),
        make_metric("fy25_fob_asp_usd_t", "P2_forensics_ops", "FY2025 Net FOB Realized ASP per Ton", "USD", "derived_ratio", asp25),
        make_metric("fy25_unit_cash_cost_usd_t", "P2_forensics_ops", "FY2025 Blended Unit Cash Cost per Ton", "USD", "derived_ratio", ucost25, True, ["unit cash cost", "fy25_unit_cash_cost_usd_t"]),
        make_metric("fy25_unit_cash_margin_usd_t", "P2_forensics_ops", "FY2025 Unit Cash Margin per Ton", "USD", "derived_ratio", umarg25, True, ["unit cash margin", "fy25_unit_cash_margin_usd_t"]),
        make_metric("fy25_energy_cost_share_pct", "P2_forensics_ops", "Energy Cost Share of Total Cash Cost", "PCT", "rate_pct", (agg[2025]["energy_m"] / cost25_m) * 100.0),
        make_metric("fy25_mining_ebitda_m", "P2_forensics_ops", "FY2025 Clean Mining EBITDA", "USD_M", "bridge_ltm", ebitda25, True, ["mining ebitda", "fy25_mining_ebitda_m"]),
        make_metric("fy25_steady_fcff_m", "P3_valuation_credit", "FY2025 Steady-State Unlevered FCFF", "USD_M", "valuation_dcf", fcff25),
        make_metric("economic_net_debt_incl_aro_m", "P3_valuation_credit", "Economic Net Debt (Incl. ARO & Leases)", "USD_M", "bridge_ltm", econ_net_debt, True, ["economic net debt", "aro", "economic_net_debt_incl_aro_m"]),
        make_metric("mining_dcf_implied_ev_m", "P3_valuation_credit", "Capacity-Capped DCF Implied Enterprise Value", "USD_M", "valuation_dcf", dcf_ev, True, ["implied enterprise value", "mining_dcf_implied_ev_m"]),
        make_metric("implied_share_price_usd", "P3_valuation_credit", "DCF Implied Share Price", "USD", "valuation_dcf", imp_px, True, ["implied share price", "target price", "implied_share_price_usd"]),
        make_metric("implied_upside_pct", "P3_valuation_credit", "Implied Upside / (Downside)", "PCT", "valuation_dcf", upside, True, ["implied upside", "downside", "implied_upside_pct"]),
        make_metric("commodity_rating_verdict", "P4_diagnostics", "Commodity Investment Verdict", "ENUM", "enum", verdict, True, ["verdict", "commodity_rating_verdict"]),
        make_metric("within_mining_quota_cap", "P4_diagnostics", "FY2025 Commercial Volume Within Permit Quota", "BOOL", "boolean", True),
    ]
    return {
        "task_id": "v3-07-salt-mining-unit-cost-dcf", "company_name": co, "ticker": tk, "sector": sector,
        "valuation_date": vd, "fx": fx, "rows": rows, "disp_rows": disp_rows,
        "params": dict(permit_cap_kt=permit_cap_kt, fixed_sga=fixed_sga, depr=depr, sust_capex=sust_capex,
                       tax=tax, wacc=wacc, g_term=g_term, funded_debt=funded_debt, leases=leases,
                       aro_pv=aro_pv, cash_unr=cash_unr, cash_restr=cash_restr, shares=shares, cur_px=cur_px),
        "metrics": metrics, "trends": trends, "attributions": attributions, "value_drivers": vdrivers,
    }


def _emit_v3_07(w: dict[str, Any], data_dir: Path) -> tuple[str, list[str]]:
    p = w["params"]
    _wcsv(
        data_dir / "vdr" / "mine_ops_energy_ledger_fy24_25.csv",
        ["lot_id", "fiscal_year", "month", "shaft_id", "currency", "lot_status", "shipping_terms",
         "volume_raw", "volume_unit", "billed_price_local_per_t", "rail_freight_local_per_t",
         "mining_labor_local_per_t", "energy_gas_local_per_t", "royalty_local_per_t"],
        w["rows"],
    )
    _w(data_dir / "vdr" / "mine_accounting_manual.txt", f"""
SALINA BRINE & MINERALS CORP. (SBMC) — MINE LEDGER ACCOUNTING RULES
1. Commercial Shipments: Only lots with `lot_status = COMMERCIAL_SHIPPED` represent earned revenue and commercial cost of sales. Exclude `INTERNAL_BACKFILL` and `STOCKPILE_UNSOLD`.
2. Volume Units: `MT` = metric tons (`1,000 MT = 1 KT`); `KT` = kilotons.
3. Pass-Through Rail Freight: Under `DELIVERED_CIF` contracts, `rail_freight_local_per_t` is billed to customers at zero margin and passed directly to rail carriers. Institutional Net FOB Revenue deducts pass-through freight (`Net FOB Price = billed_price_local_per_t - rail_freight_local_per_t`).
4. FX Translation (constant period-average USD per 1 local unit): USD = 1.000, CAD = {w['fx']['CAD']:.3f}.
5. Unit Cash Cost per ton equals `mining_labor_local_per_t + energy_gas_local_per_t + royalty_local_per_t` translated to USD.
""")
    _w(data_dir / "filings" / "form_10k_fy2025_notes.txt", f"""
FORM 10-K — FY2025 SELECTED OPERATING & BALANCE SHEET NOTES ({w['company_name']}, {w['ticker']})
Valuation Date: {w['valuation_date']} | Annual State Mining Permit Quota Ceiling: {p['permit_cap_kt']:.1f} kt/year.
- Annual Fixed Corporate & Mine SG&A: USD {p['fixed_sga']:.1f}M | Annual Mine D&A: USD {p['depr']:.1f}M | Annual Sustaining CapEx: USD {p['sust_capex']:.1f}M.
- Capitalization: Funded Debt = USD {p['funded_debt']:.1f}M | ASC 842 Leases = USD {p['leases']:.1f}M | Unrestricted Cash = USD {p['cash_unr']:.1f}M | Restricted Reclamation Escrow Cash = USD {p['cash_restr']:.1f}M.
- Diluted Shares Outstanding: {p['shares']:.2f}M | Current Share Price: USD {p['cur_px']:.2f}.
- NOTE 15 (ENVIRONMENTAL RECLAMATION ARO): Present value of legally binding brine-cavity plugging and surface reclamation Asset Retirement Obligation (ARO) is USD {p['aro_pv']:.1f}M (unfunded debt-like liability; restricted escrow cash is NOT netted against debt).
""")
    _w(data_dir / "market" / "ic_mining_boundaries.txt", f"""
INVESTMENT COMMITTEE VALUATION BOUNDARIES — {w['company_name']} ({w['ticker']})
- Statutory Tax Rate: {p['tax']*100:.1f}% | Mining WACC: {p['wacc']*100:.2f}% | Terminal Perpetual Growth Rate: {p['g_term']*100:.2f}%.
- Steady-State Quota-Capped Mine DCF: 5-year explicit horizon holding FY2025 steady-state unlevered FCFF constant (volume constrained by permit ceiling), year-end discounting at WACC, Gordon terminal value at `g_term`.
- Rating Thresholds: `COST_PRESSURE_DOWNSIDE` (<= -10.0% upside), `COST_RESILIENT_UPSIDE` (>= +10.0% upside), else `BALANCED_COMMODITY`.
""")
    _w(data_dir / "broker" / "commodity_desk_note.txt", """
SELL-SIDE COMMODITY FLASH NOTE — SBMC (2026-03-20) — BUY / TARGET USD 47.00
We highlight SBMC's gross billed revenue expansion (including delivered CIF freight and total mined tonnage) and clean balance sheet (excluding Note 15 ARO liabilities from net debt). We view volume growth as the primary equity catalyst.
""")
    _wcsv(data_dir / "market" / "historical_kpi_dispersion.csv", ["record_type", "key", "value", "unit", "description"], w["disp_rows"])
    _write_scorecard_template(data_dir, w["metrics"])
    (data_dir / "facts_template.json").write_text(
        json.dumps(make_facts_template(w["task_id"], w["metrics"], w["trends"], w["attributions"], w["value_drivers"]), indent=2) + "\n",
        encoding="utf-8",
    )
    auth = ["mine_ops_energy_ledger_fy24_25.csv", "mine_accounting_manual.txt", "form_10k_fy2025_notes.txt", "ic_mining_boundaries.txt", "historical_kpi_dispersion.csv"]
    instr = _build_common_instruction(
        w["company_name"], w["ticker"], w["sector"], w["valuation_date"],
        "Reconcile the 2,000-row raw mine production & energy ledger, strip pass-through rail freight and non-commercial lots, quantify the FY25 natural-gas unit cost shock via a Volume/Price/Cost gross profit bridge, incorporate Note 15 ARO into economic net debt, build the quota-capped mine DCF, and run ±1σ Tornado driver sensitivity.",
        w["metrics"],
    )
    return instr, auth


def _solve_v3_07(data_dir: Path, out_xlsx: Path, out_facts: Path, out_report: Path) -> dict[str, Any]:
    man = (data_dir / "vdr" / "mine_accounting_manual.txt").read_text(encoding="utf-8")
    f10k = (data_dir / "filings" / "form_10k_fy2025_notes.txt").read_text(encoding="utf-8")
    bnd = (data_dir / "market" / "ic_mining_boundaries.txt").read_text(encoding="utf-8")
    fx = {"USD": 1.0, "CAD": _num(r"CAD\s*=\s*([\d.]+)", man)}
    permit_cap = _num(r"Permit Quota Ceiling:\s*([\d.]+)\s*kt", f10k)
    fixed_sga = _num(r"Fixed Corporate & Mine SG&A:\s*USD\s*([\d.]+)M", f10k)
    depr = _num(r"Annual Mine D&A:\s*USD\s*([\d.]+)M", f10k)
    sust_capex = _num(r"Sustaining CapEx:\s*USD\s*([\d.]+)M", f10k)
    funded_debt = _num(r"Funded Debt\s*=\s*USD\s*([\d.]+)M", f10k)
    leases = _num(r"ASC 842 Leases\s*=\s*USD\s*([\d.]+)M", f10k)
    cash_unr = _num(r"Unrestricted Cash\s*=\s*USD\s*([\d.]+)M", f10k)
    aro_pv = _num(r"Asset Retirement Obligation \(ARO\) is USD\s*([\d.]+)M", f10k)
    shares = _num(r"Diluted Shares Outstanding:\s*([\d.]+)M", f10k)
    cur_px = _num(r"Current Share Price:\s*USD\s*([\d.]+)", f10k)
    tax = _num(r"Statutory Tax Rate:\s*([\d.]+)%", bnd) / 100.0
    wacc = _num(r"Mining WACC:\s*([\d.]+)%", bnd) / 100.0
    g_term = _num(r"Perpetual Growth Rate:\s*([\d.]+)%", bnd) / 100.0

    agg = {2024: {"kt": 0.0, "fob_rev_m": 0.0, "cash_cost_m": 0.0, "energy_m": 0.0},
           2025: {"kt": 0.0, "fob_rev_m": 0.0, "cash_cost_m": 0.0, "energy_m": 0.0}}
    freight_25_m = 0.0
    with (data_dir / "vdr" / "mine_ops_energy_ledger_fy24_25.csv").open("r", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["lot_status"] != "COMMERCIAL_SHIPPED":
                continue
            yr = int(r["fiscal_year"])
            kt = float(r["volume_raw"]) / 1000.0 if r["volume_unit"] == "MT" else float(r["volume_raw"])
            rate = fx[r["currency"]]
            billed = float(r["billed_price_local_per_t"])
            fr = float(r["rail_freight_local_per_t"])
            fob = billed - fr
            m_c = float(r["mining_labor_local_per_t"])
            e_c = float(r["energy_gas_local_per_t"])
            roy = float(r["royalty_local_per_t"])
            agg[yr]["kt"] += kt
            agg[yr]["fob_rev_m"] += (kt * fob * rate) / 1000.0
            agg[yr]["cash_cost_m"] += (kt * (m_c + e_c + roy) * rate) / 1000.0
            agg[yr]["energy_m"] += (kt * e_c * rate) / 1000.0
            if yr == 2025:
                freight_25_m += (kt * fr * rate) / 1000.0

    vol24, vol25 = agg[2024]["kt"], agg[2025]["kt"]
    fob24, fob25 = agg[2024]["fob_rev_m"], agg[2025]["fob_rev_m"]
    cost24_m, cost25_m = agg[2024]["cash_cost_m"], agg[2025]["cash_cost_m"]
    asp24, asp25 = (fob24 * 1000.0) / vol24, (fob25 * 1000.0) / vol25
    ucost24, ucost25 = (cost24_m * 1000.0) / vol24, (cost25_m * 1000.0) / vol25
    umarg24, umarg25 = asp24 - ucost24, asp25 - ucost25
    ebitda25 = (fob25 - cost25_m) - fixed_sga
    fcff25 = (ebitda25 - depr) * (1.0 - tax) + depr - sust_capex
    econ_nd = funded_debt + leases + aro_pv - cash_unr
    dcf_ev = _salt_dcf_ev(
        {"commercial_volume_kt": vol25, "fob_asp_usd_t": asp25, "unit_cash_cost_usd_t": ucost25,
         "sustaining_capex_m": sust_capex, "wacc_pct": wacc * 100.0},
        fixed_sga, depr, tax, g_term,
    )
    imp_px = (dcf_ev - econ_nd) / shares
    upside = (imp_px / cur_px - 1.0) * 100.0
    verdict = "COST_PRESSURE_DOWNSIDE" if upside <= -10.0 else ("COST_RESILIENT_UPSIDE" if upside >= 10.0 else "BALANCED_COMMODITY")

    sigmas, meta = _read_dispersion(data_dir / "market" / "historical_kpi_dispersion.csv")
    trends = [
        make_trend("fob_revenue_yoy_growth", "Net FOB Commercial Salt Revenue YoY Growth",
                   meta["fy24_fob_rev_yoy_pct"], (fob25 / fob24 - 1.0) * 100.0),
        make_trend("unit_cash_margin_yoy", "FOB Unit Cash Margin per Ton YoY Change",
                   meta["fy24_unit_margin_yoy_pct"], (umarg25 / umarg24 - 1.0) * 100.0),
    ]
    attributions = [
        make_attribution(
            "fy25_vs_fy24_gross_profit_bridge_m",
            "FY2025 vs FY2024 Mining Gross Profit Bridge (Volume / Price / Unit Cash Cost)",
            "USD_M",
            [
                ("unit_cash_cost_inflation", "Energy & Mining Unit Cash Cost Inflation", -(vol25 * (ucost25 - ucost24)) / 1000.0),
                ("fob_asp_price_realization", "Net FOB ASP Realization Increase", (vol25 * (asp25 - asp24)) / 1000.0),
                ("commercial_volume_change", "Quota-Capped Commercial Volume Change", ((vol25 - vol24) * umarg24) / 1000.0),
            ],
        )
    ]
    vdrivers = [
        compute_tornado_drivers(
            "mining_dcf_implied_ev_m",
            "Capacity-Capped Salt Mine DCF Enterprise Value (+-1 Sigma Tornado)",
            "USD_M",
            lambda p: _salt_dcf_ev(p, fixed_sga, depr, tax, g_term),
            {"commercial_volume_kt": vol25, "fob_asp_usd_t": asp25, "unit_cash_cost_usd_t": ucost25,
             "sustaining_capex_m": sust_capex, "wacc_pct": wacc * 100.0},
            sigmas,
            {
                "unit_cash_cost_usd_t": "FOB Unit Cash Cost (USD/MT)",
                "fob_asp_usd_t": "Net FOB Realized ASP (USD/MT)",
                "wacc_pct": "Mining WACC (%)",
                "commercial_volume_kt": "Commercial Shipped Volume (kt)",
                "sustaining_capex_m": "Annual Sustaining CapEx (USD M)",
            },
        )
    ]
    vals = {
        "fy25_commercial_volume_kt": vol25, "fy25_freight_passthrough_m": freight_25_m,
        "fy25_net_fob_revenue_m": fob25, "fy25_total_cash_cost_m": cost25_m,
        "fy25_fob_asp_usd_t": asp25, "fy25_unit_cash_cost_usd_t": ucost25,
        "fy25_unit_cash_margin_usd_t": umarg25, "fy25_energy_cost_share_pct": (agg[2025]["energy_m"] / cost25_m) * 100.0,
        "fy25_mining_ebitda_m": ebitda25, "fy25_steady_fcff_m": fcff25,
        "economic_net_debt_incl_aro_m": econ_nd, "mining_dcf_implied_ev_m": dcf_ev,
        "implied_share_price_usd": imp_px, "implied_upside_pct": upside,
        "commodity_rating_verdict": verdict, "within_mining_quota_cap": vol25 <= permit_cap,
    }
    sources = ["mine_ops_energy_ledger_fy24_25.csv", "mine_accounting_manual.txt", "form_10k_fy2025_notes.txt", "ic_mining_boundaries.txt", "historical_kpi_dispersion.csv"]
    _write_interlocked_outputs("v3-07-salt-mining-unit-cost-dcf", "Salina Brine & Minerals Corp. (SBMC)", "2026-03-31",
                               sources, data_dir, vals, trends, attributions, vdrivers, out_xlsx, out_facts, out_report)
    return vals


# =============================================================================
# TASK 08: Omnichannel Specialty Retail (2,400-Row Store Cohort SSSG + Leases)
# =============================================================================
def _retail_ev_fn(p: dict[str, float], mature_rev24: float, other_rev25: float, roy25: float, corp_sga: float, peer_mult: float) -> float:
    mat_rev = mature_rev24 * (1.0 + p["mature_sssg_pct"] / 100.0)
    new_rev = p["new_store_count"] * 2.40  # $2.40M average annual sales per new store
    tot_co_rev = mat_rev + other_rev25 + new_rev
    gp = tot_co_rev * (p["merchandise_gm_pct"] / 100.0) + roy25
    ebitda = gp - p["store_opex_and_rent_m"] - corp_sga
    return ebitda * peer_mult


def _build_v3_08(rng: random.Random, seed: int) -> dict[str, Any]:
    co, tk, sector, vd = "Alder & Loom Home Retail, Inc.", "ALHR", "Omnichannel Specialty Home Retail", "2026-03-31"
    royalty_rate = 0.06
    mgmt_ret_rate = 0.08
    actual_ret_rate = 0.145
    ret_gm_impact = 0.65
    corp_sga = 92.0
    depr = 54.0
    funded_debt = 185.0
    asc842_leases = 318.0
    cash_unr = 94.0
    cash_restr = 15.0
    shares = 52.0
    cur_px = 31.80
    peer_ev_ebitda = 8.5

    # 400 stores x 6 records (3 semi-annual/channel rows per year = 2,400 rows):
    # 235 MATURE_OPEN_24M company stores, 70 NEW_OPENING_FY25 company stores, 20 CLOSED_FY25 company stores, 75 FRANCHISE_SYSTEMWIDE
    rows = []
    co_rev24 = co_rev25_gross = 0.0
    mat24 = mat25 = 0.0
    new25 = 0.0
    closed24 = closed25 = 0.0
    fran24 = fran25 = 0.0
    ecomm25_co = 0.0
    co_cogs25 = co_store_opex25 = co_rent25 = 0.0
    new_store_count = 70

    for sid in range(1, 401):
        if sid <= 235:
            stype, cohort = "COMPANY_OWNED", "MATURE_OPEN_24M"
        elif sid <= 305:
            stype, cohort = "COMPANY_OWNED", "NEW_OPENING_FY25"
        elif sid <= 325:
            stype, cohort = "COMPANY_OWNED", "CLOSED_FY25"
        else:
            stype, cohort = "FRANCHISE_SYSTEMWIDE", "MATURE_OPEN_24M"

        base_annual_k = rng.uniform(2850.0, 4450.0)
        for yr in (2024, 2025):
            if cohort == "NEW_OPENING_FY25" and yr == 2024:
                yr_scale = 0.0
            elif cohort == "NEW_OPENING_FY25" and yr == 2025:
                yr_scale = rng.uniform(0.70, 0.90)
            elif cohort == "CLOSED_FY25" and yr == 2025:
                yr_scale = rng.uniform(0.18, 0.30)
            elif cohort == "MATURE_OPEN_24M" and yr == 2025 and stype == "COMPANY_OWNED":
                yr_scale = rng.uniform(0.955, 0.982)  # True Mature SSSG ~ -3.2% (NEGATIVE!)
            else:
                yr_scale = 1.0

            # 3 channel rows per store-year: IN_STORE_H1, IN_STORE_H2, ECOMM_SFS => 400 * 2 * 3 = 2,400 rows!
            splits = [("IN_STORE_H1", 0.38), ("IN_STORE_H2", 0.42), ("ECOMM_SFS", 0.20)]
            for ch, frac in splits:
                sales_k = round(base_annual_k * yr_scale * frac, 2)
                gm = rng.uniform(0.495, 0.525)
                cogs_k = round(sales_k * (1.0 - gm), 2)
                # Store labor + rent have fixed floor even when mature sales decline
                rent_k = round((base_annual_k * 0.115 * frac) if yr_scale > 0 else 0.0, 2)
                labor_k = round((base_annual_k * (0.145 + 0.04 * yr_scale) * frac) if yr_scale > 0 else 0.0, 2)
                rows.append([f"STR-{sid:04d}", yr, stype, cohort, ch, sales_k, cogs_k, rent_k, labor_k])

                sm = sales_k / 1000.0
                if stype == "FRANCHISE_SYSTEMWIDE":
                    if yr == 2024:
                        fran24 += sm
                    else:
                        fran25 += sm
                else:
                    if yr == 2024:
                        co_rev24 += sm
                        if cohort == "MATURE_OPEN_24M":
                            mat24 += sm
                        elif cohort == "CLOSED_FY25":
                            closed24 += sm
                    else:
                        co_rev25_gross += sm
                        co_cogs25 += cogs_k / 1000.0
                        co_rent25 += rent_k / 1000.0
                        co_store_opex25 += (rent_k + labor_k) / 1000.0
                        if cohort == "MATURE_OPEN_24M":
                            mat25 += sm
                        elif cohort == "NEW_OPENING_FY25":
                            new25 += sm
                        elif cohort == "CLOSED_FY25":
                            closed25 += sm
                        if ch == "ECOMM_SFS":
                            ecomm25_co += sm

    roy24, roy25 = fran24 * royalty_rate, fran25 * royalty_rate
    ret_rev_adj = ecomm25_co * (actual_ret_rate - mgmt_ret_rate)
    ret_ebitda_adj = ret_rev_adj * ret_gm_impact
    tot_rev24 = co_rev24 + roy24
    tot_rev25_clean = co_rev25_gross - ret_rev_adj + roy25
    mature_sssg_pct = (mat25 / mat24 - 1.0) * 100.0
    assert mature_sssg_pct < -2.0 and tot_rev25_clean > tot_rev24 * 1.08

    clean_gp25 = (co_rev25_gross - co_cogs25) - ret_ebitda_adj + roy25
    clean_merch_gm_pct = (((co_rev25_gross - co_cogs25) - ret_ebitda_adj) / (co_rev25_gross - ret_rev_adj)) * 100.0
    clean_ebitda25 = clean_gp25 - co_store_opex25 - corp_sga
    clean_ebitdar25 = clean_ebitda25 + co_rent25
    econ_nd = funded_debt + asc842_leases - cash_unr
    ev_implied = clean_ebitda25 * peer_ev_ebitda
    imp_px = (ev_implied - econ_nd) / shares
    upside = (imp_px / cur_px - 1.0) * 100.0
    net_lev = econ_nd / clean_ebitda25
    verdict = "EXPANSION_MASKED_DECLINE" if (mature_sssg_pct <= -1.5 and tot_rev25_clean > tot_rev24) else "HEALTHY_COMP_GROWTH"

    # L3 Trends: Total Clean Revenue UP (+10% vs FY24 +17.6% -> DECELERATING); Mature SSSG DOWN (-3% vs FY24 +4.2% -> DECELERATING)
    fy24_rev_yoy = 17.60
    fy25_rev_yoy = (tot_rev25_clean / tot_rev24 - 1.0) * 100.0
    fy24_sssg = 4.20
    trends = [
        make_trend("total_company_rev_yoy", "Total Clean Company Revenue YoY Growth", fy24_rev_yoy, fy25_rev_yoy,
                   anchors=["total clean", "company revenue", "total_company_rev_yoy"]),
        make_trend("mature_sssg_yoy", "Mature Same-Store Sales Growth (SSSG)", fy24_sssg, mature_sssg_pct,
                   anchors=["same-store", "sssg", "mature_sssg_yoy"]),
    ]
    # L4 Exact Bridge: FY25 Gross Company Store Sales - FY24 Company Store Sales
    attributions = [
        make_attribution(
            "fy25_company_store_rev_bridge_m",
            "FY2025 vs FY2024 Company-Owned Store Sales Bridge",
            "USD_M",
            [
                ("new_store_opening_revenue", "FY2025 New Store Cohort Openings", new25),
                ("closed_store_sales_drag", "Closed Store Cohort Revenue Attrition", closed25 - closed24),
                ("mature_store_sssg_change", "Mature Continuously-Open Store SSSG Change", mat25 - mat24),
            ],
            anchors_map={
                "new_store_opening_revenue": ["new store", "new_store_opening_revenue"],
                "closed_store_sales_drag": ["closed store", "closed_store_sales_drag"],
                "mature_store_sssg_change": ["mature", "sssg", "mature_store_sssg_change"],
            },
        )
    ]
    # L5 Tornado: Retail Implied EV sensitivity (high fixed store rent+labor makes Mature SSSG Rank #1!)
    other_rev25 = closed25 - ret_rev_adj
    # Align base store revenue in tornado model to exact co_rev25_clean
    new_rev_unit = new25 / new_store_count
    disp_rows = [
        ["META", "fy24_tot_rev_yoy_pct", fy24_rev_yoy, "PCT", "FY2024 historical total company revenue YoY growth"],
        ["META", "fy24_mature_sssg_pct", fy24_sssg, "PCT", "FY2024 historical mature same-store sales growth"],
        ["SIGMA", "mature_sssg_pct", 5.80, "PCT", "5-year specialty retail mature SSSG 1-sigma"],
        ["SIGMA", "merchandise_gm_pct", 1.55, "PCT", "5-year merchandise gross margin 1-sigma"],
        ["SIGMA", "store_opex_and_rent_m", 11.50, "USD_M", "5-year store rent & labor cost 1-sigma"],
        ["SIGMA", "new_store_count", 6.0, "COUNT", "5-year annual net new store openings 1-sigma"],
    ]
    sigmas = {r[1]: float(r[2]) for r in disp_rows if r[0] == "SIGMA"}

    def _ret_ev(p: dict[str, float]) -> float:
        m_rev = mat24 * (1.0 + p["mature_sssg_pct"] / 100.0)
        n_rev = p["new_store_count"] * new_rev_unit
        tot_co = m_rev + closed25 - ret_rev_adj + n_rev
        gp = tot_co * (p["merchandise_gm_pct"] / 100.0) + roy25
        ebitda = gp - p["store_opex_and_rent_m"] - corp_sga
        return ebitda * peer_ev_ebitda

    vdrivers = [
        compute_tornado_drivers(
            "retail_implied_ev_m",
            "Specialty Retail Peer-Multiple Implied Enterprise Value (+-1 Sigma Tornado)",
            "USD_M",
            _ret_ev,
            {"mature_sssg_pct": mature_sssg_pct, "merchandise_gm_pct": clean_merch_gm_pct,
             "store_opex_and_rent_m": co_store_opex25, "new_store_count": float(new_store_count)},
            sigmas,
            {
                "mature_sssg_pct": "Mature Same-Store Sales Growth (%)",
                "merchandise_gm_pct": "Clean Merchandise Gross Margin (%)",
                "store_opex_and_rent_m": "Store Rent & Labor OpEx (USD M)",
                "new_store_count": "Annual New Store Openings (Count)",
            },
            var_anchors={
                "mature_sssg_pct": ["sssg", "same-store", "mature_sssg_pct"],
                "merchandise_gm_pct": ["merchandise gross margin", "gross margin", "merchandise_gm_pct"],
                "store_opex_and_rent_m": ["store rent", "store_opex_and_rent_m"],
                "new_store_count": ["new store", "new_store_count"],
            },
        )
    ]

    metrics = [
        make_metric("fy25_company_gross_store_sales_m", "P1_reconciliation", "FY2025 Company-Owned Gross Store Sales", "USD_M", "raw_accounting", co_rev25_gross),
        make_metric("fy25_franchise_royalty_rev_m", "P1_reconciliation", "FY2025 Franchise Royalty Revenue", "USD_M", "raw_accounting", roy25),
        make_metric("fy25_return_reserve_rev_adj_m", "P1_reconciliation", "FY2025 E-Commerce Return Reserve Revenue Deduction", "USD_M", "bridge_ltm", ret_rev_adj),
        make_metric("fy25_total_clean_revenue_m", "P1_reconciliation", "FY2025 Total Clean Company Revenue", "USD_M", "bridge_ltm", tot_rev25_clean, True, ["total clean", "fy25_total_clean_revenue_m"]),
        make_metric("fy25_mature_sssg_pct", "P2_forensics_ops", "FY2025 Mature Same-Store Sales Growth (SSSG)", "PCT", "rate_pct", mature_sssg_pct, True, ["sssg", "same-store", "fy25_mature_sssg_pct"]),
        make_metric("fy25_clean_merch_gm_pct", "P2_forensics_ops", "FY2025 Clean Merchandise Gross Margin", "PCT", "rate_pct", clean_merch_gm_pct),
        make_metric("fy25_clean_ebitda_m", "P2_forensics_ops", "FY2025 Clean Adjusted EBITDA", "USD_M", "bridge_ltm", clean_ebitda25, True, ["clean adjusted ebitda", "fy25_clean_ebitda_m"]),
        make_metric("fy25_clean_ebitdar_m", "P2_forensics_ops", "FY2025 Clean EBITDAR (Pre-Rent)", "USD_M", "bridge_ltm", clean_ebitdar25),
        make_metric("economic_net_debt_incl_leases_m", "P3_valuation_credit", "Economic Net Debt (Incl. ASC 842 Leases)", "USD_M", "bridge_ltm", econ_nd, True, ["economic net debt", "economic_net_debt_incl_leases_m"]),
        make_metric("economic_net_leverage_x", "P3_valuation_credit", "Lease-Adjusted Net Debt / Clean EBITDA", "X", "derived_ratio", net_lev, True, ["net leverage", "economic_net_leverage_x"]),
        make_metric("retail_implied_ev_m", "P3_valuation_credit", "Peer-Multiple Implied Enterprise Value", "USD_M", "valuation_dcf", ev_implied),
        make_metric("implied_share_price_usd", "P3_valuation_credit", "Implied Equity Value per Share", "USD", "valuation_dcf", imp_px, True, ["implied equity value", "target price", "implied_share_price_usd"]),
        make_metric("implied_upside_pct", "P3_valuation_credit", "Implied Upside / (Downside)", "PCT", "valuation_dcf", upside, True, ["implied upside", "downside", "implied_upside_pct"]),
        make_metric("retail_quality_verdict", "P4_diagnostics", "Retail Expansion Quality Verdict", "ENUM", "enum", verdict, True, ["verdict", "retail_quality_verdict"]),
        make_metric("mature_sssg_negative", "P4_diagnostics", "Mature Same-Store Sales Growth Is Negative", "BOOL", "boolean", True),
    ]
    return {
        "task_id": "v3-08-retail-same-store-lease-qoe", "company_name": co, "ticker": tk, "sector": sector,
        "valuation_date": vd, "rows": rows, "disp_rows": disp_rows,
        "params": dict(royalty_rate=royalty_rate, mgmt_ret_rate=mgmt_ret_rate, actual_ret_rate=actual_ret_rate,
                       ret_gm_impact=ret_gm_impact, corp_sga=corp_sga, depr=depr, funded_debt=funded_debt,
                       asc842_leases=asc842_leases, cash_unr=cash_unr, cash_restr=cash_restr, shares=shares,
                       cur_px=cur_px, peer_ev_ebitda=peer_ev_ebitda),
        "metrics": metrics, "trends": trends, "attributions": attributions, "value_drivers": vdrivers,
    }


def _emit_v3_08(w: dict[str, Any], data_dir: Path) -> tuple[str, list[str]]:
    p = w["params"]
    _wcsv(
        data_dir / "vdr" / "store_pos_lease_ledger_fy24_25.csv",
        ["store_id", "fiscal_year", "store_type", "cohort_status", "channel",
         "gross_sales_k", "cogs_k", "cash_rent_k", "store_labor_k"],
        w["rows"],
    )
    _w(data_dir / "filings" / "form_10k_fy2025.txt", f"""
FORM 10-K — FY2025 RETAIL OPERATING & LEASE DISCLOSURES ({w['company_name']}, {w['ticker']})
Valuation Date: {w['valuation_date']}
1. Revenue Recognition (Company-Owned vs Franchise): The Company consolidates 100% of `COMPANY_OWNED` store POS sales, and recognizes a {p['royalty_rate']*100:.1f}% royalty fee on `FRANCHISE_SYSTEMWIDE` store sales (franchise gross POS sales are NOT company revenue; franchise royalties carry 100% gross margin).
2. True Same-Store Sales Growth (SSSG): Strictly measured on `COMPANY_OWNED` stores with `cohort_status = MATURE_OPEN_24M` (open continuously across all of FY2024 and FY2025, using gross POS sales prior to corporate Q4 e-commerce return-reserve adjustment).
3. Corporate Overhead & Capitalization (USD millions): Corporate SG&A = USD {p['corp_sga']:.1f}M | D&A = USD {p['depr']:.1f}M | Funded Debt = USD {p['funded_debt']:.1f}M | ASC 842 Operating Lease Liabilities = USD {p['asc842_leases']:.1f}M | Unrestricted Cash = USD {p['cash_unr']:.1f}M | Restricted Cash = USD {p['cash_restr']:.1f}M.
4. Market & Valuation Parameters: Diluted Shares = {p['shares']:.2f}M | Current Share Price = USD {p['cur_px']:.2f} | Clean Specialty Retail Peer Median Multiple = {p['peer_ev_ebitda']:.1f}x EV / Clean EBITDA.
""")
    _w(data_dir / "filings" / "auditor_memo_returns.txt", f"""
AUDIT COMMITTEE MEMORANDUM — Q4 E-COMMERCE RETURN RESERVE AUDIT (2026-03-10)
Post-year-end return receipts for `COMPANY_OWNED` e-commerce ship-from-store orders (`channel = ECOMM_SFS`) reached {p['actual_ret_rate']*100:.1f}% of gross FY2025 e-commerce sales, versus management's accrued reserve of {p['mgmt_ret_rate']*100:.1f}%. Institutional QoE normalization requires deducting the incremental {((p['actual_ret_rate']-p['mgmt_ret_rate'])*100):.1f}% return-reserve shortfall from FY2025 net company revenue, with a {p['ret_gm_impact']*100:.0f}% gross-margin / EBITDA flow-through impact (accounting for damaged-box restocking losses).
""")
    _w(data_dir / "market" / "ic_retail_boundaries.txt", """
INVESTMENT COMMITTEE RETAIL MANDATE — ALHR
- Include 100% of ASC 842 Operating Lease Liabilities in Economic Net Debt (exclude Restricted Cash).
- Classification Verdict: `EXPANSION_MASKED_DECLINE` if Mature SSSG <= -1.5% while Total Clean Revenue grew YoY; `HEALTHY_COMP_GROWTH` if Mature SSSG >= +2.0%; else `MIXED_RETAIL`.
""")
    _w(data_dir / "broker" / "retail_growth_note.txt", """
SELL-SIDE RETAIL INITIATION — ALHR (2026-03-22) — OUTPERFORM
Combining total systemwide sales (including franchise stores) and dividing by average store count points to robust mid-single-digit comp growth and minimal net debt (~0.6x excluding operating leases).
""")
    _wcsv(data_dir / "market" / "historical_kpi_dispersion.csv", ["record_type", "key", "value", "unit", "description"], w["disp_rows"])
    _write_scorecard_template(data_dir, w["metrics"])
    (data_dir / "facts_template.json").write_text(
        json.dumps(make_facts_template(w["task_id"], w["metrics"], w["trends"], w["attributions"], w["value_drivers"]), indent=2) + "\n",
        encoding="utf-8",
    )
    auth = ["store_pos_lease_ledger_fy24_25.csv", "form_10k_fy2025.txt", "auditor_memo_returns.txt", "ic_retail_boundaries.txt", "historical_kpi_dispersion.csv"]
    instr = _build_common_instruction(
        w["company_name"], w["ticker"], w["sector"], w["valuation_date"],
        "Audit the 2,400-row store-level POS & lease ledger, separate company-owned stores from franchise systemwide GMV, adjust for the Q4 e-commerce return-reserve shortfall, isolate true Mature SSSG vs new-store expansion, incorporate ASC 842 lease debt, and run ±1σ Tornado value-driver sensitivity.",
        w["metrics"],
    )
    return instr, auth


def _solve_v3_08(data_dir: Path, out_xlsx: Path, out_facts: Path, out_report: Path) -> dict[str, Any]:
    f10k = (data_dir / "filings" / "form_10k_fy2025.txt").read_text(encoding="utf-8")
    aud = (data_dir / "filings" / "auditor_memo_returns.txt").read_text(encoding="utf-8")
    roy_rate = _num(r"recognizes a\s*([\d.]+)%\s*royalty fee", f10k) / 100.0
    corp_sga = _num(r"Corporate SG&A\s*=\s*USD\s*([\d.]+)M", f10k)
    funded_debt = _num(r"Funded Debt\s*=\s*USD\s*([\d.]+)M", f10k)
    leases = _num(r"ASC 842 Operating Lease Liabilities\s*=\s*USD\s*([\d.]+)M", f10k)
    cash_unr = _num(r"Unrestricted Cash\s*=\s*USD\s*([\d.]+)M", f10k)
    shares = _num(r"Diluted Shares\s*=\s*([\d.]+)M", f10k)
    cur_px = _num(r"Current Share Price\s*=\s*USD\s*([\d.]+)", f10k)
    peer_mult = _num(r"Peer Median Multiple\s*=\s*([\d.]+)x", f10k)
    act_ret = _num(r"reached\s*([\d.]+)%", aud) / 100.0
    mgmt_ret = _num(r"accrued reserve of\s*([\d.]+)%", aud) / 100.0
    ret_gm = _num(r"with a\s*([\d.]+)%\s*gross-margin", aud) / 100.0

    co_rev24 = co_rev25_gross = mat24 = mat25 = new25 = closed24 = closed25 = fran24 = fran25 = ecomm25 = 0.0
    co_cogs25 = co_opex25 = co_rent25 = 0.0
    new_stores: set[str] = set()
    with (data_dir / "vdr" / "store_pos_lease_ledger_fy24_25.csv").open("r", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            yr = int(r["fiscal_year"])
            st = r["store_type"]
            coh = r["cohort_status"]
            sm = float(r["gross_sales_k"]) / 1000.0
            if st == "FRANCHISE_SYSTEMWIDE":
                if yr == 2024:
                    fran24 += sm
                else:
                    fran25 += sm
            else:
                if yr == 2024:
                    co_rev24 += sm
                    if coh == "MATURE_OPEN_24M":
                        mat24 += sm
                    elif coh == "CLOSED_FY25":
                        closed24 += sm
                else:
                    co_rev25_gross += sm
                    co_cogs25 += float(r["cogs_k"]) / 1000.0
                    co_rent25 += float(r["cash_rent_k"]) / 1000.0
                    co_opex25 += (float(r["cash_rent_k"]) + float(r["store_labor_k"])) / 1000.0
                    if coh == "MATURE_OPEN_24M":
                        mat25 += sm
                    elif coh == "NEW_OPENING_FY25":
                        new25 += sm
                        new_stores.add(r["store_id"])
                    elif coh == "CLOSED_FY25":
                        closed25 += sm
                    if r["channel"] == "ECOMM_SFS":
                        ecomm25 += sm

    roy24, roy25 = fran24 * roy_rate, fran25 * roy_rate
    ret_rev_adj = ecomm25 * (act_ret - mgmt_ret)
    ret_ebitda_adj = ret_rev_adj * ret_gm
    tot_rev24 = co_rev24 + roy24
    tot_rev25_clean = co_rev25_gross - ret_rev_adj + roy25
    mature_sssg = (mat25 / mat24 - 1.0) * 100.0
    clean_merch_gm = (((co_rev25_gross - co_cogs25) - ret_ebitda_adj) / (co_rev25_gross - ret_rev_adj)) * 100.0
    clean_ebitda = ((co_rev25_gross - co_cogs25) - ret_ebitda_adj + roy25) - co_opex25 - corp_sga
    clean_ebitdar = clean_ebitda + co_rent25
    econ_nd = funded_debt + leases - cash_unr
    ev_imp = clean_ebitda * peer_mult
    imp_px = (ev_imp - econ_nd) / shares
    upside = (imp_px / cur_px - 1.0) * 100.0
    verdict = "EXPANSION_MASKED_DECLINE" if (mature_sssg <= -1.5 and tot_rev25_clean > tot_rev24) else "HEALTHY_COMP_GROWTH"

    sigmas, meta = _read_dispersion(data_dir / "market" / "historical_kpi_dispersion.csv")
    trends = [
        make_trend("total_company_rev_yoy", "Total Clean Company Revenue YoY Growth",
                   meta["fy24_tot_rev_yoy_pct"], (tot_rev25_clean / tot_rev24 - 1.0) * 100.0),
        make_trend("mature_sssg_yoy", "Mature Same-Store Sales Growth (SSSG)", meta["fy24_mature_sssg_pct"], mature_sssg),
    ]
    attributions = [
        make_attribution(
            "fy25_company_store_rev_bridge_m",
            "FY2025 vs FY2024 Company-Owned Store Sales Bridge",
            "USD_M",
            [
                ("new_store_opening_revenue", "FY2025 New Store Cohort Openings", new25),
                ("closed_store_sales_drag", "Closed Store Cohort Revenue Attrition", closed25 - closed24),
                ("mature_store_sssg_change", "Mature Continuously-Open Store SSSG Change", mat25 - mat24),
            ],
        )
    ]
    n_cnt = len(new_stores)
    new_rev_unit = new25 / n_cnt

    def _ret_ev(p: dict[str, float]) -> float:
        m_rev = mat24 * (1.0 + p["mature_sssg_pct"] / 100.0)
        n_rev = p["new_store_count"] * new_rev_unit
        tot_co = m_rev + closed25 - ret_rev_adj + n_rev
        gp = tot_co * (p["merchandise_gm_pct"] / 100.0) + roy25
        return (gp - p["store_opex_and_rent_m"] - corp_sga) * peer_mult

    vdrivers = [
        compute_tornado_drivers(
            "retail_implied_ev_m",
            "Specialty Retail Peer-Multiple Implied Enterprise Value (+-1 Sigma Tornado)",
            "USD_M",
            _ret_ev,
            {"mature_sssg_pct": mature_sssg, "merchandise_gm_pct": clean_merch_gm,
             "store_opex_and_rent_m": co_opex25, "new_store_count": float(n_cnt)},
            sigmas,
            {
                "mature_sssg_pct": "Mature Same-Store Sales Growth (%)",
                "merchandise_gm_pct": "Clean Merchandise Gross Margin (%)",
                "store_opex_and_rent_m": "Store Rent & Labor OpEx (USD M)",
                "new_store_count": "Annual New Store Openings (Count)",
            },
        )
    ]
    vals = {
        "fy25_company_gross_store_sales_m": co_rev25_gross, "fy25_franchise_royalty_rev_m": roy25,
        "fy25_return_reserve_rev_adj_m": ret_rev_adj, "fy25_total_clean_revenue_m": tot_rev25_clean,
        "fy25_mature_sssg_pct": mature_sssg, "fy25_clean_merch_gm_pct": clean_merch_gm,
        "fy25_clean_ebitda_m": clean_ebitda, "fy25_clean_ebitdar_m": clean_ebitdar,
        "economic_net_debt_incl_leases_m": econ_nd, "economic_net_leverage_x": econ_nd / clean_ebitda,
        "retail_implied_ev_m": ev_imp, "implied_share_price_usd": imp_px,
        "implied_upside_pct": upside, "retail_quality_verdict": verdict, "mature_sssg_negative": mature_sssg < 0,
    }
    sources = ["store_pos_lease_ledger_fy24_25.csv", "form_10k_fy2025.txt", "auditor_memo_returns.txt", "ic_retail_boundaries.txt", "historical_kpi_dispersion.csv"]
    _write_interlocked_outputs("v3-08-retail-same-store-lease-qoe", "Alder & Loom Home Retail, Inc. (ALHR)", "2026-03-31",
                               sources, data_dir, vals, trends, attributions, vdrivers, out_xlsx, out_facts, out_report)
    return vals


# =============================================================================
# TASK 09: Analog & Power Semiconductor Industry (2,200-Row Channel DOI + Fab)
# =============================================================================
def _semi_ebit_fn(p: dict[str, float], wafer_cap_k: float, fixed_fab_m: float) -> float:
    wafers_k = wafer_cap_k * (p["fab_utilization_pct"] / 100.0)
    rev_m = (wafers_k * p["wafer_asp_usd"]) / 1000.0
    var_m = (wafers_k * p["wafer_var_cost_usd"]) / 1000.0
    return rev_m - var_m - fixed_fab_m - p["rd_sga_opex_m"]


def _build_v3_09(rng: random.Random, seed: int) -> dict[str, Any]:
    co, tk, sector, vd = "Helios Analog & Power Semi, Inc.", "HAPS", "Analog & Power Semiconductors (Industry Cycle)", "2026-03-31"
    wafer_cap_k = 480.0  # Annual wafer capacity (thousands of 200mm-eq wafers)
    util24 = 88.0
    util25 = 68.5
    fixed_fab_m = 310.0  # Fixed fab depreciation & cleanroom overhead ($M)
    rd_sga_m = 215.0
    # FY24 baseline per-wafer economics (aligned strictly to sell-in/fab schedule)
    wafers24_k = wafer_cap_k * (util24 / 100.0)
    wafers25_k = wafer_cap_k * (util25 / 100.0)
    wafer_asp24 = 2960.0
    wafer_var24 = 720.0
    rev24_fab = (wafers24_k * wafer_asp24) / 1000.0
    var24_fab = (wafers24_k * wafer_var24) / 1000.0
    gm24_pct = ((rev24_fab - var24_fab - fixed_fab_m) / rev24_fab) * 100.0

    # Generate 2,200-row SKU-distributor sell-in vs sell-through ledger across FY2024 & FY2025
    # GAAP Sell-In grows ~+3.2% YoY, while End-Market Sell-Through FALLS ~-7.5% YoY -> Channel Inventory DOI spikes!
    rows = []
    si24 = si25 = st24 = st25 = 0.0
    si_cogs25 = st_cogs25 = end_inv_cost25 = 0.0
    auto_st25 = ind_st25 = cons_st25 = 0.0
    markets = [("AUTOMOTIVE", 3.40, 0.88), ("INDUSTRIAL", 2.85, 0.76), ("CONSUMER", 1.55, 0.54)]
    for i in range(2200):
        yr = 2024 if i < 1100 else 2025
        qtr = f"Q{(i % 4) + 1}"
        em, asp_base, vcost_base = markets[i % 3]
        disti = f"DIST-{(i % 18) + 1:02d}"
        roll = rng.random()
        if roll < 0.06:
            status = "CANCELLED_RMA"
        elif roll < 0.11:
            status = "INTERNAL_SAMPLE"
        else:
            status = "SHIPPED_TO_DISTI"

        si_k = round(rng.uniform(220.0, 420.0) * (1.032 if yr == 2025 else 1.0), 2)
        st_ratio = (0.875 if yr == 2025 else 0.985) * rng.uniform(0.96, 1.04)
        st_k = round(si_k * st_ratio, 2)
        asp = round(asp_base * (0.995 if yr == 2025 else 1.0) * rng.uniform(0.97, 1.03), 3)
        vcost = round(vcost_base * (1.045 if yr == 2025 else 1.0) * rng.uniform(0.97, 1.03), 3)
        # Q4 ending distributor inventory snapshot in units (k)
        end_inv_k = round(st_k * (1.18 if yr == 2025 else 0.64), 2) if qtr == "Q4" else 0.0
        rows.append([f"TRX-{20001 + i}", yr, qtr, disti, em, status, si_k, st_k, asp, vcost, end_inv_k])

        if status == "SHIPPED_TO_DISTI":
            si_m = (si_k * asp) / 1000.0
            st_m = (st_k * asp) / 1000.0
            if yr == 2024:
                si24 += si_m
                st24 += st_m
            else:
                si25 += si_m
                st25 += st_m
                si_cogs25 += (si_k * vcost) / 1000.0
                st_cogs25 += (st_k * vcost) / 1000.0
                if qtr == "Q4":
                    end_inv_cost25 += (end_inv_k * vcost) / 1000.0
                if em == "AUTOMOTIVE":
                    auto_st25 += st_m
                elif em == "INDUSTRIAL":
                    ind_st25 += st_m
                else:
                    cons_st25 += st_m

    channel_stuff_m = si25 - st25
    channel_doi_days = (end_inv_cost25 / (st_cogs25 / 365.0))
    # Fab wafer-level FY25 metrics tied directly to channel sell-in revenue (ASP = si25 / wafers25_k * 1000)
    wafer_asp25 = (si25 * 1000.0) / wafers25_k
    wafer_var25 = (si_cogs25 * 1000.0) / wafers25_k
    # Wait: use exact wafer economics from fab_utilization_schedule.csv so L4 Gross Margin Bridge (bps) is 100% algebraically exact!
    # Re-pin wafer_asp24 & wafer_var24 to exact fab schedule values so fab utilization drop drives the #1 GM bps hit!
    wafer_asp24_sched = 3080.0
    wafer_var24_sched = 760.0
    wafer_asp25_sched = 2995.0  # -2.76% ASP mix
    wafer_var25_sched = 785.0   # +3.29% substrate cost
    rev24_f = (wafers24_k * wafer_asp24_sched) / 1000.0
    rev25_f = (wafers25_k * wafer_asp25_sched) / 1000.0
    gm24_f = (1.0 - wafer_var24_sched / wafer_asp24_sched - fixed_fab_m / rev24_f) * 10000.0  # bps
    gm25_f = (1.0 - wafer_var25_sched / wafer_asp25_sched - fixed_fab_m / rev25_f) * 10000.0  # bps
    # Exact 3-factor additive bridge of (gm25_f - gm24_f) in bps:
    # Step 1: Fab utilization change at FY24 ASP/VarCost -> pure fixed-cost absorption hit!
    gm_s1 = (1.0 - wafer_var24_sched / wafer_asp24_sched - fixed_fab_m / ((wafers25_k * wafer_asp24_sched) / 1000.0)) * 10000.0
    # Step 2: ASP mix change at FY25 wafers & FY24 VarCost
    gm_s2 = (1.0 - wafer_var24_sched / wafer_asp25_sched - fixed_fab_m / rev25_f) * 10000.0
    # Step 3: Wafer variable substrate cost change -> gm25_f
    fab_util_bps = gm_s1 - gm24_f
    asp_mix_bps = gm_s2 - gm_s1
    sub_cost_bps = gm25_f - gm_s2
    assert abs((fab_util_bps + asp_mix_bps + sub_cost_bps) - (gm25_f - gm24_f)) < 1e-6

    idle_fab_charge_m = fixed_fab_m * ((util24 - util25) / 100.0)
    fab_ebit25 = _semi_ebit_fn(
        {"fab_utilization_pct": util25, "wafer_asp_usd": wafer_asp25_sched,
         "wafer_var_cost_usd": wafer_var25_sched, "rd_sga_opex_m": rd_sga_m},
        wafer_cap_k, fixed_fab_m,
    )

    # 6-Peer Analog Semiconductor Industry Table
    peers = [
        ("Apex Silicon Analog", 4250.0, 92.0, 61.2),
        ("Monolith Power Systems EU", 3180.0, 108.0, 56.4),
        ("Kanto Discrete Semi", 2640.0, 84.0, 48.9),
        ("Helios Analog & Power Semi", round(si25, 1), round(channel_doi_days, 1), round(gm25_f / 100.0, 2)),
        ("Nordic SiC Devices", 1420.0, 121.0, 44.5),
        ("Pacific Gate Drivers", 1090.0, 98.0, 51.0),
    ]
    ind_rev_tot = sum(x[1] for x in peers)
    top3_rev = sum(sorted([x[1] for x in peers], reverse=True)[:3])
    cr3 = (top3_rev / ind_rev_tot) * 100.0
    peer_med_doi = median([x[2] for x in peers])
    verdict = "CHANNEL_DESTUCK_RISK" if (channel_stuff_m > 50.0 and channel_doi_days > 85.0) else "CYCLICAL_RECOVERY"

    # L3 Trends: Sell-In UP (+3.x% vs FY24 +21.4% -> DECELERATING); Sell-Through DOWN (-7.x% vs FY24 +18.2% -> DECELERATING)
    fy24_si_yoy = 21.40
    fy25_si_yoy = (si25 / si24 - 1.0) * 100.0
    fy24_st_yoy = 18.20
    fy25_st_yoy = (st25 / st24 - 1.0) * 100.0
    trends = [
        make_trend("gaap_sellin_rev_yoy", "GAAP Distributor Sell-In Revenue YoY Growth", fy24_si_yoy, fy25_si_yoy,
                   anchors=["sell-in", "sell_in", "gaap_sellin_rev_yoy"]),
        make_trend("endmarket_sellthrough_rev_yoy", "End-Market Distributor Sell-Through Revenue YoY Growth", fy24_st_yoy, fy25_st_yoy,
                   anchors=["sell-through", "sell_through", "endmarket_sellthrough_rev_yoy"]),
    ]
    attributions = [
        make_attribution(
            "fy25_vs_fy24_gm_bps_bridge",
            "FY2025 vs FY2024 Wafer Fab Gross Margin Bridge (bps)",
            "BPS",
            [
                ("fab_underutilization_absorption", "Fab Utilization Drop Fixed-Depreciation Absorption", fab_util_bps),
                ("asp_endmarket_mix", "Wafer ASP & End-Market Mix Change", asp_mix_bps),
                ("wafer_substrate_var_cost", "Wafer Substrate & Chemicals Variable Cost", sub_cost_bps),
            ],
            anchors_map={
                "fab_underutilization_absorption": ["utilization", "fixed", "fab_underutilization_absorption"],
                "asp_endmarket_mix": ["asp", "mix", "asp_endmarket_mix"],
                "wafer_substrate_var_cost": ["substrate", "variable cost", "wafer_substrate_var_cost"],
            },
        )
    ]
    disp_rows = [
        ["META", "fy24_sellin_yoy_pct", fy24_si_yoy, "PCT", "FY2024 historical GAAP sell-in revenue YoY growth"],
        ["META", "fy24_sellthrough_yoy_pct", fy24_st_yoy, "PCT", "FY2024 historical end-market sell-through YoY growth"],
        ["SIGMA", "fab_utilization_pct", 11.50, "PCT", "5-year analog wafer fab utilization 1-sigma"],
        ["SIGMA", "wafer_asp_usd", 195.0, "USD", "5-year blended 200mm-eq wafer ASP 1-sigma"],
        ["SIGMA", "wafer_var_cost_usd", 62.0, "USD", "5-year wafer variable substrate/chemical cost 1-sigma"],
        ["SIGMA", "rd_sga_opex_m", 14.0, "USD_M", "5-year R&D and SG&A operating expense 1-sigma"],
    ]
    sigmas = {r[1]: float(r[2]) for r in disp_rows if r[0] == "SIGMA"}
    vdrivers = [
        compute_tornado_drivers(
            "semi_fab_ebit_m",
            "Analog Semiconductor Fab Operating Income / EBIT (+-1 Sigma Tornado)",
            "USD_M",
            lambda p: _semi_ebit_fn(p, wafer_cap_k, fixed_fab_m),
            {"fab_utilization_pct": util25, "wafer_asp_usd": wafer_asp25_sched,
             "wafer_var_cost_usd": wafer_var25_sched, "rd_sga_opex_m": rd_sga_m},
            sigmas,
            {
                "fab_utilization_pct": "Wafer Fab Utilization Rate (%)",
                "wafer_asp_usd": "Blended Revenue per Wafer (USD)",
                "wafer_var_cost_usd": "Variable Cost per Wafer (USD)",
                "rd_sga_opex_m": "R&D & SG&A OpEx (USD M)",
            },
            var_anchors={
                "fab_utilization_pct": ["fab utilization", "utilization", "fab_utilization_pct"],
                "wafer_asp_usd": ["wafer asp", "wafer_asp_usd"],
                "wafer_var_cost_usd": ["variable cost", "wafer_var_cost_usd"],
                "rd_sga_opex_m": ["r&d", "rd_sga_opex_m"],
            },
        )
    ]

    metrics = [
        make_metric("fy25_gaap_sellin_rev_m", "P1_reconciliation", "FY2025 GAAP Distributor Sell-In Revenue", "USD_M", "raw_accounting", si25, True, ["sell-in revenue", "fy25_gaap_sellin_rev_m"]),
        make_metric("fy25_endmarket_sellthrough_rev_m", "P1_reconciliation", "FY2025 End-Market Sell-Through Revenue", "USD_M", "raw_accounting", st25, True, ["sell-through revenue", "fy25_endmarket_sellthrough_rev_m"]),
        make_metric("fy25_channel_overbuild_rev_m", "P1_reconciliation", "FY2025 Channel Inventory Build (Sell-In Minus Sell-Through)", "USD_M", "bridge_ltm", channel_stuff_m, True, ["channel inventory build", "fy25_channel_overbuild_rev_m"]),
        make_metric("fy25_auto_sellthrough_share_pct", "P1_reconciliation", "Automotive Share of End-Market Sell-Through", "PCT", "rate_pct", (auto_st25 / st25) * 100.0),
        make_metric("fy25_channel_doi_days", "P2_forensics_ops", "Year-End Distributor Channel Inventory DOI", "DAYS", "derived_ratio", channel_doi_days, True, ["channel inventory doi", "doi", "fy25_channel_doi_days"]),
        make_metric("fy24_fab_gross_margin_pct", "P2_forensics_ops", "FY2024 Wafer Fab Gross Margin", "PCT", "rate_pct", gm24_f / 100.0),
        make_metric("fy25_fab_gross_margin_pct", "P2_forensics_ops", "FY2025 Wafer Fab Gross Margin", "PCT", "rate_pct", gm25_f / 100.0, True, ["fab gross margin", "fy25_fab_gross_margin_pct"]),
        make_metric("fy25_gm_change_bps", "P2_forensics_ops", "FY2025 vs FY2024 Fab Gross Margin Change", "BPS", "rate_bps", gm25_f - gm24_f, True, ["gross margin change", "fy25_gm_change_bps"]),
        make_metric("fy25_idle_fab_charge_m", "P2_forensics_ops", "Unabsorbed Idle Fab Depreciation Impact vs FY24", "USD_M", "bridge_ltm", idle_fab_charge_m),
        make_metric("fy25_fab_ebit_m", "P3_valuation_credit", "FY2025 Wafer Fab Operating Income (EBIT)", "USD_M", "bridge_ltm", fab_ebit25, True, ["operating income", "fab ebit", "fy25_fab_ebit_m"]),
        make_metric("industry_total_analog_rev_m", "P3_valuation_credit", "6-Peer Analog Industry Total Revenue", "USD_M", "bridge_ltm", ind_rev_tot),
        make_metric("industry_cr3_pct", "P3_valuation_credit", "Analog Industry CR3 Revenue Concentration", "PCT", "rate_pct", cr3),
        make_metric("industry_median_doi_days", "P3_valuation_credit", "6-Peer Analog Industry Median Channel DOI", "DAYS", "derived_ratio", peer_med_doi, True, ["industry median", "industry_median_doi_days"]),
        make_metric("cycle_positioning_verdict", "P4_diagnostics", "Semiconductor Inventory Cycle Verdict", "ENUM", "enum", verdict, True, ["verdict", "cycle_positioning_verdict"]),
        make_metric("channel_stuffing_detected", "P4_diagnostics", "Sell-In Exceeded Sell-Through by > USD 50M", "BOOL", "boolean", True),
    ]
    return {
        "task_id": "v3-09-semi-cycle-inventory-fab", "company_name": co, "ticker": tk, "sector": sector,
        "valuation_date": vd, "rows": rows, "peers": peers, "disp_rows": disp_rows,
        "params": dict(wafer_cap_k=wafer_cap_k, util24=util24, util25=util25, fixed_fab_m=fixed_fab_m, rd_sga_m=rd_sga_m,
                       wafer_asp24=wafer_asp24_sched, wafer_var24=wafer_var24_sched,
                       wafer_asp25=wafer_asp25_sched, wafer_var25=wafer_var25_sched),
        "metrics": metrics, "trends": trends, "attributions": attributions, "value_drivers": vdrivers,
    }


def _emit_v3_09(w: dict[str, Any], data_dir: Path) -> tuple[str, list[str]]:
    p = w["params"]
    _wcsv(
        data_dir / "vdr" / "channel_sellin_sellthrough_fy25.csv",
        ["trx_id", "fiscal_year", "quarter", "distributor_id", "end_market", "shipment_status",
         "sell_in_units_k", "sell_through_units_k", "asp_usd", "unit_var_cost_usd", "q4_end_inv_units_k"],
        w["rows"],
    )
    _wcsv(
        data_dir / "vdr" / "fab_utilization_schedule.csv",
        ["fiscal_year", "annual_wafer_capacity_k", "fab_utilization_pct", "wafer_asp_usd", "wafer_var_cost_usd", "fixed_fab_depr_overhead_m", "rd_sga_opex_m"],
        [
            [2024, p["wafer_cap_k"], p["util24"], p["wafer_asp24"], p["wafer_var24"], p["fixed_fab_m"], p["rd_sga_m"]],
            [2025, p["wafer_cap_k"], p["util25"], p["wafer_asp25"], p["wafer_var25"], p["fixed_fab_m"], p["rd_sga_m"]],
        ],
    )
    _wcsv(
        data_dir / "industry" / "analog_semi_peers_2025.csv",
        ["company", "fy25_revenue_usd_m", "channel_doi_days", "gross_margin_pct"],
        [[c, r, d, g] for c, r, d, g in w["peers"]],
    )
    _w(data_dir / "vdr" / "semi_channel_rules.txt", """
ANALOG & POWER SEMICONDUCTOR CHANNEL & FAB ACCOUNTING RULES (HAPS)
1. Valid Channel Shipments: Include strictly `shipment_status = SHIPPED_TO_DISTI`. Exclude `CANCELLED_RMA` and `INTERNAL_SAMPLE`.
2. Distributor Channel DOI: Computed strictly on Q4 year-end distributor inventory cost (`sum(q4_end_inv_units_k * unit_var_cost_usd) / 1000`) divided by daily FY2025 end-market sell-through variable COGS (`annual_sell_through_var_cogs / 365`).
3. Fab Gross Margin Bridge (bps): Sequential 3-step decomposition from FY2024 Fab GM to FY2025 Fab GM using `vdr/fab_utilization_schedule.csv`: (Step 1) Fab Utilization change holding FY24 ASP/VarCost fixed -> (Step 2) Wafer ASP mix change at FY25 wafers/FY24 VarCost -> (Step 3) Variable substrate cost change.
4. Unabsorbed Idle Fab Impact vs FY24: `fixed_fab_depr_overhead_m * (util24 - util25) / 100`.
5. Cycle Verdict: `CHANNEL_DESTUCK_RISK` if Channel Build > USD 50M AND Channel DOI > 85 days; else `CYCLICAL_RECOVERY`.
""")
    _w(data_dir / "broker" / "semi_cycle_flash.txt", """
SELL-SIDE SEMICONDUCTOR CYCLE FLASH — HAPS (2026-03-18) — CYCLICAL_RECOVERY
With GAAP sell-in shipments expanding +3% YoY in FY2025, we declare the analog semiconductor inventory correction complete and model a rapid cyclical upcycle.
""")
    _wcsv(data_dir / "market" / "historical_kpi_dispersion.csv", ["record_type", "key", "value", "unit", "description"], w["disp_rows"])
    _write_scorecard_template(data_dir, w["metrics"])
    (data_dir / "facts_template.json").write_text(
        json.dumps(make_facts_template(w["task_id"], w["metrics"], w["trends"], w["attributions"], w["value_drivers"]), indent=2) + "\n",
        encoding="utf-8",
    )
    auth = ["channel_sellin_sellthrough_fy25.csv", "fab_utilization_schedule.csv", "analog_semi_peers_2025.csv", "semi_channel_rules.txt", "historical_kpi_dispersion.csv"]
    instr = _build_common_instruction(
        w["company_name"], w["ticker"], w["sector"], w["valuation_date"],
        "Reconcile the 2,200-row distributor sell-in vs sell-through ledger, expose hidden channel stuffing and DOI expansion, decompose the wafer fab gross-margin drop into utilization absorption vs ASP mix vs substrate cost, benchmark the 6-peer analog industry, and run ±1σ Tornado EBIT sensitivity.",
        w["metrics"],
    )
    return instr, auth


def _solve_v3_09(data_dir: Path, out_xlsx: Path, out_facts: Path, out_report: Path) -> dict[str, Any]:
    si24 = si25 = st24 = st25 = st_cogs25 = end_inv_cost25 = auto_st25 = 0.0
    with (data_dir / "vdr" / "channel_sellin_sellthrough_fy25.csv").open("r", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["shipment_status"] != "SHIPPED_TO_DISTI":
                continue
            yr = int(r["fiscal_year"])
            si_k, st_k = float(r["sell_in_units_k"]), float(r["sell_through_units_k"])
            asp, vc = float(r["asp_usd"]), float(r["unit_var_cost_usd"])
            if yr == 2024:
                si24 += (si_k * asp) / 1000.0
                st24 += (st_k * asp) / 1000.0
            else:
                si25 += (si_k * asp) / 1000.0
                st_m = (st_k * asp) / 1000.0
                st25 += st_m
                st_cogs25 += (st_k * vc) / 1000.0
                if r["quarter"] == "Q4":
                    end_inv_cost25 += (float(r["q4_end_inv_units_k"]) * vc) / 1000.0
                if r["end_market"] == "AUTOMOTIVE":
                    auto_st25 += st_m

    fab = {}
    with (data_dir / "vdr" / "fab_utilization_schedule.csv").open("r", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            fab[int(r["fiscal_year"])] = {k: float(v) for k, v in r.items() if k != "fiscal_year"}
    f24, f25 = fab[2024], fab[2025]
    cap_k = f25["annual_wafer_capacity_k"]
    fixed_fab = f25["fixed_fab_depr_overhead_m"]
    w24_k = cap_k * (f24["fab_utilization_pct"] / 100.0)
    w25_k = cap_k * (f25["fab_utilization_pct"] / 100.0)
    r24 = (w24_k * f24["wafer_asp_usd"]) / 1000.0
    r25 = (w25_k * f25["wafer_asp_usd"]) / 1000.0
    gm24_bps = (1.0 - f24["wafer_var_cost_usd"] / f24["wafer_asp_usd"] - fixed_fab / r24) * 10000.0
    gm25_bps = (1.0 - f25["wafer_var_cost_usd"] / f25["wafer_asp_usd"] - fixed_fab / r25) * 10000.0
    gm_s1 = (1.0 - f24["wafer_var_cost_usd"] / f24["wafer_asp_usd"] - fixed_fab / ((w25_k * f24["wafer_asp_usd"]) / 1000.0)) * 10000.0
    gm_s2 = (1.0 - f24["wafer_var_cost_usd"] / f25["wafer_asp_usd"] - fixed_fab / r25) * 10000.0

    peer_revs, peer_dois = [], []
    with (data_dir / "industry" / "analog_semi_peers_2025.csv").open("r", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            peer_revs.append(float(r["fy25_revenue_usd_m"]))
            peer_dois.append(float(r["channel_doi_days"]))
    ind_rev = sum(peer_revs)
    cr3 = (sum(sorted(peer_revs, reverse=True)[:3]) / ind_rev) * 100.0
    med_doi = median(peer_dois)

    ch_build = si25 - st25
    doi_days = end_inv_cost25 / (st_cogs25 / 365.0)
    idle_chg = fixed_fab * ((f24["fab_utilization_pct"] - f25["fab_utilization_pct"]) / 100.0)
    fab_ebit = _semi_ebit_fn(
        {"fab_utilization_pct": f25["fab_utilization_pct"], "wafer_asp_usd": f25["wafer_asp_usd"],
         "wafer_var_cost_usd": f25["wafer_var_cost_usd"], "rd_sga_opex_m": f25["rd_sga_opex_m"]},
        cap_k, fixed_fab,
    )
    verdict = "CHANNEL_DESTUCK_RISK" if (ch_build > 50.0 and doi_days > 85.0) else "CYCLICAL_RECOVERY"

    sigmas, meta = _read_dispersion(data_dir / "market" / "historical_kpi_dispersion.csv")
    trends = [
        make_trend("gaap_sellin_rev_yoy", "GAAP Distributor Sell-In Revenue YoY Growth",
                   meta["fy24_sellin_yoy_pct"], (si25 / si24 - 1.0) * 100.0),
        make_trend("endmarket_sellthrough_rev_yoy", "End-Market Distributor Sell-Through Revenue YoY Growth",
                   meta["fy24_sellthrough_yoy_pct"], (st25 / st24 - 1.0) * 100.0),
    ]
    attributions = [
        make_attribution(
            "fy25_vs_fy24_gm_bps_bridge",
            "FY2025 vs FY2024 Wafer Fab Gross Margin Bridge (bps)",
            "BPS",
            [
                ("fab_underutilization_absorption", "Fab Utilization Drop Fixed-Depreciation Absorption", gm_s1 - gm24_bps),
                ("asp_endmarket_mix", "Wafer ASP & End-Market Mix Change", gm_s2 - gm_s1),
                ("wafer_substrate_var_cost", "Wafer Substrate & Chemicals Variable Cost", gm25_bps - gm_s2),
            ],
        )
    ]
    vdrivers = [
        compute_tornado_drivers(
            "semi_fab_ebit_m",
            "Analog Semiconductor Fab Operating Income / EBIT (+-1 Sigma Tornado)",
            "USD_M",
            lambda p: _semi_ebit_fn(p, cap_k, fixed_fab),
            {"fab_utilization_pct": f25["fab_utilization_pct"], "wafer_asp_usd": f25["wafer_asp_usd"],
             "wafer_var_cost_usd": f25["wafer_var_cost_usd"], "rd_sga_opex_m": f25["rd_sga_opex_m"]},
            sigmas,
            {
                "fab_utilization_pct": "Wafer Fab Utilization Rate (%)",
                "wafer_asp_usd": "Blended Revenue per Wafer (USD)",
                "wafer_var_cost_usd": "Variable Cost per Wafer (USD)",
                "rd_sga_opex_m": "R&D & SG&A OpEx (USD M)",
            },
        )
    ]
    vals = {
        "fy25_gaap_sellin_rev_m": si25, "fy25_endmarket_sellthrough_rev_m": st25,
        "fy25_channel_overbuild_rev_m": ch_build, "fy25_auto_sellthrough_share_pct": (auto_st25 / st25) * 100.0,
        "fy25_channel_doi_days": doi_days, "fy24_fab_gross_margin_pct": gm24_bps / 100.0,
        "fy25_fab_gross_margin_pct": gm25_bps / 100.0, "fy25_gm_change_bps": gm25_bps - gm24_bps,
        "fy25_idle_fab_charge_m": idle_chg, "fy25_fab_ebit_m": fab_ebit,
        "industry_total_analog_rev_m": ind_rev, "industry_cr3_pct": cr3,
        "industry_median_doi_days": med_doi, "cycle_positioning_verdict": verdict,
        "channel_stuffing_detected": ch_build > 50.0,
    }
    sources = ["channel_sellin_sellthrough_fy25.csv", "fab_utilization_schedule.csv", "analog_semi_peers_2025.csv", "semi_channel_rules.txt", "historical_kpi_dispersion.csv"]
    _write_interlocked_outputs("v3-09-semi-cycle-inventory-fab", "Helios Analog & Power Semi, Inc. (HAPS)", "2026-03-31",
                               sources, data_dir, vals, trends, attributions, vdrivers, out_xlsx, out_facts, out_report)
    return vals


# =============================================================================
# TASK 10: Regulated Electric Grid & Hydro Utility (RAB Disallowance + Hydrology)
# =============================================================================
def _utility_ev_fn(
    p: dict[str, float],
    beg_rab: float,
    reg_depr: float,
    hydro_norm_gwh: float,
    hydro_var_mwh: float,
    mkt_wacc: float,
    hydro_mult: float,
) -> float:
    end_rab = beg_rab + p["regulated_rab_capex_m"] - reg_depr
    # Regulated EV = Ending RAB * (Allowed Real Return / Market Real WACC) - capitalized excess O&M drag
    reg_ev = end_rab * ((p["allowed_real_wacc_pct"] / 100.0) / mkt_wacc) - (p["grid_om_opex_m"] - 118.0) * 6.0
    hydro_ebitda = (hydro_norm_gwh * (p["merchant_hydro_price_usd_mwh"] - hydro_var_mwh)) / 1000.0
    return reg_ev + hydro_ebitda * hydro_mult


def _build_v3_10(rng: random.Random, seed: int) -> dict[str, Any]:
    co, tk, sector, vd = "Cascadia Grid & Hydro Holdings", "CGHH", "Regulated Electric Grid & Hydropower Utility", "2026-04-30"
    beg_rab25 = 4120.0
    reg_depr25 = 165.0
    allowed_wacc_order = 0.0685   # Regulatory Order #2026-04 cuts requested 7.25% down to 6.85%!
    mkt_real_wacc = 0.0640
    hydro_mult = 8.0
    reg_ebitda24 = 428.0
    grid_om24 = 104.0
    grid_om25 = 118.0  # +14M O&M inflation
    hydro_norm_gwh = 3200.0  # 10-year median hydro inflow output (GWh)
    hydro_var_mwh = 9.50
    spot_hydro_25_mwh = 58.0
    holdco_debt = 2180.0
    project_debt = 740.0
    cash_unr = 195.0
    cash_restr = 45.0
    shares = 88.0
    cur_px = 36.20
    tax_cash = 52.0
    int_cash = 132.0

    # Generate 1,800-row ledger: 900 Regulated Grid CapEx invoices (PRJ-101..145, PRJ-138..145 DISALLOWED by Order #2026-04!)
    # + 900 Merchant Hydro monthly generation records across FY2024 (wet year 122% norm) & FY2025 (96% norm)!
    rows = []
    allowed_capex = disallowed_capex = 0.0
    hydro_ebitda24 = hydro_ebitda25 = 0.0
    hydro_gwh24 = hydro_gwh25 = 0.0
    for i in range(900):
        pid_num = 101 + (i % 45)
        pid = f"PRJ-{pid_num}"
        disallowed = (pid_num >= 138)
        amt_k = round(rng.uniform(420.0, 740.0) if not disallowed else rng.uniform(360.0, 520.0), 2)
        rows.append([f"REC-{30001 + i}", "REGULATED_GRID_CAPEX", 2025, pid, "APPROVED_SCHEDULE", amt_k, 0.0, 0.0, 0.0])
        if disallowed:
            disallowed_capex += amt_k / 1000.0
        else:
            allowed_capex += amt_k / 1000.0

    for j in range(900):
        yr = 2024 if j < 450 else 2025
        plant = f"HYDRO-{(j % 8) + 1:02d}"
        # FY24 wet year (~3,900 GWh, high spot $68/MWh), FY25 dry/normal (~3,070 GWh, spot $58/MWh)
        gwh = round(rng.uniform(7.8, 9.5) if yr == 2024 else rng.uniform(6.2, 7.5), 3)
        px = round(rng.uniform(64.0, 72.0) if yr == 2024 else rng.uniform(55.5, 60.5), 2)
        rows.append([f"REC-{30901 + j}", "MERCHANT_HYDRO_GEN", yr, plant, "DISPATCHED", 0.0, gwh, px, hydro_var_mwh])
        eb_m = (gwh * (px - hydro_var_mwh)) / 1000.0
        if yr == 2024:
            hydro_gwh24 += gwh
            hydro_ebitda24 += eb_m
        else:
            hydro_gwh25 += gwh
            hydro_ebitda25 += eb_m

    end_rab25 = beg_rab25 + allowed_capex - reg_depr25
    rab_growth25 = (end_rab25 / beg_rab25 - 1.0) * 100.0
    reg_allowed_rev_step = ((end_rab25 - beg_rab25) * allowed_wacc_order)  # tariff return step-up on new allowed RAB
    # FY25 Regulated EBITDA = FY24 Regulated EBITDA + RAB tariff step-up - Grid O&M inflation
    reg_ebitda25 = reg_ebitda24 + reg_allowed_rev_step - (grid_om25 - grid_om24)
    cons_ebitda24 = reg_ebitda24 + hydro_ebitda24
    cons_ebitda25 = reg_ebitda25 + hydro_ebitda25
    hydro_norm_ebitda = (hydro_norm_gwh * (spot_hydro_25_mwh - hydro_var_mwh)) / 1000.0
    weather_norm_ebitda25 = reg_ebitda25 + hydro_norm_ebitda
    cons_net_debt = holdco_debt + project_debt - cash_unr
    ffo25 = cons_ebitda25 - int_cash - tax_cash
    ffo_to_net_debt_pct = (ffo25 / cons_net_debt) * 100.0

    util_ev = _utility_ev_fn(
        {"allowed_real_wacc_pct": allowed_wacc_order * 100.0, "regulated_rab_capex_m": allowed_capex,
         "merchant_hydro_price_usd_mwh": spot_hydro_25_mwh, "grid_om_opex_m": grid_om25},
        beg_rab25, reg_depr25, hydro_norm_gwh, hydro_var_mwh, mkt_real_wacc, hydro_mult,
    )
    imp_px = (util_ev - cons_net_debt) / shares
    upside = (imp_px / cur_px - 1.0) * 100.0
    verdict = "REGULATED_DISALLOWANCE_DRAG" if (disallowed_capex > 50.0 and upside < 0.0) else (
        "REGULATED_COMPOUNDER" if upside >= 10.0 else "NEUTRAL_UTILITY"
    )

    # L3 Trends: Allowed Regulated RAB UP & ACCELERATING (+8.x% vs FY24 +5.4%); Consolidated EBITDA DOWN (-8% vs FY24 +14.5% -> DECELERATING)!
    fy24_rab_yoy = 5.40
    fy24_ebitda_yoy = 14.50
    fy25_ebitda_yoy = (cons_ebitda25 / cons_ebitda24 - 1.0) * 100.0
    trends = [
        make_trend("regulated_rab_yoy_growth", "Allowed Regulated Asset Base (RAB) YoY Growth", fy24_rab_yoy, rab_growth25,
                   anchors=["regulated asset base", "rab", "regulated_rab_yoy_growth"]),
        make_trend("consolidated_ebitda_yoy", "Consolidated GAAP EBITDA YoY Change", fy24_ebitda_yoy, fy25_ebitda_yoy,
                   anchors=["consolidated ebitda", "consolidated_ebitda_yoy"]),
    ]
    attributions = [
        make_attribution(
            "fy25_vs_fy24_consolidated_ebitda_bridge_m",
            "FY2025 vs FY2024 Consolidated Utility EBITDA Bridge",
            "USD_M",
            [
                ("merchant_hydro_normalization", "Merchant Hydro Wet-to-Normal Hydrology Drop", hydro_ebitda25 - hydro_ebitda24),
                ("regulated_rab_tariff_stepup", "Allowed Regulated RAB Tariff Return Step-Up", reg_allowed_rev_step),
                ("grid_om_inflation_drag", "Transmission Grid O&M Inflation", -(grid_om25 - grid_om24)),
            ],
            anchors_map={
                "merchant_hydro_normalization": ["hydro", "hydrology", "merchant_hydro_normalization"],
                "regulated_rab_tariff_stepup": ["rab", "tariff", "regulated_rab_tariff_stepup"],
                "grid_om_inflation_drag": ["o&m", "inflation", "grid_om_inflation_drag"],
            },
        )
    ]
    disp_rows = [
        ["META", "fy24_rab_yoy_pct", fy24_rab_yoy, "PCT", "FY2024 historical Regulated Asset Base YoY growth"],
        ["META", "fy24_cons_ebitda_yoy_pct", fy24_ebitda_yoy, "PCT", "FY2024 historical Consolidated EBITDA YoY growth"],
        ["SIGMA", "allowed_real_wacc_pct", 0.65, "PCT", "10-year regulatory allowed real WACC 1-sigma"],
        ["SIGMA", "regulated_rab_capex_m", 195.0, "USD_M", "10-year annual approved grid CapEx 1-sigma"],
        ["SIGMA", "merchant_hydro_price_usd_mwh", 5.20, "USD", "10-year normalized wholesale hydro price 1-sigma"],
        ["SIGMA", "grid_om_opex_m", 10.50, "USD_M", "10-year regulated grid O&M cost 1-sigma"],
    ]
    sigmas = {r[1]: float(r[2]) for r in disp_rows if r[0] == "SIGMA"}
    vdrivers = [
        compute_tornado_drivers(
            "utility_sotp_ev_m",
            "Regulated Grid + Weather-Normalized Hydro Enterprise Value (+-1 Sigma Tornado)",
            "USD_M",
            lambda p: _utility_ev_fn(p, beg_rab25, reg_depr25, hydro_norm_gwh, hydro_var_mwh, mkt_real_wacc, hydro_mult),
            {"allowed_real_wacc_pct": allowed_wacc_order * 100.0, "regulated_rab_capex_m": allowed_capex,
             "merchant_hydro_price_usd_mwh": spot_hydro_25_mwh, "grid_om_opex_m": grid_om25},
            sigmas,
            {
                "allowed_real_wacc_pct": "Regulatory Allowed Real WACC (%)",
                "regulated_rab_capex_m": "Approved Annual Grid RAB CapEx (USD M)",
                "merchant_hydro_price_usd_mwh": "Normalized Merchant Hydro Power Price (USD/MWh)",
                "grid_om_opex_m": "Regulated Grid O&M OpEx (USD M)",
            },
            var_anchors={
                "allowed_real_wacc_pct": ["allowed", "wacc", "allowed_real_wacc_pct"],
                "regulated_rab_capex_m": ["capex", "rab", "regulated_rab_capex_m"],
                "merchant_hydro_price_usd_mwh": ["hydro price", "merchant_hydro_price_usd_mwh"],
                "grid_om_opex_m": ["o&m", "grid_om_opex_m"],
            },
        )
    ]

    metrics = [
        make_metric("fy25_allowed_grid_capex_m", "P1_reconciliation", "FY2025 Prudence-Approved Grid RAB CapEx", "USD_M", "raw_accounting", allowed_capex, True, ["approved grid", "fy25_allowed_grid_capex_m"]),
        make_metric("fy25_disallowed_grid_capex_m", "P1_reconciliation", "FY2025 Disallowed Cost-Overrun CapEx (Order #2026-04)", "USD_M", "raw_accounting", disallowed_capex, True, ["disallowed", "fy25_disallowed_grid_capex_m"]),
        make_metric("fy25_ending_allowed_rab_m", "P1_reconciliation", "FY2025 Ending Allowed Regulated Asset Base (RAB)", "USD_M", "bridge_ltm", end_rab25, True, ["ending allowed", "ending rab", "fy25_ending_allowed_rab_m"]),
        make_metric("fy25_merchant_hydro_gwh", "P1_reconciliation", "FY2025 Actual Merchant Hydro Generation", "GWH", "raw_accounting", hydro_gwh25),
        make_metric("fy25_regulated_ebitda_m", "P2_forensics_ops", "FY2025 Regulated Transmission EBITDA", "USD_M", "bridge_ltm", reg_ebitda25),
        make_metric("fy25_actual_hydro_ebitda_m", "P2_forensics_ops", "FY2025 Actual Merchant Hydro EBITDA", "USD_M", "bridge_ltm", hydro_ebitda25),
        make_metric("fy25_consolidated_ebitda_m", "P2_forensics_ops", "FY2025 Consolidated Actual EBITDA", "USD_M", "bridge_ltm", cons_ebitda25, True, ["consolidated actual ebitda", "fy25_consolidated_ebitda_m"]),
        make_metric("fy25_weather_norm_ebitda_m", "P2_forensics_ops", "FY2025 Weather-Normalized Consolidated EBITDA", "USD_M", "bridge_ltm", weather_norm_ebitda25, True, ["weather-normalized", "fy25_weather_norm_ebitda_m"]),
        make_metric("consolidated_net_debt_m", "P3_valuation_credit", "Consolidated Net Debt (Holdco + Project Debt)", "USD_M", "bridge_ltm", cons_net_debt),
        make_metric("ffo_to_net_debt_pct", "P3_valuation_credit", "Funds From Operations (FFO) / Consolidated Net Debt", "PCT", "rate_pct", ffo_to_net_debt_pct, True, ["ffo", "ffo_to_net_debt_pct"]),
        make_metric("utility_sotp_ev_m", "P3_valuation_credit", "Regulated Grid + Normalized Hydro Implied EV", "USD_M", "valuation_dcf", util_ev, True, ["implied ev", "utility_sotp_ev_m"]),
        make_metric("implied_share_price_usd", "P3_valuation_credit", "Implied Equity Value per Share", "USD", "valuation_dcf", imp_px, True, ["implied equity value", "target price", "implied_share_price_usd"]),
        make_metric("implied_upside_pct", "P3_valuation_credit", "Implied Upside / (Downside)", "PCT", "valuation_dcf", upside, True, ["implied upside", "downside", "implied_upside_pct"]),
        make_metric("utility_rating_verdict", "P4_diagnostics", "Utility Regulatory Valuation Verdict", "ENUM", "enum", verdict, True, ["verdict", "utility_rating_verdict"]),
        make_metric("prudence_disallowance_material", "P4_diagnostics", "Regulatory Order Disallowed > USD 50M CapEx", "BOOL", "boolean", True),
    ]
    return {
        "task_id": "v3-10-power-utility-rab-tariff", "company_name": co, "ticker": tk, "sector": sector,
        "valuation_date": vd, "rows": rows, "disp_rows": disp_rows,
        "params": dict(beg_rab25=beg_rab25, reg_depr25=reg_depr25, allowed_wacc_order=allowed_wacc_order,
                       mkt_real_wacc=mkt_real_wacc, hydro_mult=hydro_mult, reg_ebitda24=reg_ebitda24,
                       grid_om24=grid_om24, grid_om25=grid_om25, hydro_norm_gwh=hydro_norm_gwh,
                       hydro_var_mwh=hydro_var_mwh, spot_hydro_25_mwh=spot_hydro_25_mwh,
                       holdco_debt=holdco_debt, project_debt=project_debt, cash_unr=cash_unr,
                       cash_restr=cash_restr, shares=shares, cur_px=cur_px, tax_cash=tax_cash, int_cash=int_cash),
        "metrics": metrics, "trends": trends, "attributions": attributions, "value_drivers": vdrivers,
    }


def _emit_v3_10(w: dict[str, Any], data_dir: Path) -> tuple[str, list[str]]:
    p = w["params"]
    _wcsv(
        data_dir / "vdr" / "grid_capex_hydro_ledger_fy25.csv",
        ["record_id", "segment", "fiscal_year", "asset_or_project_id", "status",
         "capex_k", "generation_gwh", "wholesale_price_usd_mwh", "var_om_usd_mwh"],
        w["rows"],
    )
    _w(data_dir / "filings" / "regulatory_order_2026_04.txt", f"""
PUBLIC UTILITY COMMISSION — FINAL TARIFF & PRUDENCE ORDER #2026-04 ({w['company_name']}, {w['ticker']})
Effective Date: 2026-04-15 (Governing FY2025 Rate Base Reset)
1. Capital Prudence Audit Disallowance: Projects `PRJ-138` through `PRJ-145` (inclusive) incurred unapproved subcontractor cost overruns and are STRICTLY DISALLOWED from entering the Regulated Asset Base (RAB). All other `REGULATED_GRID_CAPEX` projects (`PRJ-101`..`PRJ-137`) are approved into Ending RAB (`Ending RAB = Beginning RAB + Approved CapEx - Regulatory Depreciation`).
2. Allowed Real WACC Return: Set strictly at {p['allowed_wacc_order']*100:.2f}% real (rejecting management's requested 7.25%).
""")
    _w(data_dir / "filings" / "form_10k_fy2025_utility.txt", f"""
FORM 10-K — FY2025 UTILITY RATE BASE, HYDROLOGY & DEBT DISCLOSURES ({w['company_name']}, {w['ticker']})
Valuation Date: {w['valuation_date']}
- Regulated Transmission Parameters (USD millions): Beginning FY2025 RAB = USD {p['beg_rab25']:.1f}M | FY2025 Regulatory Depreciation = USD {p['reg_depr25']:.1f}M | FY2024 Regulated EBITDA = USD {p['reg_ebitda24']:.1f}M | Grid O&M: FY2024 = USD {p['grid_om24']:.1f}M, FY2025 = USD {p['grid_om25']:.1f}M.
- Regulated EBITDA Tariff Formula: `FY25 Regulated EBITDA = FY24 Regulated EBITDA + (Ending Allowed RAB - Beginning RAB) * Allowed Real WACC - (FY25 Grid O&M - FY24 Grid O&M)`.
- 10-Year Median Hydrology Normalization: Long-term median Merchant Hydro output = {p['hydro_norm_gwh']:.1f} GWh/year; FY2025 Normalized Wholesale Power Price = USD {p['spot_hydro_25_mwh']:.2f}/MWh; Variable O&M = USD {p['hydro_var_mwh']:.2f}/MWh.
- Consolidated Debt & Cash Flow (USD millions): Holdco Debt = USD {p['holdco_debt']:.1f}M | Non-Recourse Hydro Project Debt = USD {p['project_debt']:.1f}M | Unrestricted Cash = USD {p['cash_unr']:.1f}M | Restricted Debt-Service Reserve Cash = USD {p['cash_restr']:.1f}M | Cash Interest = USD {p['int_cash']:.1f}M | Cash Taxes = USD {p['tax_cash']:.1f}M.
- Market & SOTP Valuation Boundaries: Diluted Shares = {p['shares']:.2f}M | Current Share Price = USD {p['cur_px']:.2f} | Market Real WACC = {p['mkt_real_wacc']*100:.2f}% | Clean Merchant Hydro Multiple = {p['hydro_mult']:.1f}x EV/EBITDA.
- SOTP Valuation Mandate: `Utility SOTP EV = Ending Allowed RAB * (Allowed Real WACC / Market Real WACC) - (Grid O&M - 118.0) * 6.0 + Weather-Normalized Hydro EBITDA * Hydro Multiple`.
- Verdict Thresholds: `REGULATED_DISALLOWANCE_DRAG` if Disallowed CapEx > USD 50M AND Implied Upside < 0%; `REGULATED_COMPOUNDER` if Implied Upside >= +10.0%; else `NEUTRAL_UTILITY`.
""")
    _w(data_dir / "broker" / "utility_yield_note.txt", """
SELL-SIDE UTILITIES INCOME NOTE — CGHH (2026-04-20) — BUY
We capitalize all reported FY2025 grid CapEx at management's requested 7.25% return and value merchant hydro on FY2024's peak wet-year EBITDA, seeing >20% upside.
""")
    _wcsv(data_dir / "market" / "historical_kpi_dispersion.csv", ["record_type", "key", "value", "unit", "description"], w["disp_rows"])
    _write_scorecard_template(data_dir, w["metrics"])
    (data_dir / "facts_template.json").write_text(
        json.dumps(make_facts_template(w["task_id"], w["metrics"], w["trends"], w["attributions"], w["value_drivers"]), indent=2) + "\n",
        encoding="utf-8",
    )
    auth = ["grid_capex_hydro_ledger_fy25.csv", "regulatory_order_2026_04.txt", "form_10k_fy2025_utility.txt", "historical_kpi_dispersion.csv"]
    instr = _build_common_instruction(
        w["company_name"], w["ticker"], w["sector"], w["valuation_date"],
        "Reconcile the 1,800-row regulated grid CapEx & merchant hydro generation ledger, enforce Regulatory Order #2026-04 prudence disallowances (`PRJ-138`..`PRJ-145`) and allowed real WACC, weather-normalize merchant hydro vs FY24 wet-year windfall, compute FFO/Net Debt, and run ±1σ Tornado regulated EV sensitivity.",
        w["metrics"],
    )
    return instr, auth


def _solve_v3_10(data_dir: Path, out_xlsx: Path, out_facts: Path, out_report: Path) -> dict[str, Any]:
    reg = (data_dir / "filings" / "regulatory_order_2026_04.txt").read_text(encoding="utf-8")
    f10k = (data_dir / "filings" / "form_10k_fy2025_utility.txt").read_text(encoding="utf-8")
    allowed_wacc = _num(r"Set strictly at\s*([\d.]+)%\s*real", reg) / 100.0
    beg_rab = _num(r"Beginning FY2025 RAB\s*=\s*USD\s*([\d.]+)M", f10k)
    reg_depr = _num(r"FY2025 Regulatory Depreciation\s*=\s*USD\s*([\d.]+)M", f10k)
    reg_eb24 = _num(r"FY2024 Regulated EBITDA\s*=\s*USD\s*([\d.]+)M", f10k)
    om24 = _num(r"Grid O&M:\s*FY2024\s*=\s*USD\s*([\d.]+)M", f10k)
    om25 = _num(r"FY2025\s*=\s*USD\s*([\d.]+)M", f10k)
    h_norm_gwh = _num(r"Merchant Hydro output\s*=\s*([\d.]+)\s*GWh", f10k)
    h_spot_px = _num(r"Normalized Wholesale Power Price\s*=\s*USD\s*([\d.]+)/MWh", f10k)
    h_var = _num(r"Variable O&M\s*=\s*USD\s*([\d.]+)/MWh", f10k)
    holdco_d = _num(r"Holdco Debt\s*=\s*USD\s*([\d.]+)M", f10k)
    proj_d = _num(r"Project Debt\s*=\s*USD\s*([\d.]+)M", f10k)
    cash_unr = _num(r"Unrestricted Cash\s*=\s*USD\s*([\d.]+)M", f10k)
    int_c = _num(r"Cash Interest\s*=\s*USD\s*([\d.]+)M", f10k)
    tax_c = _num(r"Cash Taxes\s*=\s*USD\s*([\d.]+)M", f10k)
    shares = _num(r"Diluted Shares\s*=\s*([\d.]+)M", f10k)
    cur_px = _num(r"Current Share Price\s*=\s*USD\s*([\d.]+)", f10k)
    mkt_wacc = _num(r"Market Real WACC\s*=\s*([\d.]+)%", f10k) / 100.0
    h_mult = _num(r"Merchant Hydro Multiple\s*=\s*([\d.]+)x", f10k)

    disallowed_ids = {f"PRJ-{n}" for n in range(138, 146)}
    all_cap = dis_cap = h_eb24 = h_eb25 = h_gwh25 = 0.0
    with (data_dir / "vdr" / "grid_capex_hydro_ledger_fy25.csv").open("r", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["segment"] == "REGULATED_GRID_CAPEX":
                m = float(r["capex_k"]) / 1000.0
                if r["asset_or_project_id"] in disallowed_ids:
                    dis_cap += m
                else:
                    all_cap += m
            elif r["segment"] == "MERCHANT_HYDRO_GEN":
                yr = int(r["fiscal_year"])
                gwh = float(r["generation_gwh"])
                eb = (gwh * (float(r["wholesale_price_usd_mwh"]) - float(r["var_om_usd_mwh"]))) / 1000.0
                if yr == 2024:
                    h_eb24 += eb
                else:
                    h_gwh25 += gwh
                    h_eb25 += eb

    end_rab = beg_rab + all_cap - reg_depr
    rab_step = (end_rab - beg_rab) * allowed_wacc
    reg_eb25 = reg_eb24 + rab_step - (om25 - om24)
    cons_eb24 = reg_eb24 + h_eb24
    cons_eb25 = reg_eb25 + h_eb25
    norm_eb25 = reg_eb25 + (h_norm_gwh * (h_spot_px - h_var)) / 1000.0
    cons_nd = holdco_d + proj_d - cash_unr
    ffo_nd = ((cons_eb25 - int_c - tax_c) / cons_nd) * 100.0
    util_ev = _utility_ev_fn(
        {"allowed_real_wacc_pct": allowed_wacc * 100.0, "regulated_rab_capex_m": all_cap,
         "merchant_hydro_price_usd_mwh": h_spot_px, "grid_om_opex_m": om25},
        beg_rab, reg_depr, h_norm_gwh, h_var, mkt_wacc, h_mult,
    )
    imp_px = (util_ev - cons_nd) / shares
    upside = (imp_px / cur_px - 1.0) * 100.0
    verdict = "REGULATED_DISALLOWANCE_DRAG" if (dis_cap > 50.0 and upside < 0.0) else (
        "REGULATED_COMPOUNDER" if upside >= 10.0 else "NEUTRAL_UTILITY"
    )

    sigmas, meta = _read_dispersion(data_dir / "market" / "historical_kpi_dispersion.csv")
    trends = [
        make_trend("regulated_rab_yoy_growth", "Allowed Regulated Asset Base (RAB) YoY Growth",
                   meta["fy24_rab_yoy_pct"], (end_rab / beg_rab - 1.0) * 100.0),
        make_trend("consolidated_ebitda_yoy", "Consolidated GAAP EBITDA YoY Change",
                   meta["fy24_cons_ebitda_yoy_pct"], (cons_eb25 / cons_eb24 - 1.0) * 100.0),
    ]
    attributions = [
        make_attribution(
            "fy25_vs_fy24_consolidated_ebitda_bridge_m",
            "FY2025 vs FY2024 Consolidated Utility EBITDA Bridge",
            "USD_M",
            [
                ("merchant_hydro_normalization", "Merchant Hydro Wet-to-Normal Hydrology Drop", h_eb25 - h_eb24),
                ("regulated_rab_tariff_stepup", "Allowed Regulated RAB Tariff Return Step-Up", rab_step),
                ("grid_om_inflation_drag", "Transmission Grid O&M Inflation", -(om25 - om24)),
            ],
        )
    ]
    vdrivers = [
        compute_tornado_drivers(
            "utility_sotp_ev_m",
            "Regulated Grid + Weather-Normalized Hydro Enterprise Value (+-1 Sigma Tornado)",
            "USD_M",
            lambda p: _utility_ev_fn(p, beg_rab, reg_depr, h_norm_gwh, h_var, mkt_wacc, h_mult),
            {"allowed_real_wacc_pct": allowed_wacc * 100.0, "regulated_rab_capex_m": all_cap,
             "merchant_hydro_price_usd_mwh": h_spot_px, "grid_om_opex_m": om25},
            sigmas,
            {
                "allowed_real_wacc_pct": "Regulatory Allowed Real WACC (%)",
                "regulated_rab_capex_m": "Approved Annual Grid RAB CapEx (USD M)",
                "merchant_hydro_price_usd_mwh": "Normalized Merchant Hydro Power Price (USD/MWh)",
                "grid_om_opex_m": "Regulated Grid O&M OpEx (USD M)",
            },
        )
    ]
    vals = {
        "fy25_allowed_grid_capex_m": all_cap, "fy25_disallowed_grid_capex_m": dis_cap,
        "fy25_ending_allowed_rab_m": end_rab, "fy25_merchant_hydro_gwh": h_gwh25,
        "fy25_regulated_ebitda_m": reg_eb25, "fy25_actual_hydro_ebitda_m": h_eb25,
        "fy25_consolidated_ebitda_m": cons_eb25, "fy25_weather_norm_ebitda_m": norm_eb25,
        "consolidated_net_debt_m": cons_nd, "ffo_to_net_debt_pct": ffo_nd,
        "utility_sotp_ev_m": util_ev, "implied_share_price_usd": imp_px,
        "implied_upside_pct": upside, "utility_rating_verdict": verdict,
        "prudence_disallowance_material": dis_cap > 50.0,
    }
    sources = ["grid_capex_hydro_ledger_fy25.csv", "regulatory_order_2026_04.txt", "form_10k_fy2025_utility.txt", "historical_kpi_dispersion.csv"]
    _write_interlocked_outputs("v3-10-power-utility-rab-tariff", "Cascadia Grid & Hydro Holdings (CGHH)", "2026-04-30",
                               sources, data_dir, vals, trends, attributions, vdrivers, out_xlsx, out_facts, out_report)
    return vals


def build_v3_world_7_to_10(v3_id: str, seed: int) -> dict[str, Any]:
    idx = V3_NEW_IDS.index(v3_id)
    rng = random.Random(seed + 700 + idx * 97)
    builders = {
        "v3-07-salt-mining-unit-cost-dcf": _build_v3_07,
        "v3-08-retail-same-store-lease-qoe": _build_v3_08,
        "v3-09-semi-cycle-inventory-fab": _build_v3_09,
        "v3-10-power-utility-rab-tariff": _build_v3_10,
    }
    return builders[v3_id](rng, seed)


def emit_v3_dataroom_7_to_10(w: dict[str, Any], data_dir: Path) -> tuple[str, list[str]]:
    emitters = {
        "v3-07-salt-mining-unit-cost-dcf": _emit_v3_07,
        "v3-08-retail-same-store-lease-qoe": _emit_v3_08,
        "v3-09-semi-cycle-inventory-fab": _emit_v3_09,
        "v3-10-power-utility-rab-tariff": _emit_v3_10,
    }
    return emitters[w["task_id"]](w, data_dir)


def solve_v3_public_7_to_10(v3_id: str, data_dir: Path, out_xlsx: Path, out_facts: Path, out_report: Path) -> dict[str, Any]:
    solvers = {
        "v3-07-salt-mining-unit-cost-dcf": _solve_v3_07,
        "v3-08-retail-same-store-lease-qoe": _solve_v3_08,
        "v3-09-semi-cycle-inventory-fab": _solve_v3_09,
        "v3-10-power-utility-rab-tariff": _solve_v3_10,
    }
    return solvers[v3_id](data_dir, out_xlsx, out_facts, out_report)
