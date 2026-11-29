"""Run the preselected SECANA tasks with a common code-generation protocol."""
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
PILOT_TASKS = json.loads((HERE / "pilot_tasks.json").read_text())
SYSTEM = ("You are a buy-side financial analyst. Return only a complete Python 3 program. It will run in an "
          "offline Linux workspace with the standard library and openpyxl. Read the public exhibits, fill the "
          "provided scorecard workbook and write the company report. Use the exact metric IDs to label the "
          "headline conclusions. You may use computed values. Only execution errors or missing files allow one "
          "repair; you receive no grading feedback.")


def public_exhibits(data):
    exhibits = []
    for path in sorted(data.rglob("*")):
        if not path.is_file():
            continue
        if path.suffix == ".xlsx":
            book = load_workbook(path, read_only=True, data_only=True)
            try:
                body = json.dumps({sheet.title: list(sheet.values) for sheet in book}, ensure_ascii=False)
            finally:
                book.close()
        elif path.suffix in {".txt", ".csv", ".md"}:
            body = path.read_text()
        else:
            raise ValueError(f"Unsupported exhibit: {path.name}")
        exhibits.append(f"FILE {path.relative_to(data)}\n{body}")
    return "\n\n".join(exhibits)


class Pilot(BaseAgent):
    @staticmethod
    def name():
        return "secana-pilot"

    def version(self):
        return "1"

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
        if task.name not in PILOT_TASKS:
            raise ValueError(f"Unknown pilot task {task.name}")
        data = Path(os.environ["SECANA_TASKS"]) / task.name / "environment/data"
        messages = [
            dict(role="system", content=SYSTEM),
            dict(role="user", content=instruction + "\n\nPublic exhibits:\n" + public_exhibits(data)),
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
                cwd="/work", timeout_sec=90,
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
    parser.add_argument("--tasks", type=Path, required=True)
    parser.add_argument("--jobs", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--prefix", default="pilot")
    parser.add_argument("--task", action="append", choices=PILOT_TASKS)
    args = parser.parse_args()
    tags = args.model or list(MODELS)
    env = dict(os.environ, PYTHONPATH=str(ROOT), SECANA_TASKS=str(args.tasks.resolve()), LITELLM_LOCAL_MODEL_COST_MAP="True")
    domestic_key = env.pop("ENVMUX_API_KEY", None)
    if any(tag != "sol" for tag in tags):
        if not env.get("ENVMUX_BASE_URL"):
            parser.error("Set ENVMUX_BASE_URL to the domestic gateway's v1 base URL.")
        domestic_key = domestic_key or getpass.getpass("Domestic gateway key (hidden): ")
    args.jobs.mkdir(parents=True, exist_ok=True)

    def launch(tag):
        job_name = args.prefix + "-" + tag
        cmd = [
            str(Path(sys.executable).with_name("harbor")), "run", "-p", env["SECANA_TASKS"],
            "-a", "secana20.pilot:Pilot", "-m", MODELS[tag], "-n", str(args.workers),
            "--jobs-dir", str(args.jobs.resolve()), "--job-name", job_name,
        ]
        for task in args.task or PILOT_TASKS:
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
