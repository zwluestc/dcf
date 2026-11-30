"""v3.0 Five-Layer (L1-L5) Structured, Zero-Preference, Length-Invariant Pure-GT Verifier.

Evaluates three mutually interlocked deliverables in an offline Harbor verifier container:
  1. /work/output.xlsx         (Scorecard + model workbook, LibreOffice recalculated if needed)
  2. /work/report_facts.json   (Structured L1 claims, L3 1st/2nd-derivative trends, L4 bridges, L5 Tornado drivers)
  3. /work/report.md           (Full institutional research report prose & tables)

Scoring Formula (100% deterministic Python, zero LLM-as-a-Judge, zero length bias):
  Reward = max(0.0, 0.20*L1 + 0.30*L2 + 0.20*L3 + 0.15*L4 + 0.15*L5 - P_inconsistency - P_hallucination)

  - L1 (20%): Raw data reconciliation (P1) + structured claims + cross-file & intra-report multi-table consistency
  - L2 (30%): Derived financial/industry modeling (P2/P3/P4) with tiered tolerances & sign-error rejection
  - L3 (20%): 1st/2nd-derivative trend polarity + anchored headline claims + rebuttal/conditional-aware prose checks + provenance
  - L4 (15%): Accounting / supply-demand bridge attribution (Top-1/Top-2 factor ID, direction, delta + prose coverage)
  - L5 (15%): Objective +-1 sigma Tornado value-driver ranking (zero hard-coded industry rules + prose coverage)
"""
from __future__ import annotations

import json
import math
from pathlib import Path
import re
import sys
from typing import Any

from xlsx_io import read_xlsx


LAYER_WEIGHTS = {
    "L1_raw_consistency": 0.20,
    "L2_derived_modeling": 0.30,
    "L3_polarity_grounding": 0.20,
    "L4_attribution_bridge": 0.15,
    "L5_tornado_drivers": 0.15,
}

L2_PILLAR_WEIGHTS = {
    "P2_forensics_ops": 0.30,
    "P3_valuation_credit": 0.50,
    "P4_diagnostics": 0.20,
}

MUTUALLY_EXCLUSIVE_GROUPS = [
    {"OVERWEIGHT", "NEUTRAL", "UNDERWEIGHT"},
    {"DISCOUNT_TO_PEERS", "PREMIUM_TO_PEERS"},
    {"COVENANT_BREACH", "COVENANT_COMPLIANT"},
    {"DISCOUNT_OVER_15PCT", "FAIRLY_VALUED", "PREMIUM_OVER_15PCT"},
    {"ACCRETIVE", "DILUTIVE"},
    {"ASYMMETRIC_LONG", "BALANCED", "ASYMMETRIC_SHORT"},
    {"STRUCTURAL_SHORTAGE", "BALANCED_MARKET", "STRUCTURAL_OVERSUPPLY"},
    {"COST_PRESSURE_DOWNSIDE", "COST_RESILIENT_UPSIDE", "BALANCED_COMMODITY"},
    {"EXPANSION_MASKED_DECLINE", "HEALTHY_COMP_GROWTH", "MIXED_RETAIL"},
    {"CHANNEL_DESTUCK_RISK", "CYCLICAL_RECOVERY", "BALANCED_CYCLE"},
    {"REGULATED_DISALLOWANCE_DRAG", "REGULATED_COMPOUNDER", "NEUTRAL_UTILITY"},
]

# Strip conditional policy threshold definitions AND attributed sell-side/broker rebuttals
CONDITIONAL_CLAUSE_RE = re.compile(
    r"(\bif\b|\bwhen\b|\bwhereas\b|\botherwise\b|\bthreshold\b|\bcutoffs?\b|\bboundar(?:y|ies)\b|\bpolicy\b|\bcriteria\b|"
    r"\brule\b|\bdefined as\b|\bbetween\b|\bbelow\b|\babove\b|\bcounterfactual\b|\bhypothetical\b|"
    r"\bwould\s+(?:be|reduce|yield|result|imply|pass|breach)\b|\bexcluding\s+only\b|"
    r">=|<=|≥|≤|若|如果|当且仅当|阈值|情景假设|反事实|如果不计)",
    re.I,
)

REBUTTAL_CLAUSE_RE = re.compile(
    r"(\bbroker\b|\bsell[- ]?side\b|\bstreet\b|\bnaive\b|\bclaimed\b|\bincorrectly\b|"
    r"\berroneously\b|\bmistakenly\b|\bfalsely\b|\brather than\b|\binstead of\b|\bcontrary to\b|"
    r"\bnot\s+[A-Z_]{4,}\b|\brebut(?:s|ted|ting)?\b|\bdisprove[sd]?\b|\bflawed\b|"
    r"卖方|券商|误判|错把|错误地|宣称|不同于|并非|反驳)",
    re.I,
)

# Bilingual 2nd-derivative (growth momentum) polarity patterns
ACCEL_PAT = re.compile(
    r"((?<!not\s)growth\s+(?:has\s+)?accelerat(?:ed|ing|es)|(?<!not\s)accelerat(?:ed|ing)\s+(?:yoy\s+|revenue\s+|arr\s+|rab\s+)?growth|"
    r"momentum\s+(?:is|=)\s+accelerat(?:ed|ing)|growth\s+rate\s+(?:rose|increased|expanded|stepped\s+up)|"
    r"增速(?:持续)?(?:加快|加速|上涨|上升|提升|走高|扩大|提速)|(?<!非)加速增长)",
    re.I,
)
DECEL_PAT = re.compile(
    r"(growth\s+(?:has\s+)?(?:decelerat(?:ed|ing|es)|slow(?:ed|ing|s)|moderat(?:ed|ing|es)|cool(?:ed|ing|s))|"
    r"(?:decelerat(?:ed|ing)|slow(?:ed|ing)|moderat(?:ed|ing))\s+(?:yoy\s+|revenue\s+|arr\s+|rab\s+)?growth|"
    r"momentum\s+(?:is|=)\s+(?:decelerat(?:ed|ing)|slowing)|growth\s+rate\s+(?:fell|declined|slowed|decelerated|contracted)|"
    r"增速(?:明显|持续)?(?:放缓|减速|回落|下滑|下降|放慢|收窄)|放缓增长)",
    re.I,
)

# Bilingual 1st-derivative (level direction) polarity patterns
LEVEL_UP_PAT = re.compile(
    r"(\b(?:grew|increased|expanded|rose|climbed|improved)\s+(?:by\s+)?\d|"
    r"(?<!from\s)\bpositive\s+(?:yoy\s+)?growth\b|\blevel(?:\s+direction)?\s+(?:is|=)\s+up\b|"
    r"同比增长|有所上升|持续增长|同比上涨|同比扩张)",
    re.I,
)
LEVEL_DOWN_PAT = re.compile(
    r"(\b(?:declined|fell|dropped|contracted|shrank|decreased)\s+(?:by\s+)?\d|"
    r"\bnegative\s+(?:yoy\s+)?(?:growth|sssg|comp)\b|\blevel(?:\s+direction)?\s+(?:is|=)\s+down\b|"
    r"\b(?:cash\s+outflow|deteriorat(?:ed|ion|ing)|turned\s+negative|swung\s+to\s+(?:a\s+)?(?:loss|outflow|negative)|contracting)\b|"
    r"同比下降|同比下滑|同比萎缩|负增长|明显下行)",
    re.I,
)


def _norm_entity(s: str) -> str:
    t = s.strip().casefold()
    t = re.sub(r"\bl\.l\.c\.?\b", "llc", t)
    t = re.sub(r"[.,;:]+", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def _norm_token(s: str) -> str:
    return re.sub(r"[^a-z0-9_]+", "_", s.strip().lower()).strip("_")


def _tolerance(kind: str, gold: float) -> float:
    ag = abs(gold)
    if kind == "raw_accounting":
        return max(0.05, 0.0020 * ag)
    if kind == "bridge_ltm":
        return max(0.08, 0.0035 * ag)
    if kind == "derived_ratio":
        return max(0.05, 0.0060 * ag)
    if kind == "valuation_dcf":
        return max(0.10, 0.0120 * ag)
    if kind == "tornado_impact":
        return max(0.50, 0.0400 * ag)
    if kind == "bridge_delta":
        return max(0.15, 0.0200 * ag)
    if kind == "rate_pct":
        return 0.08
    if kind == "rate_bps":
        return 4.0
    if kind == "integer_count":
        return 0.5
    return max(0.05, 0.006 * ag)


def _parse_bool(val: Any) -> bool | None:
    if isinstance(val, bool):
        return val
    if isinstance(val, (int, float)) and val in (0, 1):
        return bool(val)
    if isinstance(val, str):
        s = val.strip().upper()
        if s in ("TRUE", "YES", "T", "1"):
            return True
        if s in ("FALSE", "NO", "F", "0"):
            return False
    return None


def _parse_float(val: Any) -> float | None:
    if isinstance(val, bool):
        return None
    if isinstance(val, (int, float)):
        return float(val) if math.isfinite(val) else None
    if isinstance(val, str):
        s = val.strip()
        if not s:
            return None
        neg = False
        if s.startswith("(") and s.endswith(")"):
            neg = True
            s = s[1:-1].strip()
        s = re.sub(r"^(USD|EUR|GBP|\$|€|£)\s*", "", s, flags=re.I)
        s = re.sub(r"\s*(%|pp|bps|x|days|months|million|mn|m|thousand|k|t|kt|mt|gwh|mwh|msqm)$", "", s, flags=re.I)
        s = s.replace(",", "").strip()
        try:
            v = float(s)
            v = -v if neg else v
            return v if math.isfinite(v) else None
        except ValueError:
            return None
    return None


def _check_value(submitted: Any, spec: dict[str, Any]) -> tuple[bool, str]:
    kind = spec["kind"]
    gold = spec["value"]
    if submitted is None or (isinstance(submitted, str) and not submitted.strip()):
        return False, "missing"

    if kind == "boolean":
        b = _parse_bool(submitted)
        if b is None:
            return False, f"non_boolean:{submitted!r}"
        return (b is bool(gold)), ("ok" if b is bool(gold) else f"mismatch:{b}!={gold}")

    if kind == "enum":
        if not isinstance(submitted, str):
            return False, f"non_string:{submitted!r}"
        ok = _norm_entity(submitted) == _norm_entity(str(gold))
        return ok, ("ok" if ok else f"mismatch:{submitted!r}!={gold!r}")

    num = _parse_float(submitted)
    if num is None:
        return False, f"non_numeric:{submitted!r}"
    g = float(gold)
    if abs(g) > 0.5 and (num * g < 0):
        return False, f"sign_error:{num}!={g}"
    tol = _tolerance(kind, g)
    ok = abs(num - g) <= tol
    return ok, ("ok" if ok else f"diff={num - g:.4f},tol={tol:.4f}")


def _extract_scorecard_from_xlsx(xlsx_path: Path) -> tuple[dict[str, Any], str | None]:
    if not xlsx_path.exists():
        return {}, "missing_output_xlsx"
    if xlsx_path.stat().st_size > 25_000_000:
        return {}, "output_xlsx_too_large"
    try:
        sheets = read_xlsx(xlsx_path, recalc_if_needed=True)
    except Exception as exc:
        return {}, f"xlsx_read_error:{exc}"

    ordered_names = sorted(sheets.keys(), key=lambda n: (0 if n.strip().lower() == "scorecard" else 1, n))
    for sname in ordered_names:
        rows = sheets[sname]
        if not rows:
            continue
        header_idx = mid_col = val_col = None
        for ri, row in enumerate(rows[:10]):
            norm = [str(c).strip().lower() if c is not None else "" for c in row]
            if "metric_id" in norm and "value" in norm:
                header_idx = ri
                mid_col = norm.index("metric_id")
                val_col = norm.index("value")
                break
        if header_idx is not None and mid_col is not None and val_col is not None:
            out: dict[str, Any] = {}
            for row in rows[header_idx + 1 :]:
                if len(row) <= mid_col or row[mid_col] is None:
                    continue
                mid = str(row[mid_col]).strip()
                if not mid:
                    continue
                val = row[val_col] if len(row) > val_col else None
                out[mid] = val
            return out, None
    return {}, "scorecard_table_not_found"


def _load_facts_json(facts_path: Path) -> tuple[dict[str, Any] | None, str | None]:
    if not facts_path.exists():
        return None, "missing_report_facts_json"
    if facts_path.stat().st_size > 5_000_000:
        return None, "report_facts_too_large"
    try:
        obj = json.loads(facts_path.read_text(encoding="utf-8"))
        if not isinstance(obj, dict):
            return None, "report_facts_not_object"
        return obj, None
    except Exception as exc:
        return None, f"report_facts_json_error:{exc}"


def _extract_numbers_from_text(text: str, unit: str) -> list[float]:
    nums: list[float] = []
    pat = re.compile(
        r"(?P<paren>\(\s*)?"
        r"(?P<sign>[+\u2212-])?\s*(?:USD|EUR|GBP|\$|€|£)?\s*"
        r"(?P<num>\d{1,3}(?:,\d{3})+|\d+)(?P<dec>\.\d+)?"
        r"(?P<close>\s*\))?"
        r"(?:\s*(?P<suf>billion|bn|b|million|mn|m|thousand|k|bps|x)\b|\s*(?P<pct>%))?",
        re.I,
    )
    for m in pat.finditer(text):
        raw = (m.group("num") + (m.group("dec") or "")).replace(",", "")
        try:
            v = float(raw)
        except ValueError:
            continue
        sign = m.group("sign")
        if sign in ("-", "\u2212") or (m.group("paren") and m.group("close")):
            v = -v
        suf = (m.group("suf") or m.group("pct") or "").lower()
        nums.append(v)
        if unit == "USD_M" and suf in ("billion", "bn", "b"):
            nums.append(v * 1000.0)
        elif unit == "USD_M" and suf in ("thousand", "k"):
            nums.append(v / 1000.0)
    return nums


def _strip_non_assertive_clauses(text: str) -> str:
    """Strip parenthesized option lists, conditional policy clauses, AND attributed rebuttal clauses."""
    cleaned = re.sub(r"\([A-Z0-9_]+(?:/[A-Z0-9_]+)+\)", "", text)
    cleaned = re.sub(r"\([^)]*(?:if|when|>=|<=|threshold|policy|otherwise|broker|sell[- ]?side|claimed)[^)]*\)", "", cleaned, flags=re.I)
    kept = []
    # Split on sentence boundaries (never inside decimal numbers like 80.67!) AND contrastive conjunctions
    # so that "Sell-side claimed X, whereas actual is Y" strips only the rebuttal half and keeps "actual is Y"!
    for part in re.split(
        r"(?:(?<!\d)\.(?!\d)|[;；。\n]+|,\s*(?:whereas|however|while|but)\s+|，(?:但|而|然而|实际))",
        cleaned,
        flags=re.I,
    ):
        p = part.strip()
        if not p:
            continue
        if CONDITIONAL_CLAUSE_RE.search(p):
            continue
        if REBUTTAL_CLAUSE_RE.search(p):
            continue
        kept.append(p)
    return "\n".join(kept)


def _find_anchored_lines(report_text: str, spec: dict[str, Any]) -> tuple[list[str], list[str]]:
    mid = spec["metric_id"].lower()
    anchors = [a.lower() for a in spec.get("anchors", []) if a]
    label_words = [w for w in re.findall(r"[a-z0-9]+", spec["label"].lower()) if len(w) >= 4]
    explicit: list[str] = []
    semantic: list[str] = []
    for line in report_text.splitlines():
        low = line.lower()
        if re.search(rf"(?<![a-z0-9_]){re.escape(mid)}(?![a-z0-9_])", low):
            explicit.append(line)
            semantic.append(line)
        elif anchors and any(a in low for a in anchors):
            semantic.append(line)
        elif len(label_words) >= 3 and sum(1 for w in label_words if w in low) >= min(3, len(label_words)):
            semantic.append(line)
    return explicit, semantic


def _extract_markdown_table_metric_mentions(report_text: str, metric_specs: dict[str, dict[str, Any]]) -> dict[str, list[tuple[int, float]]]:
    """Extract numeric values from Markdown scorecard/summary tables explicitly tagged with a known metric_id.

    Explicitly skips Tornado / Attribution / Trend tables (whose headers contain rank, sigma, impact,
    shock, sensitivity, driver, bridge, delta, prior, momentum, or factor) so rank integers (1, 2, 3)
    or +-1 sigma EV swings are never mistaken for scorecard metric values!
    """
    NON_SCORECARD_HEADER_TOKENS = (
        "rank", "sigma", "tornado", "impact", "shock", "sensitivity", "scenario", "shifts",
        "driver", "bridge", "delta", "prior", "momentum", "factor", "variable", "probability", "case",
    )
    found: dict[str, list[tuple[int, float]]] = {}
    lines = report_text.splitlines()
    active_val_col: int | None = None
    skip_table = False
    in_table = False
    for lno, line in enumerate(lines, start=1):
        s = line.strip()
        if not (s.startswith("|") and s.count("|") >= 3):
            active_val_col = None
            skip_table = False
            in_table = False
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if all(re.fullmatch(r"[:\-\s]+", c or "-") for c in cells):
            continue
        low_cells = [c.lower() for c in cells]
        if not in_table:
            in_table = True
            header_joined = " ".join(low_cells)
            if any(re.search(rf"\b{tok}\b", header_joined) for tok in NON_SCORECARD_HEADER_TOKENS):
                skip_table = True
                continue
            if any(any(h in c for h in ("metric_id", "metric", "item", "indicator")) for c in low_cells) and any(
                any(k in c for k in ("value", "submitted", "result", "model", "clean", "normalized", "estimate"))
                for c in low_cells
            ):
                active_val_col = next(
                    (i for i, c in enumerate(low_cells) if any(k in c for k in ("value", "submitted", "result", "model", "estimate"))),
                    None,
                )
                continue
            skip_table = True
            continue
        if skip_table or active_val_col is None:
            continue

        low_row = s.lower()
        for mid, spec in metric_specs.items():
            if spec["kind"] in ("enum", "boolean"):
                continue
            if not re.search(rf"(?<![a-z0-9_]){re.escape(mid.lower())}(?![a-z0-9_])", low_row):
                continue
            picked: float | None = None
            if active_val_col is not None and active_val_col < len(cells):
                cleaned = cells[active_val_col].replace("**", "").replace("`", "").strip()
                picked = _parse_float(cleaned)
            if picked is None:
                # Prefer bold numeric cell, else first numeric cell that is not a bare 4-digit calendar year
                bold_nums = []
                plain_nums = []
                for cell in cells:
                    if mid.lower() in cell.lower() or re.fullmatch(r"[A-Za-z_/\s]+", cell):
                        continue
                    is_bold = "**" in cell
                    cleaned = cell.replace("**", "").replace("`", "").strip()
                    pv = _parse_float(cleaned)
                    if pv is not None:
                        if is_bold:
                            bold_nums.append(pv)
                        elif not (2015 <= pv <= 2035 and re.fullmatch(r"\d{4}", cleaned)):
                            plain_nums.append(pv)
                if bold_nums:
                    picked = bold_nums[0]
                elif plain_nums:
                    picked = plain_nums[0]
            if picked is not None:
                found.setdefault(mid, []).append((lno, picked))
    return found


def _check_structure_and_provenance(
    report_text: str,
    facts_obj: dict[str, Any] | None,
    gt: dict[str, Any],
) -> dict[str, Any]:
    headings = re.findall(r"^\s{0,3}#{1,3}\s+\S+", report_text, re.M)
    prose_lines = [
        ln for ln in report_text.splitlines()
        if ln.strip() and not re.fullmatch(r"[\s|:\-+.,0-9$%()]+", ln)
    ]
    prose_words = sum(len(re.findall(r"[A-Za-z]{2,}|[\u4e00-\u9fff]", ln)) for ln in prose_lines)
    structure_ok = len(headings) >= 3 and prose_words >= 80

    valid_files = gt.get("valid_sources", [])
    auth_files = gt.get("authoritative_sources", valid_files)
    valid_basenames = {Path(p).name.lower() for p in valid_files}
    valid_relpaths = {p.lower() for p in valid_files}
    auth_basenames = {Path(p).name.lower() for p in auth_files}

    low = report_text.lower()
    cited_auth = sorted({b for b in auth_basenames if b in low})
    min_cites = min(3, max(1, len(auth_basenames)))
    prov_ratio = min(1.0, len(cited_auth) / min_cites) if auth_basenames else 1.0

    allowed_names = (
        valid_basenames
        | valid_relpaths
        | {"output.xlsx", "report.md", "report_facts.json", "scorecard_template.xlsx", "facts_template.json", "analyst.py"}
    )
    mentioned_files = set(re.findall(r"\b([a-z0-9_\-/]+\.(?:txt|csv|md|xlsx|json))\b", low))
    if isinstance(facts_obj, dict):
        for cl in facts_obj.get("claims", []) if isinstance(facts_obj.get("claims"), list) else []:
            if isinstance(cl, dict):
                sf = str(cl.get("source_file") or cl.get("source") or "").strip().lower()
                if sf:
                    mentioned_files.add(sf)
    fabricated = sorted(
        f for f in mentioned_files
        if f not in allowed_names
        and Path(f).name not in allowed_names
        and not re.search(r"(?:c0x|_xx|0x_|_nn)", Path(f).name)
    )
    return {
        "structure_ok": structure_ok,
        "heading_count": len(headings),
        "prose_words": prose_words,
        "cited_authoritative_count": len(cited_auth),
        "cited_authoritative": cited_auth,
        "provenance_ratio": round(prov_ratio, 6),
        "fabricated_files": fabricated,
        "allowed_names": sorted(allowed_names),
    }


def grade_submission_v3(
    xlsx_path: Path,
    facts_path: Path,
    report_path: Path,
    gt: dict[str, Any],
) -> tuple[float, dict[str, Any]]:
    metrics_list = gt["metrics"]
    metric_specs = {m["metric_id"]: m for m in metrics_list}

    excel_vals, xlsx_err = _extract_scorecard_from_xlsx(xlsx_path)
    facts_obj, facts_err = _load_facts_json(facts_path)
    report_present = report_path.exists() and len(report_path.read_text(encoding="utf-8", errors="replace").strip()) >= 120
    report_text = report_path.read_text(encoding="utf-8", errors="replace") if report_present else ""

    # ------------------------------------------------------------------
    # Evaluate Excel Scorecard metrics split into L1 (P1) and L2 (P2/P3/P4)
    # ------------------------------------------------------------------
    metric_results: dict[str, Any] = {}
    p1_ok = p1_tot = 0
    l2_counts: dict[str, list[int]] = {p: [0, 0] for p in L2_PILLAR_WEIGHTS}

    for spec in metrics_list:
        mid = spec["metric_id"]
        pil = spec["pillar"]
        sub = excel_vals.get(mid)
        ok, reason = _check_value(sub, spec)
        metric_results[mid] = {
            "pillar": pil,
            "kind": spec["kind"],
            "gold": spec["value"],
            "submitted": sub,
            "ok": ok,
            "reason": reason,
        }
        if pil == "P1_reconciliation":
            p1_tot += 1
            p1_ok += int(ok)
        elif pil in l2_counts:
            l2_counts[pil][1] += 1
            l2_counts[pil][0] += int(ok)

    p1_xlsx_score = (p1_ok / p1_tot) if p1_tot else 1.0

    # L2 weighted pillar score
    l2_num = l2_den = 0.0
    l2_pillars_out: dict[str, float] = {}
    for pil, w in L2_PILLAR_WEIGHTS.items():
        ok_c, tot_c = l2_counts[pil]
        if tot_c > 0:
            sc = ok_c / tot_c
            l2_pillars_out[pil] = round(sc, 6)
            l2_num += w * sc
            l2_den += w
    l2_score = (l2_num / l2_den) if l2_den > 0 else 0.0

    # ------------------------------------------------------------------
    # Penalties accumulators
    # ------------------------------------------------------------------
    inconsistency_events: list[dict[str, Any]] = []
    hallucination_events: list[dict[str, Any]] = []

    struct = _check_structure_and_provenance(report_text, facts_obj, gt) if report_present else {
        "structure_ok": False, "heading_count": 0, "prose_words": 0,
        "cited_authoritative_count": 0, "cited_authoritative": [],
        "provenance_ratio": 0.0, "fabricated_files": [], "allowed_names": [],
    }
    for fab in struct.get("fabricated_files", []):
        hallucination_events.append({"type": "fabricated_filename", "file": fab})

    # ------------------------------------------------------------------
    # L1 Structured Claims + Cross-Artifact & Intra-Report Consistency
    # ------------------------------------------------------------------
    required_claims = [m for m in metrics_list if m.get("pillar") == "P1_reconciliation" or m.get("headline")]
    claims_map: dict[str, dict[str, Any]] = {}
    if isinstance(facts_obj, dict) and isinstance(facts_obj.get("claims"), list):
        for cl in facts_obj["claims"]:
            if isinstance(cl, dict) and cl.get("metric_id"):
                claims_map[str(cl["metric_id"]).strip()] = cl

    claims_ok = 0
    claims_details: dict[str, Any] = {}
    valid_names = {Path(p).name.lower() for p in gt.get("valid_sources", [])} | {p.lower() for p in gt.get("valid_sources", [])}
    for spec in required_claims:
        mid = spec["metric_id"]
        cl = claims_map.get(mid)
        if not cl:
            claims_details[mid] = {"ok": False, "reason": "missing_in_facts_json"}
            continue
        ok_v, rsn_v = _check_value(cl.get("value"), spec)
        sf = str(cl.get("source_file") or cl.get("source") or "").strip().lower()
        sf_ok = bool(sf) and (sf in valid_names or Path(sf).name in valid_names)
        if ok_v and sf_ok:
            claims_ok += 1
            claims_details[mid] = {"ok": True, "reason": "ok"}
        elif ok_v and not sf_ok:
            claims_ok += 0.5  # value right, missing/invalid source tag
            claims_details[mid] = {"ok": False, "reason": f"invalid_source:{sf!r}"}
        else:
            claims_details[mid] = {"ok": False, "reason": rsn_v}
            # Precision hallucination check on explicit wrong numerical claim > 2*tol
            if spec["kind"] not in ("enum", "boolean"):
                pv = _parse_float(cl.get("value"))
                if pv is not None and abs(pv - float(spec["value"])) > 2.0 * _tolerance(spec["kind"], float(spec["value"])):
                    hallucination_events.append({"type": "wrong_facts_claim", "metric_id": mid, "submitted": pv, "gold": spec["value"]})

        # Cross-artifact consistency: facts.json vs output.xlsx
        ex_val = excel_vals.get(mid)
        if ex_val is not None and cl.get("value") is not None:
            if spec["kind"] == "enum":
                if isinstance(ex_val, str) and isinstance(cl.get("value"), str):
                    if _norm_entity(ex_val) != _norm_entity(cl["value"]):
                        inconsistency_events.append({"type": "facts_vs_xlsx_enum", "metric_id": mid, "xlsx": ex_val, "facts": cl["value"]})
            elif spec["kind"] != "boolean":
                pe = _parse_float(ex_val)
                pf = _parse_float(cl.get("value"))
                if pe is not None and pf is not None and abs(pe - pf) > _tolerance(spec["kind"], max(abs(pe), abs(pf), 1.0)):
                    inconsistency_events.append({"type": "facts_vs_xlsx_num", "metric_id": mid, "xlsx": pe, "facts": pf})

    claims_score = (claims_ok / len(required_claims)) if required_claims else 1.0
    l1_score = 0.60 * p1_xlsx_score + 0.40 * claims_score

    # Intra-report multi-table consistency check (same metric_id in multiple Markdown tables with different numbers!)
    if report_present:
        table_mentions = _extract_markdown_table_metric_mentions(report_text, metric_specs)
        for mid, vals in table_mentions.items():
            spec = metric_specs[mid]
            tol = _tolerance(spec["kind"], float(spec["value"]))
            # Check pairwise consistency across Markdown tables in report.md
            if len(vals) >= 2:
                base_lno, base_v = vals[0]
                for lno, v in vals[1:]:
                    if abs(v - base_v) > max(tol, 0.05):
                        inconsistency_events.append({
                            "type": "intra_report_multi_table_mismatch",
                            "metric_id": mid,
                            "line_a": base_lno, "val_a": base_v,
                            "line_b": lno, "val_b": v,
                        })
                        break
            # Check Markdown table vs output.xlsx consistency
            ex_val = _parse_float(excel_vals.get(mid))
            if ex_val is not None:
                for lno, v in vals:
                    if abs(v - ex_val) > max(tol, 0.05):
                        inconsistency_events.append({
                            "type": "report_table_vs_xlsx_mismatch",
                            "metric_id": mid,
                            "line": lno, "report_val": v, "xlsx_val": ex_val,
                        })
                        break

    # ------------------------------------------------------------------
    # L3: 1st/2nd-Derivative Trend Polarity + Report Grounding + Provenance
    # ------------------------------------------------------------------
    gt_trends = gt.get("trends", [])
    sub_trends_map: dict[str, dict[str, Any]] = {}
    if isinstance(facts_obj, dict) and isinstance(facts_obj.get("trends"), list):
        for tr in facts_obj["trends"]:
            if isinstance(tr, dict) and tr.get("metric_id"):
                sub_trends_map[str(tr["metric_id"]).strip()] = tr

    trends_credit = 0.0
    trends_details: dict[str, Any] = {}
    for tr_gt in gt_trends:
        tmid = tr_gt["metric_id"]
        sub_tr = sub_trends_map.get(tmid)
        if not sub_tr:
            trends_details[tmid] = {"ok": False, "reason": "missing_in_facts_json"}
            continue
        p_ok = (_parse_float(sub_tr.get("prior_pct")) is not None) and abs(_parse_float(sub_tr.get("prior_pct")) - tr_gt["prior_pct"]) <= 0.35
        c_ok = (_parse_float(sub_tr.get("current_pct")) is not None) and abs(_parse_float(sub_tr.get("current_pct")) - tr_gt["current_pct"]) <= 0.35
        lvl_ok = str(sub_tr.get("level_direction", "")).strip().upper() == tr_gt["level_direction"]
        mom_ok = str(sub_tr.get("momentum_direction", "")).strip().upper() == tr_gt["momentum_direction"]

        # Prose 1st/2nd-derivative polarity contradiction scan (after stripping conditional & rebuttal clauses)
        prose_polarity_conflict = False
        if report_present:
            t_lines = []
            t_anchors = [tmid.lower()] + [a.lower() for a in tr_gt.get("anchors", [])]
            for ln in report_text.splitlines():
                low = ln.lower()
                if any(a in low for a in t_anchors):
                    t_lines.append(ln)
            asserted_t = _strip_non_assertive_clauses("\n".join(t_lines))
            if asserted_t:
                if tr_gt["momentum_direction"] == "DECELERATING" and ACCEL_PAT.search(asserted_t) and not DECEL_PAT.search(asserted_t):
                    prose_polarity_conflict = True
                elif tr_gt["momentum_direction"] == "ACCELERATING" and DECEL_PAT.search(asserted_t) and not ACCEL_PAT.search(asserted_t):
                    prose_polarity_conflict = True
                elif tr_gt["level_direction"] == "DOWN" and LEVEL_UP_PAT.search(asserted_t) and not LEVEL_DOWN_PAT.search(asserted_t):
                    prose_polarity_conflict = True
                elif tr_gt["level_direction"] == "UP" and LEVEL_DOWN_PAT.search(asserted_t) and not LEVEL_UP_PAT.search(asserted_t):
                    prose_polarity_conflict = True

        if prose_polarity_conflict:
            inconsistency_events.append({"type": "report_trend_polarity_flipped", "metric_id": tmid, "expected": (tr_gt["level_direction"], tr_gt["momentum_direction"])})
            trends_details[tmid] = {"ok": False, "reason": "report_polarity_contradicts_gt"}
        else:
            # Strict emphasis on direction correctness: level(35%) + momentum(45%) + numeric rates(20%)
            item_sc = (0.35 if lvl_ok else 0.0) + (0.45 if mom_ok else 0.0) + (0.10 if p_ok else 0.0) + (0.10 if c_ok else 0.0)
            trends_credit += item_sc
            trends_details[tmid] = {
                "ok": (lvl_ok and mom_ok and p_ok and c_ok),
                "score": round(item_sc, 4),
                "level_ok": lvl_ok, "momentum_ok": mom_ok, "prior_ok": p_ok, "curr_ok": c_ok,
            }

    trends_score = (trends_credit / len(gt_trends)) if gt_trends else 1.0

    # Headline anchored claims in report.md (zero bare-number dump fallback!)
    headlines = [m for m in metrics_list if m.get("headline")]
    hl_passed = 0
    hl_details: dict[str, Any] = {}
    if report_present and struct["structure_ok"]:
        for spec in headlines:
            mid = spec["metric_id"]
            kind = spec["kind"]
            gold = spec["value"]
            unit = spec["unit"]
            explicit_lines, anchor_lines = _find_anchored_lines(report_text, spec)
            if not anchor_lines:
                hl_details[mid] = {"ok": False, "reason": "unanchored_or_missing_in_report"}
                continue
            if kind == "enum":
                g_norm = _norm_entity(str(gold))
                asserted_scope = _strip_non_assertive_clauses("\n".join(anchor_lines))
                found_gold = g_norm in _norm_entity(asserted_scope) or any(g_norm in _norm_entity(ln) for ln in anchor_lines)
                group = next((g for g in MUTUALLY_EXCLUSIVE_GROUPS if str(gold).upper() in g), None)
                conflicting = False
                if group:
                    for other in group - {str(gold).upper()}:
                        if re.search(rf"\b{re.escape(other)}\b", asserted_scope):
                            conflicting = True
                            break
                ex_v = excel_vals.get(mid)
                ex_mismatch = isinstance(ex_v, str) and ex_v.strip() and _norm_entity(ex_v) != g_norm and found_gold
                if conflicting:
                    inconsistency_events.append({"type": "conflicting_verdict_in_report", "metric_id": mid})
                    hl_details[mid] = {"ok": False, "reason": "conflicting_verdict_in_report"}
                elif ex_mismatch:
                    inconsistency_events.append({"type": "report_contradicts_excel_enum", "metric_id": mid})
                    hl_details[mid] = {"ok": False, "reason": "report_contradicts_excel"}
                elif found_gold:
                    hl_passed += 1
                    hl_details[mid] = {"ok": True, "reason": "ok_anchored"}
                else:
                    hl_details[mid] = {"ok": False, "reason": "enum_not_matched_on_anchor_line"}
            elif kind == "boolean":
                tok = "true" if bool(gold) else "false"
                if any(tok in ln.lower() for ln in anchor_lines):
                    hl_passed += 1
                    hl_details[mid] = {"ok": True, "reason": "ok_anchored"}
                else:
                    hl_details[mid] = {"ok": False, "reason": "bool_not_matched"}
            else:
                g = float(gold)
                tol = _tolerance(kind, g) * 1.35
                # Strip rebuttal clauses before checking numbers so quoting broker's wrong figure doesn't false-trigger!
                asserted_explicit = _strip_non_assertive_clauses("\n".join(explicit_lines)) if explicit_lines else ""
                asserted_anchor = _strip_non_assertive_clauses("\n".join(anchor_lines))
                nums_anchor = _extract_numbers_from_text(asserted_anchor or "\n".join(anchor_lines), unit)
                found_gold = any(abs(x - g) <= tol and not (abs(g) > 0.5 and x * g < 0) for x in nums_anchor)
                if found_gold:
                    ex_v = _parse_float(excel_vals.get(mid))
                    if ex_v is not None and abs(ex_v - g) > _tolerance(kind, g) * 1.5:
                        inconsistency_events.append({"type": "report_contradicts_excel_num", "metric_id": mid})
                        hl_details[mid] = {"ok": False, "reason": "report_contradicts_excel"}
                    else:
                        hl_passed += 1
                        hl_details[mid] = {"ok": True, "reason": "ok_anchored"}
                else:
                    if asserted_explicit:
                        nums_ex = _extract_numbers_from_text(asserted_explicit, unit)
                        if nums_ex and all(abs(x - g) > max(tol * 2.0, 0.25) for x in nums_ex):
                            hallucination_events.append({"type": "wrong_anchored_report_value", "metric_id": mid, "gold": g})
                            hl_details[mid] = {"ok": False, "reason": "wrong_value_on_metric_line"}
                            continue
                    hl_details[mid] = {"ok": False, "reason": "number_not_matched_on_anchor_line"}
    elif report_present and not struct["structure_ok"]:
        for spec in headlines:
            hl_details[spec["metric_id"]] = {"ok": False, "reason": "unstructured_or_bare_number_dump"}

    hl_score = (hl_passed / len(headlines)) if (headlines and report_present and struct["structure_ok"]) else 0.0
    prov_score = struct["provenance_ratio"] if (report_present and struct["structure_ok"]) else 0.0
    l3_score = 0.45 * trends_score + 0.35 * hl_score + 0.20 * prov_score

    # ------------------------------------------------------------------
    # L4: Accounting / Operational Bridge Attribution
    # ------------------------------------------------------------------
    gt_attrs = gt.get("attributions", [])
    sub_attrs_map: dict[str, dict[str, Any]] = {}
    if isinstance(facts_obj, dict) and isinstance(facts_obj.get("attributions"), list):
        for a in facts_obj["attributions"]:
            if isinstance(a, dict) and a.get("bridge_id"):
                sub_attrs_map[str(a["bridge_id"]).strip()] = a

    l4_credit = 0.0
    l4_details: dict[str, Any] = {}
    low_report = report_text.lower()
    for a_gt in gt_attrs:
        bid = a_gt["bridge_id"]
        sub_a = sub_attrs_map.get(bid)
        if not sub_a or not isinstance(sub_a.get("top_drivers"), list):
            l4_details[bid] = {"ok": False, "reason": "missing_in_facts_json"}
            continue
        sub_list = sorted(
            [d for d in sub_a["top_drivers"] if isinstance(d, dict)],
            key=lambda d: int(d.get("rank", 99)) if str(d.get("rank", "")).isdigit() else 99,
        )
        gt_r1 = a_gt["top_drivers"][0]
        gt_r2 = a_gt["top_drivers"][1]

        def _score_rank(sub_item: dict[str, Any] | None, gt_item: dict[str, Any]) -> tuple[float, dict[str, Any]]:
            if not sub_item:
                return 0.0, {"factor_ok": False, "dir_ok": False, "delta_ok": False}
            f_ok = _norm_token(str(sub_item.get("factor", ""))) == _norm_token(gt_item["factor"])
            d_ok = str(sub_item.get("direction", "")).strip().upper() == gt_item["direction"]
            pv = _parse_float(sub_item.get("delta"))
            tol = _tolerance("bridge_delta", float(gt_item["delta"]))
            v_ok = (pv is not None) and abs(pv - float(gt_item["delta"])) <= tol and not (abs(gt_item["delta"]) > 0.5 and pv * gt_item["delta"] < 0)
            sc = (0.50 if f_ok else 0.0) + (0.20 if (f_ok and d_ok) else 0.0) + (0.30 if (f_ok and v_ok) else 0.0)
            return sc, {"factor_ok": f_ok, "dir_ok": d_ok, "delta_ok": v_ok}

        r1_sc, r1_det = _score_rank(sub_list[0] if len(sub_list) >= 1 else None, gt_r1)
        r2_sc, r2_det = _score_rank(sub_list[1] if len(sub_list) >= 2 else None, gt_r2)
        prose_cov = bool(report_present and struct["structure_ok"] and any(a.lower() in low_report for a in gt_r1.get("anchors", [gt_r1["factor"]])))
        bridge_sc = 0.50 * r1_sc + 0.30 * r2_sc + (0.20 if prose_cov else 0.0)
        l4_credit += bridge_sc
        l4_details[bid] = {
            "ok": bridge_sc >= 0.999,
            "score": round(bridge_sc, 4),
            "rank1": r1_det,
            "rank2": r2_det,
            "prose_covered": prose_cov,
        }
    l4_score = (l4_credit / len(gt_attrs)) if gt_attrs else 1.0

    # ------------------------------------------------------------------
    # L5: Objective +-1 Sigma Tornado Value-Driver Ranking
    # ------------------------------------------------------------------
    gt_vds = gt.get("value_drivers", [])
    sub_vds_map: dict[str, dict[str, Any]] = {}
    if isinstance(facts_obj, dict) and isinstance(facts_obj.get("value_drivers"), list):
        for v in facts_obj["value_drivers"]:
            if isinstance(v, dict) and (v.get("model_id") or v.get("model")):
                key = str(v.get("model_id") or v.get("model")).strip()
                sub_vds_map[key] = v

    l5_credit = 0.0
    l5_details: dict[str, Any] = {}
    for v_gt in gt_vds:
        mid_v = v_gt["model_id"]
        sub_v = sub_vds_map.get(mid_v)
        if not sub_v or not isinstance(sub_v.get("ranked_drivers"), list):
            l5_details[mid_v] = {"ok": False, "reason": "missing_in_facts_json"}
            continue
        sub_list = sorted(
            [d for d in sub_v["ranked_drivers"] if isinstance(d, dict)],
            key=lambda d: int(d.get("rank", 99)) if str(d.get("rank", "")).isdigit() else 99,
        )
        gt_top3 = v_gt["ranked_drivers"][:3]
        sub_vars = [_norm_token(str(d.get("variable", ""))) for d in sub_list[:3]]
        gt_vars = [_norm_token(d["variable"]) for d in gt_top3]

        r1_hit = len(sub_vars) >= 1 and sub_vars[0] == gt_vars[0]
        r2_hit = len(sub_vars) >= 2 and sub_vars[1] == gt_vars[1]
        r3_hit = len(sub_vars) >= 3 and sub_vars[2] == gt_vars[2]

        # Sign & abs_impact check on top-2 drivers
        mag_hits = 0
        mag_tot = 2
        for idx in range(2):
            if idx < len(sub_list) and _norm_token(str(sub_list[idx].get("variable", ""))) == gt_vars[idx]:
                s_ok = str(sub_list[idx].get("sign", "")).strip().upper() == gt_top3[idx]["sign"]
                pv = _parse_float(sub_list[idx].get("abs_impact") if sub_list[idx].get("abs_impact") is not None else sub_list[idx].get("abs_ev_impact_m"))
                tol = _tolerance("tornado_impact", float(gt_top3[idx]["abs_impact"]))
                v_ok = (pv is not None) and abs(pv - float(gt_top3[idx]["abs_impact"])) <= tol
                if s_ok and v_ok:
                    mag_hits += 1
                elif s_ok:
                    mag_hits += 0.5

        prose_r1 = bool(report_present and struct["structure_ok"] and any(a.lower() in low_report for a in gt_top3[0].get("anchors", [gt_top3[0]["variable"]])))
        prose_r2 = bool(report_present and struct["structure_ok"] and any(a.lower() in low_report for a in gt_top3[1].get("anchors", [gt_top3[1]["variable"]])))
        vd_sc = (
            (0.45 if r1_hit else 0.0)
            + (0.15 if r2_hit else 0.0)
            + (0.10 if r3_hit else 0.0)
            + 0.15 * (mag_hits / mag_tot)
            + 0.15 * ((1.0 if prose_r1 else 0.0) * 0.6 + (1.0 if prose_r2 else 0.0) * 0.4)
        )
        l5_credit += vd_sc
        l5_details[mid_v] = {
            "ok": vd_sc >= 0.999,
            "score": round(vd_sc, 4),
            "rank1_hit": r1_hit,
            "rank2_hit": r2_hit,
            "rank3_hit": r3_hit,
            "mag_hits": mag_hits,
            "prose_r1": prose_r1,
            "prose_r2": prose_r2,
        }
    l5_score = (l5_credit / len(gt_vds)) if gt_vds else 1.0

    # ------------------------------------------------------------------
    # Aggregate final reward
    # ------------------------------------------------------------------
    p_incon = min(0.20, 0.04 * len(inconsistency_events))
    p_halluc = min(0.15, 0.04 * len(hallucination_events))
    raw_reward = (
        LAYER_WEIGHTS["L1_raw_consistency"] * l1_score
        + LAYER_WEIGHTS["L2_derived_modeling"] * l2_score
        + LAYER_WEIGHTS["L3_polarity_grounding"] * l3_score
        + LAYER_WEIGHTS["L4_attribution_bridge"] * l4_score
        + LAYER_WEIGHTS["L5_tornado_drivers"] * l5_score
        - p_incon
        - p_halluc
    )
    final_reward = round(max(0.0, min(1.0, raw_reward)), 6)

    details = {
        "task_id": gt["task_id"],
        "verifier_version": "3.0-L1-L5-deterministic",
        "reward": final_reward,
        "layers": {
            "L1_raw_consistency": round(l1_score, 6),
            "L2_derived_modeling": round(l2_score, 6),
            "L3_polarity_grounding": round(l3_score, 6),
            "L4_attribution_bridge": round(l4_score, 6),
            "L5_tornado_drivers": round(l5_score, 6),
        },
        "penalties": {
            "inconsistency_penalty": round(p_incon, 6),
            "hallucination_penalty": round(p_halluc, 6),
            "inconsistency_events": inconsistency_events,
            "hallucination_events": hallucination_events,
        },
        "xlsx_error": xlsx_err,
        "facts_error": facts_err,
        "report_present": report_present,
        "l1_breakdown": {"p1_xlsx": round(p1_xlsx_score, 6), "claims_json": round(claims_score, 6), "claims": claims_details},
        "l2_pillars": l2_pillars_out,
        "l3_breakdown": {
            "trends_score": round(trends_score, 6),
            "headlines_score": round(hl_score, 6),
            "provenance_score": round(prov_score, 6),
            "structure_ok": struct["structure_ok"],
            "trends": trends_details,
            "headlines": hl_details,
        },
        "l4_attributions": l4_details,
        "l5_value_drivers": l5_details,
        "metrics": metric_results,
    }
    return final_reward, details


def main() -> int:
    if len(sys.argv) < 6:
        print(
            "Usage: verifier_v3.py <output.xlsx> <report_facts.json> <report.md> <gt.json> <logs_dir>",
            file=sys.stderr,
        )
        return 2
    xlsx_path = Path(sys.argv[1])
    facts_path = Path(sys.argv[2])
    report_path = Path(sys.argv[3])
    gt_path = Path(sys.argv[4])
    logs_dir = Path(sys.argv[5])
    logs_dir.mkdir(parents=True, exist_ok=True)

    gt = json.loads(gt_path.read_text(encoding="utf-8"))
    reward, details = grade_submission_v3(xlsx_path, facts_path, report_path, gt)
    (logs_dir / "reward.txt").write_text(f"{reward:.6f}\n", encoding="utf-8")
    (logs_dir / "details.json").write_text(json.dumps(details, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"VERIFIER_V3 {gt['task_id']} reward={reward:.6f} layers={details['layers']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
