"""Isolation and repeatability: parallel runs, hash seeds, no echo, no writes, no network, no shell."""
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import threading
import unittest

from support import ROOT, environment, expected, load_oracle, run_cli, TIMEOUT, stdin_of

# Runs the program under an audit hook that records any attempt to open a file for writing, use a socket,
# start a process or remove a file. The hook only records; it reports on stderr at exit, where the test
# requires silence.
AUDITED = r"""
import atexit, os, runpy, sys
seen = []
WRITE = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC
def hook(event, args):
    if event.startswith(("socket.", "subprocess.", "os.exec", "os.posix_spawn", "os.spawn", "os.fork",
                         "os.system", "os.remove", "os.rename", "os.mkdir", "shutil.", "tempfile.")):
        seen.append(event)
    elif event == "open" and len(args) > 2 and isinstance(args[2], int) and args[2] & WRITE:
        seen.append(event)
    elif event == "open" and len(args) > 1 and isinstance(args[1], str) and any(m in args[1] for m in "wax+"):
        seen.append(event)
def report():
    if seen:
        os.write(2, ("FORBIDDEN " + ",".join(sorted(set(seen))) + "\n").encode())
atexit.register(report)
sys.addaudithook(hook)
sys.argv = ["format_validator"] + sys.argv[1:]
runpy.run_module("format_validator", run_name="__main__", alter_sys=True)
"""


def sample_cases():
    return [c for c in load_oracle() if c["id"] in ("T01", "T05", "T07", "T12", "T20", "T47", "T58", "T66", "T69")]


class Isolation(unittest.TestCase):
    def test_parallel_independent_runs(self):
        cases = load_oracle()
        results = {}

        def worker(case):
            results[case["id"]] = run_cli(case["argv"], stdin_of(case))

        threads = [threading.Thread(target=worker, args=(case,)) for case in cases[:24]]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(TIMEOUT + 5)
        for case in cases[:24]:
            self.assertEqual(results[case["id"]], (case["exit"], case["stdout"].encode(), case["stderr"].encode()))

    def test_same_bytes_under_different_hash_seeds(self):
        for case in sample_cases():
            runs = {run_cli(case["argv"], stdin_of(case), env=environment(PYTHONHASHSEED=seed))
                    for seed in ("0", "1", "4242", "random")}
            self.assertEqual(runs, {(case["exit"], case["stdout"].encode(), b"")}, case["id"])

    def test_unknown_content_is_never_echoed(self):
        sentinel = "INERT-SENTINEL-7Q"
        side = {"bits": 1, "fields": [{"name": "D", "start": 0, "width": 1}], "order": "forward"}
        for value in ({"left": side, "right": side, sentinel: 1}, {"left": dict(side, note=sentinel), "right": side},
                      {"left": dict(side, order=sentinel), "right": side}, sentinel):
            code, out, err = run_cli(["compare"], json.dumps(value).encode())
            self.assertEqual((code, out, err), (2, expected("INVALID", ["INVALID_DEFINITION"]), b""))
            self.assertNotIn(sentinel.encode(), out + err)

    def test_no_writes_network_or_processes_under_an_audit_hook(self):
        for case in sample_cases():
            proc = subprocess.run([sys.executable, "-B", "-c", AUDITED, *case["argv"]],
                                  input=stdin_of(case), capture_output=True, cwd=ROOT,
                                  env=environment(), timeout=TIMEOUT)
            self.assertEqual((proc.returncode, proc.stdout, proc.stderr),
                             (case["exit"], case["stdout"].encode(), b""), case["id"])

    def test_read_only_checkout_and_no_temporary_files(self):
        # Permission bits do not stop root from writing, so under root this proves only that nothing changed;
        # the audit-hook test above is what proves that no write is attempted.
        with tempfile.TemporaryDirectory() as base:
            tree = os.path.join(base, "checkout")
            shutil.copytree(ROOT / "format_validator", os.path.join(tree, "format_validator"),
                            ignore=shutil.ignore_patterns("__pycache__"))
            scratch = os.path.join(base, "tmp")
            os.mkdir(scratch)
            for folder, dirs, files in os.walk(tree):
                for name in files:
                    os.chmod(os.path.join(folder, name), stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
            for folder, dirs, files in os.walk(tree, topdown=False):
                os.chmod(folder, stat.S_IRUSR | stat.S_IXUSR | stat.S_IRGRP | stat.S_IXGRP)
            before = sorted(os.walk(tree))
            try:
                for case in sample_cases():
                    got = run_cli(case["argv"], stdin_of(case), cwd=tree,
                                  env=environment(TMPDIR=scratch, TEMP=scratch, TMP=scratch))
                    self.assertEqual(got, (case["exit"], case["stdout"].encode(), b""), case["id"])
                self.assertEqual(sorted(os.walk(tree)), before)
                self.assertEqual(os.listdir(scratch), [])
            finally:
                for folder, dirs, files in os.walk(tree):
                    os.chmod(folder, stat.S_IRWXU)


if __name__ == "__main__":
    unittest.main()
