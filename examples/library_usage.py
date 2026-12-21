"""Use OpenFinGuard as a library: build data in code, add an invariant, audit, render.

Run with:  python examples/library_usage.py
"""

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
from openfinguard.audit import render_markdown


@invariant(
    "APP001",
    severity=Severity.HIGH,
    requires=("postings",),
    recommendation="Suspense balances must be cleared before closing the period.",
)
def suspense_is_empty(ds):
    """The suspense account 1999 has no balance."""
    net = sum((p.debit - p.credit for p in ds.postings if p.account == "1999"), Decimal(0))
    if net:
        yield Violation("account:1999", f"suspense account holds {net}", {"net": str(net)})


books = Dataset.build(
    entries=[JournalEntry("E1"), JournalEntry("E2")],
    postings=[
        Posting("P1", "E1", "1000", "USD", debit=Decimal("250.00")),
        Posting("P2", "E1", "4000", "USD", credit=Decimal("250.00")),
        Posting("P3", "E2", "1999", "USD", debit=Decimal("12.40")),
        Posting("P4", "E2", "1000", "USD", credit=Decimal("12.40")),
    ],
    source="library-example",
)

report = Engine([*default_rules(), suspense_is_empty]).run(books)
print(render_markdown(report))
print("exit status for CI:", 1 if report.fails(Severity.LOW) else 0)
