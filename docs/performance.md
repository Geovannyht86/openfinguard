# Performance and large data

## Measured

`python benchmarks/bench_memory.py --entries 10000 100000`, one fresh process per row,
default rules, synthetic balanced books. Measured on 2026-12-22 in a cloud container with
4 vCPUs (Intel Xeon @ 2.10GHz), Python 3.12.3. Indicative only: run it on your hardware.

| Input | File MiB | Records | Load s | Audit s | Peak MiB |
|---|---:|---:|---:|---:|---:|
| JSON | 5.1 | 50,004 | 0.31 | 0.33 | 58 |
| CSV | 1.7 | 50,004 | 0.31 | 0.35 | 50 |
| JSON | 51.5 | 500,004 | 3.49 | 4.43 | 396 |
| CSV | 17.5 | 500,004 | 3.32 | 4.40 | 340 |

Time and memory grow linearly with the number of records, at about 0.7 to 0.8 MiB per
thousand records here. Rows with long texts need more. OpenFinGuard uses one CPU core.

## What to do with more data than memory

* **PostgreSQL:** read one period or one entity at a time with [filters](postgresql.md#filters).
* **Files:** export one CSV directory per period. CSV rows are validated as they are read;
  JSON has to be decoded whole first.
* Raise `--max-records` knowingly. Reaching a limit is always an error, never a shorter audit.

A partial audit says so in the report, and it proves less than a full one. The table says
which rules lose meaning.

## What each rule needs to see

| Scope | Rules | Can it be checked in parts? |
|---|---|---|
| One record | DQ001, LG003, LG005, TG005, TG007, LN001, WL002 | Yes, any split |
| One group | LG001, LG002 | Yes, if each entry stays with all its postings |
| Related records | LG004, LG006, TG003, TG004, TG006, LN002, LN003, WL001, WL003 | Only if every referenced record is in the same part. Otherwise expect orphans, or a refund total that is too low |
| Every identifier | LG008, TG001, TG002, LN004, WL004 | No: a duplicate in another part is not seen |
| Every amount | LG007, AC001, AC002 | Each part must balance on its own; account balances need all periods |

## Why there is no streaming mode yet

Rules receive the whole `Dataset`. Reading in chunks would only be honest if every rule
declared its scope and the engine refused to run the last three groups on a chunk, or kept
an index of identifiers on disk. Doing it for some rules and calling the audit complete
would be a false pass. The design is recorded as D-025 and the work is
[issue #6](https://github.com/Geovannyht86/openfinguard/issues/6).
