# Known limitations

These are deliberate limits of version 0.1.0.

| ID | Limitation |
|---|---|
| structural-model-only | COMPATIBLE means exact agreement under this toy model. It says nothing about real readers, permissions or security. |
| invented-formats-only | Format A, B and C are invented for this lab. The tool knows no real format. |
| order-rule-is-a-label | forward and reverse are labels compared for equality. Nothing is reordered or decoded. |
| no-read-timeout | The program reads until end of input or until 4097 bytes have arrived. A writer that never closes its end and sends fewer bytes keeps the program waiting. |
| interruption | Ctrl-C (SIGINT) while the program waits for or processes input ends it with exit 130 and no further output. An interrupt in the first moments, before the program's modules have loaded, is handled by Python itself: the process may end killed by the signal or with exit 1 and a traceback. |
| partial-delivery | Each reply is under 100 bytes. A full blocking pipe can wait indefinitely for space. If a write fails, the program exits 3 and tries to write `IO_ERROR` to standard error. A reader may have received part of the reply before the failure. Check the exit code. |
| io-error-best-effort | When standard error also fails, exit 3 is the only report. |
| unusable standard streams | If standard input or output is a directory, Python stops before the program starts, with exit 1 and its own message. The program cannot answer USAGE or IO_ERROR in that case. |
| platform | The tests that use `/dev/full` are skipped on systems without it. Tests were run on Linux only. |
