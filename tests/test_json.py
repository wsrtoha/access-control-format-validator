"""Strict JSON and Unicode handling: what is a JSON error and what is a definition error."""
import json
import subprocess
import time
import unittest

from support import command, definition, document, environment, expected, ROOT, run_cli

BAD_JSON = expected("INVALID", ["INVALID_JSON"])
BAD_DEF = expected("INVALID", ["INVALID_DEFINITION"])
SIDE = json.dumps(definition(9, [("A", 0, 3), ("B", 3, 6)]), separators=(",", ":"))
VALID = ('{"left":%s,"right":%s}' % (SIDE, SIDE)).encode()


class JsonAndUnicode(unittest.TestCase):
    def test_escaped_key_names_decode_before_matching(self):
        raw = ('{"l\\u0065ft":%s,"\\u0072ight":%s}' % (SIDE, SIDE)).encode()
        self.assertEqual(run_cli(["compare"], raw), (0, expected("COMPATIBLE", []), b""))

    def test_surrogate_pair_is_valid_json_but_an_invalid_field_name(self):
        raw = VALID.replace(b'"name":"A"', b'"name":"\\ud83d\\ude00"', 2)
        self.assertEqual(run_cli(["compare"], raw), (2, BAD_DEF, b""))

    def test_unpaired_surrogates_anywhere_are_json_errors(self):
        for text in (b'{"\\udc00":1}', VALID.replace(b'"forward"', b'"\\ud800x"', 1), b'["\\ude00\\ud800"]'):
            self.assertEqual(run_cli(["compare"], text), (2, BAD_JSON, b""), text)

    def test_json_whitespace_around_the_document_is_allowed(self):
        for padded in (b" \t\r\n" + VALID, VALID + b"\n", VALID + b" \t\r\n "):
            self.assertEqual(run_cli(["compare"], padded)[0], 0)

    def test_embedded_null(self):
        raw_null = VALID.replace(b'"name":"A"', b'"name":"A\x00"', 1)
        self.assertEqual(run_cli(["compare"], raw_null), (2, BAD_JSON, b""))
        self.assertEqual(run_cli(["compare"], VALID + b"\x00"), (2, BAD_JSON, b""))
        escaped = VALID.replace(b'"name":"A"', b'"name":"\\u0000"', 1)
        self.assertEqual(run_cli(["compare"], escaped), (2, BAD_DEF, b""))

    def test_brackets_inside_escaped_strings_do_not_count_as_nesting(self):
        for text in (b'{"x":"\\"[[[[[[[[[[{{{{{{"}', b'{"x":"\\\\","y":"[[[[[[[[[[[["}',
                     b'[[[[[[[{"x":"]]]]]]]]]]]]]]"}]]]]]]]'):
            self.assertEqual(run_cli(["compare"], text), (2, BAD_DEF, b""), text)

    def test_adversarial_depth_is_a_json_error(self):
        for text in (b"[" * 9 + b"]" * 9, b"[" * 3000, b'{"a":' * 9 + b"0" + b"}" * 9, b"[" * 9):
            self.assertEqual(run_cli(["compare"], text), (2, BAD_JSON, b""))

    def test_duplicate_keys_anywhere_are_json_errors(self):
        nested = VALID[:-1] + b',"x":{"a":1,"a":2}}'
        self.assertEqual(run_cli(["compare"], nested), (2, BAD_JSON, b""))
        escaped = VALID.replace(b'"bits":9,', b'"bits":9,"bit\\u0073":9,', 1)
        self.assertEqual(run_cli(["compare"], escaped), (2, BAD_JSON, b""))

    def test_nonstandard_number_spellings_are_json_errors(self):
        for number in (b"+9", b"09", b".5", b"9.", b"0x9", b"1e", b"-"):
            raw = VALID.replace(b'"bits":9', b'"bits":' + number, 1)
            self.assertEqual(run_cli(["compare"], raw), (2, BAD_JSON, b""), number)

    def test_fragmented_input_gives_the_same_answer(self):
        proc = subprocess.Popen(command(["compare"]), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, cwd=ROOT, env=environment())
        try:
            for start in range(0, len(VALID), 7):
                proc.stdin.write(VALID[start:start + 7])
                proc.stdin.flush()
                time.sleep(0.002)
            proc.stdin.close()
            out, err = proc.stdout.read(), proc.stderr.read()
            code = proc.wait(timeout=20)
        finally:
            for stream in (proc.stdout, proc.stderr):
                stream.close()
            if proc.poll() is None:
                proc.kill()
                proc.wait()
        self.assertEqual((code, out, err), (0, expected("COMPATIBLE", []), b""))


if __name__ == "__main__":
    unittest.main()
