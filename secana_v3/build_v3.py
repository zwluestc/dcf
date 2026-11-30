"""One-command builder for the 10-task secana_v3 Harbor v1.4 L1-L5 benchmark suite.

Usage:
    python3 -B secana_v3/build_v3.py --seed 202612 --out secana_v3/tasks
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from tasks_1_to_6 import (
    V3_MAP_1_TO_6,
    build_v3_world_1_to_6,
    emit_v3_dataroom_1_to_6,
    solve_v3_public_1_to_6,
)
from tasks_7_to_10 import (
    V3_NEW_IDS,
    build_v3_world_7_to_10,
    emit_v3_dataroom_7_to_10,
    solve_v3_public_7_to_10,
)
from verifier_v3 import grade_submission_v3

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


def build_v3_suite(out_dir: Path, seed: int, manifest_path: Path, local_image: str | None = None) -> None:
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    dockerfile_text = (
        f"FROM {local_image}\nWORKDIR /work\nCOPY data /work/data\n"
        if local_image
        else DOCKERFILE
    )

    all_specs = [(v3_id, hard_arch, True) for v3_id, hard_arch in V3_MAP_1_TO_6] + [
        (v3_id, v3_id, False) for v3_id in V3_NEW_IDS
    ]

    tasks_meta = []
    for v3_id, arch_or_id, is_1_to_6 in all_specs:
        if is_1_to_6:
            world = build_v3_world_1_to_6(v3_id, arch_or_id, seed)
        else:
            world = build_v3_world_7_to_10(v3_id, seed)

        tdir = out_dir / v3_id
        data_dir = tdir / "environment" / "data"
        sol_dir = tdir / "solution"
        test_dir = tdir / "tests"
        for d in (data_dir, sol_dir, test_dir):
            d.mkdir(parents=True, exist_ok=True)

        if is_1_to_6:
            instruction, auth_sources = emit_v3_dataroom_1_to_6(world, data_dir)
        else:
            instruction, auth_sources = emit_v3_dataroom_7_to_10(world, data_dir)

        (tdir / "instruction.md").write_text(instruction.strip() + "\n", encoding="utf-8")

        all_files = sorted(p.relative_to(data_dir).as_posix() for p in data_dir.rglob("*") if p.is_file())
        total_bytes = sum(p.stat().st_size for p in data_dir.rglob("*") if p.is_file())

        desc = f"v3 L1-L5 research ({v3_id}): {world['company_name']} ({world['ticker']}) as of {world['valuation_date']}"
        (tdir / "task.toml").write_text(
            f'''schema_version = "1.4"
artifacts = ["/work/report.md", "/work/output.xlsx", "/work/report_facts.json"]
[task]
name = "secana-v3/{v3_id}"
description = "{desc}"
[agent]
timeout_sec = 2400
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
        (tdir / "environment" / "Dockerfile").write_text(dockerfile_text, encoding="utf-8")

        gt_payload = {
            "task_id": v3_id,
            "company_name": world["company_name"],
            "ticker": world["ticker"],
            "sector": world["sector"],
            "valuation_date": world["valuation_date"],
            "valid_sources": all_files,
            "authoritative_sources": auth_sources,
            "metrics": world["metrics"],
            "trends": world["trends"],
            "attributions": world["attributions"],
            "value_drivers": world["value_drivers"],
        }
        (test_dir / "gt.json").write_text(json.dumps(gt_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        shutil.copyfile(HERE / "verifier_v3.py", test_dir / "verifier_v3.py")
        shutil.copyfile(HERE / "xlsx_io.py", test_dir / "xlsx_io.py")
        test_sh = test_dir / "test.sh"
        test_sh.write_text(
            "#!/bin/sh\nset -eu\npython3 /tests/verifier_v3.py /work/output.xlsx /work/report_facts.json /work/report.md /tests/gt.json /logs/verifier\n",
            encoding="utf-8",
        )
        test_sh.chmod(0o755)

        ref_xlsx = sol_dir / "reference.xlsx"
        ref_facts = sol_dir / "reference_facts.json"
        ref_md = sol_dir / "reference_report.md"
        if is_1_to_6:
            solve_v3_public_1_to_6(v3_id, data_dir, ref_xlsx, ref_facts, ref_md)
        else:
            solve_v3_public_7_to_10(v3_id, data_dir, ref_xlsx, ref_facts, ref_md)

        score, details = grade_submission_v3(ref_xlsx, ref_facts, ref_md, gt_payload)
        if score != 1.0:
            raise RuntimeError(f"Dual-path check FAILED for {v3_id}: score={score}, layers={details['layers']}, penalties={details['penalties']}")

        solve_sh = sol_dir / "solve.sh"
        solve_sh.write_text(
            "#!/bin/sh\nset -eu\n"
            "cp /solution/reference.xlsx /work/output.xlsx\n"
            "cp /solution/reference_facts.json /work/report_facts.json\n"
            "cp /solution/reference_report.md /work/report.md\n",
            encoding="utf-8",
        )
        solve_sh.chmod(0o755)

        vd0 = world["value_drivers"][0]
        at0 = world["attributions"][0]
        tasks_meta.append({
            "task_id": v3_id,
            "company_name": world["company_name"],
            "ticker": world["ticker"],
            "sector": world["sector"],
            "valuation_date": world["valuation_date"],
            "metrics_count": len(world["metrics"]),
            "trends_count": len(world["trends"]),
            "l4_top1_driver": at0["top_drivers"][0]["factor"],
            "l4_gap_ratio": at0["top1_to_top2_ratio"],
            "l5_top1_driver": vd0["ranked_drivers"][0]["variable"],
            "l5_gap_12_ratio": vd0["gap_12_ratio"],
            "l5_gap_23_ratio": vd0["gap_23_ratio"],
            "dataroom_files": len(all_files),
            "dataroom_kb": round(total_bytes / 1024.0, 1),
            "dataroom_sha256": _dir_sha256(data_dir),
            "dual_path_oracle_score": score,
        })
        print(
            f"[OK] {v3_id:38s} | files={len(all_files):2d} | {total_bytes/1024:6.1f} KB | "
            f"m={len(world['metrics']):2d} | L5#1={vd0['ranked_drivers'][0]['variable']:24s} ({vd0['gap_12_ratio']:.2f}x) | dual={score:.4f}"
        )

    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest = {
        "benchmark": "secana_v3",
        "version": "3.0-L1-L5",
        "schema_version": "1.4",
        "seed": seed,
        "total_tasks": len(tasks_meta),
        "tasks": tasks_meta,
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\nBuilt {len(tasks_meta)} secana_v3 L1-L5 Harbor tasks in {out_dir}.")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--seed", type=int, default=202612)
    p.add_argument("--out", type=Path, default=Path("secana_v3/tasks"))
    p.add_argument("--manifest", type=Path, default=Path("secana_v3/results/manifest.json"))
    p.add_argument("--local-image", default=None, help="Optional cached local Docker base image (e.g. dcfeval-calc:v1)")
    args = p.parse_args()
    build_v3_suite(args.out, args.seed, args.manifest, args.local_image)


if __name__ == "__main__":
    main()
