"""Demonstrations and documents: exact regeneration, the diagram, command examples, version and limits."""
import ast
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

import format_validator
from support import ROOT, document, environment, load_oracle, run_cli, stdin_of

DOCS = ["README.md", "SECURITY.md"] + ["docs/" + n for n in sorted(os.listdir(ROOT / "docs"))]


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def read_bytes(path):
    with open(path, "rb") as handle:
        return handle.read()


def oracle_side(case_id, side):
    case = next(c for c in load_oracle() if c["id"] == case_id)
    return json.loads(stdin_of(case).decode("utf-8"))[side]


def method_names():
    names = set()
    for path in sorted((ROOT / "tests").glob("test_*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                names.update(n.name for n in node.body if isinstance(n, ast.FunctionDef) and n.name.startswith("test_"))
    return names


class Demonstrations(unittest.TestCase):
    def test_named_formats_are_the_oracle_references(self):
        for name, case_id, side in (("format-a", "T01", "left"), ("format-b", "T03", "right"),
                                    ("format-c", "T05", "right")):
            stored = json.loads(read("demo/formats/%s.json" % name))
            self.assertEqual(stored, oracle_side(case_id, side), name)

    def test_regenerated_results_match_the_committed_files_twice(self):
        with tempfile.TemporaryDirectory() as base:
            outputs = []
            for run in ("first", "second"):
                target = os.path.join(base, run)
                proc = subprocess.run([sys.executable, "-B", "demo/run_demo.py", "--output", target], cwd=ROOT,
                                      capture_output=True, env=environment(), timeout=120)
                self.assertEqual((proc.returncode, proc.stderr), (0, b""))
                outputs.append({n: read_bytes(os.path.join(target, n)) for n in ("results.json", "summary.md")})
            self.assertEqual(outputs[0], outputs[1])
            for name, data in outputs[0].items():
                self.assertEqual(data, (ROOT / "demo" / "results" / name).read_bytes(), name)

    def test_demo_refuses_an_existing_output_directory(self):
        with tempfile.TemporaryDirectory() as existing:
            proc = subprocess.run([sys.executable, "-B", "demo/run_demo.py", "--output", existing], cwd=ROOT,
                                  capture_output=True, env=environment(), timeout=60)
            self.assertEqual((proc.returncode, proc.stdout, os.listdir(existing)), (2, b"", []))

    def test_summary_counts_and_expected_incompatibility(self):
        results = json.loads(read("demo/results/results.json"))
        self.assertEqual(results["counts"], {"checks": {"FAIL": 0, "PASS": 5},
                                             "decisions": {"COMPATIBLE": 1, "INCOMPATIBLE": 3, "INVALID": 1}})
        self.assertEqual([r["name"] for r in results["scenarios"]], ["A/A", "A/B", "A/C", "rule only", "invalid input"])
        self.assertIn("Checks: 5 PASS, 0 FAIL. Decisions: 1 COMPATIBLE, 3 INCOMPATIBLE, 1 INVALID.",
                      read("demo/results/summary.md"))


class Documents(unittest.TestCase):
    def test_readme_diagram_is_the_source_diagram(self):
        block = re.search(r"```mermaid\n(.*?)```", read("README.md"), re.S).group(1)
        self.assertEqual(block, read("architecture/components.mmd"))

    def test_readme_quick_start_output(self):
        readme = read("README.md")
        self.assertIn('json.load(open("demo/formats/format-a.json")), "right": json.load(open("demo/formats/format-b.json"))',
                      readme)
        code, out, err = run_cli(["compare"], document(json.loads(read("demo/formats/format-a.json")),
                                                       json.loads(read("demo/formats/format-b.json"))))
        self.assertEqual((code, err), (1, b""))
        self.assertIn("```\n" + out.decode("ascii") + "```", readme)
        self.assertIn("The exit code is 1.", readme)

    def test_readme_quick_start_command_runs_as_written(self):
        line = re.search(r"```\n(python3 -B -c .*? \| python3 -B -m format_validator compare)\n```", read("README.md")).group(1)
        producer = line.split(" | ")[0]
        program = ast.literal_eval("'" + producer.split(" -c '", 1)[1].rstrip("'") + "'")
        made = subprocess.run([sys.executable, "-B", "-c", program], cwd=ROOT, capture_output=True,
                              env=environment(), timeout=30)
        self.assertEqual(made.returncode, 0)
        self.assertEqual(run_cli(["compare"], made.stdout)[0], 1)

    def test_version_is_stated_consistently(self):
        self.assertEqual(format_validator.__version__, "0.1.0")
        self.assertIn("Version 0.1.0.", read("README.md"))
        self.assertIn("version 0.1.0", read("docs/known-limitations.md"))

    def test_limitations_match_the_demo(self):
        table = read("docs/known-limitations.md")
        for item in json.loads(read("demo/results/results.json"))["limitations"]:
            self.assertIn("| %s | %s |" % (item["id"], item["text"]), table)

    def test_requirements_mapping_names_every_test_and_only_real_tests(self):
        mapping = read("docs/requirements-to-tests.md")
        named = set(re.findall(r"`(test_[a-z0-9_]+)`", mapping))
        self.assertEqual(named, method_names())

    def test_test_coverage_counts_are_current(self):
        coverage = read("docs/test-coverage.md")
        count = len(method_names())
        files = len(list((ROOT / "tests").glob("test_*.py")))
        self.assertIn("%d test methods in %d files" % (count, files), coverage)

    def test_no_web_addresses_outside_the_license(self):
        for path in DOCS:
            self.assertNotRegex(read(path), r"https?" + "://", path)

    def test_documents_use_no_em_dash(self):
        for path in DOCS + ["demo/results/summary.md"]:
            self.assertNotIn("\u2014", read(path), path)


if __name__ == "__main__":
    unittest.main()
