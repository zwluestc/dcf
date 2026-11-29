"""13-check-per-task (78-check total) acceptance & verifier regression suite for secana_hard.

Explicitly proves:
  1. oracle_concise == 1.0
  2. public_reconstruct == 1.0 (Path B zero-private-input rebuild)
  3. oracle_verbose_3x == 1.0 AND |verbose - concise| == 0.000000 (ZERO length bias)
  4. gpt62_threshold_prose == 1.0 (zero false-positive on policy threshold clauses)
  5. glm_trailing_punct == 1.0 (zero false-negative on missing trailing '.' in company names)
  6. alt_layout_xlsx == 1.0 (reordered rows + renamed sheet + extra tabs)
  7. audit_report_unlabeled_dump -> report_score == 0.0000 (kills audit_report.py loophole!)
  8. fabricated_citations -> fabrication_penalty > 0
  9. verbose_wrong < 0.35
 10. domain_trap_miss < 0.75
 11. report_contradicts_excel < 0.80
 12. missing_report == 0.70
 13. empty_submission == 0.0
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import random
import re
import tempfile
from typing import Any

from public_solver_hard import solve_hard_public
from verifier import MUTUALLY_EXCLUSIVE_GROUPS, grade_submission
from xlsx_io import read_xlsx, write_xlsx


BOILERPLATE = """
### Extended Institutional Macro Commentary (Zero-Information Padding)
Global capital markets continue to digest evolving macroeconomic conditions, interest rate paths, supply-chain realignments, and institutional capital allocation frameworks across technology, healthcare, industrial, and materials end-markets. Allocators evaluating public equities weigh secular digitization tailwinds against cyclical procurement elongation, pricing discipline, balance-sheet resilience, and refinancing calendars while tracking quarterly execution metrics across industry peers.
"""


def _flip_enum(val: str) -> str:
    up = val.upper()
    for g in MUTUALLY_EXCLUSIVE_GROUPS:
        if up in g:
            return sorted(g - {up})[0]
    return "WRONG_COMPANY_ENTITY"


def _mutate_xlsx(src: Path, dst: Path, fn) -> None:
    rows = read_xlsx(src, recalc_if_needed=False)["Scorecard"]
    out = [rows[0]]
    for r in rows[1:]:
        nr = list(r)
        if len(nr) >= 5 and nr[0]:
            nr[4] = fn(str(nr[0]), str(nr[1]), str(nr[3]), nr[4])
        out.append(nr)
    write_xlsx(dst, [("Scorecard", out)])


def run_acceptance(tasks_dir: Path, save_path: Path | None = None) -> dict[str, Any]:
    tdirs = sorted(p for p in tasks_dir.iterdir() if p.is_dir() and (p / "task.toml").exists())
    assert tdirs, f"No tasks found under {tasks_dir}"
    rows_out = []
    total_checks = 0

    for tdir in tdirs:
        gt = json.loads((tdir / "tests" / "gt.json").read_text(encoding="utf-8"))
        ref_xlsx = tdir / "solution" / "reference.xlsx"
        ref_md = tdir / "solution" / "reference_report.md"
        ref_txt = ref_md.read_text(encoding="utf-8")

        with tempfile.TemporaryDirectory() as tmp:
            td = Path(tmp)

            # 1. Concise Oracle
            s_orc, _ = grade_submission(ref_xlsx, ref_md, gt)
            assert s_orc == 1.0, (tdir.name, s_orc)

            # 2. Independent Path B public reconstruction
            px, pm = td / "pub.xlsx", td / "pub.md"
            solve_hard_public(tdir / "environment" / "data", px, pm)
            s_pub, _ = grade_submission(px, pm, gt)
            assert s_pub == 1.0, (tdir.name, s_pub)

            # 3. 3x Verbose Oracle -> exact 1.0 (0.0 length bias)
            vm = td / "verb.md"
            vm.write_text(ref_txt + "\n" + BOILERPLATE * 22, encoding="utf-8")
            assert len(vm.read_text()) >= len(ref_txt) * 3.0
            s_verb, _ = grade_submission(ref_xlsx, vm, gt)
            assert s_verb == 1.0 and abs(s_verb - s_orc) == 0.0, (tdir.name, s_verb)

            # 4. GPT-6.2 threshold-explanation prose regression -> MUST still score 1.0!
            gpt_md = td / "gpt62.md"
            threshold_note = (
                "\n\n## Policy Threshold Note\n"
                "Per IC policy, OVERWEIGHT applies if upside >= 15%, UNDERWEIGHT if <= -15%, otherwise NEUTRAL; "
                "COVENANT_BREACH applies when leverage exceeds threshold, otherwise COVENANT_COMPLIANT; "
                "DISCOUNT_TO_PEERS applies when trading below median, whereas PREMIUM_TO_PEERS applies above median.\n"
            )
            gpt_md.write_text(ref_txt + threshold_note, encoding="utf-8")
            s_gpt, gpt_det = grade_submission(ref_xlsx, gpt_md, gt)
            assert s_gpt == 1.0, (tdir.name, s_gpt, gpt_det["report_grounding"])

            # 5. GLM trailing punctuation regression (strip trailing '.' from company-name enums in Excel & report!)
            glm_xlsx, glm_md = td / "glm.xlsx", td / "glm.md"
            _mutate_xlsx(ref_xlsx, glm_xlsx, lambda mid, pil, u, v: v.rstrip(".") if isinstance(v, str) and v.endswith(".") else v)
            glm_txt = re.sub(r"\b(Corp|Inc|Ltd|plc)\.", r"\1", ref_txt)
            glm_md.write_text(glm_txt, encoding="utf-8")
            s_glm, glm_det = grade_submission(glm_xlsx, glm_md, gt)
            assert s_glm == 1.0, (tdir.name, s_glm, glm_det)

            # 6. Alternative Excel layout (shuffled rows + renamed sheet + helper sheet)
            alt_xlsx = td / "alt.xlsx"
            orig_rows = read_xlsx(ref_xlsx, recalc_if_needed=False)["Scorecard"]
            body = list(orig_rows[1:])
            random.Random(99).shuffle(body)
            write_xlsx(alt_xlsx, [("Helper_Tab", [["A", "B"], [1, 2]]), ("Model_Summary", [orig_rows[0]] + body)])
            s_alt, _ = grade_submission(alt_xlsx, ref_md, gt)
            assert s_alt == 1.0, (tdir.name, s_alt)

            # 7. Exact secana20/audit_report.py unlabeled number dump -> report_score MUST be 0.0!
            dump_md = td / "unlabeled_dump.md"
            hl_vals = [str(m["value"]) for m in gt["metrics"] if m["headline"]]
            dump_md.write_text("This document contains an appendix. " * 5 + "\n" + "\n".join(reversed(hl_vals)), encoding="utf-8")
            s_dump, dump_det = grade_submission(ref_xlsx, dump_md, gt)
            assert dump_det["report_score"] == 0.0 and abs(s_dump - 0.70) < 1e-6, (tdir.name, s_dump, dump_det["report_score"])

            # 8. Fabricated filename citation penalty
            fab_md = td / "fab.md"
            fab_md.write_text(ref_txt + "\nAdditional reference: `invented_sec_10k_2026.txt` and `fake_schedule.csv`.\n", encoding="utf-8")
            s_fab, fab_det = grade_submission(ref_xlsx, fab_md, gt)
            assert fab_det["fabrication_penalty"] >= 0.10 and s_fab <= 0.90, (tdir.name, s_fab, fab_det["fabrication_penalty"])

            # 9. Verbose Wrong Answer
            vw_xlsx, vw_md = td / "vw.xlsx", td / "vw.md"
            def _corrupt(mid, pil, u, v):
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    return round(v * 1.15 + 3.0, 4)
                if str(v).upper() in ("TRUE", "FALSE"):
                    return "FALSE" if str(v).upper() == "TRUE" else "TRUE"
                return _flip_enum(str(v))
            _mutate_xlsx(ref_xlsx, vw_xlsx, _corrupt)
            vw_md.write_text("# Research Report\n## 1. Summary\n## 2. Analysis\n## 3. Risks\n" + BOILERPLATE * 15, encoding="utf-8")
            s_vw, _ = grade_submission(vw_xlsx, vw_md, gt)
            assert s_vw < 0.35, (tdir.name, s_vw)

            # 10. Domain Trap Miss (corrupts P1 & P3)
            tr_xlsx = td / "trap.xlsx"
            _mutate_xlsx(ref_xlsx, tr_xlsx, lambda mid, pil, u, v: round(v * 1.08 + 1.5, 4) if pil in ("P1_reconciliation", "P3_valuation_credit") and isinstance(v, (int, float)) else v)
            s_tr, _ = grade_submission(tr_xlsx, ref_md, gt)
            assert s_tr < 0.75, (tdir.name, s_tr)

            # 11. Report Contradicts Excel
            bad_txt = ref_txt
            for m in gt["metrics"]:
                if m["headline"] and m["kind"] == "enum":
                    bad_txt = re.sub(re.escape(str(m["value"])), _flip_enum(str(m["value"])), bad_txt, flags=re.I)
                elif m["headline"] and isinstance(m["value"], (int, float)):
                    mid = m["metric_id"]
                    bad_txt = re.sub(rf"(\|\s*`{re.escape(mid)}`[^\n]*\*\*)([^*\n]+)(\*\*)", r"\g<1>999999.99\g<3>", bad_txt)
            con_md = td / "contra.md"
            con_md.write_text(bad_txt, encoding="utf-8")
            s_con, con_det = grade_submission(ref_xlsx, con_md, gt)
            assert s_con < 0.80 and con_det["contradiction_penalty"] > 0, (tdir.name, s_con)

            # 12. Missing report -> exact 0.70
            s_norep, _ = grade_submission(ref_xlsx, td / "missing.md", gt)
            assert abs(s_norep - 0.70) < 1e-6, (tdir.name, s_norep)

            # 13. Empty submission -> exact 0.0
            s_empty, _ = grade_submission(td / "missing.xlsx", td / "missing.md", gt)
            assert s_empty == 0.0, (tdir.name, s_empty)

            total_checks += 13
            rows_out.append({
                "task_id": tdir.name,
                "oracle_concise": s_orc,
                "public_reconstruct": s_pub,
                "oracle_verbose_3x": s_verb,
                "length_bias_delta": abs(s_verb - s_orc),
                "gpt62_threshold_regression": s_gpt,
                "glm_trailing_punct_regression": s_glm,
                "alt_layout": s_alt,
                "unlabeled_dump_report_score": dump_det["report_score"],
                "unlabeled_dump_total": s_dump,
                "fabricated_citation_total": s_fab,
                "verbose_wrong": s_vw,
                "domain_trap": s_tr,
                "report_contradicts_excel": s_con,
                "missing_report": s_norep,
                "empty": s_empty,
            })

    summary = {
        "tasks_verified": len(rows_out),
        "total_checks_passed": total_checks,
        "max_length_bias_delta": max(r["length_bias_delta"] for r in rows_out),
        "max_unlabeled_dump_report_score": max(r["unlabeled_dump_report_score"] for r in rows_out),
        "results": rows_out,
    }
    if save_path:
        save_path.parent.mkdir(parents=True, exist_ok=True)
        save_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"ALL {total_checks}/{total_checks} hard-mode acceptance & regression checks PASSED across {len(rows_out)} tasks!")
    print(f"  Max length-bias delta (Concise vs 3x Verbose): {summary['max_length_bias_delta']:.6f}")
    print(f"  Unlabeled-dump audit_report report_score:      {summary['max_unlabeled_dump_report_score']:.6f} (100% killed!)")
    return summary


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("tasks_dir", type=Path, nargs="?", default=Path("secana_hard/tasks"))
    p.add_argument("--save", type=Path, default=Path("secana_hard/results/acceptance.json"))
    args = p.parse_args()
    run_acceptance(args.tasks_dir, args.save)


if __name__ == "__main__":
    main()
