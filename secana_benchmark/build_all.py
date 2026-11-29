"""One-command zero-human-in-the-loop Harbor generator for secana_eval.

Usage:
    python3 secana_benchmark/build_all.py --seed 202611 --waves 2 --out secana_eval
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil

from dataroom import emit_dataroom
from public_solver import solve_public_dataroom
from verifier import grade_submission
from world import ARCHETYPES, build_world

HERE = Path(__file__).resolve().parent

DOCKERFILE = """FROM debian:12-slim
RUN set -eu; \\
    if [ -f /etc/apt/sources.list.d/debian.sources ]; then \\
      cp /etc/apt/sources.list.d/debian.sources /tmp/debian.sources.bak; \\
      sed -i 's|deb.debian.org|mirrors.aliyun.com|g' /etc/apt/sources.list.d/debian.sources; \\
      if ! apt-get -o Acquire::Retries=2 -o Acquire::http::Timeout=15 update; then \\
        mv /tmp/debian.sources.bak /etc/apt/sources.list.d/debian.sources; \\
        apt-get -o Acquire::Retries=2 update; \\
      fi; \\
      rm -f /tmp/debian.sources.bak; \\
    else \\
      apt-get -o Acquire::Retries=2 update; \\
    fi; \\
    DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \\
      bash python3 python3-openpyxl libreoffice-calc ca-certificates && \\
    rm -rf /var/lib/apt/lists/*
WORKDIR /work
COPY data /work/data
"""


def _dir_sha256(root: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        if p.is_file():
            h.update(p.relative_to(root).as_posix().encode("utf-8"))
            h.update(p.read_bytes())
    return h.hexdigest()


def build_all(out_dir: Path, seed: int, waves: int, manifest_path: Path,
              count: int | None = None, start_wave: int = 1) -> None:
    if waves < 1 or start_wave < 1 or (count is not None and not 1 <= count <= waves * len(ARCHETYPES)):
        raise ValueError("Specify positive waves/start-wave and count within the requested waves.")
    if out_dir.exists() and any(out_dir.iterdir()):
        raise ValueError(f"Choose a new or empty output directory: {out_dir}")
    out_dir.mkdir(parents=True, exist_ok=True)

    manifest_tasks = []
    idx = 1
    for wave in range(start_wave - 1, start_wave - 1 + waves):
        for arch in ARCHETYPES:
            if count is not None and idx > count:
                break
            world = build_world(arch, seed, wave, idx)
            idx += 1
            tid = world["task_id"]
            task_dir = out_dir / tid
            data_dir = task_dir / "environment" / "data"
            sol_dir = task_dir / "solution"
            test_dir = task_dir / "tests"
            for d in (data_dir, sol_dir, test_dir):
                d.mkdir(parents=True, exist_ok=True)

            # Stage 1: Emit messy unstructured offline Data Room + blank template + instruction.md
            instruction = emit_dataroom(world, data_dir)
            (task_dir / "instruction.md").write_text(instruction.strip() + "\n", encoding="utf-8")

            # Stage 2: Write Harbor v1.4 task.toml & Dockerfile
            desc = f"Company research ({arch}): {world['company_name']} ({world['ticker']}) as of {world['valuation_date']}"
            (task_dir / "task.toml").write_text(
                f'''schema_version = "1.4"
artifacts = ["/work/report.md", "/work/output.xlsx"]
[task]
name = "secana-eval/{tid}"
description = "{desc}"
[agent]
timeout_sec = 900
[environment]
build_timeout_sec = 1200
cpus = 1
memory_mb = 1536
storage_mb = 4096
network_mode = "no-network"
workdir = "/work"
[verifier]
timeout_sec = 180
environment_mode = "separate"
[verifier.environment]
build_timeout_sec = 1200
cpus = 1
memory_mb = 1536
network_mode = "no-network"
workdir = "/tests"
''',
                encoding="utf-8",
            )
            (task_dir / "environment" / "Dockerfile").write_text(DOCKERFILE, encoding="utf-8")

            # Stage 3: Write Path A Ground Truth & Verifier under tests/
            gt_payload = {
                "task_id": tid,
                "archetype": arch,
                "company_name": world["company_name"],
                "ticker": world["ticker"],
                "valuation_date": world["valuation_date"],
                "metrics": world["metrics"],
            }
            (test_dir / "gt.json").write_text(
                json.dumps(gt_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
            shutil.copyfile(HERE / "verifier.py", test_dir / "verifier.py")
            shutil.copyfile(HERE / "xlsx_io.py", test_dir / "xlsx_io.py")
            test_sh = test_dir / "test.sh"
            test_sh.write_text(
                "#!/bin/sh\nset -eu\npython3 /tests/verifier.py /work/output.xlsx /work/report.md /tests/gt.json /logs/verifier\n",
                encoding="utf-8",
            )
            test_sh.chmod(0o755)

            # Stage 4: Path B (Zero-Private-Input Public Solver) -> solution/reference.{xlsx,md}
            ref_xlsx = sol_dir / "reference.xlsx"
            ref_md = sol_dir / "reference_report.md"
            solve_public_dataroom(data_dir, ref_xlsx, ref_md)

            # Gate: Dual-path agreement check (Path B public solver MUST score exact 1.0 against Path A gt.json!)
            score, details = grade_submission(ref_xlsx, ref_md, gt_payload)
            if score != 1.0:
                failed = {k: v for k, v in details["metrics"].items() if not v["ok"]}
                rep_failed = {k: v for k, v in details["report_grounding"]["details"].items() if not v["ok"]}
                raise RuntimeError(
                    f"Dual-path verification FAILED for {tid}: score={score}, excel_failed={failed}, report_failed={rep_failed}"
                )

            solve_sh = sol_dir / "solve.sh"
            solve_sh.write_text(
                "#!/bin/sh\nset -eu\ncp /solution/reference.xlsx /work/output.xlsx\ncp /solution/reference_report.md /work/report.md\n",
                encoding="utf-8",
            )
            solve_sh.chmod(0o755)

            data_files = sorted(p.relative_to(data_dir).as_posix() for p in data_dir.rglob("*") if p.is_file())
            total_bytes = sum(p.stat().st_size for p in data_dir.rglob("*") if p.is_file())
            manifest_tasks.append(
                {
                    "task_id": tid,
                    "archetype": arch,
                    "wave": world["wave"],
                    "company_name": world["company_name"],
                    "ticker": world["ticker"],
                    "sector": world["sector"],
                    "valuation_date": world["valuation_date"],
                    "metrics_count": len(world["metrics"]),
                    "headlines_count": sum(1 for m in world["metrics"] if m["headline"]),
                    "dataroom_files": len(data_files),
                    "dataroom_bytes": total_bytes,
                    "dataroom_sha256": _dir_sha256(data_dir),
                    "dual_path_oracle_score": score,
                }
            )
            print(f"[OK] {tid:38s} | {world['ticker']:4s} | files={len(data_files):2d} | metrics={len(world['metrics'])} | dual_path_score={score:.4f}")

    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest = {
        "benchmark": "secana_eval",
        "schema_version": "1.4",
        "seed": seed,
        "waves": waves,
        "start_wave": start_wave,
        "total_tasks": len(manifest_tasks),
        "archetypes": ARCHETYPES,
        "tasks": manifest_tasks,
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\nBuilt {len(manifest_tasks)} Harbor tasks in {out_dir} (manifest -> {manifest_path}).")


def main() -> None:
    p = argparse.ArgumentParser(description="Build secana_eval Harbor benchmark tasks.")
    p.add_argument("--seed", type=int, default=202611)
    p.add_argument("--waves", type=int, default=2)
    p.add_argument("--start-wave", type=int, default=1)
    p.add_argument("--count", type=int, help="Emit the first N instances in wave order.")
    p.add_argument("--out", type=Path, default=Path("secana_eval"))
    p.add_argument("--manifest", type=Path, default=Path("secana_eval_results/manifest.json"))
    args = p.parse_args()
    build_all(args.out, args.seed, args.waves, args.manifest, args.count, args.start_wave)


if __name__ == "__main__":
    main()
