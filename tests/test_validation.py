"""Strict types, closed keys and exact coverage, on either side, through the real program."""
import json
import unittest

from format_validator import schema, strictjson

from support import definition, document, expected, load_oracle, run_cli, stdin_of

INVALID = expected("INVALID", ["INVALID_DEFINITION"])
NINE = [("A", 0, 3), ("B", 3, 6)]


def raw_side(text):
    """Splice a hand-written definition text so literal JSON tokens such as 3.0 or true survive unchanged."""
    valid = json.dumps(definition(9, NINE), separators=(",", ":"))
    return ('{"left":%s,"right":%s}' % (text, valid)).encode(), ('{"left":%s,"right":%s}' % (valid, text)).encode()


class StrictDefinitions(unittest.TestCase):
    def assertInvalidBothSides(self, text):
        for raw in raw_side(text):
            self.assertEqual(run_cli(["compare"], raw), (2, INVALID, b""), raw)

    def test_oracle_invalid_definitions_are_rejected_on_the_other_side_too(self):
        for case in load_oracle():
            if case["exit"] != 2 or "INVALID_DEFINITION" not in case["stdout"] or not 14 <= int(case["id"][1:]) <= 53:
                continue
            value = json.loads(stdin_of(case).decode("utf-8"))
            if not isinstance(value, dict) or set(value) != {"left", "right"}:
                continue
            swapped = json.dumps({"left": value["right"], "right": value["left"]}, separators=(",", ":")).encode()
            with self.subTest(case=case["id"]):
                self.assertEqual(run_cli(["compare"], swapped), (2, INVALID, b""))

    def test_invalid_side_beats_any_mismatch(self):
        other = definition(15, [("A", 0, 15)], "reverse")
        bad = definition(9, [("A", 0, 3), ("B", 4, 5)])
        for left, right in ((bad, other), (other, bad)):
            self.assertEqual(run_cli(["compare"], document(left, right)), (2, INVALID, b""))

    def test_booleans_never_count_as_integers(self):
        self.assertInvalidBothSides('{"bits":1,"fields":[{"name":"D","start":0,"width":true}],"order":"forward"}')
        self.assertInvalidBothSides('{"bits":1,"fields":[{"name":"D","start":false,"width":1}],"order":"forward"}')
        self.assertInvalidBothSides('{"bits":true,"fields":[{"name":"D","start":0,"width":1}],"order":"forward"}')

    def test_fractions_exponents_and_nulls_are_definitions_not_json_errors(self):
        for text in ('{"bits":9,"fields":[{"name":"A","start":0,"width":3.0},{"name":"B","start":3,"width":6}],"order":"forward"}',
                     '{"bits":9e0,"fields":[{"name":"A","start":0,"width":3},{"name":"B","start":3,"width":6}],"order":"forward"}',
                     '{"bits":9,"fields":[{"name":"A","start":0E0,"width":3},{"name":"B","start":3,"width":6}],"order":"forward"}',
                     '{"bits":9,"fields":[{"name":"A","start":null,"width":3},{"name":"B","start":3,"width":6}],"order":"forward"}',
                     '{"bits":9,"fields":[{"name":null,"start":0,"width":3},{"name":"B","start":3,"width":6}],"order":"forward"}',
                     '{"bits":9,"fields":null,"order":"forward"}',
                     '{"bits":1e999,"fields":[{"name":"A","start":0,"width":1}],"order":"forward"}'):
            with self.subTest(text=text):
                self.assertInvalidBothSides(text)

    def test_large_and_long_integers_are_rejected_without_conversion(self):
        for number in ("100", "-15", "4294967296", "9" * 3800):
            with self.subTest(digits=len(number)):
                self.assertInvalidBothSides('{"bits":%s,"fields":[{"name":"A","start":0,"width":1}],"order":"forward"}' % number)
        # Past the 4096-byte cap only a direct call can reach: Python's int() refuses more than 4300 digits
        # with ValueError, so a schema that converted first would raise that instead of InvalidDefinition.
        huge = strictjson.JsonInt("9" * 5000)
        with self.assertRaises(schema.InvalidDefinition):
            schema.definition({"bits": huge, "fields": [], "order": "forward"})

    def test_range_limits_hold_even_when_coverage_is_exact(self):
        self.assertInvalidBothSides('{"bits":9,"fields":[{"name":"A","start":0,"width":9},{"name":"B","start":0,"width":0}],"order":"forward"}')
        self.assertInvalidBothSides('{"bits":16,"fields":[{"name":"A","start":0,"width":1},{"name":"B","start":1,"width":15}],"order":"forward"}')
        sixteen = '{"bits":16,"fields":[{"name":"A","start":0,"width":1},{"name":"B","start":1,"width":15}],"order":"forward"}'
        self.assertEqual(run_cli(["compare"], ('{"left":%s,"right":%s}' % (sixteen, sixteen)).encode()), (2, INVALID, b""))

    def test_negative_zero_is_the_integer_zero(self):
        text = '{"bits":9,"fields":[{"name":"A","start":-0,"width":3},{"name":"B","start":3,"width":6}],"order":"forward"}'
        for raw in raw_side(text):
            self.assertEqual(run_cli(["compare"], raw), (0, expected("COMPATIBLE", []), b""))

    def test_touching_endpoints_are_valid(self):
        for fields in ([("A", 0, 1), ("B", 1, 1)], [("B", 1, 1), ("A", 0, 1)]):
            side = definition(2, fields)
            self.assertEqual(run_cli(["compare"], document(side, side))[0], 0)

    def test_overlap_plus_gap_with_the_right_width_sum_is_rejected(self):
        two = definition(9, [("A", 0, 5), ("B", 2, 4)])
        three = definition(9, [("A", 0, 4), ("B", 2, 3), ("C", 6, 2)])
        for side in (two, three):
            self.assertEqual(sum(f["width"] for f in side["fields"]), 9)
        for side in (two, three):
            self.assertEqual(run_cli(["compare"], document(side, definition(9, NINE))), (2, INVALID, b""))
            self.assertEqual(run_cli(["compare"], document(definition(9, NINE), side)), (2, INVALID, b""))

    def test_field_ending_past_bits_and_empty_names_are_rejected(self):
        self.assertInvalidBothSides('{"bits":9,"fields":[{"name":"A","start":0,"width":3},{"name":"B","start":3,"width":7}],"order":"forward"}')
        self.assertInvalidBothSides('{"bits":9,"fields":[{"name":"","start":0,"width":9}],"order":"forward"}')
        self.assertInvalidBothSides('{"bits":9,"fields":[{"name":"AB","start":0,"width":9}],"order":"forward"}')

    def test_a_fifth_field_must_repeat_a_name_and_is_rejected(self):
        # Four names allow at most four fields, so the 1-to-4 count limit cannot be reached on its own.
        self.assertInvalidBothSides('{"bits":5,"fields":[' + ",".join(
            '{"name":"%s","start":%d,"width":1}' % (n, i) for i, n in enumerate("ABCDA")) + '],"order":"forward"}')


if __name__ == "__main__":
    unittest.main()
