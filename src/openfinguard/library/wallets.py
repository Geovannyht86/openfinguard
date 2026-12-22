"""Digital wallet invariants.

``wallets``: ``id``, ``currency``, ``balance``, optional ``allow_negative`` (bool).

``wallet_movements``: ``id``, ``wallet_id``, ``amount`` (signed: credits to the
wallet are positive, debits negative), ``currency``.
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


def _truthy(value: object) -> bool:
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "t", "yes", "y"}
    return bool(value)


@invariant(
    "WL001",
    name="Wallet balance reconciliation",
    severity=Severity.CRITICAL,
    description="Each wallet's stored balance equals the sum of its movements.",
    recommendation=(
        "Treat movements as the source of truth: recompute the balance, then find the "
        "write path that updated the balance without a movement (or vice versa)."
    ),
    requires=("wallets",),
)
def balance_reconciles(ds: Dataset) -> Iterator[Violation]:
    sums: dict[str, list[Decimal]] = defaultdict(list)
    for row in ds.tables.get("wallet_movements", ()):
        problems: list[Violation] = []
        amount = amount_field(row, "amount", f"wallet_movement:{text(row, 'id')}", problems)
        yield from problems
        wallet_id = text(row, "wallet_id")
        if amount is not None and wallet_id is not None:
            sums[wallet_id].append(amount)
    for row in ds.tables["wallets"]:
        wallet_id = text(row, "id") or "?"
        subject = f"wallet:{wallet_id}"
        problems = []
        balance = amount_field(row, "balance", subject, problems)
        yield from problems
        if balance is None:
            continue
        computed = exact_sum(sums.get(wallet_id, []))
        if computed != balance:
            yield Violation(
                subject,
                f"Wallet {wallet_id} balance {fmt(balance)} != movements total {fmt(computed)}",
                {
                    "wallet_id": wallet_id,
                    "stored_balance": fmt(balance),
                    "movements_total": fmt(computed),
                    "difference": fmt(exact_sub(balance, computed)),
                    "movement_count": len(sums.get(wallet_id, [])),
                },
            )


@invariant(
    "WL002",
    name="Negative wallet balance",
    severity=Severity.HIGH,
    description="A wallet's balance is never negative unless overdraft is explicitly allowed.",
    recommendation="Check balance and debit inside one transaction with a row lock.",
    requires=("wallets",),
)
def no_negative_balance(ds: Dataset) -> Iterator[Violation]:
    for row in ds.tables["wallets"]:
        problems: list[Violation] = []
        balance = amount_field(row, "balance", f"wallet:{text(row, 'id')}", problems)
        yield from problems
        if balance is not None and balance < ZERO and not _truthy(row.get("allow_negative")):
            yield Violation(
                f"wallet:{text(row, 'id')}",
                f"Wallet {text(row, 'id')} has negative balance {fmt(balance)}",
                {"wallet_id": text(row, "id"), "balance": fmt(balance)},
            )


@invariant(
    "WL003",
    name="Wallet movement consistency",
    severity=Severity.HIGH,
    description="Movements belong to an existing wallet and use the wallet's currency.",
    recommendation=(
        "Enforce a foreign key from movements to wallets and reject cross-currency "
        "movements that have no explicit FX conversion record."
    ),
    requires=("wallet_movements",),
)
def movement_consistency(ds: Dataset) -> Iterator[Violation]:
    wallets = {text(row, "id"): row for row in ds.tables.get("wallets", ())}
    for row in ds.tables["wallet_movements"]:
        movement_id = text(row, "id")
        wallet_id = text(row, "wallet_id")
        subject = f"wallet_movement:{movement_id}"
        wallet = None if wallet_id is None else wallets.get(wallet_id)
        if wallet is None:
            yield Violation(
                subject,
                f"Movement {movement_id} references unknown wallet {wallet_id}",
                {"movement_id": movement_id, "wallet_id": wallet_id},
            )
        elif text(row, "currency") != text(wallet, "currency"):
            yield Violation(
                subject,
                f"Movement {movement_id} is in {text(row, 'currency')} but wallet {wallet_id} "
                f"is in {text(wallet, 'currency')}",
                {
                    "movement_id": movement_id,
                    "wallet_id": wallet_id,
                    "movement_currency": text(row, "currency"),
                    "wallet_currency": text(wallet, "currency"),
                },
            )


@invariant(
    "WL004",
    name="Duplicate wallet records",
    severity=Severity.CRITICAL,
    description="Wallet ids and wallet movement ids are unique.",
    recommendation=(
        "Check whether the movement was applied twice; keep one record and add a unique constraint."
    ),
    requires_any=("wallets", "wallet_movements"),
)
def unique_wallet_records(ds: Dataset) -> Iterator[Violation]:
    yield from duplicate_ids(ds, {"wallets": "wallet", "wallet_movements": "wallet_movement"})


RULES: list[FunctionInvariant] = [
    balance_reconciles,
    no_negative_balance,
    movement_consistency,
    unique_wallet_records,
]
