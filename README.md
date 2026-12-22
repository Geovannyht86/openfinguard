# OpenFinGuard

[Español](README.es.md)

Open-source framework for verifying the **financial, accounting and transactional
integrity** of applications and databases.

OpenFinGuard reads your data (a JSON export or a PostgreSQL database, strictly
read-only), runs integrity rules over it, and produces a report in which every
finding names the rule, the severity, the exact evidence and a recommendation.
Exit codes make it usable as a CI/CD gate.

> **Status: alpha (v0.1.0).** APIs and the report schema may still change.
> OpenFinGuard runs automated checks on the data it is given. It is **not** a
> financial audit, an accounting opinion or a regulatory certification, and a
> clean report does not mean a system is correct or compliant.

## What it checks

| Module | Rules | Examples of what is detected |
|---|---|---|
| **LedgerGuard** | `LG001`-`LG007` | entries that are not double entry, debits != credits per entry and currency, lines with both or neither side, orphan postings, excess decimal places for the currency (ISO 4217), reversals that do not mirror the original or reverse twice, ledger-level trial balance |
| **TransactionGuard** | `TG001`-`TG006` | duplicate ids, idempotency keys reused with another payload or executed twice, dirty or colliding identifiers, missing parents, illegal state transitions, incomplete or stale transactions, refunds above the original amount |
| **InvariantGuard** | your own + `LN`, `WL`, `AC` packs | an engine for custom invariants (`@invariant`, `RecordInvariant`), plus ready-made packs for loans, digital wallets and generic accounting (accounting equation, normal balances) |
| **AuditGuard** | - | reports as terminal text, JSON (`openfinguard.report/v2`) and Markdown, with a dataset SHA-256 and a fingerprint per finding |
| Core | `DQ001` | records that cannot be read (e.g. `"12,50"` as an amount or a binary float) are reported, never silently dropped |

Run `openfinguard rules` for the full list, or see [docs/rules.md](docs/rules.md).

## Install

Not yet published on PyPI (the name `openfinguard` was free on PyPI when v0.1.0 was prepared).
Install from source:

```bash
git clone https://github.com/Geovannyht86/openfinguard.git
cd openfinguard
pip install .                 # core: no runtime dependencies
pip install ".[postgres]"     # adds the read-only PostgreSQL adapter (psycopg 3)
```

Python 3.12 or newer is required.

## Quick start

```bash
openfinguard demo
```

`demo` audits built-in synthetic books that contain 40 planted defects, prints
the report and self-checks that every planted defect was found and that the
clean version of the same books has no findings. It exits `0` when the
self-check passes.

Audit a JSON dataset:

```bash
openfinguard validate examples/datasets/ecommerce_payments.json
openfinguard audit --input examples/datasets/ecommerce_payments.json
openfinguard audit --input books.json --format markdown --output report.md --fail-on high
```

Audit PostgreSQL (the DSN is read from an environment variable, never from a file or the command line):

```bash
export OPENFINGUARD_DSN="host=db.internal dbname=ledger user=ofg_auditor"
openfinguard audit --postgres examples/postgres/mapping.toml --format json
```

See [docs/postgresql.md](docs/postgresql.md) for the mapping format and the security model.

### Exit codes

| Code | Meaning |
|---:|---|
| 0 | audit complete, no finding at or above `--fail-on` (default `low`; `info` never fails) |
| 1 | audit complete, findings at or above `--fail-on` |
| 2 | usage error, unreadable input or invalid configuration |
| 3 | audit incomplete: a rule crashed, a rule hit `--max-findings-per-rule` (unseen findings may exist), or the database failed. Never treat this as a pass |

## Use it as a library

```python
from decimal import Decimal
from openfinguard import (
    Dataset,
    Engine,
    JournalEntry,
    Posting,
    Severity,
    Violation,
    default_rules,
    invariant,
)
from openfinguard.audit import render_json


@invariant(
    "APP001",
    severity=Severity.HIGH,
    requires=("postings",),
    recommendation="Clear the suspense account before closing the period.",
)
def suspense_is_empty(ds):
    """Suspense account 1999 has no balance."""
    net = sum((p.debit - p.credit for p in ds.postings if p.account == "1999"), Decimal(0))
    if net:
        yield Violation("account:1999", f"suspense account holds {net}", {"net": str(net)})


books = Dataset.build(
    entries=[JournalEntry("E1")],
    postings=[
        Posting("P1", "E1", "1000", "USD", debit=Decimal("10.00")),
        Posting("P2", "E1", "4000", "USD", credit=Decimal("10.00")),
    ],
)
report = Engine([*default_rules(), suspense_is_empty]).run(books)
print(render_json(report))
```

More: [docs/invariants.md](docs/invariants.md) and [examples/](examples/).

## Design principles

* **Exact money.** Amounts are `decimal.Decimal`. Binary floats, `NaN`,
  `Infinity` and exponent notation are rejected; totals are computed in a
  context that raises instead of rounding.
* **Read-only.** The engine never writes. The PostgreSQL adapter forces a
  read-only session, verifies it, and only issues `SELECT`s composed from
  validated identifiers.
* **No silent results.** Crashing rules, and rules that hit their finding
  limit, make the audit *incomplete* (exit 3, fail-closed); unreadable records
  are findings; a row limit stops the audit instead of truncating it.
* **Reproducible evidence.** Each finding carries the values used to decide it
  and a stable fingerprint; each report carries the SHA-256 of the dataset.
* **No services required.** The core has zero runtime dependencies and runs
  fully offline.

## Project

* Documentation: [docs/](docs/) - rules, data format, PostgreSQL, invariants, testing.
* Roadmap: [ROADMAP.md](ROADMAP.md) - Changelog: [CHANGELOG.md](CHANGELOG.md)
* Contributing: [CONTRIBUTING.md](CONTRIBUTING.md) - Security: [SECURITY.md](SECURITY.md)
* Code of conduct: [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)

OpenFinGuard is an independent project, licensed under the [Apache License 2.0](LICENSE).
