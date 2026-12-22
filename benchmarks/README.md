# Benchmarks

`bench_engine.py` builds synthetic balanced books (one journal entry with three
postings plus one payment transaction per step) and times:

* **parse**: validation of the raw document into a `Dataset` (`parse_dataset`);
* **audit**: all default rules (`DQ`, `LG`, `TG`, `LN`, `WL`, `AC`) in one engine run.

```bash
python benchmarks/bench_engine.py --entries 10000 100000
```

## Recorded results

Measured on 2026-12-21 during the v0.1.0 work, single process, in a cloud
container with 4 vCPUs (Intel Xeon @ 2.10GHz), Python 3.13.18. These numbers are
indicative only; re-run on your own hardware.

| entries | records | parse s | audit s | records/s (audit) | findings |
|---:|---:|---:|---:|---:|---:|
| 10,000 | 50,004 | 0.27 | 0.41 | 120,671 | 0 |
| 100,000 | 500,004 | 3.49 | 5.57 | 89,840 | 0 |

`bench_memory.py` measures whole audits with their peak memory, from JSON and from CSV;
the results are in [docs/performance.md](../docs/performance.md).
