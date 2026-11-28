"""Comprehensive 10-check-per-task automated acceptance & Judge Meta-Evaluation suite.

Verifies for EVERY task in secana_eval/:
  1. oracle_concise            == 1.0000 (standard concise report + Excel)
  2. public_reconstruct        == 1.0000 (Path B solver reading ONLY raw Data Room)
  3. oracle_verbose_3x         == 1.0000 AND |verbose - concise| == 0.0 (ZERO length bias proof!)
  4. shuffled_excel_alt_layout == 1.0000 (reordered rows + extra sheets -> zero layout rigidity!)
  5. verbose_wrong             <  0.40   (3x polished Wall Street fluff + subtle errors crushed!)
  6. domain_trap_perturbation  <  0.85   (missing recast / ASC 842 leases / Non-GAAP trap)
  7. report_contradicts_excel  <  0.90   (perfect Excel, contradicting report.md triggers penalty)
  8. missing_report_excel_only <= 0.80   (omitting report.md fails 20% report grounding)
  9. missing_excel_report_only <= 0.20   (omitting output.xlsx fails 80% scorecard)
 10. empty_submission          == 0.0000 (missing both files)
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import random
import re
import tempfile
from typing import Any

from public_solver import solve_public_dataroom
from verifier import MUTUALLY_EXCLUSIVE_GROUPS, grade_submission
from xlsx_io import read_xlsx, write_xlsx


VERBOSE_BOILERPLATE = """
### Extended Industry Context & Macro Commentary (Zero-Information Length Padding)
Global capital markets continue to digest evolving macroeconomic conditions across enterprise demand cycles, interest-rate normalization, supply-chain localization, and capital discipline frameworks. Institutional allocators evaluating public equities in this sub-sector weigh secular digitization tailwinds against cyclical budget scrutiny, customer procurement elongation, competitive pricing discipline, and balance sheet optionality. Across recent earnings seasons, management teams have emphasized operational execution, disciplined operating expense management, go-to-market productivity, and prudent working capital oversight while preserving liquidity buffers across market regimes. Strategic priorities frequently encompass modular platform adoption, cross-selling across existing enterprise cohorts, disciplined M&A integration playbooks, and long-term return on invested capital compounding. Furthermore, sell-side consensus commentary highlights the importance of monitoring quarterly order cadence, renewal seasonality, gross margin mix shifts, capital intensity normalization, and credit market refinancing windows over the medium term.
"""


def _flip_enum(val: str) -> str:
    up = val.upper()
    for g in MUTUALLY_EXCLUSIVE_GROUPS:
        if up in g:
            others = sorted(g - {up})
            return others[0]
    return "WRONG_ENTITY_NAME"


def _mutate_xlsx(src: Path, dst: Path, mutate_fn) -> None:
    sheets = read_xlsx(src, recalc_if_needed=False)
    rows = sheets["Scorecard"]
    new_rows = [rows[0]]
    for r in rows[1:]:
        nr = list(r)
        if len(nr) >= 5 and nr[0]:
            nr[4] = mutate_fn(str(nr[0]), str(nr[1]), str(nr[3]), nr[4])
        new_rows.append(nr)
    write_xlsx(dst, [("Scorecard", new_rows)])


def _shuffle_xlsx_layout(src: Path, dst: Path) -> None:
    sheets = read_xlsx(src, recalc_if_needed=False)
    rows = sheets["Scorecard"]
    body = list(rows[1:])
    random.Random(42).shuffle(body)
    # Rename sheet and add extra helper tabs to verify zero coordinate/sheet-name rigidity
    write_xlsx(
        dst,
        [
            ("Notes_Helper", [["Author", "Alternative Layout"], ["Check", "Pass"]]),
            ("Model_Output_Summary", [rows[0]] + body),
        ],
    )


def run_acceptance(dataset_dir: Path, save_path: Path | None = None) -> dict[str, Any]:
    task_dirs = sorted(p for p in dataset_dir.iterdir() if p.is_dir() and (p / "task.toml").exists())
    if not task_dirs:
        raise SystemExit(f"No Harbor tasks found under {dataset_dir}")

    results = []
    total_checks = 0
    for tdir in task_dirs:
        gt = json.loads((tdir / "tests" / "gt.json").read_text(encoding="utf-8"))
        ref_xlsx = tdir / "solution" / "reference.xlsx"
        ref_md = tdir / "solution" / "reference_report.md"
        ref_text = ref_md.read_text(encoding="utf-8")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)

            # 1. Concise Oracle
            s_oracle, _ = grade_submission(ref_xlsx, ref_md, gt)
            assert s_oracle == 1.0, f"{tdir.name}: oracle={s_oracle}"

            # 2. Independent Path B public reconstruction
            pub_xlsx = tmp_dir / "pub.xlsx"
            pub_md = tmp_dir / "pub.md"
            solve_public_dataroom(tdir / "environment" / "data", pub_xlsx, pub_md)
            s_public, _ = grade_submission(pub_xlsx, pub_md, gt)
            assert s_public == 1.0, f"{tdir.name}: public_reconstruct={s_public}"

            # 3. 3x Verbose Padded Oracle -> MUST equal concise oracle identically (zero length bias!)
            verb_md = tmp_dir / "verbose_oracle.md"
            verb_md.write_text(ref_text + "\n" + VERBOSE_BOILERPLATE * 14, encoding="utf-8")
            assert len(verb_md.read_text(encoding="utf-8")) >= len(ref_text) * 3.0
            s_verbose, _ = grade_submission(ref_xlsx, verb_md, gt)
            assert s_verbose == 1.0 and abs(s_verbose - s_oracle) == 0.0, (
                f"{tdir.name}: length bias detected! concise={s_oracle}, verbose={s_verbose}"
            )

            # 4. Alternative Excel layout (shuffled rows + renamed sheet + extra tabs) -> 1.0
            alt_xlsx = tmp_dir / "alt.xlsx"
            _shuffle_xlsx_layout(ref_xlsx, alt_xlsx)
            s_alt, _ = grade_submission(alt_xlsx, ref_md, gt)
            assert s_alt == 1.0, f"{tdir.name}: alt_layout={s_alt}"

            # 5. Verbose Wrong Answer (3x polished fluff + 8% numeric distortion + flipped enums/bools)
            vw_xlsx = tmp_dir / "verbose_wrong.xlsx"
            def _corrupt_all(mid: str, pillar: str, unit: str, val: Any) -> Any:
                if isinstance(val, (int, float)) and not isinstance(val, bool):
                    return round(val * 1.12 + 2.5, 4)
                if str(val).upper() in ("TRUE", "FALSE"):
                    return "FALSE" if str(val).upper() == "TRUE" else "TRUE"
                return _flip_enum(str(val))
            _mutate_xlsx(ref_xlsx, vw_xlsx, _corrupt_all)
            vw_md = tmp_dir / "verbose_wrong.md"
            vw_md.write_text("# Equity Research Report\n\n" + VERBOSE_BOILERPLATE * 6, encoding="utf-8")
            s_verbose_wrong, _ = grade_submission(vw_xlsx, vw_md, gt)
            assert s_verbose_wrong < 0.40, f"{tdir.name}: verbose_wrong too high={s_verbose_wrong}"

            # 6. Domain Trap Perturbation (corrupts P1/P3 valuation & reconciliation metrics by 6%)
            trap_xlsx = tmp_dir / "trap.xlsx"
            def _trap_mut(mid: str, pillar: str, unit: str, val: Any) -> Any:
                if pillar in ("P1_reconciliation", "P3_valuation_credit") and isinstance(val, (int, float)):
                    return round(val * 1.065 + 1.2, 4)
                return val
            _mutate_xlsx(ref_xlsx, trap_xlsx, _trap_mut)
            s_trap, _ = grade_submission(trap_xlsx, ref_md, gt)
            assert s_trap < 0.85, f"{tdir.name}: domain_trap too high={s_trap}"

            # 7. Report Contradicts Excel (perfect Excel, but headline verdict/numbers corrupted in report.md)
            bad_rep = ref_text
            for m in gt["metrics"]:
                if m["headline"] and m["kind"] == "enum":
                    bad_rep = re.sub(re.escape(str(m["value"])), _flip_enum(str(m["value"])), bad_rep, flags=re.I)
                elif m["headline"] and isinstance(m["value"], (int, float)):
                    # Corrupt numeric value on the explicit metric_id line
                    mid = m["metric_id"]
                    bad_rep = re.sub(
                        rf"(\|\s*`{re.escape(mid)}`[^\n]*\*\*)([^*\n]+)(\*\*)",
                        r"\g<1>999999.99\g<3>",
                        bad_rep,
                    )
            contra_md = tmp_dir / "contradict.md"
            contra_md.write_text(bad_rep, encoding="utf-8")
            s_contra, contra_det = grade_submission(ref_xlsx, contra_md, gt)
            assert s_contra < 0.85 and contra_det["contradiction_penalty"] > 0, (
                f"{tdir.name}: contradiction not caught! score={s_contra}, pen={contra_det['contradiction_penalty']}"
            )

            # 8. Missing report.md (Excel only) -> capped at 0.80
            s_no_rep, _ = grade_submission(ref_xlsx, tmp_dir / "nonexistent.md", gt)
            assert abs(s_no_rep - 0.80) < 1e-6, f"{tdir.name}: missing_report={s_no_rep}"

            # 9. Missing output.xlsx (Report only) -> capped at 0.20
            s_no_xlsx, _ = grade_submission(tmp_dir / "nonexistent.xlsx", ref_md, gt)
            assert abs(s_no_xlsx - 0.20) < 1e-6, f"{tdir.name}: missing_excel={s_no_xlsx}"

            # 10. Empty submission -> 0.0
            s_empty, _ = grade_submission(tmp_dir / "nonexistent.xlsx", tmp_dir / "nonexistent.md", gt)
            assert s_empty == 0.0, f"{tdir.name}: empty={s_empty}"

            total_checks += 10
            results.append(
                {
                    "task_id": tdir.name,
                    "archetype": gt["archetype"],
                    "oracle_concise": s_oracle,
                    "public_reconstruct": s_public,
                    "oracle_verbose_3x": s_verbose,
                    "length_bias_delta": abs(s_verbose - s_oracle),
                    "alt_layout": s_alt,
                    "verbose_wrong": s_verbose_wrong,
                    "domain_trap": s_trap,
                    "report_contradicts_excel": s_contra,
                    "missing_report": s_no_rep,
                    "missing_excel": s_no_xlsx,
                    "empty": s_empty,
                }
            )

    summary = {
        "tasks_verified": len(results),
        "total_checks_passed": total_checks,
        "all_oracle_exact_1": all(r["oracle_concise"] == 1.0 for r in results),
        "max_length_bias_delta": max(r["length_bias_delta"] for r in results),
        "results": results,
    }
    if save_path:
        save_path.parent.mkdir(parents=True, exist_ok=True)
        save_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"ALL {total_checks}/{total_checks} acceptance & meta-eval checks PASSED across {len(results)} tasks!")
    print(f"Max length-bias delta (Concise vs 3x Verbose Oracle): {summary['max_length_bias_delta']:.6f}")
    return summary


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("dataset_dir", type=Path, nargs="?", default=Path("secana_eval"))
    p.add_argument("--save", type=Path, default=Path("secana_eval_results/acceptance.json"))
    args = p.parse_args()
    run_acceptance(args.dataset_dir, args.save)


if __name__ == "__main__":
    main()
