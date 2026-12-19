"""Shared helpers: run the real command-line program in a child process."""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ORACLE = ROOT / "tests" / "oracle" / "acceptance-oracle-v1.1.json"
TIMEOUT = 20


def command(argv):
    """The documented invocation, as an argument list (no shell)."""
    return [sys.executable, "-B", "-m", "format_validator", *argv]


def run_cli(argv, stdin_bytes=b"", env=None, cwd=ROOT, timeout=TIMEOUT):
    """Run the program once with stdin fed and then closed. Returns (exit code, stdout bytes, stderr bytes)."""
    proc = subprocess.run(command(argv), input=stdin_bytes, capture_output=True, cwd=cwd,
                          env=env if env is not None else {}, timeout=timeout, shell=False)
    return proc.returncode, proc.stdout, proc.stderr


def stdin_of(case):
    """The case's literal input octets: a list of exact integers 0 to 255, booleans refused, no reserialization."""
    values = case["stdin_bytes"]
    if not isinstance(values, list) or not all(type(v) is int and 0 <= v <= 255 for v in values):
        raise ValueError("stdin_bytes must be a list of integers from 0 to 255")
    return bytes(values)


def load_oracle():
    with open(ORACLE, "rb") as handle:
        return json.loads(handle.read().decode("utf-8"))


def definition(bits, fields, order="forward"):
    """Build a definition from (name, start, width) tuples."""
    return {"bits": bits, "fields": [{"name": n, "start": s, "width": w} for n, s, w in fields], "order": order}


def document(left, right):
    return json.dumps({"left": left, "right": right}, separators=(",", ":")).encode("ascii")


def expected(status, codes):
    return (json.dumps({"codes": codes, "status": status}, separators=(",", ":"), sort_keys=True) + "\n").encode()


EXIT = {"COMPATIBLE": 0, "INCOMPATIBLE": 1, "INVALID": 2}


def environment(**extra):
    """A small explicit environment for child runs; nothing is inherited."""
    env = {"PATH": os.defpath}
    env.update(extra)
    return env
