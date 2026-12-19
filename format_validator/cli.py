"""Command-line flow: argument check, bounded read, strict decoding, validation, comparison, one write."""
import os
import select

from . import boundedio, compare, render, schema, strictjson

EXIT_COMPATIBLE, EXIT_INCOMPATIBLE, EXIT_INVALID, EXIT_IO, EXIT_INTERRUPTED = 0, 1, 2, 3, 130
IO_ERROR_LINE = b"IO_ERROR\n"


def decide(argv, read):
    """Return (exit code, output bytes). `read(n)` is only called when the arguments are valid."""
    if list(argv) != ["compare"]:
        return EXIT_INVALID, render.result("INVALID", ["USAGE"])
    try:
        data = boundedio.read_bounded(read)
    except boundedio.InputTooLarge:
        return EXIT_INVALID, render.result("INVALID", ["INPUT_TOO_LARGE"])
    try:
        value = strictjson.decode(data)
    except strictjson.InvalidJSON:
        return EXIT_INVALID, render.result("INVALID", ["INVALID_JSON"])
    try:
        left, right = schema.document(value)
    except schema.InvalidDefinition:
        return EXIT_INVALID, render.result("INVALID", ["INVALID_DEFINITION"])
    codes = compare.compare(left, right)
    if codes:
        return EXIT_INCOMPATIBLE, render.result("INCOMPATIBLE", codes)
    return EXIT_COMPATIBLE, render.result("COMPATIBLE", [])


def _read_stdin(n):
    """Read up to n bytes from standard input, waiting if the descriptor was handed over non-blocking."""
    while True:
        try:
            return os.read(0, n)
        except BlockingIOError:
            select.select([0], [], [])


def _write_all(fd, data):
    view = memoryview(data)
    while view:
        written = os.write(fd, view)
        view = view[written:]


def _silence(fd):
    """After a failed write, point the descriptor at the null device so shutdown cannot print a traceback."""
    try:
        null = os.open(os.devnull, os.O_WRONLY)
        os.dup2(null, fd)
        os.close(null)
    except OSError:
        pass


def main(argv):
    """Run once. Interruption (Ctrl-C) ends the run with exit 130 and writes nothing further."""
    try:
        try:
            code, output = decide(argv, _read_stdin)
        except OSError:
            return _io_failure()
        try:
            _write_all(1, output)
        except OSError:
            _silence(1)
            return _io_failure()
        return code
    except KeyboardInterrupt:
        return EXIT_INTERRUPTED


def _io_failure():
    try:
        _write_all(2, IO_ERROR_LINE)
    except OSError:
        _silence(2)
    return EXIT_IO
