"""Measure audit throughput on synthetic, balanced books.

    python benchmarks/bench_engine.py --entries 10000 100000

Generates N balanced journal entries (3 postings each) and N payment
transactions, then times dataset validation and a full default-rule audit.
Results depend on the machine; record the hardware next to any number.
"""

from __future__ import annotations

import argparse
import platform
import random
import time

from openfinguard import Engine, default_rules, parse_dataset


def synthetic(entries: int, seed: int = 7) -> dict:
    rng = random.Random(seed)
    accounts = [
        {"code": c, "type": t}
        for c, t in [
            ("1000", "asset"),
            ("2000", "liability"),
            ("4000", "income"),
            ("5000", "expense"),
        ]
    ]
    headers, postings, transactions = [], [], []
    for n in range(entries):
        cents = rng.randint(100, 10_000_00)
        fee = rng.randint(1, cents // 10)
        eid = f"E{n}"
        headers.append({"id": eid})
        postings += [
            {
                "id": f"{eid}-1",
                "entry_id": eid,
                "account": "1000",
                "currency": "USD",
                "side": "debit",
                "amount": f"{cents / 100:.2f}",
            },
            {
                "id": f"{eid}-2",
                "entry_id": eid,
                "account": "4000",
                "currency": "USD",
                "side": "credit",
                "amount": f"{(cents - fee) / 100:.2f}",
            },
            {
                "id": f"{eid}-3",
                "entry_id": eid,
                "account": "2000",
                "currency": "USD",
                "side": "credit",
                "amount": f"{fee / 100:.2f}",
            },
        ]
        transactions.append(
            {
                "id": f"T{n}",
                "idempotency_key": f"K{n}",
                "amount": f"{cents / 100:.2f}",
                "currency": "USD",
                "status": "settled",
                "account": f"C{n % 977}",
                "status_history": ["pending", "settled"],
            }
        )
    return {
        "accounts": accounts,
        "entries": headers,
        "postings": postings,
        "transactions": transactions,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--entries", type=int, nargs="+", default=[10_000, 100_000])
    args = parser.parse_args()
    print(f"python {platform.python_version()} on {platform.machine()} ({platform.system()})")
    print("| entries | records | parse s | audit s | records/s (audit) | findings |")
    print("|---:|---:|---:|---:|---:|---:|")
    for n in args.entries:
        doc = synthetic(n)
        t0 = time.perf_counter()
        ds = parse_dataset(doc)
        t1 = time.perf_counter()
        report = Engine(default_rules()).run(ds)
        t2 = time.perf_counter()
        print(
            f"| {n:,} | {ds.record_count:,} | {t1 - t0:.2f} | {t2 - t1:.2f} | "
            f"{ds.record_count / (t2 - t1):,.0f} | {len(report.findings)} |"
        )


if __name__ == "__main__":
    main()
