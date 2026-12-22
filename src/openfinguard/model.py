"""Immutable data model inspected by the guards.

The model is deliberately small and storage-agnostic: loaders (JSON files, the
PostgreSQL adapter, or your own code) build a :class:`Dataset`, and rules only
ever read it.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from types import MappingProxyType
from typing import Any

from openfinguard.money import ZERO


@dataclass(frozen=True, slots=True)
class Account:
    """An account of the chart of accounts.

    ``type`` is one of ``asset``, ``liability``, ``equity``, ``income``,
    ``expense`` (or ``None`` if unknown). ``contra`` marks contra accounts whose
    normal balance is the opposite of their type.
    """

    code: str
    type: str | None = None
    currency: str | None = None
    contra: bool = False


@dataclass(frozen=True, slots=True)
class JournalEntry:
    """Header of a journal entry. ``reverses`` names the entry it reverses."""

    id: str
    date: str | None = None
    description: str | None = None
    reverses: str | None = None


@dataclass(frozen=True, slots=True)
class Posting:
    """One line of a journal entry.

    Both ``debit`` and ``credit`` are kept so that a line carrying both (a data
    defect in many systems) can be detected instead of being netted away.
    """

    id: str
    entry_id: str
    account: str
    currency: str
    debit: Decimal = ZERO
    credit: Decimal = ZERO


@dataclass(frozen=True, slots=True)
class Transaction:
    """A business transaction (payment, transfer, refund, ...)."""

    id: str
    idempotency_key: str | None = None
    amount: Decimal | None = None
    currency: str | None = None
    status: str | None = None
    account: str | None = None
    kind: str = "payment"
    parent_id: str | None = None
    created_at: datetime | None = None
    status_history: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class DataIssue:
    """A record that could not be loaded as valid data."""

    collection: str
    index: int
    field: str
    problem: str
    record_id: str | None = None


def _freeze_tables(
    tables: Mapping[str, list[dict[str, Any]]] | None,
) -> Mapping[str, tuple[Mapping[str, Any], ...]]:
    if not tables:
        return MappingProxyType({})
    return MappingProxyType(
        {name: tuple(MappingProxyType(dict(row)) for row in rows) for name, rows in tables.items()}
    )


@dataclass(frozen=True, slots=True)
class Dataset:
    """Everything one audit looks at. Instances are read-only."""

    accounts: tuple[Account, ...] = ()
    entries: tuple[JournalEntry, ...] = ()
    postings: tuple[Posting, ...] = ()
    transactions: tuple[Transaction, ...] = ()
    tables: Mapping[str, tuple[Mapping[str, Any], ...]] = field(
        default_factory=lambda: MappingProxyType({})
    )
    issues: tuple[DataIssue, ...] = ()
    currency_exponents: Mapping[str, int] = field(default_factory=lambda: MappingProxyType({}))
    source: str = "memory"
    #: Fields present in the input that no check reads, as ``collection.field``.
    ignored_fields: tuple[str, ...] = ()
    #: Row filters applied while reading, as text for the report.
    filters: tuple[str, ...] = ()

    @classmethod
    def build(
        cls,
        *,
        accounts: list[Account] | tuple[Account, ...] = (),
        entries: list[JournalEntry] | tuple[JournalEntry, ...] = (),
        postings: list[Posting] | tuple[Posting, ...] = (),
        transactions: list[Transaction] | tuple[Transaction, ...] = (),
        tables: Mapping[str, list[dict[str, Any]]] | None = None,
        issues: list[DataIssue] | tuple[DataIssue, ...] = (),
        currency_exponents: Mapping[str, int] | None = None,
        source: str = "memory",
        ignored_fields: tuple[str, ...] = (),
    ) -> Dataset:
        return cls(
            accounts=tuple(accounts),
            entries=tuple(entries),
            postings=tuple(postings),
            transactions=tuple(transactions),
            tables=_freeze_tables(tables),
            issues=tuple(issues),
            currency_exponents=MappingProxyType(dict(currency_exponents or {})),
            source=source,
            ignored_fields=ignored_fields,
        )

    @property
    def record_count(self) -> int:
        return (
            len(self.accounts)
            + len(self.entries)
            + len(self.postings)
            + len(self.transactions)
            + sum(len(rows) for rows in self.tables.values())
        )

    def fingerprint(self) -> str:
        """SHA-256 of a canonical serialisation: identifies exactly what was audited."""
        digest = hashlib.sha256()

        def feed(obj: object) -> None:
            digest.update(json.dumps(obj, sort_keys=True, default=str).encode())
            digest.update(b"\n")

        for a in self.accounts:
            feed(["A", a.code, a.type, a.currency, a.contra])
        for e in self.entries:
            feed(["E", e.id, e.date, e.description, e.reverses])
        for p in self.postings:
            feed(["P", p.id, p.entry_id, p.account, p.currency, str(p.debit), str(p.credit)])
        for t in self.transactions:
            feed(
                [
                    "T",
                    t.id,
                    t.idempotency_key,
                    None if t.amount is None else str(t.amount),
                    t.currency,
                    t.status,
                    t.account,
                    t.kind,
                    t.parent_id,
                    None if t.created_at is None else t.created_at.isoformat(),
                    list(t.status_history),
                ]
            )
        for name in sorted(self.tables):
            for row in self.tables[name]:
                feed(["R", name, dict(row)])
        # Records that could not be read and precision overrides also change the result.
        for i in self.issues:
            feed(["I", i.collection, i.index, i.field, i.problem, i.record_id])
        if self.currency_exponents:
            feed(["X", dict(self.currency_exponents)])
        return digest.hexdigest()
