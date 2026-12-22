"""Custom invariants for `openfinguard audit --invariants examples/invariants/business_rules.py`.

Loading this file executes it, so only load invariant files you trust.
"""

from decimal import Decimal

from openfinguard import RecordInvariant, Severity, Violation, invariant

# A per-record rule: single card payments above 10,000 need manual review.
large_payment = RecordInvariant(
    "BIZ001",
    collection="transactions",
    predicate=lambda t: t.kind != "payment" or t.amount is None or t.amount <= Decimal("10000"),
    message="Payment above the 10,000 review threshold",
    severity=Severity.LOW,
    recommendation="Confirm the payment was reviewed under the large-payment procedure.",
    evidence=lambda t: {"amount": str(t.amount), "currency": t.currency},
)


@invariant(
    "BIZ002",
    name="One currency per customer",
    severity=Severity.MEDIUM,
    recommendation="Customers are billed in a single currency; check the pricing configuration.",
    requires=("transactions",),
)
def one_currency_per_customer(ds):
    """Each customer account transacts in exactly one currency."""
    seen: dict[str, set[str]] = {}
    for t in ds.transactions:
        if t.account and t.currency:
            seen.setdefault(t.account, set()).add(t.currency)
    for account, currencies in sorted(seen.items()):
        if len(currencies) > 1:
            yield Violation(
                f"account:{account}",
                f"customer {account} uses {len(currencies)} currencies",
                {"account": account, "currencies": sorted(currencies)},
            )
