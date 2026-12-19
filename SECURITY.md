# Security

## What this tool is

An offline comparison of two invented bit-field definitions. It reads at most 4097 bytes from standard input and writes one line to standard output. It opens no network connection, writes no file, starts no process, reads no environment variable for policy and loads no plugin.

## What it is not

It does not read, decode, generate or emulate any real data. It has no knowledge of real formats, readers or controllers. A COMPATIBLE result is not a statement that anything is permitted, supported or secure.

## Handling of untrusted input

- Input is capped at 4096 bytes. The program never asks for more than 4097 bytes in total.
- Decoding is strict: one JSON document, no duplicate keys, no non-finite numbers, no unpaired surrogates and at most eight nested containers, counted before the parser runs.
- Numbers are kept as their source text until the schema check, which converts only one- or two-digit integers. Long digit strings and fractions are rejected without conversion.
- Output never contains input text, paths, environment values or tracebacks.

## Reporting a problem

Open an issue in this repository. Please do not include real format details, credentials or site information in a report; use invented examples like the ones in `demo/formats/`.
