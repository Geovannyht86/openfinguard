"""Loan portfolio invariants.

Expected tables (column names are the logical names; map them in the
PostgreSQL mapping file or use them as JSON keys):

``loans``: ``id``, ``principal``, ``currency``, ``status`` (``active``/``closed``/...),
optional ``outstanding_principal`` (the balance your system reports).

``loan_payments``: ``id``, ``loan_id``, ``amount``, ``principal``, ``interest``,
optional ``fees``.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterator
from decimal import Decimal

from openfinguard.findings import Severity
from openfinguard.invariants import FunctionInvariant, Violation, invariant
from openfinguard.library._util import amount_field, duplicate_ids, text
from openfinguard.model import Dataset
from openfinguard.money import ZERO, exact_sub, exact_sum, fmt


@invariant(
    "LN001",
    name="Payment allocation",
    severity=Severity.HIGH,
    description="Each loan payment is fully allocated: principal + interest + fees = amount.",
    recommendation="Re-run the allocation for the payment and store all components atomically.",
    requires=("loan_payments",),
)
def payment_allocation(ds: Dataset) -> Iterator[Violation]:
    for row in ds.tables["loan_payments"]:
        subject = f"loan_payment:{text(row, 'id')}"
        problems: list[Violation] = []
        amount = amount_field(row, "amount", subject, problems)
        principal = amount_field(row, "principal", subject, problems)
        interest = amount_field(row, "interest", subject, problems)
        fees = amount_field(row, "fees", subject, problems) if row.get("fees") is not None else ZERO
        yield from problems
        if amount is None or principal is None or interest is None or fees is None:
            continue
        allocated = exact_sum([principal, interest, fees])
        if allocated != amount:
            yield Violation(
                subject,
                f"Payment {text(row, 'id')} of {fmt(amount)} allocates {fmt(allocated)}",
                {
                    "payment_id": text(row, "id"),
                    "loan_id": text(row, "loan_id"),
                    "amount": fmt(amount),
                    "principal": fmt(principal),
                    "interest": fmt(interest),
                    "fees": fmt(fees),
                    "difference": fmt(exact_sub(amount, allocated)),
                },
            )


@invariant(
    "LN002",
    name="Outstanding principal",
    severity=Severity.CRITICAL,
    description=(
        "Outstanding principal = original principal - principal repaid; it is never negative, "
        "matches the reported balance, and is zero for closed loans."
    ),
    recommendation=(
        "Recompute the balance from the payment history and correct it with an adjusting "
        "transaction; refund any overpayment."
    ),
    requires=("loans",),
)
def outstanding_principal(ds: Dataset) -> Iterator[Violation]:
    repaid: dict[str, list[Decimal]] = defaultdict(list)
    for row in ds.tables.get("loan_payments", ()):
        loan_id = text(row, "loan_id")
        problems: list[Violation] = []
        value = amount_field(row, "principal", f"loan_payment:{text(row, 'id')}", problems)
        yield from problems
        if loan_id is not None and value is not None:
            repaid[loan_id].append(value)
    for row in ds.tables["loans"]:
        loan_id = text(row, "id") or "?"
        subject = f"loan:{loan_id}"
        problems = []
        principal = amount_field(row, "principal", subject, problems)
        yield from problems
        if principal is None:
            continue
        paid = exact_sum(repaid.get(loan_id, []))
        expected = exact_sub(principal, paid)
        evidence = {
            "loan_id": loan_id,
            "principal": fmt(principal),
            "principal_repaid": fmt(paid),
            "expected_outstanding": fmt(expected),
        }
        if expected < ZERO:
            yield Violation(
                subject, f"Loan {loan_id} is overpaid by {fmt(expected.copy_negate())}", evidence
            )
        if row.get("outstanding_principal") is not None:
            problems = []
            reported = amount_field(row, "outstanding_principal", subject, problems)
            yield from problems
            if reported is not None and reported != expected:
                yield Violation(
                    subject,
                    f"Loan {loan_id} reports outstanding {fmt(reported)} but payments imply "
                    f"{fmt(expected)}",
                    {**evidence, "reported_outstanding": fmt(reported)},
                )
        if (text(row, "status") or "").strip().casefold() == "closed" and expected != ZERO:
            yield Violation(
                subject,
                f"Loan {loan_id} is closed with outstanding principal {fmt(expected)}",
                {**evidence, "status": "closed"},
            )


@invariant(
    "LN003",
    name="Orphan loan payment",
    severity=Severity.HIGH,
    description="Every loan payment belongs to an existing loan.",
    recommendation="Link the payment to its loan or move it to a suspense account for review.",
    requires=("loan_payments",),
)
def orphan_payments(ds: Dataset) -> Iterator[Violation]:
    loan_ids = {text(row, "id") for row in ds.tables.get("loans", ())} - {None}
    for row in ds.tables["loan_payments"]:
        if text(row, "loan_id") not in loan_ids:
            yield Violation(
                f"loan_payment:{text(row, 'id')}",
                f"Payment {text(row, 'id')} references unknown loan {text(row, 'loan_id')}",
                {"payment_id": text(row, "id"), "loan_id": text(row, "loan_id")},
            )


@invariant(
    "LN004",
    name="Duplicate loan records",
    severity=Severity.CRITICAL,
    description="Loan ids and loan payment ids are unique.",
    recommendation=(
        "Check whether the payment was applied twice; keep one record and add a unique constraint."
    ),
    requires_any=("loans", "loan_payments"),
)
def unique_loan_records(ds: Dataset) -> Iterator[Violation]:
    yield from duplicate_ids(ds, {"loans": "loan", "loan_payments": "loan_payment"})


RULES: list[FunctionInvariant] = [
    payment_allocation,
    outstanding_principal,
    orphan_payments,
    unique_loan_records,
]
