# Demonstration summary

Each row ran the real command once. Decision is the tool's answer; check says whether it matched the expected answer.

| Scenario | Left | Right | Decision | Codes | Exit | Check |
|---|---|---|---|---|---|---|
| A/A | format-a | format-a | COMPATIBLE | none | 0 | PASS |
| A/B | format-a | format-b | INCOMPATIBLE | LAYOUT_MISMATCH | 1 | PASS |
| A/C | format-a | format-c | INCOMPATIBLE | LENGTH_MISMATCH, LAYOUT_MISMATCH | 1 | PASS |
| rule only | format-a | format-a with order reverse | INCOMPATIBLE | RULE_MISMATCH | 1 | PASS |
| invalid input | format-a | format-a with a one-position gap | INVALID | INVALID_DEFINITION | 2 | PASS |

Checks: 5 PASS, 0 FAIL. Decisions: 1 COMPATIBLE, 3 INCOMPATIBLE, 1 INVALID.

## What the answers mean

- A/A: The two definitions agree exactly under this model.
- A/B: At least one field name has a different start, width or presence.
- A/C: The total number of positions differs. At least one field name has a different start, width or presence.
- rule only: The order rule differs, even where the layout is the same.
- invalid input: One side is outside the closed schema, so nothing was compared.

## Limitations

- LIMITATION structural-model-only: COMPATIBLE means exact agreement under this toy model. It says nothing about real readers, permissions or security.
- LIMITATION invented-formats-only: Format A, B and C are invented for this lab. The tool knows no real format.
- LIMITATION order-rule-is-a-label: forward and reverse are labels compared for equality. Nothing is reordered or decoded.
