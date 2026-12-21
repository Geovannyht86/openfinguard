"""Shared helpers. Every builder produces plain, readable test data."""

from __future__ import annotations

import itertools
import os
from decimal import Decimal

import pytest

from openfinguard import Dataset, Engine, Finding, JournalEntry, Posting, Rule, Transaction

_ids = itertools.count(1)


def D(value: str | int) -> Decimal:
    return Decimal(str(value))


def posting(
    entry_id: str,
    account: str,
    *,
    debit: str | int = 0,
    credit: str | int = 0,
    currency: str = "USD",
    id: str | None = None,
) -> Posting:
    return Posting(
        id=id or f"P{next(_ids)}",
        entry_id=entry_id,
        account=account,
        currency=currency,
        debit=D(debit),
        credit=D(credit),
    )


def entry(
    entry_id: str,
    *lines: tuple[str, str, str | int],
    reverses: str | None = None,
    currency: str = "USD",
) -> tuple[JournalEntry, list[Posting]]:
    """lines: (account, 'debit'|'credit', amount)."""
    postings = [
        posting(
            entry_id,
            account,
            debit=amount if side == "debit" else 0,
            credit=amount if side == "credit" else 0,
            currency=currency,
            id=f"{entry_id}-{n}",
        )
        for n, (account, side, amount) in enumerate(lines, start=1)
    ]
    return JournalEntry(entry_id, reverses=reverses), postings


def books(*entries: tuple[JournalEntry, list[Posting]], **kwargs: object) -> Dataset:
    headers = [e for e, _ in entries]
    lines = [p for _, ps in entries for p in ps]
    return Dataset.build(entries=headers, postings=lines, **kwargs)  # type: ignore[arg-type]


def tx(tx_id: str, amount: str | None = "10.00", **kwargs: object) -> Transaction:
    defaults: dict[str, object] = {
        "currency": "USD",
        "status": "settled",
        "account": "C1",
    }
    defaults.update(kwargs)
    return Transaction(id=tx_id, amount=None if amount is None else D(amount), **defaults)  # type: ignore[arg-type]


def run(rule: Rule, dataset: Dataset) -> list[Finding]:
    """Run one rule through the real engine and fail loudly if it crashed."""
    report = Engine([rule]).run(dataset)
    assert report.complete, report.errors
    return list(report.findings)


def subjects(findings: list[Finding]) -> list[str]:
    return sorted(f.subject for f in findings)


def postgres_dsn() -> str | None:
    return os.environ.get("OPENFINGUARD_TEST_DSN")


def require_postgres() -> str:
    """Return the test DSN, or skip *visibly*; in CI a missing server is a failure."""
    dsn = postgres_dsn()
    if dsn:
        return dsn
    if os.environ.get("OPENFINGUARD_REQUIRE_POSTGRES") == "1":
        pytest.fail("OPENFINGUARD_REQUIRE_POSTGRES=1 but OPENFINGUARD_TEST_DSN is not set")
    pytest.skip(
        "PostgreSQL tests need OPENFINGUARD_TEST_DSN (set OPENFINGUARD_REQUIRE_POSTGRES=1 to make this a failure)"
    )
