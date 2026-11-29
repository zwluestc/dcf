"""Validate and fingerprint the from-scratch DCF ground truth before a blind run."""
import argparse
import contextlib
import csv
import hashlib
import io
import json
import os
import shutil
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import ModuleType

from openpyxl import load_workbook

import model
import reference
from audit_sources import reconstruct
from grade import check_accounting_ties, close, run_soffice_recalc
from gt_cases import HAND_CASES, contribute_cash, split_shares, write_specimen
from public_valuation import source_valuation

PUBLIC_FILES = {
    "north_close.csv", "south_close.csv", "operations_memo.md", "finance_budget.csv",
    "treasury_note.md", "peer_set.csv", "valuation_policy.md",
}
SCENARIO_INPUTS = {"operations": "B4", "collection": "B5", "discount": "B6"}
# Use the published cell contract for this five-year suite, including historical actuals.
BASE_CELLS = {
    "Statements": {f"{col}{row}" for col in "CDEFG" for row in range(4, 34)}
    | {f"B{row}" for row in model.HIST},
    "DCF": {f"B{row}" for row in (4, 5, 6, 7, 8, 9, 12, 13, 14, 15)},
}

# Change both real implementations in memory. Stop if either injection point changes.
MUTATIONS = {
    "short_terminal": ("terminal", ("tv / (1 + w) ** 5", "tv / (1 + w) ** 4.5"),
                       ("B5/(1+B4)^5", "B5/(1+B4)^4.5")),
    "omit_cash": ("level", ('ev + h["cash"] - h["debt"]', 'ev - h["debt"]'),
                  ("B7+Statements!B22-Statements!B20", "B7-Statements!B20")),
    "reverse_working_capital": ("collections", ("x[9] - x[18] - x[31]", "x[9] - x[18] + x[31]"),
                                ("+{q(9)}-{q(18)}-{q(31)}", "+{q(9)}-{q(18)}+{q(31)}")),
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def frozen_inputs(cases):
    tasks = {}
    for task in cases:
        public = task / "environment/data"
        if {p.name for p in public.iterdir()} != PUBLIC_FILES:
            raise ValueError(f"{task.name}: expected the seven from-scratch exhibits")
        paths = [public / name for name in sorted(PUBLIC_FILES)]
        paths.extend(task / name for name in (
            "instruction.md", "task.toml", "environment/Dockerfile", "tests/answers.json",
            "tests/grade.py", "tests/test.sh", "solution/canonical.json", "solution/reference.xlsx",
        ))
        tasks[task.name] = {p.relative_to(task).as_posix(): digest(p) for p in paths}
    code = Path(__file__).resolve().parent
    sources = {f.name: digest(f) for f in (code / name for name in (
        "generate.py", "model.py", "raw.py", "reference.py", "audit_sources.py", "grade.py",
        "verify_gt.py", "gt_cases.py", "public_valuation.py",
    ))}
    manifest = {"tasks": tasks, "sources": sources}
    data = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()
    return {"sha256": hashlib.sha256(data).hexdigest(), **manifest}


def mutant(original, edit):
    source = Path(original.__file__).read_text()
    before, after = edit
    if source.count(before) != 1:
        raise ValueError(f"Review the fault injection for {original.__name__}: {before}")
    module = ModuleType("mutant_" + original.__name__)
    exec(compile(source.replace(before, after), original.__file__, "exec"), module.__dict__)
    return module


def prepare(case, destination, numeric=model, excel=reference):
    (case / "solution").mkdir(exist_ok=True)
    data, asset_beta, dilution = reconstruct(case / "environment/data")
    answer = numeric.calculate(data)
    answer["DCF"].update(B12=data["scalar"]["beta"], B13=data["scalar"]["shares"],
                         B14=asset_beta, B15=dilution)
    with contextlib.redirect_stdout(io.StringIO()):
        excel.build_task_workbook(case)
    shutil.copyfile(case / "solution/reference.xlsx", destination)
    return {sheet + "!" + cell: value for sheet, cells in answer.items() for cell, value in cells.items()}


def recalc_batch(batch):
    source, output = batch
    output.mkdir()
    run_soffice_recalc(source, output, timeout=240)


def read_valuation(path, ties=False):
    wb = load_workbook(path, data_only=True)
    try:
        values = {sheet + "!" + cell: wb[sheet][cell].value for sheet, cells in BASE_CELLS.items() for cell in cells}
        residuals = check_accounting_ties(wb["Statements"]) if ties else []
        return values, residuals
    finally:
        wb.close()


def scenarios_for(task):
    spec = json.loads((task / "tests/answers.json").read_text())
    if set(spec["shocks"]) != set(SCENARIO_INPUTS):
        raise ValueError(f"{task.name}: missing or unexpected scenario")
    for name, cell in SCENARIO_INPUTS.items():
        if set(spec["shocks"][name]["changes"]) != {cell}:
            raise ValueError(f"{task.name}/{name}: unexpected intervention")
    scenarios = {"base": {"expected": spec["base"], "changes": {}}, **spec["shocks"]}
    for name, entry in scenarios.items():
        shape = {sheet: set(cells) for sheet, cells in entry["expected"].items()}
        if shape != BASE_CELLS:
            raise ValueError(f"{task.name}/{name}: incomplete reference targets")
    return scenarios


def variant_expectations(base, variant):
    metric_names = ["DCF!B4", "DCF!B7", *(f"Statements!{c}32" for c in "CDEFG")]
    expected = {metric: base[metric] for metric in metric_names}
    shares = base["DCF!B13"]
    if variant == "cash":
        expected.update({"DCF!B8": base["DCF!B8"] + 1, "DCF!B13": shares,
                         "DCF!B9": base["DCF!B9"] + 1 / shares})
    else:
        expected.update({"DCF!B8": base["DCF!B8"], "DCF!B13": 2 * shares, "DCF!B9": base["DCF!B9"] / 2})
    return expected


def evaluate(cases, work, check):
    pending = work / "workbooks"
    pending.mkdir()
    python_outputs = {}

    def make_book(case, tag, *implementations):
        python_outputs[tag] = prepare(case, pending / (tag + ".xlsx"), *implementations)

    for task in cases:
        case = work / "public" / task.name
        shutil.copytree(task / "environment/data", case / "environment/data")
        base = task.name + "-base"
        make_book(case, base)
        for name, entry in scenarios_for(task).items():
            for metric, target in source_valuation(case, entry["changes"]).items():
                sheet, cell = metric.split("!")
                check("source", task.name, name, metric, "published GT", entry["expected"][sheet][cell], target)
            if name != "base":
                wb = load_workbook(pending / (base + ".xlsx"))
                for cell, value in entry["changes"].items():
                    wb["Inputs"][cell] = value
                wb.save(pending / f"{task.name}-{name}.xlsx")
                wb.close()
        # Recalculate the actual distributed reference, as well as the fresh public-only build.
        shutil.copyfile(task / "solution/reference.xlsx", pending / f"{task.name}-published.xlsx")
        for tag, transform in [("cash", contribute_cash), ("split", split_shares)]:
            variant = work / tag / task.name
            shutil.copytree(case / "environment/data", variant / "environment/data")
            transform(variant / "environment/data")
            make_book(variant, task.name + "-" + tag)

    for name, hand_targets in HAND_CASES.items():
        case = work / name / "dcf-00-saas"
        write_specimen(case / "environment/data", name)
        make_book(case, name)
        direct = source_valuation(case, {})
        for key, expected in hand_targets.items():
            check("hand", name, "clean", key, "public solver", float(direct[key]), expected)
    for name, (hand_case, py_edit, xl_edit) in MUTATIONS.items():
        case = work / name / "dcf-00-saas"
        write_specimen(case / "environment/data", hand_case)
        make_book(case, name, mutant(model, py_edit), mutant(reference, xl_edit))

    files = sorted(pending.glob("*.xlsx"))
    batches = []
    results = {}
    for start in range(0, len(files), 10):
        source, output = work / f"input-{start}", work / f"output-{start}"
        source.mkdir()
        for path in files[start:start + 10]:
            path.rename(source / path.name)
            results[path.stem] = output / path.name
        batches.append((source, output))
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(recalc_batch, batches))

    for task in cases:
        scenarios = scenarios_for(task)
        for scenario, entry in {**scenarios, "published": scenarios["base"]}.items():
            values, residuals = read_valuation(results[f"{task.name}-{scenario}"], scenario in ("base", "operations", "collection"))
            group = "published_excel" if scenario == "published" else "excel"
            for sheet, targets in entry["expected"].items():
                for cell, target in targets.items():
                    key = sheet + "!" + cell
                    check(group, task.name, scenario, key, "Calc", values[key], target)
            for label, residual, _ in residuals:
                check("identities", task.name, scenario, label, "Calc", residual, 0)
        for variant in ["cash", "split"]:
            base, changed = task.name + "-base", task.name + "-" + variant
            for impl, initial, final in [
                ("Python", python_outputs[base], python_outputs[changed]),
                ("Excel", read_valuation(results[base])[0], read_valuation(results[changed])[0]),
            ]:
                for key, expected in variant_expectations(initial, variant).items():
                    check("relationship", task.name, variant, key, impl, final[key], expected)
    for name, targets in HAND_CASES.items():
        for impl, values in [("Python", python_outputs[name]), ("Excel", read_valuation(results[name])[0])]:
            for key, target in targets.items():
                check("hand", name, "clean", key, impl, values[key], target)

    controls = []
    for name, (hand_case, _, _) in MUTATIONS.items():
        expected = HAND_CASES[hand_case]["DCF!B9"]
        py = python_outputs[name]["DCF!B9"]
        xl = read_valuation(results[name])[0]["DCF!B9"]
        controls.append(dict(fault=name, case=hand_case, expected=expected, python=py, excel=xl,
                             both_agree=close(py, xl), caught=not close(py, expected) and not close(xl, expected)))
    return controls


def inspect_release(dataset, expected_freeze=None):
    cases = sorted(path for path in dataset.glob("dcf-*") if path.is_dir())
    if not cases:
        raise ValueError(f"No DCF tasks in {dataset}")
    freeze = frozen_inputs(cases)
    if expected_freeze:
        previous = json.loads(expected_freeze.read_text())
        if previous.get("passed") is not True or previous["freeze"] != freeze:
            raise ValueError("Frozen inputs or verifier sources have changed. Review the release before comparing trials.")
    return cases, freeze


def run(dataset, destination, expected_freeze=None):
    cases, freeze = inspect_release(dataset, expected_freeze)
    counts, passed = Counter(), Counter()
    destination.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temp, tempfile.TemporaryDirectory(dir=destination) as report_dir:
        staging = Path(report_dir)
        with (staging / "checks.csv").open("w", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["method", "task", "scenario", "metric", "implementation", "actual", "expected", "passed"])

            def check(method, task, scenario, metric, implementation, actual, target):
                expected = float(target)
                ok = close(actual, expected)
                counts[method] += 1
                passed[method] += int(ok)
                writer.writerow([method, task, scenario, metric, implementation, actual, expected, ok])

            faults = evaluate(cases, Path(temp), check)
        if frozen_inputs(cases) != freeze:
            raise RuntimeError("Inputs changed during validation")
        success = counts == passed and all(f["both_agree"] and f["caught"] for f in faults)
        summary = dict(passed=success, suite_size=len(cases), freeze=freeze,
                       groups={k: {"passed": passed[k], "total": counts[k]} for k in sorted(counts)},
                       shared_fault_controls=faults, checks_sha256=digest(staging / "checks.csv"))
        (staging / "results.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
        for filename in ("checks.csv", "results.json"):
            os.replace(staging / filename, destination / filename)
    print(f"{sum(passed.values())}/{sum(counts.values())} checks; {len(faults)} shared faults tested. Freeze {freeze['sha256']}")
    if not success:
        raise ValueError(f"GT validation failed. See {destination / 'checks.csv'} and the shared fault controls.")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("destination", type=Path, nargs="?", help="Directory for checks.csv and results.json")
    parser.add_argument("--expect-freeze", type=Path, help="Require the same inputs as this successful results.json")
    parser.add_argument("--check-freeze", type=Path, help="Only verify the stored release and verifier fingerprints")
    args = parser.parse_args()
    if args.check_freeze:
        if args.destination or args.expect_freeze:
            parser.error("--check-freeze takes only the dataset and a successful saved report")
        _, freeze = inspect_release(args.dataset, args.check_freeze)
        print(freeze["sha256"])
    elif args.destination:
        run(args.dataset.resolve(), args.destination.resolve(), args.expect_freeze)
    else:
        parser.error("Specify a report directory or --check-freeze")
