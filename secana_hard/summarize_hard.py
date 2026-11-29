"""Summarize Harbor 4-model pilot trials for secana_hard."""
from __future__ import annotations

import argparse
from datetime import datetime
import json
from pathlib import Path
import statistics
from typing import Any

TAGS = ("sol", "deepseek", "qwen", "glm")
MODEL_LABELS = {
    "sol": "GPT-6.2-Sol",
    "deepseek": "DeepSeek V4.1 Flash 1017",
    "qwen": "Qwen4-Max",
    "glm": "GLM-5.3",
}


def _read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def summarize(jobs_dir: Path, prefix: str = "hard6") -> dict[str, Any]:
    rows_by_key: dict[tuple[str, str], dict[str, Any]] = {}
    errors = []
    for res_path in sorted(jobs_dir.glob(f"{prefix}*/*/result.json")):
        trial = res_path.parent
        job = trial.parent.name
        tag = job.rsplit("-", 1)[-1]
        if tag not in TAGS:
            continue
        res = _read(res_path)
        task = Path(res["config"]["task"]["path"]).name
        if res.get("exception_info"):
            errors.append({"model": tag, "task": task, "trial": trial.name, "job": job, "error": res["exception_info"]})
            continue
        det_path = trial / "verifier" / "details.json"
        if not det_path.exists():
            errors.append({"model": tag, "task": task, "trial": trial.name, "job": job, "error": "missing verifier/details.json"})
            continue
        det = _read(det_path)
        turns = [_read(p) for p in sorted(trial.glob("agent/turn-*/reply.json"))]
        timing = res.get("agent_execution") or {}
        elapsed_s = 0.0
        if timing.get("started_at") and timing.get("finished_at"):
            dt = datetime.fromisoformat(timing["finished_at"].replace("Z", "+00:00")) - datetime.fromisoformat(
                timing["started_at"].replace("Z", "+00:00")
            )
            elapsed_s = round(dt.total_seconds(), 2)
        total_tokens = 0
        for t in turns:
            u = t.get("usage") or {}
            total_tokens += u.get("total_tokens") or (u.get("input_tokens", 0) + u.get("output_tokens", 0))
        rows_by_key[(tag, task)] = {
            "model": tag,
            "model_label": MODEL_LABELS[tag],
            "task": task,
            "trial": trial.name,
            "job": job,
            "reported_model": turns[-1].get("model") if turns else None,
            "reward": det["reward"],
            "excel_score": det["excel_score"],
            "report_score": det["report_score"],
            "penalty": round(det.get("contradiction_penalty", 0.0) + det.get("fabrication_penalty", 0.0), 6),
            "metrics_ok": det["metrics_passed"],
            "metrics_total": det["metrics_total"],
            "misses": [k for k, v in det["metrics"].items() if not v["ok"]],
            "report_misses": {
                k: v["reason"]
                for k, v in det.get("report_grounding", {}).get("details", {}).items()
                if not v["ok"]
            },
            "turns": len(turns),
            "tokens": total_tokens,
            "agent_seconds": elapsed_s,
        }

    rows = list(rows_by_key.values())
    unresolved_errors = [e for e in errors if (e["model"], e["task"]) not in rows_by_key]
    rows.sort(key=lambda r: (TAGS.index(r["model"]), r["task"]))
    by_model = {}
    for tag in TAGS:
        sub = [r for r in rows if r["model"] == tag]
        if sub:
            by_model[tag] = {
                "label": MODEL_LABELS[tag],
                "trials": len(sub),
                "mean_reward_pct": round(statistics.mean(r["reward"] for r in sub) * 100.0, 2),
                "full_pass": sum(1 for r in sub if r["reward"] == 1.0),
                "metrics_ok": sum(r["metrics_ok"] for r in sub),
                "metrics_total": sum(r["metrics_total"] for r in sub),
                "excel_mean_pct": round(statistics.mean(r["excel_score"] for r in sub) * 100.0, 2),
                "report_mean_pct": round(statistics.mean(r["report_score"] for r in sub) * 100.0, 2),
                "avg_seconds": round(statistics.mean(r["agent_seconds"] for r in sub), 1),
                "avg_turns": round(statistics.mean(r["turns"] for r in sub), 2),
                "total_tokens": sum(r["tokens"] for r in sub),
            }
    return {"complete_24": len(rows) == 24 and not unresolved_errors, "models": by_model, "trials": rows, "errors": unresolved_errors, "retried_errors_count": len(errors) - len(unresolved_errors)}


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("jobs_dir", type=Path)
    p.add_argument("--prefix", default="hard6")
    p.add_argument("--save", type=Path)
    args = p.parse_args()
    out = summarize(args.jobs_dir, args.prefix)
    print(json.dumps(out["models"], ensure_ascii=False, indent=2))
    if out["errors"]:
        print("ERRORS:", json.dumps(out["errors"], ensure_ascii=False, indent=2))
    if args.save:
        args.save.parent.mkdir(parents=True, exist_ok=True)
        args.save.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
