# Model and boundaries

## The model

A definition is a total length (`bits`), up to four named fields that tile the positions exactly, and an order rule. Two definitions are compared on three properties:

1. Length: `bits` is equal or not.
2. Layout: the map from field name to `(start, width)` is equal or not. Field sets that differ count as a layout difference.
3. Rule: `order` is equal or not.

COMPATIBLE means all three are equal. INCOMPATIBLE lists every property that differs, in that fixed order, each once.

## Why these choices

- Layout is compared by name, not by array position, so reordering the `fields` array changes nothing.
- A length difference always implies a layout difference, because no field map can match across two lengths. Both are reported, so a reader who looks only at the layout code still sees the problem.
- The order rule is a label. It is compared for equality and never applied. Two definitions with the same layout but different rules are reported as `RULE_MISMATCH` alone.
- Validation is closed. Unknown keys, extra fields, booleans in place of integers, fractions and out-of-range values are all rejected. Both sides are validated before any comparison, so a malformed side is reported even when the other side would also differ.
- At most four fields are allowed, and only four names exist, so a fifth field always repeats a name. The count limit is checked anyway.
- Exact coverage is checked position by position, not by summing widths. A definition can have the right width total and still overlap in one place and leave a gap in another.

## Boundaries

The program is stateless and offline. It does not:

- read files, write files or use the network;
- know or infer anything about real formats, readers, controllers or sites;
- decide whether anything is allowed, supported or secure;
- keep history, track freshness, revocation or replay, or write anything durable.

`-0` is accepted as the integer zero, because JSON allows that spelling for zero. Every other non-canonical integer spelling is already invalid JSON.

The input cap of 4096 bytes is checked on raw bytes before decoding. JSON whitespace counts toward the cap.

If standard input was handed over in non-blocking mode, the program waits for data instead of treating the empty read as a failure.
