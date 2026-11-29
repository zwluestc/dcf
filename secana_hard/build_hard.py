"""One-command builder for the 6-task secana_hard Harbor v1.4 benchmark suite.

Usage:
    python3 -B secana_hard/build_hard.py --seed 202612 --out secana_hard/tasks
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil

from dataroom_hard import emit_hard_dataroom
from public_solver_hard import solve_hard_public
from verifier import grade_submission
from world_hard import HARD_ARCHETYPES, build_hard_world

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


def build_hard_suite(out_dir: Path, seed: int, manifest_path: Path) -> None:
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    tasks_meta = []
    for arch in HARD_ARCHETYPES:
        world = build_hard_world(arch, seed)
        tid = world["task_id"]
        tdir = out_dir / tid
        data_dir = tdir / "environment" / "data"
        sol_dir = tdir / "solution"
        test_dir = tdir / "tests"
        for d in (data_dir, sol_dir, test_dir):
            d.mkdir(parents=True, exist_ok=True)

        instruction, auth_sources = emit_hard_dataroom(world, data_dir)
        (tdir / "instruction.md").write_text(instruction.strip() + "\n", encoding="utf-8")

        all_files = sorted(p.relative_to(data_dir).as_posix() for p in data_dir.rglob("*") if p.is_file())
        total_bytes = sum(p.stat().st_size for p in data_dir.rglob("*") if p.is_file())

        desc = f"Hard research ({arch}): {world['company_name']} ({world['ticker']}) as of {world['valuation_date']}"
        (tdir / "task.toml").write_text(
            f'''schema_version = "1.4"
artifacts = ["/work/report.md", "/work/output.xlsx"]
[task]
name = "secana-hard/{tid}"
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
        (tdir / "environment" / "Dockerfile").write_text(DOCKERFILE, encoding="utf-8")

        gt_payload = {
            "task_id": tid,
            "archetype": arch,
            "company_name": world["company_name"],
            "ticker": world["ticker"],
            "valuation_date": world["valuation_date"],
            "valid_sources": all_files,
            "authoritative_sources": auth_sources,
            "metrics": world["metrics"],
        }
        (test_dir / "gt.json").write_text(json.dumps(gt_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        shutil.copyfile(HERE / "verifier.py", test_dir / "verifier.py")
        shutil.copyfile(HERE / "xlsx_io.py", test_dir / "xlsx_io.py")
        test_sh = test_dir / "test.sh"
        test_sh.write_text(
            "#!/bin/sh\nset -eu\npython3 /tests/verifier.py /work/output.xlsx /work/report.md /tests/gt.json /logs/verifier\n",
            encoding="utf-8",
        )
        test_sh.chmod(0o755)

        ref_xlsx = sol_dir / "reference.xlsx"
        ref_md = sol_dir / "reference_report.md"
        solve_hard_public(data_dir, ref_xlsx, ref_md)

        score, details = grade_submission(ref_xlsx, ref_md, gt_payload)
        if score != 1.0:
            ex_fail = {k: v for k, v in details["metrics"].items() if not v["ok"]}
            rp_fail = {k: v for k, v in details["report_grounding"]["details"].items() if not v["ok"]}
            raise RuntimeError(
                f"Dual-path check FAILED for {tid}: score={score}, ex_fail={ex_fail}, rp_fail={rp_fail}, "
                f"struct={details['report_grounding'].get('structure_ok')}, prov={details['report_grounding'].get('provenance_ratio')}"
            )

        solve_sh = sol_dir / "solve.sh"
        solve_sh.write_text(
            "#!/bin/sh\nset -eu\ncp /solution/reference.xlsx /work/output.xlsx\ncp /solution/reference_report.md /work/report.md\n",
            encoding="utf-8",
        )
        solve_sh.chmod(0o755)

        tasks_meta.append({
            "task_id": tid,
            "archetype": arch,
            "company_name": world["company_name"],
            "ticker": world["ticker"],
            "sector": world["sector"],
            "valuation_date": world["valuation_date"],
            "metrics_count": len(world["metrics"]),
            "headlines_count": sum(1 for m in world["metrics"] if m["headline"]),
            "dataroom_files": len(all_files),
            "dataroom_kb": round(total_bytes / 1024.0, 1),
            "dataroom_sha256": _dir_sha256(data_dir),
            "dual_path_oracle_score": score,
        })
        print(f"[OK] {tid:40s} | files={len(all_files):2d} | size={total_bytes/1024:6.1f} KB | metrics={len(world['metrics'])} | dual_path={score:.4f}")

    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest = {
        "benchmark": "secana_hard",
        "version": "2.0",
        "schema_version": "1.4",
        "seed": seed,
        "total_tasks": len(tasks_meta),
        "tasks": tasks_meta,
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\nBuilt {len(tasks_meta)} Hard Mode Harbor tasks in {out_dir}.")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--seed", type=int, default=202612)
    p.add_argument("--out", type=Path, default=Path("secana_hard/tasks"))
    p.add_argument("--manifest", type=Path, default=Path("secana_hard/results/manifest.json"))
    args = p.parse_args()
    build_hard_suite(args.out, args.seed, args.manifest)


if __name__ == "__main__":
    main()
