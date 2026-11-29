"""Measure how the frozen verifier grades a report containing only unlabelled values."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "secana_benchmark"))
from verifier import grade_submission


def audit(tasks):
    results = []
    with tempfile.TemporaryDirectory() as directory:
        report = Path(directory) / "report.md"
        for task in sorted(tasks.glob("*/tests/gt.json")):
            ground_truth = json.loads(task.read_text())
            values = [str(m["value"]) for m in ground_truth["metrics"] if m["headline"]]
            report.write_text("This document contains an appendix. " * 5 + "\n" + "\n".join(reversed(values)))
            root = task.parents[1]
            reward, details = grade_submission(root / "solution/reference.xlsx", report, ground_truth)
            results.append(dict(task=root.name, report_score=details["report_score"], total=reward))
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tasks", type=Path, default=HERE / "tasks", nargs="?")
    args = parser.parse_args()
    print(json.dumps(audit(args.tasks), ensure_ascii=False, indent=2))
