"""4-Model Harbor Pilot Runner for secana_hard (VDR-aware for large CSV ledgers).

Reuses `secana20.gateway` directly so you can benchmark the exact same 4 models
(GPT-6.2-Sol, DeepSeek V4.1 Flash, Qwen4-Max, GLM-5.3) on the 6 ultra-hard tasks.
For large CSV ledgers (>40 rows), passes schema + exact row count + first 8 rows
in the prompt while the full raw CSV lives on disk at `/work/data/...` for the
model's Python program to read and aggregate.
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

from harbor.agents.base import BaseAgent
from openpyxl import load_workbook

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
MODELS = {
    "sol": "openai/gpt-6.2-sol",
    "deepseek": "dashscope.deepseek-v4.1-flash-1017",
    "qwen": "qwen4-max",
    "glm": "dashscope.glm-5.3",
}
HARD_TASKS = [
    "hard-01-company-dcf-forensic",
    "hard-02-industry-supply-cost-curve",
    "hard-03-company-forensic-qoe-credit",
    "hard-04-industry-comps-calendar-split",
    "hard-05-company-sotp-ma-swap-credit",
    "hard-06-industry-cohort-unit-econ",
]
SYSTEM = (
    "You are a senior buy-side financial & industry research analyst. Return only a complete Python 3 program. "
    "It will run in an offline Linux workspace at `/work` with the standard library and openpyxl, where ALL full "
    "primary filings and raw multi-thousand-row VDR CSV ledgers are located under `/work/data/`. "
    "Large CSV files are previewed below with headers and sample rows—your Python program MUST read and aggregate "
    "the full CSV files on disk at `/work/data/...`. Populate `/work/output.xlsx` (Scorecard tab) and write a "
    "complete, well-structured, source-cited institutional research report to `/work/report.md` labeling each "
    "headline conclusion with its exact `metric_id` and citing the authoritative `/work/data/` filenames used. "
    "Only execution errors or missing files allow one repair; you receive no grading feedback."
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
        elif path.suffix in {".txt", ".md"}:
            body = path.read_text(encoding="utf-8")
            exhibits.append(f"FILE /work/data/{rel}\n{body}")
    return "\n\n".join(exhibits)


class HardPilot(BaseAgent):
    @staticmethod
    def name():
        return "secana-hard-pilot"

    def version(self):
        return "2"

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
        data = Path(os.environ["SECANA_HARD_TASKS"]) / task.name / "environment/data"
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
                "python3 /work/analyst.py && test -s /work/output.xlsx && test -s /work/report.md",
                cwd="/work", timeout_sec=120,
            )
            diagnostic = ((result.stdout or "") + "\n" + (result.stderr or ""))[-3000:]
            (dest / "execution.json").write_text(json.dumps(dict(exit_code=result.return_code, diagnostic=diagnostic)))
            if result.return_code == 0:
                break
            messages.extend([
                dict(role="assistant", content=content),
                dict(role="user", content="Execution failed or a required file was missing. Return the corrected complete program.\n" + diagnostic),
            ])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=list(MODELS), action="append")
    parser.add_argument("--tasks", type=Path, default=HERE / "tasks")
    parser.add_argument("--jobs", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--prefix", default="hard6")
    parser.add_argument("--task", action="append", choices=HARD_TASKS)
    args = parser.parse_args()
    tags = args.model or list(MODELS)
    path_val = os.environ.get("PATH", "")
    if "/usr/local/bin" not in path_val.split(":"):
        path_val = "/usr/local/bin:" + path_val
    env = dict(
        os.environ,
        PATH=path_val,
        PYTHONPATH=str(ROOT),
        SECANA_HARD_TASKS=str(args.tasks.resolve()),
        LITELLM_LOCAL_MODEL_COST_MAP="True",
    )
    domestic_key = env.pop("ENVMUX_API_KEY", None)
    if any(tag != "sol" for tag in tags):
        if not env.get("ENVMUX_BASE_URL"):
            parser.error("Set ENVMUX_BASE_URL to the domestic gateway's v1 base URL.")
        domestic_key = domestic_key or getpass.getpass("Domestic gateway key (hidden): ")
    args.jobs.mkdir(parents=True, exist_ok=True)

    def launch(tag):
        job_name = args.prefix + "-" + tag
        cmd = [
            str(Path(sys.executable).with_name("harbor")), "run", "-p", env["SECANA_HARD_TASKS"],
            "-a", "secana_hard.pilot_hard:HardPilot", "-m", MODELS[tag], "-n", str(args.workers),
            "--jobs-dir", str(args.jobs.resolve()), "--job-name", job_name,
        ]
        for task in args.task or HARD_TASKS:
            cmd.extend(["-i", task])
        child = env.copy()
        if tag != "sol":
            child.pop("SECANA_SOL_API_KEY", None)
            child["ENVMUX_API_KEY"] = domestic_key
        with (args.jobs / (job_name + ".log")).open("w") as log:
            return subprocess.run(cmd, env=child, stdout=log, stderr=subprocess.STDOUT, cwd=ROOT).returncode

    with ThreadPoolExecutor(len(tags)) as pool:
        return max(pool.map(launch, tags))


if __name__ == "__main__":
    sys.exit(main())
