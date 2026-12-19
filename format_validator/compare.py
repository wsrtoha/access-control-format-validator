"""Pure comparison of two validated definitions. No input, output or state."""

LENGTH_MISMATCH = "LENGTH_MISMATCH"
LAYOUT_MISMATCH = "LAYOUT_MISMATCH"
RULE_MISMATCH = "RULE_MISMATCH"


def compare(left, right):
    """Return every applicable code once, in the fixed order; an empty list means compatible."""
    left_bits, left_layout, left_order = left
    right_bits, right_layout, right_order = right
    codes = []
    if left_bits != right_bits:
        codes.append(LENGTH_MISMATCH)
    if left_layout != right_layout:
        codes.append(LAYOUT_MISMATCH)
    if left_order != right_order:
        codes.append(RULE_MISMATCH)
    return codes
