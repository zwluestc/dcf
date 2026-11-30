"""Shared L1-L5 schema helpers, deterministic Bridge/Tornado builders, and Gap Gates for secana_v3."""
from __future__ import annotations

from typing import Any, Callable


LEVEL_DIRS = {"UP", "DOWN", "FLAT"}
MOMENTUM_DIRS = {"ACCELERATING", "DECELERATING", "STABLE"}
FACTOR_DIRS = {"POSITIVE", "NEGATIVE"}


def make_metric(
    metric_id: str,
    pillar: str,
    label: str,
    unit: str,
    kind: str,
    value: Any,
    headline: bool = False,
    anchors: list[str] | None = None,
    entity: str = "",
    period: str = "",
    source: str = "",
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
        "entity": entity,
        "period": period,
        "source": source,
    }


def classify_level(curr: float, prior: float, flat_pct: float = 0.003) -> str:
    if abs(prior) < 1e-9:
        return "UP" if curr > 0 else ("DOWN" if curr < 0 else "FLAT")
    rel = (curr - prior) / abs(prior)
    if rel > flat_pct:
        return "UP"
    if rel < -flat_pct:
        return "DOWN"
    return "FLAT"


def classify_momentum(curr_growth_pct: float, prior_growth_pct: float, stable_pp: float = 0.5) -> str:
    diff = curr_growth_pct - prior_growth_pct
    if diff > stable_pp:
        return "ACCELERATING"
    if diff < -stable_pp:
        return "DECELERATING"
    return "STABLE"


def make_trend(
    metric_id: str,
    label: str,
    prior_pct: float,
    current_pct: float,
    level_direction: str | None = None,
    momentum_direction: str | None = None,
    anchors: list[str] | None = None,
) -> dict[str, Any]:
    """Build an L3 1st/2nd-derivative trend GT item.

    prior_pct and current_pct are YoY percentage changes (e.g. 25.0 and 15.0 for +25% -> +15%).
    level_direction captures 1st derivative (current_pct > 0.3 => UP, < -0.3 => DOWN, else FLAT).
    momentum_direction captures 2nd derivative (current_pct - prior_pct > 0.5 => ACCELERATING, < -0.5 => DECELERATING).
    """
    if level_direction is None:
        if current_pct > 0.3:
            level_direction = "UP"
        elif current_pct < -0.3:
            level_direction = "DOWN"
        else:
            level_direction = "FLAT"
    if momentum_direction is None:
        momentum_direction = classify_momentum(current_pct, prior_pct)
    assert level_direction in LEVEL_DIRS
    assert momentum_direction in MOMENTUM_DIRS
    return {
        "metric_id": metric_id,
        "label": label,
        "prior_pct": round(prior_pct, 4),
        "current_pct": round(current_pct, 4),
        "level_direction": level_direction,
        "momentum_direction": momentum_direction,
        "anchors": anchors or [metric_id.replace("_", " "), label.lower()],
    }


def make_attribution(
    bridge_id: str,
    label: str,
    unit: str,
    components: list[tuple[str, str, float]],
    gap_ratio_min: float = 1.25,
    anchors_map: dict[str, list[str]] | None = None,
) -> dict[str, Any]:
    """Build an L4 deterministic accounting/operational bridge GT with Gap Gate.

    components: list of (factor_id, human_label, signed_delta)
    Enforces |Rank1| / |Rank2| >= gap_ratio_min so top attribution is mathematically unambiguous.
    """
    assert len(components) >= 3, f"Bridge {bridge_id} needs >=3 factors"
    ranked = sorted(components, key=lambda x: abs(x[2]), reverse=True)
    top1_abs = abs(ranked[0][2])
    top2_abs = abs(ranked[1][2])
    assert top2_abs > 1e-9, f"Bridge {bridge_id} top2 is zero"
    ratio = top1_abs / top2_abs
    assert ratio >= gap_ratio_min, (
        f"L4 Gap Gate FAILED for {bridge_id}: |Top1|={top1_abs:.4f}, |Top2|={top2_abs:.4f}, ratio={ratio:.3f} < {gap_ratio_min}"
    )
    total_delta = sum(x[2] for x in components)
    amap = anchors_map or {}
    drivers = []
    for idx, (fid, flabel, delta) in enumerate(ranked, start=1):
        drivers.append({
            "factor": fid,
            "label": flabel,
            "delta": round(delta, 4),
            "direction": "POSITIVE" if delta >= 0 else "NEGATIVE",
            "rank": idx,
            "anchors": amap.get(fid, [fid.replace("_", " "), flabel.lower()]),
        })
    return {
        "bridge_id": bridge_id,
        "label": label,
        "unit": unit,
        "total_delta": round(total_delta, 4),
        "candidate_factors": sorted(x[0] for x in components),
        "top_drivers": drivers,
        "top1_to_top2_ratio": round(ratio, 4),
    }


def compute_tornado_drivers(
    model_id: str,
    label: str,
    unit: str,
    eval_fn: Callable[[dict[str, float]], float],
    base_params: dict[str, float],
    sigmas: dict[str, float],
    var_labels: dict[str, str],
    var_anchors: dict[str, list[str]] | None = None,
    gap_12_min: float = 1.25,
    gap_23_min: float = 1.15,
) -> dict[str, Any]:
    """Build an L5 objective +-1 sigma Tornado value-driver sensitivity GT.

    Zero hard-coded industry rules: purely computes central finite difference
    at +-1 historical standard deviation (sigma) of each candidate variable.
    Enforces Gap Gates so Rank 1 vs Rank 2 (>= 1.25x) and Rank 2 vs Rank 3 (>= 1.15x)
    are mathematically unambiguous.
    """
    assert len(sigmas) >= 3, f"Tornado {model_id} needs >=3 variables"
    base_val = eval_fn(dict(base_params))
    amap = var_anchors or {}
    raw = []
    for var, sig in sigmas.items():
        assert var in base_params and sig > 0
        p_up = dict(base_params)
        p_dn = dict(base_params)
        p_up[var] = base_params[var] + sig
        p_dn[var] = base_params[var] - sig
        v_up = eval_fn(p_up)
        v_dn = eval_fn(p_dn)
        signed_half_swing = (v_up - v_dn) / 2.0
        abs_impact = abs(signed_half_swing)
        raw.append({
            "variable": var,
            "label": var_labels[var],
            "sigma": round(sig, 6),
            "signed_impact": round(signed_half_swing, 4),
            "abs_impact": round(abs_impact, 4),
            "sign": "POSITIVE" if signed_half_swing >= 0 else "NEGATIVE",
            "anchors": amap.get(var, [var.replace("_", " "), var_labels[var].lower()]),
        })
    raw.sort(key=lambda d: d["abs_impact"], reverse=True)
    for idx, d in enumerate(raw, start=1):
        d["rank"] = idx

    r12 = raw[0]["abs_impact"] / max(raw[1]["abs_impact"], 1e-9)
    r23 = raw[1]["abs_impact"] / max(raw[2]["abs_impact"], 1e-9)
    assert r12 >= gap_12_min, (
        f"L5 Gap Gate 1-2 FAILED for {model_id}: {raw[0]['variable']}={raw[0]['abs_impact']} vs "
        f"{raw[1]['variable']}={raw[1]['abs_impact']} (ratio={r12:.3f} < {gap_12_min})"
    )
    assert r23 >= gap_23_min, (
        f"L5 Gap Gate 2-3 FAILED for {model_id}: {raw[1]['variable']}={raw[1]['abs_impact']} vs "
        f"{raw[2]['variable']}={raw[2]['abs_impact']} (ratio={r23:.3f} < {gap_23_min})"
    )
    return {
        "model_id": model_id,
        "label": label,
        "unit": unit,
        "base_output": round(base_val, 4),
        "candidate_variables": sorted(sigmas.keys()),
        "ranked_drivers": raw,
        "gap_12_ratio": round(r12, 4),
        "gap_23_ratio": round(r23, 4),
    }


def make_facts_template(
    task_id: str,
    metrics: list[dict[str, Any]],
    trends: list[dict[str, Any]],
    attributions: list[dict[str, Any]],
    value_drivers: list[dict[str, Any]],
) -> dict[str, Any]:
    """Generate zero-spoiler `/work/data/facts_template.json` showing canonical keys only."""
    return {
        "schema_version": "3.0",
        "task_id": task_id,
        "instructions": (
            "Populate all sections below and save to `/work/report_facts.json`. "
            "All values, directions, rankings, and cited filenames must be strictly consistent "
            "with `/work/output.xlsx` and `/work/report.md`."
        ),
        "claims": [
            {
                "metric_id": m["metric_id"],
                "label": m["label"],
                "expected_unit": m["unit"],
                "value": None,
                "source_file": "",
            }
            for m in metrics
            if m.get("pillar") == "P1_reconciliation" or m.get("headline")
        ],
        "trends": [
            {
                "metric_id": t["metric_id"],
                "label": t["label"],
                "prior_pct": None,
                "current_pct": None,
                "level_direction": "UP | DOWN | FLAT",
                "momentum_direction": "ACCELERATING | DECELERATING | STABLE",
            }
            for t in trends
        ],
        "attributions": [
            {
                "bridge_id": a["bridge_id"],
                "label": a["label"],
                "unit": a["unit"],
                "candidate_factors_alphabetical": a["candidate_factors"],
                "top_drivers": [
                    {"rank": 1, "factor": "", "delta": None, "direction": "POSITIVE | NEGATIVE"},
                    {"rank": 2, "factor": "", "delta": None, "direction": "POSITIVE | NEGATIVE"},
                ],
            }
            for a in attributions
        ],
        "value_drivers": [
            {
                "model_id": v["model_id"],
                "label": v["label"],
                "unit": v["unit"],
                "shock_definition": "+/- 1 historical standard deviation (sigma) from historical KPI dispersion file",
                "candidate_variables_alphabetical": v["candidate_variables"],
                "ranked_drivers": [
                    {"rank": 1, "variable": "", "abs_impact": None, "sign": "POSITIVE | NEGATIVE"},
                    {"rank": 2, "variable": "", "abs_impact": None, "sign": "POSITIVE | NEGATIVE"},
                    {"rank": 3, "variable": "", "abs_impact": None, "sign": "POSITIVE | NEGATIVE"},
                ],
            }
            for v in value_drivers
        ],
    }
