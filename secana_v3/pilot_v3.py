"""4-Model Harbor Pilot Runner for secana_v3 (10 L1-L5 tasks, 3 interlocked deliverables).

Reuses `secana20.gateway` directly so you can benchmark the exact same 4 frontier models
(GPT-6.2-Sol, DeepSeek V4.1 Flash 1017, Qwen4-Max, GLM-5.3) on all 10 L1-L5 tasks.
"""
from __future__ import annotations

import argparse
import asyncio
from concurrent.futures import ThreadPoolExecutor
import getpass
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

from harbor.agents.base import BaseAgent
from openpyxl import load_workbook

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
MODELS = {
    "sol": "openai/gpt-6.2-sol",
    "kimi": "dashscope.kimi-k3.1-pro",
    "deepseek": "dashscope.deepseek-v4.1-flash-1017",
    "qwen": "qwen4-max",
    "glm": "dashscope.glm-5.3",
}
V3_TASKS = [
    "v3-01-cloud-dcf-forensic",
    "v3-02-separator-supply-cost-curve",
    "v3-03-medtech-forensic-qoe-credit",
    "v3-04-industrial-comps-calendar-split",
    "v3-05-conglom-sotp-ma-swap-credit",
    "v3-06-saas-cohort-unit-econ",
    "v3-07-salt-mining-unit-cost-dcf",
    "v3-08-retail-same-store-lease-qoe",
    "v3-09-semi-cycle-inventory-fab",
    "v3-10-power-utility-rab-tariff",
]
SYSTEM = (
    "You are a senior buy-side equity & industry research analyst. Return only a complete Python 3 program. "
    "It will execute in an offline Linux container at `/work` with the standard library and openpyxl, where ALL "
    "primary filings, regulatory orders, historical KPI dispersion CSVs, and raw multi-thousand-row VDR CSV ledgers "
    "live under `/work/data/`. Large CSVs are previewed below with headers and first 8 rows—your Python code MUST "
    "read and aggregate the full CSV files on disk at `/work/data/...`. "
    "Produce ALL THREE strictly consistent deliverables: "
    "(1) `/work/output.xlsx` (Scorecard tab from `/work/data/scorecard_template.xlsx`), "
    "(2) `/work/report_facts.json` (populating every section of `/work/data/facts_template.json`: claims, 1st/2nd-derivative trends, L4 attribution bridges, and L5 ±1σ Tornado value drivers), and "
    "(3) `/work/report.md` (complete institutional research report with Markdown sections, labeled headline conclusions using exact `metric_id`s, accurate 1st/2nd-derivative trend direction prose, discussion of Rank #1 attribution & Top-2 Tornado drivers, and real `/work/data/` filenames). "
    "Only execution errors or missing files allow one repair turn; no grading feedback is provided."
)


def public_exhibits_vdr(data: Path) -> str:
    exhibits = []
    for path in sorted(data.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(data).as_posix()
        if path.suffix == ".xlsx":
            book = load_workbook(path, read_only=True, data_only=True)
            try:
                body = json.dumps({sheet.title: list(sheet.values) for sheet in book}, ensure_ascii=False)
            finally:
                book.close()
            exhibits.append(f"FILE /work/data/{rel}\n{body}")
        elif path.suffix == ".csv":
            lines = path.read_text(encoding="utf-8").splitlines()
            if len(lines) <= 45:
                body = "\n".join(lines)
                exhibits.append(f"FILE /work/data/{rel} (FULL CSV, {len(lines)-1} data rows)\n{body}")
            else:
                preview = "\n".join(lines[:9])
                exhibits.append(
                    f"FILE /work/data/{rel} (LARGE CSV PREVIEW: {len(lines)-1} total data rows on disk — "
                    f"read the FULL file at `/work/data/{rel}` in Python! First 8 rows shown):\n{preview}\n..."
                )
        elif path.suffix in {".txt", ".md", ".json"}:
            body = path.read_text(encoding="utf-8")
            exhibits.append(f"FILE /work/data/{rel}\n{body}")
    return "\n\n".join(exhibits)


class V3Pilot(BaseAgent):
    @staticmethod
    def name():
        return "secana-v3-pilot"

    def version(self):
        return "3"

    async def setup(self, environment):
        pass

    async def run(self, instruction, environment, context):
        from secana20.gateway import complete_domestic, complete_sol

        model = self.model_name
        if model not in MODELS.values():
            raise ValueError(f"Unexpected model {model}")
        if model == MODELS["sol"]:
            solve = complete_sol
            key_file = os.environ.get("SECANA_SOL_KEY_FILE", Path.home() / ".config/tb-sci/gpt-eval.key")
            key = os.environ.get("SECANA_SOL_API_KEY") or Path(key_file).read_text().strip()
        else:
            solve = complete_domestic
            key = os.environ["ENVMUX_API_KEY"]

        self.logs_dir.mkdir(parents=True, exist_ok=True)
        trial = json.loads((self.logs_dir.parent / "config.json").read_text())
        task = Path(trial["task"]["path"])
        data = Path(os.environ["SECANA_V3_TASKS"]) / task.name / "environment/data"
        messages = [
            dict(role="system", content=SYSTEM),
            dict(role="user", content=instruction + "\n\nPublic VDR Exhibits:\n" + public_exhibits_vdr(data)),
        ]
        context.n_input_tokens = context.n_output_tokens = 0
        for turn in (1, 2):
            dest = self.logs_dir / f"turn-{turn}"
            reply = await asyncio.to_thread(solve, key, model, messages, dest)
            usage = reply.get("usage") or {}
            context.n_input_tokens += usage.get("input_tokens", usage.get("prompt_tokens", 0))
            context.n_output_tokens += usage.get("output_tokens", usage.get("completion_tokens", 0))
            content = reply["content"]
            blocks = re.findall(r"```(?:python3?|py)?\s*\n(.*?)```", content, re.S | re.I)
            script = dest / "analyst.py"
            script.write_text(blocks[-1] if blocks else content)
            await environment.upload_file(script, "/work/analyst.py")
            result = await environment.exec(
                "python3 /work/analyst.py && test -s /work/output.xlsx && test -s /work/report_facts.json && test -s /work/report.md",
                cwd="/work",
                timeout_sec=150,
            )
            diagnostic = ((result.stdout or "") + "\n" + (result.stderr or ""))[-3000:]
            (dest / "execution.json").write_text(json.dumps(dict(exit_code=result.return_code, diagnostic=diagnostic)))
            if result.return_code == 0:
                break
            messages.extend([
                dict(role="assistant", content=content),
                dict(
                    role="user",
                    content="Execution failed or one of the 3 required deliverables (/work/output.xlsx, /work/report_facts.json, /work/report.md) was missing/empty. Return the corrected complete program.\n" + diagnostic,
                ),
            ])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=list(MODELS), action="append")
    parser.add_argument("--tasks", type=Path, default=HERE / "tasks")
    parser.add_argument("--jobs", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--prefix", default="v3eval")
    parser.add_argument("--task", action="append", choices=V3_TASKS)
    args = parser.parse_args()
    tags = args.model or list(MODELS)
    path_val = os.environ.get("PATH", "")
    if "/usr/local/bin" not in path_val.split(":"):
        path_val = "/usr/local/bin:" + path_val
    env = dict(
        os.environ,
        PATH=path_val,
        PYTHONPATH=str(ROOT),
        SECANA_V3_TASKS=str(args.tasks.resolve()),
        LITELLM_LOCAL_MODEL_COST_MAP="True",
    )
    domestic_key = env.pop("ENVMUX_API_KEY", None)
    if any(tag != "sol" for tag in tags):
        if not env.get("ENVMUX_BASE_URL"):
            parser.error("Set ENVMUX_BASE_URL to the domestic gateway's v1 base URL.")
        domestic_key = domestic_key or getpass.getpass("Domestic gateway key (hidden): ")
    args.jobs.mkdir(parents=True, exist_ok=True)

    def launch(idx_tag):
        idx, tag = idx_tag
        if idx > 0:
            time.sleep(idx * 8)
        job_name = args.prefix + "-" + tag
        cmd = [
            str(Path(sys.executable).with_name("harbor")), "run", "-p", env["SECANA_V3_TASKS"],
            "-a", "secana_v3.pilot_v3:V3Pilot", "-m", MODELS[tag], "-n", str(args.workers),
            "--jobs-dir", str(args.jobs.resolve()), "--job-name", job_name,
        ]
        for task in args.task or V3_TASKS:
            cmd.extend(["-i", task])
        child = env.copy()
        if tag != "sol":
            child.pop("SECANA_SOL_API_KEY", None)
            child["ENVMUX_API_KEY"] = domestic_key
        subprocess.run(cmd, env=child, check=True)

    with ThreadPoolExecutor(max_workers=len(tags)) as pool:
        for _ in pool.map(launch, enumerate(tags)):
            pass


if __name__ == "__main__":
    main()
