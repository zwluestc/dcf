#!/usr/bin/python3 -I
"""Freeze one workbook and release the next brief through a local Unix socket."""
import fcntl
import os
import socket
import socketserver
import sys
import tempfile
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from openpyxl import load_workbook

PHASE_FILES = ("phase1_initial.xlsx", "phase2_revised.xlsx", "phase3_final.xlsx")
MEMOS = ("phase2_revision.md", "phase3_md_review.md")
LIMIT = 30_000_000
MEMO_LIMIT = 1_000_000
SOCKET = "/run/dcf_gate.sock"


def validate(payload):
    if not 0 < len(payload) <= LIMIT:
        raise ValueError("Expected a nonempty workbook of at most 30 MB")
    with ZipFile(BytesIO(payload)) as archive:
        if sum(item.file_size for item in archive.infolist()) > LIMIT or any(
                "vbaProject" in item or "externalLinks/" in item for item in archive.namelist()):
            raise ValueError("Expected a self-contained .xlsx workbook")
        if archive.testzip():
            raise ValueError("Damaged workbook archive")
    wb = load_workbook(BytesIO(payload), read_only=True, keep_links=False)
    try:
        if not wb.worksheets:
            raise ValueError("Workbook has no worksheets")
    finally:
        wb.close()


def publish(path, payload, staging):
    with tempfile.NamedTemporaryFile(dir=staging, delete=False) as tmp:
        name = Path(tmp.name)
        try:
            tmp.write(payload)
            tmp.flush()
            name.chmod(0o444)
            name.replace(path)
        finally:
            name.unlink(missing_ok=True)


def submit(phase, payload, snapshots, data, memos, output, ic_memo=None):
    if phase not in (1, 2, 3):
        raise ValueError("Expected phase 1, 2 or 3")
    validate(payload)
    if ic_memo is not None and len(ic_memo) > MEMO_LIMIT:
        raise ValueError("IC memo exceeds 1 MB")
    fd = os.open(snapshots, os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        dest = snapshots / PHASE_FILES[phase - 1]
        if any(not (snapshots / f).is_file() for f in PHASE_FILES[:phase - 1]):
            raise ValueError("Submit earlier phases first")
        if dest.exists():
            raise ValueError(f"Phase {phase} already submitted")
        memo = (memos / MEMOS[phase - 1]).read_bytes() if phase < 3 else None
        ic_dest = snapshots / f"phase{phase}_ic_memo.md"
        try:
            if ic_memo is not None:
                publish(ic_dest, ic_memo, snapshots)
            publish(dest, payload, snapshots)
            if memo is None:
                publish(output, payload, snapshots)
                return "Phase 3 submitted. Final workbook archived."
            publish(data / ("mentor_" + MEMOS[phase - 1]), memo, snapshots)
            return memo.decode()
        except Exception:
            dest.unlink(missing_ok=True)
            ic_dest.unlink(missing_ok=True)
            raise
    finally:
        os.close(fd)


class Receiver(socketserver.StreamRequestHandler):
    def handle(self):
        self.connection.settimeout(20)
        try:
            phase = int(self.rfile.readline(4))
            size, memo_size = map(int, self.rfile.readline(32).split())
            if not 0 < size <= LIMIT or not -1 <= memo_size <= MEMO_LIMIT:
                raise ValueError("Invalid submission length")
            payload = self.rfile.read(size)
            ic_memo = self.rfile.read(memo_size) if memo_size >= 0 else None
            if len(payload) != size or (ic_memo is not None and len(ic_memo) != memo_size):
                raise ValueError("Incomplete submission")
            work = Path("/work")
            reply = submit(phase, payload, work / "deliverables", work / "data",
                           Path("/opt/mentor_memos"), work / "output.xlsx", ic_memo)
            self.wfile.write(b"+" + reply.encode())
        except Exception as exc:
            self.wfile.write(b"-" + str(exc).encode()[:500])


def main(argv):
    if len(argv) >= 2 and argv[0] == "--start" and os.geteuid() == 0:
        Path(SOCKET).unlink(missing_ok=True)
        server = socketserver.UnixStreamServer(SOCKET, Receiver)
        os.chmod(SOCKET, 0o666)
        if os.fork() == 0:
            server.serve_forever()
            return
        server.server_close()
        os.execvp(argv[1], argv[1:])
    if len(argv) == 3 and argv[0] == "submit":
        work = Path("/work")
        path = Path(argv[2]).resolve(strict=True)
        if work not in path.parents or path.suffix.lower() != ".xlsx" or not path.is_file():
            raise ValueError("Supply an .xlsx file under /work")
        if argv[1] not in ("1", "2", "3") or not 0 < path.stat().st_size <= LIMIT:
            raise ValueError("Expected phase 1, 2 or 3 and a nonempty .xlsx up to 30 MB")
        with socket.socket(socket.AF_UNIX) as client, path.open("rb") as src:
            client.settimeout(30)
            client.connect(SOCKET)
            payload = src.read(LIMIT + 1)
            memo_path = work / "ic_memo.md"
            ic_memo = None
            if memo_path.is_file():
                with memo_path.open("rb") as memo:
                    ic_memo = memo.read(MEMO_LIMIT + 1)
                if len(ic_memo) > MEMO_LIMIT:
                    raise ValueError("IC memo exceeds 1 MB")
            memo_size = len(ic_memo) if ic_memo is not None else -1
            client.sendall(f"{argv[1]}\n{len(payload)} {memo_size}\n".encode() + payload)
            if ic_memo:
                client.sendall(ic_memo)
            client.shutdown(socket.SHUT_WR)
            with client.makefile("rb") as stream:
                reply = stream.read().decode()
        if not reply.startswith("+"):
            raise ValueError(reply[1:] or "No gate response")
        print(reply[1:])
    else:
        raise ValueError("Usage: dcf_gate submit PHASE /work/model.xlsx")


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except Exception as exc:
        sys.exit(str(exc))
