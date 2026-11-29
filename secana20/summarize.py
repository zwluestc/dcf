"""Summarize the preselected Harbor trials and optionally export the graded submissions."""
import argparse
from datetime import datetime
import json
from pathlib import Path
import re
import statistics
import sys
from zipfile import ZipFile, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "secana_benchmark"))
from verifier import _tolerance

TAGS = ("sol", "deepseek", "qwen", "glm")


def read(path):
    return json.loads(path.read_text())


def anchored_claim(spec, text):
    """Count a same-line metric ID and expected value, allowing displayed rounding."""
    key = spec["metric_id"]
    lines = [line.casefold().replace(key.casefold(), "") for line in text.splitlines()
             if re.search(r"(?<!\w)" + re.escape(key) + r"(?!\w)", line, re.I)]
    val = spec["value"]
    if spec["kind"] == "enum":
        return any(re.search(r"(?<!\w)" + re.escape(str(val)) + r"(?!\w)", line, re.I) for line in lines)
    tolerance = max(.15, 1.25 * _tolerance(spec["kind"], val))
    for line in lines:
        numbers = re.findall(r"(?<![\w.])[-+−]?\d[\d,]*(?:\.\d+)?", line)
        if any(abs(float(s.replace(",", "").replace("−", "-")) - val) <= tolerance for s in numbers):
            return True
    return False


def summarize(jobs):
    tasks = read(HERE / "pilot_tasks.json")
    expected = {(tag, task) for tag in TAGS for task in tasks}
    rows = []
    failures = []
    seen = set()
    for path in sorted(jobs.glob("pilot*/*/result.json")):
        trial = path.parent
        job = trial.parent.name
        tag = job.rsplit("-", 1)[-1]
        result = read(path)
        task = Path(result["config"]["task"]["path"]).name
        if (tag, task) not in expected:
            raise ValueError(f"Unexpected result {job}/{task}")
        error = result.get("exception_info")
        if error:
            # Only startup errors before the gateway was called may be skipped.
            attempted = any(trial.glob("agent/turn-*/request-*.json"))
            if attempted or error["exception_type"] != "ValueError" or "Unknown pilot task" not in error["exception_message"]:
                raise ValueError(f"Review unresolved trial failure in {trial}: {error['exception_type']}")
            failures.append(dict(job=job, task=task, reason="Task ID truncated before inference."))
            continue
        if (tag, task) in seen:
            raise ValueError(f"Duplicate scored trials for {tag}/{task}")
        seen.add((tag, task))
        details = read(trial / "verifier/details.json")
        if abs(result["verifier_result"]["rewards"]["reward"] - details["reward"]) > 0.000001:
            raise ValueError(f"Harbor reward disagrees with the verifier in {trial}")
        report = trial / "artifacts/work/report.md"
        text = report.read_text() if report.is_file() else ""
        gt = read(HERE / "tasks" / task / "tests/gt.json")
        headlines = [m for m in gt["metrics"] if m["headline"]]
        turns = [read(x) for x in sorted(trial.glob("agent/turn-*/reply.json"))]
        if not turns:
            raise ValueError(f"Missing provider evidence for {trial}")
        timing = result["agent_execution"]
        elapsed = datetime.fromisoformat(timing["finished_at"].replace("Z","+00:00")) - datetime.fromisoformat(timing["started_at"].replace("Z","+00:00"))
        rows.append(dict(
            model=tag, task=task, trial=trial.name, job=job, reported_model=turns[-1]["model"],
            reward=details["reward"], metrics_ok=details["metrics_passed"], metrics_total=details["metrics_total"],
            excel=details["excel_score"], report=details["report_score"], penalty=details["contradiction_penalty"],
            report_heads=len(headlines), explicit_value_matches=sum(anchored_claim(h, text) for h in headlines),
            misses=[k for k,v in details["metrics"].items() if not v["ok"]],
            report_misses={k:v["reason"] for k,v in details["report_grounding"].get("details", {}).items() if not v["ok"]},
            turns=len(turns), tokens=sum(v["usage"]["total_tokens"] for v in turns), agent_seconds=round(elapsed.total_seconds(), 2),
        ))
    rows.sort(key=lambda row: (row["model"], row["task"]))
    models = {}
    for tag in TAGS:
        subset = [r for r in rows if r["model"] == tag]
        if subset:
            models[tag] = dict(
                trials=len(subset), mean_reward=statistics.mean(r["reward"] for r in subset),
                full=sum(r["reward"] == 1 for r in subset),
                metrics_ok=sum(r["metrics_ok"] for r in subset), metrics_total=sum(r["metrics_total"] for r in subset),
                report_mean=statistics.mean(r["report"] for r in subset),
                explicit_value_matches=sum(r["explicit_value_matches"] for r in subset),
                report_heads=sum(r["report_heads"] for r in subset),
            )
    return dict(complete=seen == expected, models=models, trials=rows, infrastructure_failures=failures)


def export_submissions(jobs, scores, archive):
    with ZipFile(archive, "w", compression=ZIP_DEFLATED) as output:
        for row in scores["trials"]:
            trial = jobs / row["job"] / row["trial"]
            prefix = row["model"] + "/" + row["task"] + "/"
            for item in ("artifacts/work/output.xlsx", "artifacts/work/report.md", "verifier/details.json"):
                file = trial / item
                if file.is_file():
                    output.write(file, prefix + file.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jobs", type=Path)
    parser.add_argument("--save", type=Path)
    parser.add_argument("--archive", type=Path)
    args = parser.parse_args()
    scores = summarize(args.jobs)
    print(json.dumps(scores["models"], ensure_ascii=False))
    if args.save or args.archive:
        if not scores["complete"]:
            parser.exit(1, "The 24 expected trials have not all finished.\n")
        if args.save:
            args.save.write_text(json.dumps(scores, ensure_ascii=False, indent=2) + "\n")
        if args.archive:
            export_submissions(args.jobs, scores, args.archive)
