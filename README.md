# access-control-format-validator

A small offline command-line tool that compares two invented bit-field format definitions before a hypothetical configuration change. It answers one question: do the two definitions agree exactly, and if not, in which ways do they differ?

Version 0.1.0. Python 3.11 to 3.13, standard library only, no network, no files written.

## Why equal lengths are not enough

Two definitions can have the same total length and still disagree. Format A and Format B are both 9 positions long:

- Format A: field A covers positions 0 to 2, field B covers 3 to 8.
- Format B: field A covers positions 0 to 3, field B covers 4 to 8.

A length check alone would call them the same. This tool reports `LAYOUT_MISMATCH`, because the map from field name to start and width differs. The order rule is a third property, and it can differ while the layout matches.

## Quick start

From the repository root:

```
python3 -B -c 'import json; print(json.dumps({"left": json.load(open("demo/formats/format-a.json")), "right": json.load(open("demo/formats/format-b.json"))}))' | python3 -B -m format_validator compare
```

Output:

```
{"codes":["LAYOUT_MISMATCH"],"status":"INCOMPATIBLE"}
```

The exit code is 1.

## Input

The program takes exactly one argument, `compare`, and reads one UTF-8 JSON document from standard input:

```
{"left": DEFINITION, "right": DEFINITION}
```

A definition has exactly three keys:

- `bits`: an integer from 1 to 15, the total number of positions.
- `fields`: an array of 1 to 4 objects, each with exactly `name`, `start` and `width`. `name` is one of `A`, `B`, `C` or `D` and may appear at most once per definition. `start` is 0 to 14 and `width` is 1 to 15. A field covers the positions from `start` up to, but not including, `start + width`.
- `order`: `forward` or `reverse`, a symbolic rule label compared for equality.

Every position from 0 to `bits - 1` must be covered by exactly one field. Overlaps, gaps and fields that end past `bits` are rejected. The order of the `fields` array does not matter. Both sides are validated before anything is compared.

## Results

The program writes one line of compact JSON with sorted keys, `codes` and `status`, and nothing on standard error.

| Exit | Status | Codes |
|---|---|---|
| 0 | COMPATIBLE | none |
| 1 | INCOMPATIBLE | every applicable code, once, in this order: `LENGTH_MISMATCH`, `LAYOUT_MISMATCH`, `RULE_MISMATCH` |
| 2 | INVALID | exactly one of `USAGE`, `INPUT_TOO_LARGE`, `INVALID_JSON`, `INVALID_DEFINITION`, checked in that order |
| 3 | none | input or output failed; standard error gets `IO_ERROR` when it can be written |
| 130 | none | interrupted (Ctrl-C); nothing further is written |

Different lengths always come with `LAYOUT_MISMATCH` too, because the field map cannot match. Neither finding hides the other.

`INPUT_TOO_LARGE` means more than 4096 bytes, whitespace included. `INVALID_JSON` covers bad UTF-8, a byte order mark, empty input, trailing data, duplicate keys at any depth, `NaN` and `Infinity`, unpaired surrogates and more than eight nested containers. Valid JSON outside the schema, including numbers written with a fraction or exponent such as `3.0`, is `INVALID_DEFINITION`. The program never echoes input back.

A compatible result means exact structural agreement under this model only. It says nothing about any real reader, permission or security property. See [docs/model-and-boundaries.md](docs/model-and-boundaries.md).

## Architecture

```mermaid
flowchart LR
    args["Arguments: exactly compare"] --> read["boundedio: read at most 4097 bytes"]
    read --> decode["strictjson: one strict JSON document"]
    decode --> schema["schema: closed definition check, both sides"]
    schema --> core["compare: pure comparison"]
    core --> render["render: one sorted JSON line"]
    render --> out["stdout line and exit code"]
```

The comparison core (`format_validator/compare.py`) is a pure function. Reading, decoding, validation and output are separate modules.

## Demonstration

```
python3 -B demo/run_demo.py
```

This runs five scenarios through the real command: A/A, A/B, A/C, a rule-only difference and an invalid input. It checks each exact output line and exit code. The committed results are in `demo/results/`. See [docs/demo-guide.md](docs/demo-guide.md).

## Testing

```
python3 -B -W always::ResourceWarning -m unittest discover -s tests
python3 tests/privacy_scan.py --self-test
python3 tests/privacy_scan.py
```

The credential gate needs `detect-secrets` 1.5.0: `python3 tests/credential_gate.py` and `python3 tests/credential_gate.py --unfiltered`. The tests run the 74 frozen acceptance cases and the additional checks listed in [docs/requirements-to-tests.md](docs/requirements-to-tests.md).

## Layout

- `format_validator/`: the program (`boundedio`, `strictjson`, `schema`, `compare`, `render`, `cli`).
- `demo/`: three invented formats, five scenarios and the committed results.
- `tests/`: the frozen oracle, the additional checks, the privacy scan and the credential gate.
- `docs/`: model and boundaries, requirements to tests, test coverage, limitations, demo guide and review history.

## Provenance

This is personal work. The implementation is AI-assisted: an AI model wrote the code, tests and documents from a written specification, and the author directed and checked the work. Format A, B and C and every test input are invented. Review by a second AI provider had not happened when this candidate was built.

## License

Apache License 2.0. See `LICENSE`.
