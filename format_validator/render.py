"""The single output line: compact ASCII JSON, keys sorted, one LF."""
import json


def result(status, codes):
    return (json.dumps({"codes": list(codes), "status": status}, separators=(",", ":"), sort_keys=True,
                       ensure_ascii=True) + "\n").encode("ascii")
