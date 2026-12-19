# Demonstration guide

## Run it

From a fresh checkout, at the repository root:

```
python3 -B demo/run_demo.py
python3 -B demo/run_demo.py --output demo-results
```

The second form also writes `results.json` and `summary.md` into a new directory, which must not exist yet. Compare them with the committed copies:

```
diff -u demo/results/results.json demo-results/results.json
diff -u demo/results/summary.md demo-results/summary.md
```

## The three formats

All three are invented. They are stored in `demo/formats/`.

| Name | bits | Fields | order |
|---|---|---|---|
| Format A | 9 | A 0..2, B 3..8 | forward |
| Format B | 9 | A 0..3, B 4..8 | forward |
| Format C | 11 | A 0..2, B 3..10 | forward |

## The five scenarios

| Scenario | Expected decision | Expected codes |
|---|---|---|
| A/A | COMPATIBLE | none |
| A/B | INCOMPATIBLE | LAYOUT_MISMATCH |
| A/C | INCOMPATIBLE | LENGTH_MISMATCH, LAYOUT_MISMATCH |
| rule only (A against A with order reverse) | INCOMPATIBLE | RULE_MISMATCH |
| invalid input (A against A with a one-position gap) | INVALID | INVALID_DEFINITION |

The expected exit codes and exact output lines are written by hand in `demo/scenarios.json`. The runner never derives them from the program.

## Reading the summary

A decision is what the program answered. A check says whether that answer was the expected one. Three of the five scenarios are expected to be INCOMPATIBLE, and that is a PASS. A FAIL means the program gave a different line or exit code than expected, and the runner exits 1.

## Diagnosis

- `the output directory must not exist yet`: choose a new directory name or remove the old one.
- A FAIL row: run the scenario by hand with the same two formats and compare the line with `demo/scenarios.json`.
- An `IO_ERROR` line or exit 3 from the program: standard input or output was closed or failed.
