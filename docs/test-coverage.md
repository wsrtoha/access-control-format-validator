# Test coverage

60 test methods in 8 files, run with `python3 -B -W always::ResourceWarning -m unittest discover -s tests`.

| File | Methods | What it covers |
|---|---|---|
| test_oracle.py | 2 | the frozen 74-case oracle and its loader |
| test_model.py | 8 | structural equality and the three mismatch codes |
| test_validation.py | 11 | the closed schema on both sides |
| test_json.py | 10 | strict JSON and Unicode |
| test_cli_io.py | 10 | bounded reading, arguments, input and output failures, interruption |
| test_isolation.py | 5 | parallel runs, hash seeds, no echo, no writes, network or processes |
| test_demo_docs.py | 13 | demonstrations and documents |
| test_regressions.py | 1 | defects found by the author's pre-delivery audit |

Results on the delivered candidate are recorded outside the repository with the exact tree they ran on. A pass count is not the same as a decision count: the demo's three INCOMPATIBLE answers are expected decisions and count as passes. Two tests skip on systems without `/dev/full`.
