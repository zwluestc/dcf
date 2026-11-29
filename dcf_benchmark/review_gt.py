"""Triage recorded blind trials against one verified release; retain original scores."""
import argparse
import csv
import itertools
import json
from collections import defaultdict
from pathlib import Path

from grade import close, is_num
from verify_gt import inspect_release


def review(dataset, release, index):
    cases, freeze = inspect_release(dataset, release)
    tasks = {p.name for p in cases}
    runs, pairs = [], []
    observed = set()
    evidence = defaultdict(list)
    with index.open(newline="") as stream:
        rows = csv.DictReader(stream)
        required = {"task", "model", "trial", "freeze_sha256", "details"}
        if not required.issubset(rows.fieldnames or ()):
            raise ValueError(f"Missing index columns: {sorted(required - set(rows.fieldnames or ()))!r}")
        for line, row in enumerate(rows, 2):
            task, model, trial = (row[k].strip() for k in ("task", "model", "trial"))
            key = task, model, trial
            if (task not in tasks or not model or not trial or key in observed
                    or row["freeze_sha256"] != freeze["sha256"]):
                raise ValueError(f"Invalid trial identity or freeze at {index}:{line}")
            observed.add(key)
            path = index.parent / row["details"]
            details = json.loads(path.read_text())
            if not is_num(details.get("reward")) or not 0 <= details["reward"] <= 1:
                raise ValueError(f"Invalid verifier reward: {path}")
            result = dict(task=task, model=model, trial=trial, details=row["details"],
                          reward=details["reward"], pass_strict=details["pass_strict"],
                          reason=details.get("reason"), examples=details.get("examples", {}))
            runs.append(result)
            for group, examples in result["examples"].items():
                for address, actual, expected in examples:
                    if is_num(actual) and is_num(expected):
                        evidence[task, group, address].append((model, trial, actual, expected))
    if not runs:
        raise ValueError("No blind trials were indexed")
    for (task, group, address), values in sorted(evidence.items()):
        for left, right in itertools.combinations(values, 2):
            if left[0] == right[0] or not close(left[3], right[3]) or not close(left[2], right[2]):
                continue
            pairs.append(dict(task=task, group=group, metric=address, expected=left[3],
                              observations=[dict(model=m, trial=t, actual=a) for m, t, a, _ in (left, right)]))
    return {"freeze_sha256": freeze["sha256"], "trial_count": len(runs),
            "matching_numeric_failures": pairs, "trials": runs}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("release", type=Path, help="Successful frozen results.json")
    parser.add_argument("index", type=Path, help="CSV with one row per blind trial")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    report = review(args.dataset, args.release, args.index)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
