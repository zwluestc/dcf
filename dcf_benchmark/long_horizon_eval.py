"""Run interactive, three-submission DCF engagements in offline Docker workspaces."""
import argparse
import base64
import contextlib
import fcntl
import json
import os
import random
import re
import shutil
import subprocess
import tempfile
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit
from zipfile import BadZipFile

from openpyxl.utils.exceptions import InvalidFileException

if __package__:
    from .dcf_gate import PHASE_FILES, submit
    from .grade import grade_engagement
else:
    from dcf_gate import PHASE_FILES, submit
    from grade import grade_engagement

if "/usr/local/bin" not in os.environ.get("PATH", "").split(":"):
    os.environ["PATH"] = "/usr/local/bin:" + os.environ.get("PATH", "")

ROOT = Path(__file__).resolve().parents[1]
SLOT_DIR = Path(os.environ.get("DCF_SLOT_DIR", "/tmp/dcf_eval_slots"))


@contextlib.contextmanager
def acquire_slot(pool: str, slots: int):
    """Cross-process non-blocking flock slot limiter to prevent Docker/LibreOffice OOM."""
    if slots <= 0:
        yield
        return
    SLOT_DIR.mkdir(parents=True, exist_ok=True)
    while True:
        for idx in range(slots):
            lock_path = SLOT_DIR / f"{pool}_{idx}.lock"
            fd = os.open(lock_path, os.O_CREAT | os.O_RDWR, 0o666)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                os.close(fd)
                continue
            try:
                yield
            finally:
                try:
                    fcntl.flock(fd, fcntl.LOCK_UN)
                finally:
                    os.close(fd)
            return
        time.sleep(0.15 + random.uniform(0.0, 0.15))
IMAGE = "dcfeval-calc:v1"
DOCKER = ["docker", "run", "--pull=never", "--network=none", "--cap-drop=ALL",
          "--security-opt=no-new-privileges", "--pids-limit=128", "--memory=1536m", "--cpus=1"]
SYSTEM = ("You are a financial modeling agent. Inspect the public exhibits using tools in your offline "
          "Python/openpyxl and LibreOffice workspace. Maintain /work/model.xlsx and /work/ic_memo.md. "
          "Use submit_phase to freeze both artifacts and receive the next instruction.")


def tool(name, description, fields, required):
    properties = {key: {"type": typ, "description": desc} for key, (typ, desc) in fields.items()}
    return {"type": "function", "function": {"name": name, "description": description, "parameters": {
        "type": "object", "properties": properties, "required": required, "additionalProperties": False}}}


TOOLS = [
    tool("list_files", "List files under /work.", {"path": ("string", "Directory, default /work")}, []),
    tool("read_file", "Read a bounded slice of a UTF-8 text file.", {
        "path": ("string", "File under /work"), "start_line": ("integer", "First line, starting at 1"),
        "end_line": ("integer", "Inclusive last line, at most 200 lines per call")}, ["path"]),
    tool("run_python", "Run Python 3 with openpyxl in /work. Files persist. Timeout 65 seconds.",
         {"code": ("string", "Python source")}, ["code"]),
    tool("submit_phase", "Freeze an .xlsx and the current /work/ic_memo.md and receive the next brief.", {
        "phase": ("integer", "1, 2 or 3"), "workbook_path": ("string", "Path to .xlsx under /work")},
         ["phase", "workbook_path"]),
]

# This program runs inside Docker. Even read-only operations resolve paths in
# the agent's filesystem namespace. Only a submitted workbook crosses to the host.
FILE_TOOL = """
import itertools, json, sys
from pathlib import Path
name, args = json.load(sys.stdin)
root = Path('/work')
if name == 'read_ic_memo' and not (root / 'ic_memo.md').is_file():
    sys.exit(0)
path = (root / args.get('path', '/work')).resolve(strict=True)
if path != root and root not in path.parents:
    sys.exit('Expected a path inside /work')
if name == 'list_files':
    print(json.dumps(sorted(p.name for p in itertools.islice(path.iterdir(), 500))))
elif name == 'read_file':
    start = args.get('start_line', 1)
    end = args.get('end_line', start + 79)
    if not 1 <= start <= end < start + 200:
        sys.exit('Request 1 to 200 lines, starting at line 1 or later')
    if path.suffix.lower() == '.xlsx' or not path.is_file() or path.stat().st_size > 8_000_000:
        sys.exit('Use run_python for workbooks or large files')
    with path.open(encoding='utf-8') as f:
        print(''.join(itertools.islice(f, start - 1, end))[:16000], end='')
elif name == 'read_ic_memo':
    if not path.is_file() or path.stat().st_size > 1_000_000:
        sys.exit('Expected an IC memo up to 1 MB')
    sys.stdout.buffer.write(b'+' + path.read_bytes())
else:
    if path.suffix.lower() != '.xlsx' or not path.is_file() or not 0 < path.stat().st_size <= 30_000_000:
        sys.exit('Expected a nonempty .xlsx file up to 30 MB')
    with path.open('rb') as f:
        sys.stdout.buffer.write(f.read(30_000_001))
"""

PYTHON_TOOL = """
import json, subprocess, sys, tempfile
with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
    p = subprocess.run(['timeout','-k','2','65','/usr/bin/python3','-'], input=sys.stdin.buffer.read(),
                       stdout=out, stderr=err)
    def read(stream):
        stream.seek(0)
        data = stream.read(16001)
        return data[:16000].decode(errors='replace') + (' [truncated]' if len(data) > 16000 else '')
    print(json.dumps(dict(exit_code=p.returncode, stdout=read(out), stderr=read(err))))
"""


def write_json(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    tmp.replace(path)


def docker(args, **kwargs):
    proc = subprocess.run(args, capture_output=True, timeout=kwargs.pop("timeout", 85), **kwargs)
    if proc.returncode:
        raise RuntimeError(proc.stderr.decode(errors="replace")[-1200:] or f"Docker exit {proc.returncode}")
    return proc.stdout


class Workspace:
    def __init__(self, task, dest, temp, exec_slots=8):
        self.task, self.dest, self.exec_slots = task, dest, exec_slots
        self.work, self.data = temp / "work", temp / "public"
        self.snapshots = dest / "deliverables"
        self.container = "dcf-" + uuid.uuid4().hex
        self.completed = 0

    def __enter__(self):
        self.work.mkdir()
        self.work.chmod(0o777)
        self.snapshots.mkdir(exist_ok=True)
        shutil.copytree(self.task / "environment/data", self.data)
        docker(DOCKER + ["--rm", "-d", "--name", self.container, "--user=65534:65534", "--read-only",
            "--tmpfs", "/tmp:rw,size=128m,mode=1777", "-e", "HOME=/tmp", "-w", "/work",
            "-v", f"{self.work}:/work:rw", "-v", f"{self.data}:/work/data:ro",
            "-v", f"{self.snapshots}:/work/deliverables:ro", IMAGE, "sleep", "infinity"])
        return self

    def __exit__(self, *exc):
        try:
            docker(["docker", "rm", "-f", self.container], timeout=30)
        except Exception:
            pass

    def execute(self, name, args):
        cmd = ["docker", "exec", "-i", self.container, "/usr/bin/python3", "-I", "-c"]
        if name == "run_python":
            with acquire_slot("exec", self.exec_slots):
                return json.loads(docker(cmd + [PYTHON_TOOL], input=args["code"].encode()))
        if name in ("list_files", "read_file"):
            data = docker(cmd + [FILE_TOOL], input=json.dumps([name, args]).encode()).decode()
            return json.loads(data) if name == "list_files" else data
        if name != "submit_phase":
            raise ValueError("Unknown tool")
        phase = args["phase"]
        if type(phase) != int or phase != self.completed + 1 or phase > 3:
            raise ValueError(f"Next expected phase is {self.completed + 1}")
        request = json.dumps([name, {"path": args["workbook_path"]}]).encode()
        workbook = docker(cmd + [FILE_TOOL], input=request)
        ic_memo = docker(cmd + [FILE_TOOL], input=json.dumps(["read_ic_memo", {"path": "/work/ic_memo.md"}]).encode())
        response = submit(phase, workbook, self.snapshots, self.data, self.task / "environment/mentor_memos",
                          self.work / "output.xlsx", ic_memo[1:] if ic_memo else None)
        self.completed = phase
        if phase == 3:
            shutil.copyfile(self.snapshots / PHASE_FILES[2], self.dest / "output.xlsx")
        return response


def fallback_messages(messages):
    instructions = ("Return exactly one JSON object with keys name and arguments. The available functions are "
                    + json.dumps([t["function"] for t in TOOLS]))
    history = [dict(role="system", content=SYSTEM + " " + instructions)]
    for msg in messages[1:]:
        if msg["role"] == "tool":
            history.append(dict(role="user", content="Tool result: " + msg["content"]))
        elif msg.get("tool_calls"):
            for call in msg["tool_calls"]:
                history.append(dict(role="assistant", content=json.dumps(call["function"])))
        else:
            history.append(msg)
    return history


def unpack_chat_response(body: bytes):
    """Unpack either a standard JSON response or an SSE streaming chat completion (including tool_calls)."""
    if body.lstrip().startswith(b"{"):
        reply = json.loads(body)
        if reply.get("error"):
            raise ValueError(str(reply["error"])[:400])
        return reply["choices"][0]["message"], reply.get("usage") or {}
    content_parts = []
    reasoning_parts = []
    tool_map = {}
    usage = {}
    finish = None
    for line in body.splitlines():
        if not line.startswith(b"data:"):
            continue
        raw = line[5:].strip()
        if not raw or raw == b"[DONE]":
            continue
        chunk = json.loads(raw)
        if chunk.get("error"):
            raise ValueError(str(chunk["error"])[:400])
        if chunk.get("usage"):
            usage = chunk["usage"]
        for choice in chunk.get("choices") or ():
            if choice.get("index", 0) != 0:
                continue
            delta = choice.get("delta") or {}
            if delta.get("content"):
                content_parts.append(delta["content"])
            if delta.get("reasoning_content"):
                reasoning_parts.append(delta["reasoning_content"])
            for tc in delta.get("tool_calls") or ():
                idx = tc.get("index", 0)
                slot = tool_map.setdefault(idx, {"id": "", "type": "function", "function": {"name": "", "arguments": ""}})
                if tc.get("id"):
                    slot["id"] = tc["id"]
                fn = tc.get("function") or {}
                if fn.get("name"):
                    slot["function"]["name"] += fn["name"]
                if fn.get("arguments"):
                    slot["function"]["arguments"] += fn["arguments"]
            if choice.get("finish_reason"):
                finish = choice["finish_reason"]
    if not finish and not content_parts and not tool_map:
        raise ValueError("Empty or truncated SSE stream from gateway")
    msg = {"role": "assistant", "content": "".join(content_parts) or None}
    if reasoning_parts:
        msg["reasoning_content"] = "".join(reasoning_parts)
    if tool_map:
        msg["tool_calls"] = [tool_map[i] for i in sorted(tool_map)]
    return msg, usage


class Gateway:
    def __init__(self, model, kimi_max, sol_max=True):
        self.key = os.environ.get("ENVMUX_API_KEY", "")
        self.url = os.environ.get("ENVMUX_BASE_URL", "").rstrip("/")
        url = urlsplit(self.url)
        if url.scheme != "https" or not url.hostname or url.username or url.password or url.query or url.fragment:
            raise ValueError("Set ENVMUX_BASE_URL to the HTTPS API base URL")
        if not re.fullmatch(r'[A-Za-z0-9._~+/=:-]+', self.key):
            raise ValueError("Set ENVMUX_API_KEY to a bearer token")
        self.model, self.native = model, True
        self.settings = {"max_tokens": 32768, "stream": True, "stream_options": {"include_usage": True}}
        if "glm" in model.lower():
            self.settings["thinking"] = {"type": "enabled"}
        elif "kimi" in model.lower() or "deepseek" in model.lower() or "qwen" in model.lower():
            self.settings["enable_thinking"] = True
        if kimi_max and "kimi" in model.lower():
            self.settings["reasoning_effort"] = "max"
        if model.lower().split("/")[-1] in ("gpt-6.1-sol", "gpt-6.2-sol"):
            self.settings.pop("max_tokens")
            if sol_max:
                self.settings["reasoning_effort"] = "max"

    def reply(self, messages, temp):
        request_path = temp / "request.json"
        max_attempts = 8
        for attempt in range(max_attempts):
            payload = dict(model=self.model, messages=messages if self.native else fallback_messages(messages),
                           **self.settings)
            if self.native:
                payload.update(tools=TOOLS, tool_choice="auto")
            write_json(request_path, payload)
            cmd = ["/usr/bin/curl", "-q", "-sS", "--proto", "=https", "--max-time", "900",
                   "--connect-timeout", "20", "--config", "-", "-H", "Content-Type: application/json",
                   "--data-binary", "@"+str(request_path), "-w", "\n%{http_code}", self.url+"/chat/completions"]
            proc = subprocess.run(cmd, input=f'header = "Authorization: Bearer {self.key}"\n'.encode(),
                                  capture_output=True)
            body, _, status = proc.stdout.replace(self.key.encode(), b"[redacted]").rpartition(b"\n")
            if not proc.returncode and status == b"200":
                try:
                    return unpack_chat_response(body)
                except (ValueError, KeyError, IndexError) as exc:
                    error = str(exc)
            else:
                error = (body.decode(errors="replace") or proc.stderr.decode(errors="replace"))[:1200]
                if self.native and status in (b"400", b"404", b"422", b"501") and re.search(
                        "tools?|function.call", error, re.I):
                    self.native = False
                    continue
                retryable_http = status in (b"408", b"429", b"500", b"502", b"503", b"504")
                retryable_curl = proc.returncode in (6, 7, 18, 28, 35, 52, 55, 56, 92)
                if attempt == max_attempts - 1 or (not retryable_curl and not retryable_http):
                    raise RuntimeError(f"Gateway HTTP {status.decode()} (rc={proc.returncode}): {error[:400]}")
            if attempt == max_attempts - 1:
                raise RuntimeError(f"Gateway parse/retry exhausted: {error[:400]}")
            base = 8.0 if status == b"429" else 2.5
            time.sleep(min(60.0, base * (1.65 ** attempt)) + random.uniform(0.0, 3.0))
        raise RuntimeError("No gateway response")


def decode_action(content):
    text = (content or "").strip()
    fenced = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", text, re.S)
    obj = json.loads(fenced[1] if fenced else text)
    if not isinstance(obj, dict) or not isinstance(obj.get("arguments"), dict):
        raise ValueError("Expected a JSON object with name and arguments")
    return obj["name"], obj["arguments"]


def dry_action(ws, index):
    """Exercise the same tools without a model call. Only the current oracle is staged."""
    phase = ws.completed + 1
    if index == 1:
        return "list_files", {"path": "/work/data"}
    if index == 2:
        return "read_file", {"path": "/work/data/valuation_policy.md", "start_line": 1, "end_line": 3}
    if index % 2:
        data = (ws.task / "solution" / PHASE_FILES[phase-1]).read_bytes()
        memo = (ws.task / "solution" / f"phase{phase}_ic_memo.md").read_text()
        return "run_python", {"code": "import base64\nfrom pathlib import Path\nPath('/work/model.xlsx').write_bytes("
                f"base64.b64decode({base64.b64encode(data).decode()!r}))\nPath('/work/ic_memo.md').write_text({memo!r})"}
    return "submit_phase", dict(phase=phase, workbook_path="/work/model.xlsx")


def safe_rmtree(path: Path):
    for root, dirs, files in os.walk(path, topdown=False):
        for name in files:
            try:
                os.chmod(os.path.join(root, name), 0o600)
            except OSError:
                pass
        for name in dirs:
            try:
                os.chmod(os.path.join(root, name), 0o700)
            except OSError:
                pass
    shutil.rmtree(path, ignore_errors=True)


def grade_trial(dest, spec, grade_slots=4):
    def recalc(src, out):
        docker(DOCKER + ["--rm", "-v", f"{src}:/input:ro", "-v", f"{out}:/results:rw", IMAGE,
            "soffice", "-env:UserInstallation=file:///tmp/dcf-profile", "--headless", "--convert-to", "xlsx",
            "--outdir", "/results", *["/input/"+f.name for f in sorted(src.glob("*.xlsx"))]], timeout=600)
    with acquire_slot("grade", grade_slots):
        details = grade_engagement(dest / "deliverables", spec, recalc)
    verifier = dest / "verifier"
    verifier.mkdir(exist_ok=True)
    write_json(verifier / "details.json", details)
    (verifier / "reward.txt").write_text(str(details["reward"]) + "\n")
    return details


def trial(task, args):
    model = "oracle" if args.dry_run_oracle else args.model
    dest = args.jobs_dir.resolve() / model.replace("/", "--") / task.name
    st_file = dest / "status.json"
    if args.resume and st_file.is_file():
        prev = json.loads(st_file.read_text())
        if prev.get("reward") is not None and (
                prev.get("status") == "submitted"
                or (prev.get("status") == "turn_limit" and prev.get("total_turns", 0) >= args.max_turns)):
            print(task.name, "cached", prev["reward"], flush=True)
            return
        if prev.get("p3_submitted") and prev.get("reward") is None:
            details = grade_trial(dest, json.loads((task / "tests/answers.json").read_text()), grade_slots=args.grade_slots)
            prev.update(status="submitted", reward=details["reward"], pass_strict=details["pass_strict"])
            prev.update({f"r{i}": details["phase_scores"][f"phase{i}"] for i in (1, 2, 3)})
            prev.pop("verifier_error", None)
            write_json(st_file, prev)
            print(task.name, "regraded", prev["reward"], flush=True)
            return
    if dest.exists():
        if not args.resume:
            raise FileExistsError(f"Output directory already exists: {dest} (pass --resume to skip/retry)")
        safe_rmtree(dest)
    dest.mkdir(parents=True, exist_ok=True)
    state = dict(task=task.name, model=model, total_turns=0, api_time_s=0.0, reasoning_tokens=0,
                 p1_submitted=False, p2_submitted=False, p3_submitted=False, status="solving")
    messages = [dict(role="system", content=SYSTEM), dict(role="user", content=(task/"instruction.md").read_text())]
    write_json(dest / "status.json", state)
    start = time.monotonic()
    tmp_dir = Path(tempfile.mkdtemp(dir=dest))
    with (dest / "turns.jsonl").open("w", buffering=1) as log:
        def record(**event):
            log.write(json.dumps(event, ensure_ascii=False) + "\n")
        record(messages=messages)
        try:
            gateway = None if args.dry_run_oracle else Gateway(model, args.kimi_max, args.sol_max)
            with Workspace(task, dest, tmp_dir, exec_slots=args.exec_slots) as ws:
                for turn in range(1, args.max_turns + 1):
                    state["total_turns"] = turn
                    if gateway:
                        tick = time.monotonic()
                        try:
                            msg, usage = gateway.reply(messages, tmp_dir)
                        finally:
                            state["api_time_s"] += time.monotonic() - tick
                    else:
                        name, params = dry_action(ws, turn)
                        msg = dict(role="assistant", content=None, tool_calls=[dict(id=f"dry-{turn}", type="function",
                                   function=dict(name=name, arguments=json.dumps(params)))])
                        usage = {}
                    state["reasoning_tokens"] += ((usage.get("completion_tokens_details") or {}).get("reasoning_tokens")
                                                  or usage.get("reasoning_tokens") or 0)
                    record(turn=turn, assistant=msg, usage=usage, protocol="native" if not gateway or gateway.native else "json")
                    messages.append(msg)
                    calls = msg.get("tool_calls") or []
                    if not calls:
                        try:
                            name, params = decode_action(msg.get("content"))
                            calls = [dict(function=dict(name=name, arguments=json.dumps(params)))]
                        except (KeyError, ValueError, TypeError) as exc:
                            fb = dict(role="user", content=f"Invoke one tool action to continue (current completed phase: {ws.completed}/3). {exc}")
                            messages.append(fb)
                            record(turn=turn, feedback=fb)
                    starting_phase = ws.completed
                    for call in calls:
                        try:
                            fn = call["function"]
                            if ws.completed != starting_phase:
                                raise ValueError("Read the new brief before the next tool action")
                            result = ws.execute(fn["name"], json.loads(fn["arguments"]))
                        except (KeyError, ValueError, AttributeError, TypeError, RuntimeError,
                                subprocess.TimeoutExpired, OSError, SyntaxError, BadZipFile, InvalidFileException) as exc:
                            result = {"error": str(exc)[:1500]}
                        response = dict(content=json.dumps(result, ensure_ascii=False))
                        if call.get("id"):
                            response.update(role="tool", tool_call_id=call["id"])
                        else:
                            response.update(role="user")
                        messages.append(response)
                        record(turn=turn, response=response)
                    for i in (1, 2, 3):
                        state[f"p{i}_submitted"] = ws.completed >= i
                    write_json(dest / "status.json", state)
                    if ws.completed == 3:
                        break
            state["status"] = "submitted" if state["p3_submitted"] else "turn_limit"
        except Exception as exc:
            state.update(status="error", error=str(exc)[:1000])
        finally:
            safe_rmtree(tmp_dir)
            state["solve_time_s"] = round(time.monotonic() - start, 3)
            state["api_time_s"] = round(state["api_time_s"], 3)
            write_json(dest / "status.json", state)
    try:
        details = grade_trial(dest, json.loads((task / "tests/answers.json").read_text()), grade_slots=args.grade_slots)
    except Exception as exc:
        state.update(status="verifier_error", verifier_error=str(exc)[:1000])
        write_json(dest / "status.json", state)
        if args.dry_run_oracle:
            raise
        print(task.name, "verifier_error", str(exc)[:200], flush=True)
        return
    state.update(reward=details["reward"], pass_strict=details["pass_strict"])
    state.update({f"r{i}": details["phase_scores"][f"phase{i}"] for i in (1, 2, 3)})
    write_json(dest / "status.json", state)
    print(task.name, state["status"], state["reward"], flush=True)
    if args.dry_run_oracle and (state["status"] == "error" or not state["pass_strict"]):
        raise RuntimeError(state.get("error", "Oracle dry run failed"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", help="OpenAI-compatible gateway model ID")
    parser.add_argument("--task", action="append", help="Exact task name, repeatable (default all tasks)")
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--exec-slots", type=int, default=8, help="Global cross-process concurrency cap for run_python")
    parser.add_argument("--grade-slots", type=int, default=4, help="Global cross-process concurrency cap for LibreOffice grading")
    parser.add_argument("--jobs-dir", type=Path, default=ROOT/"dcf_benchmark/jobs/long-horizon")
    parser.add_argument("--max-turns", type=int, default=1000)
    parser.add_argument("--kimi-max", action="store_true", help="Opt in to Kimi maximum reasoning effort")
    parser.add_argument("--sol-max", action=argparse.BooleanOptionalAction, default=True,
                        help="Use maximum reasoning effort for GPT-6.1 Sol and GPT-6.2 Sol (default on)")
    parser.add_argument("--resume", action="store_true", help="Skip already-scored tasks and retry incomplete ones")
    parser.add_argument("--dry-run-oracle", action="store_true", help="Test real offline tools and grading without an API")
    args = parser.parse_args()
    if not args.dry_run_oracle and (not args.model or not re.fullmatch(r"[\w-][\w./:-]*", args.model)):
        parser.error("Provide --model or --dry-run-oracle")
    tasks = {t.name: t for t in sorted((ROOT/"DCFEval").glob("dcf-*"))}
    if args.workers < 1 or args.max_turns < 1 or set(args.task or []) - tasks.keys():
        parser.error("Expected known task names and positive turn and worker limits")
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        list(pool.map(lambda name: trial(tasks[name], args), dict.fromkeys(args.task or tasks)))


if __name__ == "__main__":
    main()
