"""Fail CI unless mutation testing really ran, finished, and killed enough mutants.

Usage (after ``mutmut run``)::

    python scripts/mutation_gate.py --min-score 0.98 --summary mutation-summary.json

The gate fails when:

* no mutants were generated or checked (mutation testing silently did nothing);
* any mutant is not in a final state (not checked, timeout, suspicious,
  segfault, no tests...): incomplete results are failures, not passes;
* the kill rate is below ``--min-score``.

Survivors are listed so they can be reviewed; known *equivalent* mutants are
documented in docs/testing.md.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections import Counter
from collections.abc import Iterable

FINAL_OK = {"killed"}
FINAL_SURVIVED = {"survived"}


def parse_results(lines: Iterable[str]) -> dict[str, str]:
    """Parse ``mutmut results --all true`` output into {mutant: status}."""
    results: dict[str, str] = {}
    for raw in lines:
        line = raw.strip()
        if not line or ": " not in line:
            continue
        name, status = line.rsplit(": ", 1)
        results[name.strip()] = status.strip()
    return results


def evaluate(results: dict[str, str], min_score: float) -> tuple[bool, dict[str, object]]:
    counts = Counter(results.values())
    total = len(results)
    killed = sum(counts[s] for s in FINAL_OK)
    survived = sorted(name for name, status in results.items() if status in FINAL_SURVIVED)
    incomplete = sorted(
        f"{name}: {status}"
        for name, status in results.items()
        if status not in FINAL_OK | FINAL_SURVIVED
    )
    score = killed / total if total else 0.0
    problems = []
    if total == 0:
        problems.append("no mutants were generated or checked")
    if incomplete:
        problems.append(f"{len(incomplete)} mutant(s) did not reach a final state")
    if total and score < min_score:
        problems.append(f"kill rate {score:.4f} is below the minimum {min_score:.4f}")
    by_module: dict[str, Counter[str]] = {}
    for name, status in results.items():
        module = ".".join(name.split(".")[:2])
        by_module.setdefault(module, Counter())[status] += 1
    summary: dict[str, object] = {
        "total": total,
        "killed": killed,
        "survived": len(survived),
        "score": round(score, 4),
        "min_score": min_score,
        "by_status": dict(sorted(counts.items())),
        "by_module": {m: dict(sorted(c.items())) for m, c in sorted(by_module.items())},
        "survivors": survived,
        "incomplete": incomplete,
        "problems": problems,
        "passed": not problems,
    }
    return not problems, summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--min-score", type=float, default=0.98)
    parser.add_argument("--summary", help="write a JSON summary to this file")
    args = parser.parse_args(argv)
    proc = subprocess.run(
        ["mutmut", "results", "--all", "true"], capture_output=True, text=True, check=False
    )
    if proc.returncode != 0:
        print(f"mutmut results failed:\n{proc.stderr}", file=sys.stderr)
        return 2
    ok, summary = evaluate(parse_results(proc.stdout.splitlines()), args.min_score)
    if args.summary:
        with open(args.summary, "w", encoding="utf-8") as handle:
            json.dump(summary, handle, indent=2)
            handle.write("\n")
    print(
        f"mutants: {summary['total']}  killed: {summary['killed']}  "
        f"survived: {summary['survived']}  score: {summary['score']}"
    )
    for name in summary["survivors"]:  # type: ignore[attr-defined]
        print(f"  survived: {name}")
    incomplete = summary["incomplete"]
    for item in incomplete[:20]:  # type: ignore[index]
        print(f"  incomplete: {item}")
    if len(incomplete) > 20:  # type: ignore[arg-type]
        print(f"  ... and {len(incomplete) - 20} more")  # type: ignore[arg-type]
    for problem in summary["problems"]:  # type: ignore[attr-defined]
        print(f"FAIL: {problem}", file=sys.stderr)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
