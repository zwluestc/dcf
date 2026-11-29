"""Zero-Preference, Length-Invariant, Pure-GT Verifier for secana_eval Harbor tasks.

Grades ONLY factual & analytical Ground Truth accuracy across BOTH deliverables:
  - /work/output.xlsx  (80% weight: 4-pillar semantic metric scorecard)
  - /work/report.md    (20% weight: headline GT grounding + cross-artifact consistency)

Zero LLM-as-a-Judge calls, zero verbosity/style rubrics, zero citation-set
exact-match bias, zero row/coordinate rigidity.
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
]


def _tolerance(kind: str, gold: float) -> float:
    ag = abs(gold)
    if kind == "raw_accounting":
        return max(0.05, 0.0015 * ag)
    if kind == "bridge_ltm":
        return max(0.08, 0.0030 * ag)
    if kind == "derived_ratio":
        return max(0.05, 0.0050 * ag)
    if kind == "valuation_dcf":
        return max(0.10, 0.0100 * ag)
    if kind == "rate_pct":
        return 0.06
    if kind == "rate_bps":
        return 3.0
    if kind == "integer_count":
        return 0.5
    return max(0.05, 0.005 * ag)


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
        s = re.sub(r"^(USD|EUR|\$)\s*", "", s, flags=re.I)
        s = re.sub(r"\s*(%|bps|x|days|months|million|m|k)$", "", s, flags=re.I)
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
        ok = submitted.strip().casefold() == str(gold).strip().casefold()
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

    # Locate Scorecard sheet semantically (by header containing metric_id, preferring "Scorecard")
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
    """Extract candidate numeric values from prose/tables, handling $B->M scaling and negative parens."""
    nums: list[float] = []
    # Match optional sign or parens, number with optional commas/decimals, and optional unit suffix
    pat = re.compile(
        r"(?P<paren>\(\s*)?"
        r"(?P<sign>[+\u2212-])?\s*(?:USD|EUR|\$)?\s*"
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
        # If prose writes "$1.25 billion" while expected unit is USD_M -> also register 1250.0
        if unit == "USD_M" and suf in ("billion", "bn", "b"):
            nums.append(v * 1000.0)
        elif unit == "USD_M" and suf in ("thousand", "k"):
            nums.append(v / 1000.0)
    return nums


def _find_metric_specific_lines(report_text: str, spec: dict[str, Any]) -> list[str]:
    mid = spec["metric_id"]
    label_words = [w for w in re.findall(r"[A-Za-z0-9]+", spec["label"].lower()) if len(w) >= 4]
    matched = []
    for line in report_text.splitlines():
        low = line.lower()
        if mid.lower() in low:
            matched.append(line)
        elif len(label_words) >= 3 and sum(1 for w in label_words[:5] if w in low) >= min(3, len(label_words)):
            matched.append(line)
    return matched


def _verify_report_grounding(
    report_path: Path,
    gt_metrics: list[dict[str, Any]],
    excel_values: dict[str, Any],
) -> dict[str, Any]:
    if not report_path.exists():
        return {"present": False, "grounding_ratio": 0.0, "contradictions": 0, "details": {}, "error": "missing_report_md"}
    text = report_path.read_text(encoding="utf-8", errors="replace")
    if len(text.strip()) < 120:
        return {"present": False, "grounding_ratio": 0.0, "contradictions": 0, "details": {}, "error": "report_too_short"}

    headlines = [m for m in gt_metrics if m.get("headline")]
    if not headlines:
        return {"present": True, "grounding_ratio": 1.0, "contradictions": 0, "details": {}}

    passed = 0
    contradictions = 0
    details: dict[str, Any] = {}

    for spec in headlines:
        mid = spec["metric_id"]
        kind = spec["kind"]
        gold = spec["value"]
        unit = spec["unit"]
        spec_lines = _find_metric_specific_lines(text, spec)

        if kind == "enum":
            g_str = str(gold).strip()
            found_gold = bool(re.search(re.escape(g_str), text, re.I))
            # Check for contradictory mutually exclusive enum on metric-specific lines or bold verdicts
            group = next((g for g in MUTUALLY_EXCLUSIVE_GROUPS if g_str.upper() in g), None)
            conflicting = False
            if group:
                others = group - {g_str.upper()}
                # Strip parenthesized slash-delimited option lists like (OVERWEIGHT/NEUTRAL/UNDERWEIGHT)
                raw_scope = "\n".join(spec_lines) if spec_lines else "\n".join(
                    re.findall(r"\*\*([A-Z0-9_]{4,})\*\*", text)
                )
                check_scope = re.sub(r"\([A-Z0-9_]+(?:/[A-Z0-9_]+)+\)", "", raw_scope)
                for other in others:
                    if re.search(rf"\b{re.escape(other)}\b", check_scope):
                        conflicting = True
                        break
            # Cross-artifact check against Excel
            ex_v = excel_values.get(mid)
            ex_mismatch = isinstance(ex_v, str) and ex_v.strip() and ex_v.strip().casefold() != g_str.casefold() and found_gold
            if conflicting:
                contradictions += 1
                details[mid] = {"ok": False, "reason": "conflicting_verdict_in_report"}
            elif found_gold and not ex_mismatch:
                passed += 1
                details[mid] = {"ok": True, "reason": "ok"}
            elif ex_mismatch:
                contradictions += 1
                details[mid] = {"ok": False, "reason": "report_contradicts_excel"}
            else:
                details[mid] = {"ok": False, "reason": "headline_enum_missing_in_report"}
            continue

        # Numeric headline verification
        g = float(gold)
        # Allow slightly wider display-rounding tolerance in prose (e.g., 1-2 decimal places)
        prose_tol = max(0.15, _tolerance(kind, g) * 1.25)

        # Prefer metric-specific lines if the report explicitly labels this metric (enables exact contradiction detection!)
        explicit_id_lines = [ln for ln in spec_lines if mid.lower() in ln.lower()]
        if explicit_id_lines:
            per_line_hits = []
            for ln in explicit_id_lines:
                lnums = _extract_numbers_from_text(ln, unit)
                lhit = any(abs(v - g) <= prose_tol and (abs(g) <= 0.5 or v * g >= 0) for v in lnums)
                per_line_hits.append((lhit, bool(lnums)))
            # Every explicit metric_id line that states a number must agree with GT (anti-shotgunning / self-consistency!)
            has_bad_line = any((not hit and has_nums) for hit, has_nums in per_line_hits)
            any_good_line = any(hit for hit, _ in per_line_hits)
            if has_bad_line:
                contradictions += 1
                details[mid] = {"ok": False, "reason": "contradictory_value_on_metric_line"}
            elif any_good_line:
                ex_num = _parse_float(excel_values.get(mid))
                if ex_num is not None and abs(ex_num - g) > _tolerance(kind, g):
                    contradictions += 1
                    details[mid] = {"ok": False, "reason": "report_contradicts_excel"}
                else:
                    passed += 1
                    details[mid] = {"ok": True, "reason": "ok_anchored"}
            else:
                details[mid] = {"ok": False, "reason": "headline_number_missing_in_report"}
        elif spec_lines:
            line_nums = _extract_numbers_from_text("\n".join(spec_lines), unit)
            hit_gold = any(abs(v - g) <= prose_tol and (abs(g) <= 0.5 or v * g >= 0) for v in line_nums)
            if hit_gold:
                ex_num = _parse_float(excel_values.get(mid))
                if ex_num is not None and abs(ex_num - g) > _tolerance(kind, g):
                    contradictions += 1
                    details[mid] = {"ok": False, "reason": "report_contradicts_excel"}
                else:
                    passed += 1
                    details[mid] = {"ok": True, "reason": "ok_anchored"}
            else:
                all_nums = _extract_numbers_from_text(text, unit)
                if any(abs(v - g) <= prose_tol and (abs(g) <= 0.5 or v * g >= 0) for v in all_nums):
                    passed += 1
                    details[mid] = {"ok": True, "reason": "ok_body"}
                else:
                    details[mid] = {"ok": False, "reason": "headline_number_missing_in_report"}
        else:
            all_nums = _extract_numbers_from_text(text, unit)
            if any(abs(v - g) <= prose_tol and (abs(g) <= 0.5 or v * g >= 0) for v in all_nums):
                passed += 1
                details[mid] = {"ok": True, "reason": "ok_body"}
            else:
                details[mid] = {"ok": False, "reason": "headline_number_missing_in_report"}

    return {
        "present": True,
        "grounding_ratio": passed / len(headlines),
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
    """Grade (output.xlsx, report.md) strictly on GT accuracy & cross-artifact consistency."""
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

    # Weighted 4-pillar Excel GT accuracy
    active_weight = sum(PILLAR_WEIGHTS.get(p, 0.0) for p in pillar_hits)
    pillar_scores: dict[str, float] = {}
    excel_score = 0.0
    for p, hits in pillar_hits.items():
        ps = sum(1 for h in hits if h) / len(hits)
        pillar_scores[p] = round(ps, 6)
        w = PILLAR_WEIGHTS.get(p, 0.0) / active_weight if active_weight > 0 else 0.0
        excel_score += w * ps

    # Report grounding & cross-artifact consistency
    rep = _verify_report_grounding(report_path, metrics, excel_vals)
    report_score = rep["grounding_ratio"]

    # Contradiction penalty: each explicit contradiction between report & Excel or within verdict costs 0.05
    penalty = min(0.25, 0.05 * rep["contradictions"])

    if xlsx_err is not None and not rep["present"]:
        final = 0.0
    else:
        final = max(0.0, round(0.80 * excel_score + 0.20 * report_score - penalty, 6))

    summary = {
        "task_id": gt.get("task_id"),
        "archetype": gt.get("archetype"),
        "reward": final,
        "excel_score": round(excel_score, 6),
        "report_score": round(report_score, 6),
        "contradiction_penalty": round(penalty, 6),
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
