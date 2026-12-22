"""Measure time and peak memory of a whole ``openfinguard audit``, per input format.

    python benchmarks/bench_memory.py --entries 10000 50000

Each row is a fresh process, so the peak is that of one real run. Linux and macOS only.
"""

from __future__ import annotations

import argparse
import csv
import json
import platform
import resource
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from bench_engine import synthetic

from openfinguard import Engine, default_rules, load_dataset_file


def child(path: str) -> None:
    start = time.perf_counter()
    dataset = load_dataset_file(path)
    loaded = time.perf_counter()
    report = Engine(default_rules()).run(dataset)
    done = time.perf_counter()
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    mib = peak / (1024 * 1024 if sys.platform == "darwin" else 1024)
    print(json.dumps([dataset.record_count, loaded - start, done - loaded, mib, report.status()]))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--entries", type=int, nargs="+", default=[10_000, 50_000])
    parser.add_argument("--child", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.child:
        child(args.child)
        return
    print(f"python {platform.python_version()} on {platform.machine()} ({platform.system()})")
    print("| input | file MiB | records | load s | audit s | peak MiB | result |")
    print("|---|---:|---:|---:|---:|---:|---|")
    with tempfile.TemporaryDirectory() as folder:
        for n in args.entries:
            document = synthetic(n)
            source = Path(folder) / f"{n}.json"
            source.write_text(json.dumps(document))
            tables = Path(folder) / f"{n}"
            tables.mkdir()
            for name, rows in document.items():
                with (tables / f"{name}.csv").open("w", newline="") as handle:
                    writer = csv.DictWriter(handle, rows[0])
                    writer.writeheader()
                    for row in rows:
                        if "status_history" in row:
                            row["status_history"] = ">".join(row["status_history"])
                        writer.writerow(row)
            for path in (source, tables):
                files = [path] if path.is_file() else list(path.iterdir())
                size = sum(f.stat().st_size for f in files) / 1024 / 1024
                command = [sys.executable, __file__, "--child", str(path)]
                out = subprocess.run(  # noqa: S603 - this same file
                    command, check=True, capture_output=True, text=True
                ).stdout
                records, load, audit, peak, status = json.loads(out)
                kind = "JSON" if path.is_file() else "CSV"
                print(
                    f"| {kind} | {size:.1f} | {records:,} | {load:.2f} | {audit:.2f} | "
                    f"{peak:.0f} | {status} |"
                )


if __name__ == "__main__":
    main()
