#!/usr/bin/env python3
"""Run the five demonstration scenarios through the real command and summarize them.

Usage, from the repository root:
  python3 -B demo/run_demo.py                     print the Markdown summary
  python3 -B demo/run_demo.py --output NEW_DIR    also write results.json and summary.md into NEW_DIR

Each scenario feeds one document to `python -B -m format_validator compare` in a child process and checks
the exact output line and exit code against demo/scenarios.json, which was written by hand. A decision
(COMPATIBLE, INCOMPATIBLE or INVALID) is what the tool answered; a check (PASS or FAIL) says whether that
answer was the expected one. INCOMPATIBLE is an expected decision here, not a failure.

Exit: 0 every check passed, 1 a check failed, 2 the output directory was refused.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEMO = ROOT / "demo"
DECISIONS = ("COMPATIBLE", "INCOMPATIBLE", "INVALID")
MEANINGS = {
    "COMPATIBLE": "The two definitions agree exactly under this model.",
    "LENGTH_MISMATCH": "The total number of positions differs.",
    "LAYOUT_MISMATCH": "At least one field name has a different start, width or presence.",
    "RULE_MISMATCH": "The order rule differs, even where the layout is the same.",
    "INVALID_DEFINITION": "One side is outside the closed schema, so nothing was compared.",
}
LIMITATIONS = [
    {"id": "structural-model-only",
     "text": "COMPATIBLE means exact agreement under this toy model. It says nothing about real readers, "
             "permissions or security."},
    {"id": "invented-formats-only",
     "text": "Format A, B and C are invented for this lab. The tool knows no real format."},
    {"id": "order-rule-is-a-label",
     "text": "forward and reverse are labels compared for equality. Nothing is reordered or decoded."},
]


def load_format(name):
    with open(DEMO / "formats" / (name + ".json"), encoding="utf-8") as handle:
        return json.load(handle)


def variant(description):
    """The two derived sides used by the demo, named in plain words in demo/scenarios.json."""
    base = load_format("format-a")
    if description == "format-a with order reverse":
        return dict(base, order="reverse")
    if description == "format-a with a one-position gap":
        return dict(base, fields=[{"name": "A", "start": 0, "width": 3}, {"name": "B", "start": 3, "width": 5}])
    return load_format(description)


def run_scenario(scenario):
    document = json.dumps({"left": variant(scenario["left"]), "right": variant(scenario["right"])},
                          separators=(",", ":")).encode("ascii")
    proc = subprocess.run([sys.executable, "-B", "-m", "format_validator", "compare"], input=document,
                          capture_output=True, cwd=ROOT, env={}, timeout=30, shell=False)
    stdout = proc.stdout.decode("ascii", "replace")
    passed = (proc.returncode == scenario["expect_exit"] and stdout == scenario["expect_stdout"]
              and proc.stderr == b"")
    try:
        answer = json.loads(stdout)
        decision, codes = answer["status"], answer["codes"]
    except (ValueError, KeyError, TypeError):
        decision, codes = "NO_ANSWER", []
    meanings = [MEANINGS[c] for c in (codes or [decision]) if c in MEANINGS]
    return {"name": scenario["name"], "left": scenario["left"], "right": scenario["right"], "exit": proc.returncode,
            "decision": decision, "codes": codes, "meanings": meanings, "check": "PASS" if passed else "FAIL"}


def build():
    with open(DEMO / "scenarios.json", encoding="utf-8") as handle:
        scenarios = json.load(handle)
    rows = [run_scenario(s) for s in scenarios]
    counts = {"decisions": {d: sum(r["decision"] == d for r in rows) for d in DECISIONS},
              "checks": {c: sum(r["check"] == c for r in rows) for c in ("PASS", "FAIL")}}
    return {"command": "python -B -m format_validator compare", "scenarios": rows, "counts": counts,
            "limitations": LIMITATIONS}


def markdown(results):
    lines = ["# Demonstration summary", "",
             "Each row ran the real command once. Decision is the tool's answer; check says whether it matched "
             "the expected answer.", "",
             "| Scenario | Left | Right | Decision | Codes | Exit | Check |",
             "|---|---|---|---|---|---|---|"]
    for r in results["scenarios"]:
        lines.append("| %s | %s | %s | %s | %s | %d | %s |" % (
            r["name"], r["left"], r["right"], r["decision"], ", ".join(r["codes"]) or "none", r["exit"], r["check"]))
    c = results["counts"]
    lines += ["", "Checks: %d PASS, %d FAIL. Decisions: %d COMPATIBLE, %d INCOMPATIBLE, %d INVALID." % (
        c["checks"]["PASS"], c["checks"]["FAIL"], c["decisions"]["COMPATIBLE"], c["decisions"]["INCOMPATIBLE"],
        c["decisions"]["INVALID"]), "", "## What the answers mean", ""]
    for r in results["scenarios"]:
        lines.append("- %s: %s" % (r["name"], " ".join(r["meanings"])))
    lines += ["", "## Limitations", ""]
    lines += ["- LIMITATION %s: %s" % (item["id"], item["text"]) for item in results["limitations"]]
    return "\n".join(lines) + "\n"


def write_new(directory, name, data):
    fd = os.open(os.path.join(directory, name), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(data)


def main(argv):
    if argv not in ([], ) and not (len(argv) == 2 and argv[0] == "--output"):
        print("usage: python3 -B demo/run_demo.py [--output NEW_DIR]", file=sys.stderr)
        return 2
    results = build()
    summary = markdown(results)
    if argv:
        try:
            os.mkdir(argv[1])
        except FileExistsError:
            print("the output directory must not exist yet", file=sys.stderr)
            return 2
        except OSError:
            print("cannot create the output directory", file=sys.stderr)
            return 2
        write_new(argv[1], "results.json", json.dumps(results, indent=2, sort_keys=True) + "\n")
        write_new(argv[1], "summary.md", summary)
    sys.stdout.write(summary)
    return 0 if results["counts"]["checks"]["FAIL"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
