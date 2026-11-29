"""Hardened v2.0 Zero-Preference, Length-Invariant, Pure-GT Verifier for secana_hard.

Fixes all 3 empirical verifier defects discovered during the secana20 4-model pilot:
  1. Kills the unlabeled-number-dump loophole (audit_report.py -> report_score=0.0):
     removes whole-body bare-number fallback; requires every headline claim to be
     context-anchored on the same line/row/sentence as its metric_id or domain anchor,
     plus genuine report structure & valid data-room filename provenance (without
     brittle exact-set citation bias!).
  2. Eliminates GPT-6.2-Sol false-positive contradiction on policy threshold clauses:
     distinguishes asserted verdicts from conditional rule explanations ("if >= 15%").
  3. Eliminates GLM-5.3 trailing-punctuation false negative on company names:
     normalizes trailing punctuation and corporate suffix periods ("Corp." == "Corp").

Weights:
  - 70% /work/output.xlsx (4-pillar semantic metric scorecard)
  - 30% /work/report.md   (24% anchored headline GT claims + 6% valid source provenance)
  - Minus objective penalties for cross-artifact / internal contradictions or fabricated filenames.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
import re
import sys
from typing import Any

from xlsx_io import read_xlsx


PILLAR_WEIGHTS = {
    "P1_reconciliation": 0.25,
    "P2_forensics_ops": 0.25,
    "P3_valuation_credit": 0.35,
    "P4_diagnostics": 0.15,
}

MUTUALLY_EXCLUSIVE_GROUPS = [
    {"OVERWEIGHT", "NEUTRAL", "UNDERWEIGHT"},
    {"DISCOUNT_TO_PEERS", "PREMIUM_TO_PEERS"},
    {"COVENANT_BREACH", "COVENANT_COMPLIANT"},
    {"DISCOUNT_OVER_15PCT", "FAIRLY_VALUED", "PREMIUM_OVER_15PCT"},
    {"ACCRETIVE", "DILUTIVE"},
    {"ASYMMETRIC_LONG", "BALANCED", "ASYMMETRIC_SHORT"},
    {"STRUCTURAL_SHORTAGE", "BALANCED_MARKET", "STRUCTURAL_OVERSUPPLY"},
]

CONDITIONAL_CLAUSE_RE = re.compile(
    r"(\bif\b|\bwhen\b|\bwhereas\b|\botherwise\b|\bthreshold\b|\bpolicy\b|\bcriteria\b|"
    r"\brule\b|\bdefined as\b|\bbetween\b|\bbelow\b|\babove\b|>=|<=|≥|≤)",
    re.I,
)


def _norm_entity(s: str) -> str:
    t = s.strip().casefold()
    t = re.sub(r"\bl\.l\.c\.?\b", "llc", t)
    t = re.sub(r"[.,;:]+", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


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
        s = re.sub(r"\s*(%|bps|x|days|months|million|mn|m|thousand|k|t|mt|gwh|msqm)$", "", s, flags=re.I)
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
        header_idx = None
        mid_col = None
        val_col = None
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


def _find_anchored_lines(report_text: str, spec: dict[str, Any]) -> tuple[list[str], list[str]]:
    """Return (explicit_id_lines, semantic_anchor_lines)."""
    mid = spec["metric_id"].lower()
    anchors = [a.lower() for a in spec.get("anchors", []) if a]
    label_words = [w for w in re.findall(r"[a-z0-9]+", spec["label"].lower()) if len(w) >= 4]
    explicit: list[str] = []
    semantic: list[str] = []
    for line in report_text.splitlines():
        low = line.lower()
        if mid in low:
            explicit.append(line)
            semantic.append(line)
        elif anchors and any(a in low for a in anchors):
            semantic.append(line)
        elif len(label_words) >= 3 and sum(1 for w in label_words if w in low) >= min(3, len(label_words)):
            semantic.append(line)
    return explicit, semantic


def _strip_conditional_clauses(text: str) -> str:
    """Remove parenthesized option lists and conditional policy threshold clauses."""
    cleaned = re.sub(r"\([A-Z0-9_]+(?:/[A-Z0-9_]+)+\)", "", text)
    # Remove parenthetical explanations that define policy thresholds (e.g. "(policy: OVERWEIGHT if >= 15%...)")
    cleaned = re.sub(r"\([^)]*(?:if|when|>=|<=|threshold|policy|otherwise)[^)]*\)", "", cleaned, flags=re.I)
    kept = []
    for part in re.split(r"[.;\n]+", cleaned):
        if not part.strip():
            continue
        if CONDITIONAL_CLAUSE_RE.search(part):
            continue
        kept.append(part)
    return "\n".join(kept)


def _check_report_structure_and_provenance(
    text: str,
    gt: dict[str, Any],
) -> dict[str, Any]:
    headings = re.findall(r"^\s{0,3}#{1,3}\s+\S+", text, re.M)
    # Count prose words excluding pure numeric/punctuation lines
    prose_lines = [
        ln for ln in text.splitlines()
        if ln.strip() and not re.fullmatch(r"[\s|:\-+.,0-9$%()]+", ln)
    ]
    prose_words = sum(len(re.findall(r"[A-Za-z]{2,}|[\u4e00-\u9fff]", ln)) for ln in prose_lines)
    structure_ok = len(headings) >= 3 and prose_words >= 80

    valid_files = gt.get("valid_sources", [])
    auth_files = gt.get("authoritative_sources", valid_files)
    valid_basenames = {Path(p).name.lower() for p in valid_files}
    valid_relpaths = {p.lower() for p in valid_files}
    auth_basenames = {Path(p).name.lower() for p in auth_files}

    low = text.lower()
    cited_auth = sorted({b for b in auth_basenames if b in low})
    min_cites = min(3, max(1, len(auth_basenames)))
    prov_ratio = min(1.0, len(cited_auth) / min_cites) if auth_basenames else 1.0

    # Detect fabricated filenames (tokens ending in .txt/.csv/.md/.xlsx not in valid_sources or outputs)
    allowed_names = valid_basenames | valid_relpaths | {"output.xlsx", "report.md", "scorecard_template.xlsx", "analyst.py"}
    mentioned_files = set(re.findall(r"\b([a-z0-9_\-/]+\.(?:txt|csv|md|xlsx))\b", low))
    fabricated = sorted(
        f for f in mentioned_files
        if f not in allowed_names and Path(f).name not in allowed_names
    )
    return {
        "structure_ok": structure_ok,
        "heading_count": len(headings),
        "prose_words": prose_words,
        "cited_authoritative_count": len(cited_auth),
        "cited_authoritative": cited_auth,
        "provenance_ratio": round(prov_ratio, 6),
        "fabricated_files": fabricated,
    }


def _verify_report_grounding(
    report_path: Path,
    gt: dict[str, Any],
    excel_values: dict[str, Any],
) -> dict[str, Any]:
    if not report_path.exists():
        return {
            "present": False, "structure_ok": False, "grounding_ratio": 0.0,
            "provenance_ratio": 0.0, "contradictions": 0, "fabricated_files": [],
            "details": {}, "error": "missing_report_md",
        }
    text = report_path.read_text(encoding="utf-8", errors="replace")
    if len(text.strip()) < 120:
        return {
            "present": False, "structure_ok": False, "grounding_ratio": 0.0,
            "provenance_ratio": 0.0, "contradictions": 0, "fabricated_files": [],
            "details": {}, "error": "report_too_short",
        }

    struct = _check_report_structure_and_provenance(text, gt)
    headlines = [m for m in gt["metrics"] if m.get("headline")]
    if not headlines:
        return {
            "present": True, **struct, "grounding_ratio": 1.0 if struct["structure_ok"] else 0.0,
            "contradictions": 0, "details": {},
        }

    passed = 0
    contradictions = 0
    details: dict[str, Any] = {}

    for spec in headlines:
        mid = spec["metric_id"]
        kind = spec["kind"]
        gold = spec["value"]
        unit = spec["unit"]
        explicit_lines, anchor_lines = _find_anchored_lines(text, spec)

        # NO whole-body unlabelled fallback! Must appear on a context-anchored line.
        if not anchor_lines:
            details[mid] = {"ok": False, "reason": "unanchored_or_missing_in_report"}
            continue

        if kind == "enum":
            g_norm = _norm_entity(str(gold))
            # Check whether normalized entity/enum appears on any anchored line
            found_gold = any(g_norm in _norm_entity(ln) for ln in anchor_lines)
            group = next((g for g in MUTUALLY_EXCLUSIVE_GROUPS if str(gold).upper() in g), None)
            conflicting = False
            if group:
                others = group - {str(gold).upper()}
                asserted_scope = _strip_conditional_clauses("\n".join(anchor_lines))
                for other in others:
                    if re.search(rf"\b{re.escape(other)}\b", asserted_scope):
                        conflicting = True
                        break
            ex_v = excel_values.get(mid)
            ex_mismatch = isinstance(ex_v, str) and ex_v.strip() and _norm_entity(ex_v) != g_norm and found_gold
            if conflicting:
                contradictions += 1
                details[mid] = {"ok": False, "reason": "conflicting_verdict_in_report"}
            elif ex_mismatch:
                contradictions += 1
                details[mid] = {"ok": False, "reason": "report_contradicts_excel"}
            elif found_gold:
                passed += 1
                details[mid] = {"ok": True, "reason": "ok_anchored"}
            else:
                if explicit_lines:
                    contradictions += 1
                    details[mid] = {"ok": False, "reason": "wrong_enum_on_metric_line"}
                else:
                    details[mid] = {"ok": False, "reason": "headline_enum_missing_on_anchor_line"}
            continue

        # Numeric headline verification strictly on anchored lines
        g = float(gold)
        prose_tol = max(0.15, _tolerance(kind, g) * 1.25)

        if explicit_lines:
            per_line = []
            for ln in explicit_lines:
                lnums = _extract_numbers_from_text(ln, unit)
                lhit = any(abs(v - g) <= prose_tol and (abs(g) <= 0.5 or v * g >= 0) for v in lnums)
                per_line.append((lhit, bool(lnums)))
            if any((not hit and has_nums) for hit, has_nums in per_line):
                contradictions += 1
                details[mid] = {"ok": False, "reason": "contradictory_value_on_metric_line"}
            elif any(hit for hit, _ in per_line):
                ex_num = _parse_float(excel_values.get(mid))
                if ex_num is not None and abs(ex_num - g) > _tolerance(kind, g):
                    contradictions += 1
                    details[mid] = {"ok": False, "reason": "report_contradicts_excel"}
                else:
                    passed += 1
                    details[mid] = {"ok": True, "reason": "ok_anchored"}
            else:
                details[mid] = {"ok": False, "reason": "headline_number_missing_on_metric_line"}
        else:
            lnums = _extract_numbers_from_text("\n".join(anchor_lines), unit)
            if any(abs(v - g) <= prose_tol and (abs(g) <= 0.5 or v * g >= 0) for v in lnums):
                ex_num = _parse_float(excel_values.get(mid))
                if ex_num is not None and abs(ex_num - g) > _tolerance(kind, g):
                    contradictions += 1
                    details[mid] = {"ok": False, "reason": "report_contradicts_excel"}
                else:
                    passed += 1
                    details[mid] = {"ok": True, "reason": "ok_semantic_anchor"}
            else:
                details[mid] = {"ok": False, "reason": "headline_number_missing_on_anchor_line"}

    raw_grounding = passed / len(headlines)
    # Gate report grounding on genuine narrative structure (kills bare-number/table-only dumps)
    eff_grounding = raw_grounding if struct["structure_ok"] else 0.0
    eff_prov = struct["provenance_ratio"] if struct["structure_ok"] else 0.0
    return {
        "present": True,
        **struct,
        "raw_grounding_ratio": round(raw_grounding, 6),
        "grounding_ratio": round(eff_grounding, 6),
        "effective_provenance_ratio": round(eff_prov, 6),
        "passed": passed,
        "total": len(headlines),
        "contradictions": contradictions,
        "details": details,
    }


def grade_submission(
    xlsx_path: Path,
    report_path: Path,
    gt: dict[str, Any],
) -> tuple[float, dict[str, Any]]:
    metrics: list[dict[str, Any]] = gt["metrics"]
    excel_vals, xlsx_err = _extract_scorecard_from_xlsx(xlsx_path)

    pillar_hits: dict[str, list[bool]] = {}
    metric_results: dict[str, Any] = {}
    for spec in metrics:
        mid = spec["metric_id"]
        sub = excel_vals.get(mid)
        ok, reason = _check_value(sub, spec) if xlsx_err is None else (False, xlsx_err)
        pillar_hits.setdefault(spec["pillar"], []).append(ok)
        metric_results[mid] = {
            "pillar": spec["pillar"],
            "expected": spec["value"],
            "submitted": sub,
            "ok": ok,
            "reason": reason,
        }

    active_weight = sum(PILLAR_WEIGHTS.get(p, 0.0) for p in pillar_hits)
    pillar_scores: dict[str, float] = {}
    excel_score = 0.0
    for p, hits in pillar_hits.items():
        ps = sum(1 for h in hits if h) / len(hits)
        pillar_scores[p] = round(ps, 6)
        w = PILLAR_WEIGHTS.get(p, 0.0) / active_weight if active_weight > 0 else 0.0
        excel_score += w * ps

    rep = _verify_report_grounding(report_path, gt, excel_vals)
    report_score = round(0.80 * rep["grounding_ratio"] + 0.20 * rep.get("effective_provenance_ratio", 0.0), 6)

    contra_pen = min(0.25, 0.05 * rep["contradictions"])
    fab_pen = min(0.15, 0.05 * len(rep.get("fabricated_files", [])))
    penalty = contra_pen + fab_pen

    if xlsx_err is not None and not rep["present"]:
        final = 0.0
    else:
        final = max(0.0, round(0.70 * excel_score + 0.30 * report_score - penalty, 6))

    summary = {
        "task_id": gt.get("task_id"),
        "archetype": gt.get("archetype"),
        "reward": final,
        "excel_score": round(excel_score, 6),
        "report_score": report_score,
        "contradiction_penalty": round(contra_pen, 6),
        "fabrication_penalty": round(fab_pen, 6),
        "xlsx_error": xlsx_err,
        "pillar_scores": pillar_scores,
        "metrics_passed": sum(1 for r in metric_results.values() if r["ok"]),
        "metrics_total": len(metrics),
        "report_grounding": rep,
        "metrics": metric_results,
    }
    return final, summary


def main() -> None:
    if len(sys.argv) != 5:
        print("Usage: verifier.py <output.xlsx> <report.md> <gt.json> <logs_dir>", file=sys.stderr)
        sys.exit(2)
    xlsx_path, report_path, gt_path, logs_dir = [Path(a) for a in sys.argv[1:5]]
    gt = json.loads(gt_path.read_text(encoding="utf-8"))
    score, details = grade_submission(xlsx_path, report_path, gt)
    logs_dir.mkdir(parents=True, exist_ok=True)
    (logs_dir / "reward.txt").write_text(f"{score:.6f}\n", encoding="utf-8")
    (logs_dir / "details.json").write_text(json.dumps(details, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
