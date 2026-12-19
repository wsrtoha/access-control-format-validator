"""Structural equality and the three independent mismatch reasons, checked through the real program."""
import copy
import itertools
import json
import unittest

from format_validator import compare, schema, strictjson
from support import definition, document, expected, load_oracle, run_cli, stdin_of

FOUR = [("A", 0, 4), ("B", 4, 5), ("C", 9, 5), ("D", 14, 1)]
NINE = [("A", 0, 3), ("B", 3, 6)]


def frozen(value):
    """A comparable copy of a decoded document; number tokens become (kind, source text)."""
    if isinstance(value, dict):
        return tuple((key, frozen(item)) for key, item in value.items())
    if isinstance(value, list):
        return tuple(frozen(item) for item in value)
    if isinstance(value, (strictjson.JsonInt, strictjson.JsonFraction)):
        return (type(value).__name__, value.text)
    return value


def oracle_input(case_id):
    case = next(c for c in load_oracle() if c["id"] == case_id)
    return json.loads(stdin_of(case).decode("utf-8")), case


class StructuralEquality(unittest.TestCase):
    def test_all_permutations_of_the_four_field_fixture_are_compatible(self):
        base = definition(15, FOUR, "reverse")
        for perm in itertools.permutations(FOUR):
            with self.subTest(order=[name for name, _, _ in perm]):
                code, out, err = run_cli(["compare"], document(base, definition(15, list(perm), "reverse")))
                self.assertEqual((code, out, err), (0, expected("COMPATIBLE", []), b""))

    def test_both_sides_permuted_independently(self):
        perms = list(itertools.permutations(FOUR))
        for left, right in ((perms[5], perms[18]), (perms[23], perms[0]), (perms[11], perms[12])):
            code, out, _ = run_cli(["compare"], document(definition(15, list(left)), definition(15, list(right))))
            self.assertEqual((code, out), (0, expected("COMPATIBLE", [])))

    def test_equal_reverse_order_definitions_are_compatible(self):
        side = definition(9, NINE, "reverse")
        self.assertEqual(run_cli(["compare"], document(side, side))[:2], (0, expected("COMPATIBLE", [])))

    def test_validation_and_comparison_do_not_mutate_the_input(self):
        raw = document(definition(15, FOUR), definition(15, list(reversed(FOUR)), "reverse"))
        value = strictjson.decode(raw)
        before = frozen(value)
        left, right = schema.document(value)
        snapshot = (copy.deepcopy(left), copy.deepcopy(right))
        self.assertEqual(compare.compare(left, right), ["RULE_MISMATCH"])
        self.assertEqual((left, right), snapshot)
        self.assertEqual(frozen(value), before)
        self.assertEqual([f["name"] for f in value["right"]["fields"]], ["D", "C", "B", "A"])


class MismatchReasons(unittest.TestCase):
    def test_swapping_sides_keeps_the_same_ordered_codes(self):
        for case_id in ("T03", "T04", "T05", "T06", "T07", "T08", "T09"):
            value, case = oracle_input(case_id)
            swapped = json.dumps({"left": value["right"], "right": value["left"]}, separators=(",", ":")).encode()
            with self.subTest(case=case_id):
                code, out, err = run_cli(["compare"], swapped)
                self.assertEqual((code, out, err), (case["exit"], case["stdout"].encode(), b""))
                codes = json.loads(out)["codes"]
                self.assertEqual(len(codes), len(set(codes)))
                self.assertEqual(codes, [c for c in ("LENGTH_MISMATCH", "LAYOUT_MISMATCH", "RULE_MISMATCH")
                                         if c in codes])

    def test_split_and_merged_fields_are_layout_mismatches(self):
        merged = definition(9, [("A", 0, 9)])
        split = definition(9, NINE)
        three = definition(9, [("A", 0, 3), ("B", 3, 3), ("C", 6, 3)])
        for left, right in ((merged, split), (split, merged), (split, three), (three, merged)):
            self.assertEqual(run_cli(["compare"], document(left, right))[:2],
                             (1, expected("INCOMPATIBLE", ["LAYOUT_MISMATCH"])))

    def test_same_length_different_assignment_needs_layout_not_length(self):
        moved = definition(9, [("A", 6, 3), ("B", 0, 6)])
        self.assertEqual(run_cli(["compare"], document(definition(9, NINE), moved))[:2],
                         (1, expected("INCOMPATIBLE", ["LAYOUT_MISMATCH"])))

    def test_length_mismatch_is_never_reported_alone(self):
        code, out, _ = run_cli(["compare"], document(definition(9, NINE), definition(10, [("A", 0, 3), ("B", 3, 7)])))
        self.assertEqual((code, out), (1, expected("INCOMPATIBLE", ["LENGTH_MISMATCH", "LAYOUT_MISMATCH"])))


if __name__ == "__main__":
    unittest.main()
