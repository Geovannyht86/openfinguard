<div align="center">

<img src="docs/assets/logo.svg" width="72" height="72" alt="">

# OpenFinGuard

**Financial integrity you can verify.**

[Español](README.es.md) · [Documentation](docs/README.md) · [Rules](docs/rules.md) · [Changelog](CHANGELOG.md)

</div>

OpenFinGuard checks that ledgers, transactions, loans and wallets add up. It reads your data
(JSON, CSV or PostgreSQL, always read-only), runs 26 integrity rules and your own, and writes
a report in which every finding shows the rule, the severity, the exact evidence and what to
do. Exit codes make it a gate for CI/CD.

![HTML report: FAIL, 47 findings in 120 records, with a table of findings by severity](docs/assets/report-en.png)

> **Status: alpha, 0.2.0 in development. Not on PyPI yet.** APIs and the report schema may
> still change. OpenFinGuard runs automated checks on the data it is given. It is **not** a
> financial audit, an accounting opinion or a regulatory certification, and a clean report
> does not mean that a system is correct or compliant.

## Try it in two minutes

Python 3.12 or newer. The core has no dependencies and works offline.

```bash
git clone https://github.com/Geovannyht86/openfinguard.git
cd openfinguard
pip install .

openfinguard demo                                   # synthetic books with 47 planted defects
openfinguard demo --format html --output demo.html  # the report shown above
```

`demo` also checks itself: it exits 0 only if it finds every planted defect and nothing in
the clean version of the same books.

Now a small shop with two typical problems, an invoice booked with the wrong tax and a
checkout charged twice:

```bash
openfinguard audit --input examples/datasets/shop_csv
```

![Finding LG002: entry JE-1003 is unbalanced by 0.45 EUR, with its evidence and recommendation](docs/assets/finding-en.png)

**Where to go next**

| You are | Start with |
|---|---|
| A developer adding checks to a system | [Quick start for developers](docs/quickstart-developers.md) |
| Responsible for control, accounting or audit | [Quick start for control and audit](docs/quickstart-control.md) |

## What it checks

| Module | Rules | Examples of what it detects |
|---|---|---|
| **LedgerGuard** | `LG001`-`LG008` | entries where debits and credits differ, lines with both sides or none, orphan and duplicate postings, more decimals than the currency allows, reversals that do not mirror the original, a ledger that does not balance |
| **TransactionGuard** | `TG001`-`TG007` | duplicate transactions, a retried request charged twice, missing parents, illegal status changes, stale payments, refunds above the original amount or without an original payment |
| **InvariantGuard** | `LN`, `WL`, `AC` and yours | loans whose principal does not match the payments, wallets whose balance differs from their movements, a broken accounting equation, and any rule you write in Python |
| **AuditGuard** | - | HTML, terminal, JSON, Markdown and SARIF reports, in English or Spanish, with the SHA-256 of the data and a fingerprint per finding |
| Core | `DQ001` | records that cannot be read are reported, never silently dropped |

## Three verdicts, never a silent pass

| Result | Exit code | Meaning |
|---|---:|---|
| `PASS` | 0 | every rule that applied ran to the end and nothing reached `--fail-on` (default `low`) |
| `FAIL` | 1 | at least one finding at or above `--fail-on` |
| usage error | 2 | unreadable input or invalid configuration; nothing was audited |
| `INCOMPLETE` | 3 | a rule crashed or hit its limit, nothing could be checked, records were unreadable, or the database failed. **Never treat it as a pass** |

## Common uses

```bash
openfinguard audit -i books.json --format html --lang es -o informe.html
openfinguard audit -i exports/ --config openfinguard.toml     # accepted findings, with expiry
openfinguard audit -i books.json --invariants my_rules.py     # runs the file: trusted code only

export OPENFINGUARD_DSN="host=db.internal dbname=ledger user=ofg_auditor"
openfinguard audit --postgres mapping.toml --format json -o report.json
```

As a library:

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

## Design principles

* **Exact money.** Amounts are `decimal.Decimal`. Binary floats, `NaN` and exponent notation
  are rejected, and totals are computed in a context that raises instead of rounding.
* **Read-only.** The PostgreSQL session is forced read-only and verified before reading.
  Queries are built from validated identifiers and bound parameters; there is no free SQL.
* **Fail closed.** What was not checked is said, and it is never a pass.
* **Reproducible evidence.** The same data gives the same hash, findings and fingerprints.
* **Private by design.** No telemetry, no services, no network access except your own
  database. The HTML report has no scripts and opens offline.

## Known limits

Data must fit in memory (about 400 MiB for 500,000 records in
[our measurement](docs/performance.md)). PostgreSQL is the only database adapter. It checks
the data you give it: a transaction missing from both the export and the ledger is invisible.

## Project

[Roadmap](ROADMAP.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) ·
[Code of conduct](CODE_OF_CONDUCT.md) · [How it is tested](docs/testing.md)

OpenFinGuard is an independent project, licensed under the [Apache License 2.0](LICENSE).
