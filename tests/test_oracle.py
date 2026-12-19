"""The frozen acceptance oracle: 74 cases, run against the real program, bytes compared exactly."""
import hashlib
import unittest

from support import ORACLE, load_oracle, run_cli, stdin_of

ORACLE_SHA256 = "87813cb75d21af7bb491378e4b5c7df2e25910aaf33c138e961ac7bf008a7580"


class OracleTests(unittest.TestCase):
    def test_oracle_file_is_the_frozen_bytes(self):
        self.assertEqual(hashlib.sha256(ORACLE.read_bytes()).hexdigest(), ORACLE_SHA256)
        cases = load_oracle()
        self.assertEqual(len(cases), 74)
        self.assertEqual([c["id"] for c in cases], ["T%02d" % n for n in range(1, 75)])
        for case in cases:
            self.assertEqual(sorted(case), ["argv", "exit", "id", "stderr", "stdin_bytes", "stdout"])
            self.assertEqual(len(stdin_of(case)), len(case["stdin_bytes"]))
        for bad in ([True], [256], [-1], [1.0], "abc", [None]):
            with self.assertRaises(ValueError):
                stdin_of({"stdin_bytes": bad})

    def test_every_oracle_case(self):
        for case in load_oracle():
            with self.subTest(case=case["id"]):
                code, out, err = run_cli(case["argv"], stdin_of(case))
                self.assertEqual(out, case["stdout"].encode("ascii"))
                self.assertEqual(err, case["stderr"].encode("ascii"))
                self.assertEqual(code, case["exit"])


if __name__ == "__main__":
    unittest.main()
