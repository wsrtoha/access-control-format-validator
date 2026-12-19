# Review history

## v0.1.0 build (author checks)

Defects the author found while building, each fixed:

1. Test defect: the first bounded-read check summed every requested size, which exceeds 4097 when reads return partial chunks. The check now asserts that no single request reaches past byte 4097.
2. Test defect: a directory passed as standard input stops Python before the program starts, so it did not test the program. The failing-read test now passes the write end of a pipe as standard input.
3. Test defect: one long-integer case was over the 4096-byte cap and tested the size limit instead of the schema. The digit count was reduced.

## v0.1.0 input transport change

The acceptance oracle was reissued as version 1.1. Each input is now a list of byte values instead of base64 text, because the base64 strings looked like secrets to the credential scanner. Every case keeps its ID, arguments, input bytes and expected output; the loader and its references were updated.

## v0.1.0 author audit before delivery

A separate, read-only audit pass by the same AI tooling, run by the author, reported the items below. Each was reproduced first.

| Item | Change |
|---|---|
| A non-blocking input pipe with no data yet made the program exit 3 | The program now waits for input when the read would block. Regression test `test_non_blocking_input_waits_for_data_instead_of_failing` failed before the fix. |
| One test left files open, giving ResourceWarning | Files are now closed. |
| The immutability test compared two fresh decodes, so it could not fail | It now snapshots the decoded document passed to validation and comparison. |
| Width 0 and bits 16 were only tested with inputs that also had a gap | `test_range_limits_hold_even_when_coverage_is_exact` covers both with exact coverage. |
| The no-conversion claim for long integers was not tested past the input cap | A direct call with 5000 digits now must raise the schema error, not Python's conversion error. |
| Only T14 to T39 were tested on both sides | The swap test now covers every two-sided invalid case from T14 to T53. |
| The interrupt test relied on a fixed pause | It now waits until the child is blocked reading input, where Linux exposes that. |
| Limits for unusable standard streams and early interrupts were undocumented | Both are in `docs/known-limitations.md`. |
| The field-count test could not isolate the count limit | It was renamed; four names make a fifth field always a repeated name. |
| CI planted controls accepted any failure | They now require the planted line itself to be the reported finding. |
| Baselines were empty | Reviewed baselines were generated from the final tree. |

No review by a second AI provider had happened when this candidate was built.
