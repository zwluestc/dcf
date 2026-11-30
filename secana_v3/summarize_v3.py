"""Aggregate Harbor secana_v3 4-model evaluation results with full L1-L5 per-layer breakdown."""
from __future__ import annotations

import argparse
from datetime import datetime
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from verifier_v3 import grade_submission_v3

MODEL_LABELS = {
    "sol": "GPT-6.2-Sol",
    "kimi": "Kimi K3.1 Pro",
    "deepseek": "DeepSeek V4.1 Flash 1017",
    "qwen": "Qwen4-Max",
    "glm": "GLM-5.3",
}
LAYERS = [
    "L1_raw_consistency",
    "L2_derived_modeling",
    "L3_polarity_grounding",
    "L4_attribution_bridge",
    "L5_tornado_drivers",
]


def _sec(a: str | None, b: str | None) -> float | None:
    if not a or not b:
        return None
    return (datetime.fromisoformat(b) - datetime.fromisoformat(a)).total_seconds()


def _tag_from_job(name: str) -> str | None:
    for tag in MODEL_LABELS:
        if name.endswith("-" + tag):
            return tag
    return None


def summarize(jobs_dir: Path, prefix: str, save_path: Path | None, regrade_tasks_dir: Path | None = None) -> dict:
    best: dict[tuple[str, str], dict] = {}
    retried = 0
    for jdir in sorted(jobs_dir.iterdir()):
        if not jdir.is_dir() or not jdir.name.startswith(prefix):
            continue
        tag = _tag_from_job(jdir.name)
        if not tag:
            continue
        for tdir in sorted(jdir.iterdir()):
            res_p = tdir / "result.json"
            if not tdir.is_dir() or not res_p.exists():
                continue
            r = json.loads(res_p.read_text(encoding="utf-8"))
            task_name = r["task_name"]
            exc = r.get("exception_info")
            det_p = tdir / "verifier" / "details.json"
            if exc is not None or not det_p.exists():
                key = (tag, task_name)
                if key not in best:
                    best[key] = {
                        "model": tag, "task": task_name, "job": jdir.name, "error": True,
                        "exc": (exc or {}).get("exception_type") or "missing_details",
                        "ts": r.get("finished_at") or "",
                    }
                else:
                    retried += 1
                continue
            d = json.loads(det_p.read_text(encoding="utf-8"))
            harbor_raw_reward = round(float(d["reward"]), 6)
            if regrade_tasks_dir is not None:
                gt_p = regrade_tasks_dir / task_name.split("/")[-1] / "tests" / "gt.json"
                work_dir = tdir / "artifacts" / "work"
                gt = json.loads(gt_p.read_text(encoding="utf-8"))
                _, d = grade_submission_v3(
                    work_dir / "output.xlsx",
                    work_dir / "report_facts.json",
                    work_dir / "report.md",
                    gt,
                )
            turns = len(list((tdir / "agent").glob("turn-*")))
            ar = r.get("agent_result") or {}
            toks = int(ar.get("n_input_tokens") or 0) + int(ar.get("n_output_tokens") or 0)
            ae = r.get("agent_execution") or {}
            metrics_ok = sum(1 for v in d["metrics"].values() if v["ok"])
            rec = {
                "model": tag,
                "model_label": MODEL_LABELS[tag],
                "task": task_name,
                "trial": tdir.name,
                "job": jdir.name,
                "error": False,
                "ts": r.get("finished_at") or "",
                "reward": round(float(d["reward"]), 6),
                "harbor_raw_reward": harbor_raw_reward,
                "layers": d["layers"],
                "inconsistency_penalty": round(float(d["penalties"]["inconsistency_penalty"]), 6),
                "hallucination_penalty": round(float(d["penalties"]["hallucination_penalty"]), 6),
                "inconsistency_events": d["penalties"]["inconsistency_events"],
                "hallucination_events": d["penalties"]["hallucination_events"],
                "metrics_ok": metrics_ok,
                "metrics_total": len(d["metrics"]),
                "misses": [k for k, v in d["metrics"].items() if not v["ok"]],
                "turns": turns,
                "tokens": toks,
                "agent_seconds": round(_sec(ae.get("started_at"), ae.get("finished_at")) or 0.0, 2),
            }
            key = (tag, task_name)
            prev = best.get(key)
            if prev is None or prev.get("error") or rec["ts"] > prev.get("ts", ""):
                if prev is not None and prev.get("error"):
                    retried += 1
                best[key] = rec

    trials = [v for v in best.values() if not v.get("error")]
    errors = [v for v in best.values() if v.get("error")]
    by_model = {}
    for tag, label in MODEL_LABELS.items():
        mt = [t for t in trials if t["model"] == tag]
        if not mt:
            continue
        n = len(mt)
        layer_means = {
            L: round(100.0 * sum(t["layers"][L] for t in mt) / n, 2)
            for L in LAYERS
        }
        by_model[tag] = {
            "label": label,
            "trials": n,
            "mean_reward_pct": round(100.0 * sum(t["reward"] for t in mt) / n, 2),
            "full_pass": sum(1 for t in mt if t["reward"] >= 0.999999),
            "metrics_ok": sum(t["metrics_ok"] for t in mt),
            "metrics_total": sum(t["metrics_total"] for t in mt),
            "layer_means_pct": layer_means,
            "mean_incon_pen_pct": round(100.0 * sum(t["inconsistency_penalty"] for t in mt) / n, 2),
            "mean_halluc_pen_pct": round(100.0 * sum(t["hallucination_penalty"] for t in mt) / n, 2),
            "avg_seconds": round(sum(t["agent_seconds"] for t in mt) / n, 1),
            "avg_turns": round(sum(t["turns"] for t in mt) / n, 2),
            "total_tokens": sum(t["tokens"] for t in mt),
        }

    out = {
        "complete_40": (len(trials) == 40 and len(errors) == 0),
        "completed_trials": len(trials),
        "models": by_model,
        "trials": sorted(trials, key=lambda x: (list(MODEL_LABELS).index(x["model"]), x["task"])),
        "errors": errors,
        "retried_errors_count": retried,
    }
    if save_path:
        save_path.parent.mkdir(parents=True, exist_ok=True)
        save_path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(by_model, indent=2, ensure_ascii=False))
    print(f"\nCOMPLETE_40: {out['complete_40']} ({len(trials)}/40 ok, {len(errors)} errors, {retried} retried)")
    return out


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("jobs_dir", type=Path)
    p.add_argument("--prefix", default="v3eval")
    p.add_argument("--save", type=Path, default=None)
    p.add_argument("--regrade", type=Path, default=None, help="Re-score saved Harbor artifacts uniformly with canonical verifier_v3.py")
    args = p.parse_args()
    summarize(args.jobs_dir, args.prefix, args.save, args.regrade)


if __name__ == "__main__":
    main()
