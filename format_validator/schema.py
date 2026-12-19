"""The closed definition schema. Validation never compares; it returns plain values or refuses."""
import re

from .strictjson import JsonInt

NAMES = ("A", "B", "C", "D")
ORDERS = ("forward", "reverse")
_SMALL_INT = re.compile(r"-?0|[1-9][0-9]?")


class InvalidDefinition(Exception):
    """Valid JSON that is outside the closed schema."""


def _int(value, low, high):
    """A JSON integer in [low, high]. Booleans, fractions and long digit strings never qualify."""
    if not isinstance(value, JsonInt) or not _SMALL_INT.fullmatch(value.text):
        raise InvalidDefinition()
    number = int(value.text)
    if not low <= number <= high:
        raise InvalidDefinition()
    return number


def _keys(value, keys):
    if not isinstance(value, dict) or set(value) != set(keys):
        raise InvalidDefinition()


def definition(value):
    """Return (bits, {name: (start, width)}, order) for one valid side."""
    _keys(value, ("bits", "fields", "order"))
    bits = _int(value["bits"], 1, 15)
    fields = value["fields"]
    if not isinstance(fields, list) or not 1 <= len(fields) <= 4:
        raise InvalidDefinition()
    layout = {}
    covered = [0] * bits
    for field in fields:
        _keys(field, ("name", "start", "width"))
        name = field["name"]
        if not isinstance(name, str) or name not in NAMES or name in layout:
            raise InvalidDefinition()
        start = _int(field["start"], 0, 14)
        width = _int(field["width"], 1, 15)
        if start + width > bits:
            raise InvalidDefinition()
        for position in range(start, start + width):
            covered[position] += 1
        layout[name] = (start, width)
    if any(count != 1 for count in covered):
        raise InvalidDefinition()
    order = value["order"]
    if not isinstance(order, str) or order not in ORDERS:
        raise InvalidDefinition()
    return bits, layout, order


def document(value):
    """Validate the whole input, both sides, before any comparison."""
    _keys(value, ("left", "right"))
    return definition(value["left"]), definition(value["right"])
