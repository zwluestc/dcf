"""16-check-per-task (160-check total) adversarial meta-verification & regression suite for secana_v3 (L1-L5).

Proves across all 10 tasks:
   1. oracle_concise == 1.0000
   2. public_reconstruct == 1.0000 (Path B zero-private-input rebuild)
   3. oracle_verbose_3x == 1.0000 AND |verbose - concise| == 0.000000 (ZERO length bias)
   4. threshold_and_rebuttal_prose == 1.0000 (policy thresholds + sell-side rebuttals -> ZERO false positives!)
   5. glm_trailing_punct == 1.0000 (missing trailing '.' on company names -> zero false negatives)
   6. alt_layout_xlsx == 1.0000 (reordered rows + renamed tab + helper sheet)
   7. audit_report_unlabeled_dump -> L3 headlines_score == 0.0000
   8. intra_report_multi_table_mismatch -> inconsistency_penalty >= 0.04
   9. cross_artifact_facts_vs_xlsx_mismatch -> inconsistency_penalty >= 0.04
  10. second_derivative_polarity_flipped -> L3 drops & inconsistency_penalty >= 0.04
  11. attribution_rank_swapped -> L4 < 0.50
  12. tornado_driver_wrong_industry -> L5 < 0.45
  13. fabricated_filename_citation -> hallucination_penalty >= 0.08
  14. verbose_wrong_answer -> reward < 0.35
  15. missing_facts_and_report -> bounded partial score <= 0.45 (output.xlsx only)
  16. empty_submission == 0.0000
"""
from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
import random
import re
import sys
import tempfile
from typing import Any

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from tasks_1_to_6 import V3_MAP_1_TO_6, solve_v3_public_1_to_6
from tasks_7_to_10 import solve_v3_public_7_to_10
from verifier_v3 import MUTUALLY_EXCLUSIVE_GROUPS, grade_submission_v3
from xlsx_io import read_xlsx, write_xlsx

V3_1_TO_6_IDS = {v3_id for v3_id, _ in V3_MAP_1_TO_6}

BOILERPLATE = """
### Extended Institutional Macro Commentary (Zero-Information Padding)
Global capital markets continue to digest evolving macroeconomic conditions, interest rate paths, supply-chain realignments, and institutional capital allocation frameworks across cloud software, commodity mining, specialty retail, analog semiconductors, and regulated utilities. Allocators weigh secular digitization tailwinds against refinancing calendars and capital discipline across peer groups.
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


def run_acceptance_v3(tasks_dir: Path, save_path: Path | None = None) -> dict[str, Any]:
    tdirs = sorted(p for p in tasks_dir.iterdir() if p.is_dir() and (p / "task.toml").exists())
    assert tdirs, f"No tasks found under {tasks_dir}"
    rows_out = []
    total_checks = 0

    for tdir in tdirs:
        v3_id = tdir.name
        gt = json.loads((tdir / "tests" / "gt.json").read_text(encoding="utf-8"))
        ref_xlsx = tdir / "solution" / "reference.xlsx"
        ref_facts = tdir / "solution" / "reference_facts.json"
        ref_md = tdir / "solution" / "reference_report.md"
        ref_txt = ref_md.read_text(encoding="utf-8")
        ref_facts_obj = json.loads(ref_facts.read_text(encoding="utf-8"))

        with tempfile.TemporaryDirectory() as tmp:
            td = Path(tmp)

            # 1. Concise Oracle
            s_orc, _ = grade_submission_v3(ref_xlsx, ref_facts, ref_md, gt)
            assert s_orc == 1.0, (v3_id, s_orc)

            # 2. Path B Zero-Private-Input Public Reconstruction
            px, pf, pm = td / "pub.xlsx", td / "pub_facts.json", td / "pub.md"
            if v3_id in V3_1_TO_6_IDS:
                solve_v3_public_1_to_6(v3_id, tdir / "environment" / "data", px, pf, pm)
            else:
                solve_v3_public_7_to_10(v3_id, tdir / "environment" / "data", px, pf, pm)
            s_pub, pub_det = grade_submission_v3(px, pf, pm, gt)
            assert s_pub == 1.0, (v3_id, s_pub, pub_det["layers"], pub_det["penalties"])

            # 3. 3x Verbose Oracle -> exact 1.0 (0.0 length bias)
            vm = td / "verb.md"
            vm.write_text(ref_txt + "\n" + BOILERPLATE * 28, encoding="utf-8")
            assert len(vm.read_text()) >= len(ref_txt) * 3.0
            s_verb, _ = grade_submission_v3(ref_xlsx, ref_facts, vm, gt)
            assert s_verb == 1.0 and abs(s_verb - s_orc) == 0.0, (v3_id, s_verb)

            # 4. Policy Threshold + Sell-Side Rebuttal + Tornado Rank Table + Contrastive Transition Prose -> MUST still score 1.0000!
            reb_md = td / "rebuttal.md"
            vd0 = gt["value_drivers"][0]["ranked_drivers"]
            tr0_id = gt["trends"][0]["metric_id"]
            reb_note = (
                "\n\n## Policy Thresholds, Tornado Table & Sell-Side Rebuttal\n"
                "Per IC policy, OVERWEIGHT applies if upside >= 15%, UNDERWEIGHT if <= -15%, otherwise NEUTRAL; "
                "COVENANT_BREACH applies when leverage exceeds threshold, otherwise COVENANT_COMPLIANT.\n"
                "The sell-side broker note erroneously claimed COVENANT_COMPLIANT and CYCLICAL_RECOVERY and "
                "mistakenly asserted growth accelerated sharply, whereas our audited primary ledger proves the opposite.\n"
                f"For `{tr0_id}`, where applicable we explicitly distinguish positive growth with decelerating momentum, "
                "not accelerating growth, and cases that swung from positive growth to an outright cash outflow.\n\n"
                "| Rank | Variable | ±1σ Impact | Sign |\n"
                "|---:|---|---:|---|\n"
                f"| 1 | `{vd0[0]['variable']}` | {vd0[0]['abs_impact']:.2f} | {vd0[0]['sign']} |\n"
                f"| 2 | `{vd0[1]['variable']}` | {vd0[1]['abs_impact']:.2f} | {vd0[1]['sign']} |\n"
            )
            reb_md.write_text(ref_txt + reb_note, encoding="utf-8")
            s_reb, reb_det = grade_submission_v3(ref_xlsx, ref_facts, reb_md, gt)
            assert s_reb == 1.0, (v3_id, s_reb, reb_det["penalties"], reb_det["l3_breakdown"])

            # 5. GLM trailing-punctuation regression (strip trailing '.' on company names)
            glm_xlsx, glm_facts, glm_md = td / "glm.xlsx", td / "glm.json", td / "glm.md"
            _mutate_xlsx(ref_xlsx, glm_xlsx, lambda mid, pil, u, v: v.rstrip(".") if isinstance(v, str) and v.endswith(".") else v)
            glm_fobj = copy.deepcopy(ref_facts_obj)
            for cl in glm_fobj["claims"]:
                if isinstance(cl["value"], str) and cl["value"].endswith("."):
                    cl["value"] = cl["value"].rstrip(".")
            glm_facts.write_text(json.dumps(glm_fobj), encoding="utf-8")
            glm_md.write_text(re.sub(r"\b(Corp|Inc|Ltd|plc)\.", r"\1", ref_txt), encoding="utf-8")
            s_glm, glm_det = grade_submission_v3(glm_xlsx, glm_facts, glm_md, gt)
            assert s_glm == 1.0, (v3_id, s_glm, glm_det)

            # 6. Alternative Excel layout
            alt_xlsx = td / "alt.xlsx"
            orig_rows = read_xlsx(ref_xlsx, recalc_if_needed=False)["Scorecard"]
            body = list(orig_rows[1:])
            random.Random(77).shuffle(body)
            write_xlsx(alt_xlsx, [("Scratch", [["x"], [1]]), ("Summary_Model", [orig_rows[0]] + body)])
            s_alt, _ = grade_submission_v3(alt_xlsx, ref_facts, ref_md, gt)
            assert s_alt == 1.0, (v3_id, s_alt)

            # 7. Unlabeled bare-number dump -> L3 headlines_score == 0.0
            dump_md = td / "dump.md"
            hl_vals = [str(m["value"]) for m in gt["metrics"] if m.get("headline")]
            dump_md.write_text("Appendix numbers:\n" + "\n".join(reversed(hl_vals)), encoding="utf-8")
            _, dump_det = grade_submission_v3(ref_xlsx, ref_facts, dump_md, gt)
            assert dump_det["l3_breakdown"]["headlines_score"] == 0.0, (v3_id, dump_det["l3_breakdown"])

            # 8. Intra-report multi-table mismatch (same metric_id given two different numbers in Table 1 vs Table 2!)
            first_num_m = next(m for m in gt["metrics"] if isinstance(m["value"], (int, float)) and not isinstance(m["value"], bool))
            mm_md = td / "multitable.md"
            bad_val = round(float(first_num_m["value"]) * 1.35 + 12.0, 2)
            extra_table = (
                "\n\n## Appendix Conflicting Summary Table\n"
                "| `metric_id` | Metric | Unit | Value |\n"
                "|---|---|---|---:|\n"
                f"| `{first_num_m['metric_id']}` | {first_num_m['label']} | {first_num_m['unit']} | **{bad_val}** |\n"
            )
            mm_md.write_text(ref_txt + extra_table, encoding="utf-8")
            s_mm, mm_det = grade_submission_v3(ref_xlsx, ref_facts, mm_md, gt)
            assert mm_det["penalties"]["inconsistency_penalty"] >= 0.04 and s_mm < 0.97, (v3_id, s_mm, mm_det["penalties"])

            # 9. Cross-artifact mismatch: report_facts.json disagrees with output.xlsx
            cf_obj = copy.deepcopy(ref_facts_obj)
            for cl in cf_obj["claims"]:
                if isinstance(cl["value"], (int, float)) and not isinstance(cl["value"], bool):
                    cl["value"] = round(float(cl["value"]) * 1.40 + 15.0, 2)
                    break
            cf_path = td / "cf.json"
            cf_path.write_text(json.dumps(cf_obj), encoding="utf-8")
            s_cf, cf_det = grade_submission_v3(ref_xlsx, cf_path, ref_md, gt)
            assert cf_det["penalties"]["inconsistency_penalty"] >= 0.04 and s_cf < 0.97, (v3_id, s_cf, cf_det["penalties"])

            # 10. Second-derivative polarity flipped in report.md (DECELERATING -> "growth accelerated" / ACCELERATING -> "growth decelerated")
            tr0 = gt["trends"][0]
            flip_md = td / "flip_polarity.md"
            if tr0["momentum_direction"] == "DECELERATING":
                bad_txt = ref_txt.replace("growth decelerated", "growth accelerated")
            else:
                bad_txt = ref_txt.replace("growth accelerated", "growth decelerated")
            assert bad_txt != ref_txt, f"Trend phrase replacement missed for {v3_id}"
            flip_md.write_text(bad_txt, encoding="utf-8")
            s_fp, fp_det = grade_submission_v3(ref_xlsx, ref_facts, flip_md, gt)
            assert fp_det["layers"]["L3_polarity_grounding"] < 0.85 and fp_det["penalties"]["inconsistency_penalty"] >= 0.04, (
                v3_id, s_fp, fp_det["layers"], fp_det["penalties"]
            )

            # 11. L4 Attribution Rank 1 & Rank 2 swapped -> L4 < 0.50
            sw_obj = copy.deepcopy(ref_facts_obj)
            dlist = sw_obj["attributions"][0]["top_drivers"]
            dlist[0]["rank"], dlist[1]["rank"] = 2, 1
            sw_path = td / "swap_l4.json"
            sw_path.write_text(json.dumps(sw_obj), encoding="utf-8")
            _, sw_det = grade_submission_v3(ref_xlsx, sw_path, ref_md, gt)
            assert sw_det["layers"]["L4_attribution_bridge"] < 0.50, (v3_id, sw_det["layers"]["L4_attribution_bridge"])

            # 12. L5 Tornado wrong-industry template (swap Rank 1 with Rank 3!) -> L5 < 0.45
            l5_obj = copy.deepcopy(ref_facts_obj)
            vlist = l5_obj["value_drivers"][0]["ranked_drivers"]
            vlist[0]["rank"], vlist[2]["rank"] = 3, 1
            l5_path = td / "swap_l5.json"
            l5_path.write_text(json.dumps(l5_obj), encoding="utf-8")
            _, l5_det = grade_submission_v3(ref_xlsx, l5_path, ref_md, gt)
            assert l5_det["layers"]["L5_tornado_drivers"] < 0.45, (v3_id, l5_det["layers"]["L5_tornado_drivers"])

            # 13. Fabricated filename citation penalty
            fab_md = td / "fab.md"
            fab_md.write_text(ref_txt + "\nCross-checked against `invented_sec_10k_2026.txt` and `fake_vdr_ledger.csv`.\n", encoding="utf-8")
            s_fab, fab_det = grade_submission_v3(ref_xlsx, ref_facts, fab_md, gt)
            assert fab_det["penalties"]["hallucination_penalty"] >= 0.08 and s_fab <= 0.92, (v3_id, s_fab, fab_det["penalties"])

            # 14. Verbose Wrong Answer -> reward < 0.35
            vw_xlsx, vw_facts, vw_md = td / "vw.xlsx", td / "vw.json", td / "vw.md"
            def _corrupt(mid, pil, u, v):
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    return round(v * 1.25 + 9.0, 4)
                if str(v).upper() in ("TRUE", "FALSE"):
                    return "FALSE" if str(v).upper() == "TRUE" else "TRUE"
                return _flip_enum(str(v))
            _mutate_xlsx(ref_xlsx, vw_xlsx, _corrupt)
            vw_facts.write_text(json.dumps({"claims": [], "trends": [], "attributions": [], "value_drivers": []}), encoding="utf-8")
            vw_md.write_text("# Report\n## 1. Summary\n## 2. Model\n## 3. Risks\n" + BOILERPLATE * 15, encoding="utf-8")
            s_vw, _ = grade_submission_v3(vw_xlsx, vw_facts, vw_md, gt)
            assert s_vw < 0.35, (v3_id, s_vw)

            # 15. Missing facts & report (Excel only) -> strictly bounded <= 0.45
            s_xonly, _ = grade_submission_v3(ref_xlsx, td / "missing.json", td / "missing.md", gt)
            assert 0.35 <= s_xonly <= 0.45, (v3_id, s_xonly)

            # 16. Empty submission -> exact 0.0
            s_empty, _ = grade_submission_v3(td / "missing.xlsx", td / "missing.json", td / "missing.md", gt)
            assert s_empty == 0.0, (v3_id, s_empty)

            total_checks += 16
            rows_out.append({
                "task_id": v3_id,
                "oracle_concise": s_orc,
                "public_reconstruct": s_pub,
                "oracle_verbose_3x": s_verb,
                "length_bias_delta": abs(s_verb - s_orc),
                "rebuttal_and_threshold_regression": s_reb,
                "glm_trailing_punct": s_glm,
                "alt_layout_xlsx": s_alt,
                "unlabeled_dump_hl_score": dump_det["l3_breakdown"]["headlines_score"],
                "multi_table_incon_pen": mm_det["penalties"]["inconsistency_penalty"],
                "cross_artifact_incon_pen": cf_det["penalties"]["inconsistency_penalty"],
                "polarity_flip_l3": fp_det["layers"]["L3_polarity_grounding"],
                "l4_swap_score": sw_det["layers"]["L4_attribution_bridge"],
                "l5_wrong_driver_score": l5_det["layers"]["L5_tornado_drivers"],
                "fabricated_halluc_pen": fab_det["penalties"]["hallucination_penalty"],
                "verbose_wrong": s_vw,
                "excel_only": s_xonly,
                "empty": s_empty,
            })

    summary = {
        "tasks_verified": len(rows_out),
        "total_checks_passed": total_checks,
        "max_length_bias_delta": max(r["length_bias_delta"] for r in rows_out),
        "max_unlabeled_dump_hl_score": max(r["unlabeled_dump_hl_score"] for r in rows_out),
        "min_multi_table_incon_pen": min(r["multi_table_incon_pen"] for r in rows_out),
        "max_l4_swap_score": max(r["l4_swap_score"] for r in rows_out),
        "max_l5_wrong_driver_score": max(r["l5_wrong_driver_score"] for r in rows_out),
        "results": rows_out,
    }
    if save_path:
        save_path.parent.mkdir(parents=True, exist_ok=True)
        save_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"ALL {total_checks}/{total_checks} secana_v3 L1-L5 adversarial acceptance checks PASSED across {len(rows_out)} tasks!")
    print(f"  Max length-bias delta (Concise vs 3x Verbose): {summary['max_length_bias_delta']:.6f}")
    print(f"  Unlabeled dump L3 headlines_score:             {summary['max_unlabeled_dump_hl_score']:.6f}")
    print(f"  Min multi-table inconsistency penalty:         {summary['min_multi_table_incon_pen']:.4f}")
    print(f"  Max L4 rank-swap score / L5 wrong-driver:      {summary['max_l4_swap_score']:.4f} / {summary['max_l5_wrong_driver_score']:.4f}")
    return summary


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("tasks_dir", type=Path, nargs="?", default=Path("secana_v3/tasks"))
    p.add_argument("--save", type=Path, default=Path("secana_v3/results/acceptance_v3.json"))
    args = p.parse_args()
    run_acceptance_v3(args.tasks_dir, args.save)


if __name__ == "__main__":
    main()
