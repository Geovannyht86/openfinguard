"""TransactionGuard: duplicate, idempotency, identifier, state and completeness controls."""

from __future__ import annotations

import itertools
import unicodedata
from collections import defaultdict
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from decimal import Decimal

from openfinguard.cycles import find_cycles
from openfinguard.engine import Rule
from openfinguard.findings import Finding, Severity
from openfinguard.model import Dataset, Transaction
from openfinguard.money import (
    ZERO,
    currency_exponent,
    decimal_places,
    exact_sum,
    exceeds_precision,
    fmt,
    is_valid_currency,
)

MODULE = "TransactionGuard"


@dataclass(frozen=True, slots=True)
class StateMachine:
    """Allowed status transitions. States without outgoing edges are terminal."""

    transitions: Mapping[str, frozenset[str]]
    initial: frozenset[str]
    #: Statuses in which a payment can be refunded.
    refundable: frozenset[str] = frozenset()
    #: Statuses that do not move money (refunds in these states are ignored).
    void: frozenset[str] = frozenset()
    #: Statuses that are expected to change soon (used for staleness checks).
    in_flight: frozenset[str] = frozenset()

    states: frozenset[str] = field(init=False)

    def __post_init__(self) -> None:
        states: set[str] = set(self.transitions) | set(self.initial)
        for targets in self.transitions.values():
            states |= targets
        object.__setattr__(self, "states", frozenset(states))

    def allowed(self, source: str, target: str) -> bool:
        return target in self.transitions.get(source, frozenset())


DEFAULT_STATE_MACHINE = StateMachine(
    transitions={
        "pending": frozenset({"authorized", "failed", "cancelled", "settled"}),
        "authorized": frozenset({"captured", "cancelled", "failed"}),
        "captured": frozenset({"settled", "refunded", "partially_refunded"}),
        "settled": frozenset({"refunded", "partially_refunded"}),
        "partially_refunded": frozenset({"refunded"}),
        "failed": frozenset(),
        "cancelled": frozenset(),
        "refunded": frozenset(),
    },
    initial=frozenset({"pending"}),
    refundable=frozenset({"captured", "settled", "partially_refunded", "refunded"}),
    void=frozenset({"failed", "cancelled"}),
    in_flight=frozenset({"pending", "authorized"}),
)


#: Unicode categories that are invisible in an identifier: control and format characters.
_INVISIBLE = {"Cc", "Cf"}


def _normalise_id(value: str) -> str:
    visible = "".join(c for c in value if unicodedata.category(c) != "Cf")
    return unicodedata.normalize("NFKC", visible).strip().casefold()


def _is_refund(tx: Transaction) -> bool:
    return tx.kind.strip().casefold() == "refund"


class _TxRule(Rule):
    module = MODULE

    def applies(self, dataset: Dataset) -> bool:
        return bool(dataset.transactions)


class DuplicateTransactionRule(_TxRule):
    id = "TG001"
    name = "Duplicate transaction"
    severity = Severity.CRITICAL
    description = "Transaction identifiers are unique."
    recommendation = (
        "Determine whether money moved twice; keep one record, reverse the other through "
        "the ledger, and add a unique constraint on the identifier."
    )

    def check(self, dataset: Dataset) -> Iterator[Finding]:
        seen: dict[str, list[Transaction]] = defaultdict(list)
        for tx in dataset.transactions:
            seen[tx.id].append(tx)
        for tx_id, copies in sorted(seen.items()):
            if len(copies) > 1:
                identical = len({_payload(t) for t in copies}) == 1
                yield self.finding(
                    f"transaction:{tx_id}",
                    f"Transaction id {tx_id} appears {len(copies)} times"
                    f"{' with identical payloads' if identical else ' with different payloads'}.",
                    {
                        "transaction_id": tx_id,
                        "occurrences": len(copies),
                        "identical_payloads": identical,
                        "amounts": [fmt(t.amount) for t in copies],
                        "statuses": [t.status for t in copies],
                    },
                )


def _payload(tx: Transaction) -> tuple[object, ...]:
    """The request content an idempotency key promises not to change.

    The amount is compared by value, so 10.0 and 10.00 are the same payload.
    """
    return (tx.amount, tx.currency, tx.account, tx.kind, tx.parent_id)


class IdempotencyRule(_TxRule):
    id = "TG002"
    name = "Idempotency key"
    severity = Severity.CRITICAL
    description = (
        "An idempotency key maps to exactly one transaction. A key reused with a different "
        "payload is a conflict; a key that produced several transactions with the same payload "
        "means a retried request was executed more than once."
    )
    recommendation = (
        "Store the key with a unique constraint and return the original result on retry; "
        "reject a reused key whose payload differs."
    )

    def __init__(self, scope: tuple[str, ...] = ()) -> None:
        unknown = set(scope) - {"account", "currency", "kind"}
        if unknown:
            raise ValueError(f"unsupported idempotency scope fields: {sorted(unknown)}")
        self.scope = scope

    def check(self, dataset: Dataset) -> Iterator[Finding]:
        groups: dict[tuple[str | None, ...], list[Transaction]] = defaultdict(list)
        for tx in dataset.transactions:
            if tx.idempotency_key is None:
                continue
            key = (tx.idempotency_key, *(getattr(tx, name) for name in self.scope))
            groups[key].append(tx)
        # Input order is deterministic; the engine sorts the final report.
        for key, txs in groups.items():
            ids = sorted({t.id for t in txs})
            if len(ids) < 2:
                continue
            payloads = {_payload(t) for t in txs}
            conflict = len(payloads) > 1
            idem_key = key[0]
            yield self.finding(
                f"idempotency_key:{idem_key}",
                (
                    f"Idempotency key {idem_key} was reused for {len(ids)} transactions with "
                    "different payloads."
                    if conflict
                    else f"Idempotency key {idem_key} produced {len(ids)} transactions with the "
                    "same payload: the request was executed more than once."
                ),
                {
                    "idempotency_key": idem_key,
                    "transaction_ids": ids,
                    "kind": "payload_conflict" if conflict else "duplicate_execution",
                    "distinct_payloads": len(payloads),
                },
            )


class IdentifierConsistencyRule(_TxRule):
    id = "TG003"
    name = "Identifier consistency"
    severity = Severity.HIGH
    description = (
        "Identifiers are clean (no surrounding whitespace or control characters), do not "
        "collide after case and Unicode normalisation, and parent references point to an "
        "existing transaction with the same currency and account, without cycles."
    )
    recommendation = (
        "Normalise identifiers at the API boundary and enforce referential integrity "
        "between child transactions (refunds, reversals) and their parent."
    )

    def check(self, dataset: Dataset) -> Iterator[Finding]:
        by_id: dict[str, Transaction] = {}
        variants: dict[str, set[str]] = defaultdict(set)
        for tx in dataset.transactions:
            by_id.setdefault(tx.id, tx)
            variants[_normalise_id(tx.id)].add(tx.id)
            if tx.id != tx.id.strip() or any(unicodedata.category(c) in _INVISIBLE for c in tx.id):
                yield self.finding(
                    f"transaction:{tx.id}",
                    f"Transaction id {tx.id!r} contains whitespace padding or control characters.",
                    {"transaction_id": tx.id, "problem": "unclean_identifier"},
                )
        for normalised, originals in sorted(variants.items()):
            if len(originals) > 1:
                yield self.finding(
                    f"transaction:{normalised}",
                    f"Identifiers {sorted(originals)} differ only by case, spacing or Unicode "
                    "form and may refer to the same transaction.",
                    {"normalised_id": normalised, "identifiers": sorted(originals)},
                )
        for tx in dataset.transactions:
            if tx.parent_id is None:
                continue
            parent = by_id.get(tx.parent_id)
            subject = f"transaction:{tx.id}"
            if parent is None:
                yield self.finding(
                    subject,
                    f"Transaction {tx.id} references parent {tx.parent_id}, which does not exist.",
                    {"transaction_id": tx.id, "missing_parent_id": tx.parent_id},
                )
                continue
            if parent.id == tx.id:
                yield self.finding(
                    subject,
                    f"Transaction {tx.id} is its own parent.",
                    {"transaction_id": tx.id, "parent_id": tx.parent_id},
                )
                continue
            for attr in ("currency", "account"):
                mine, theirs = getattr(tx, attr), getattr(parent, attr)
                if mine is not None and theirs is not None and mine != theirs:
                    yield self.finding(
                        subject,
                        f"Transaction {tx.id} has {attr} {mine} but its parent {parent.id} "
                        f"has {theirs}.",
                        {
                            "transaction_id": tx.id,
                            "parent_id": parent.id,
                            "field": attr,
                            "value": mine,
                            "parent_value": theirs,
                        },
                    )
        for cycle in find_cycles({i: t.parent_id for i, t in by_id.items() if t.parent_id}):
            yield self.finding(
                f"transaction:{cycle[0]}",
                f"Transactions are each other's parent in a cycle: "
                f"{' -> '.join([*cycle, cycle[0]])}.",
                {"transaction_id": cycle[0], "cycle": cycle},
            )


class StateConsistencyRule(_TxRule):
    id = "TG004"
    name = "Compatible states"
    severity = Severity.HIGH
    description = (
        "Statuses belong to the state machine, status histories only use allowed "
        "transitions and end in the current status, and refunds only target refundable "
        "payments."
    )
    recommendation = (
        "Enforce the state machine in one place (database constraint or domain service) "
        "and investigate how the illegal transition happened."
    )

    def __init__(self, machine: StateMachine = DEFAULT_STATE_MACHINE) -> None:
        self.machine = machine

    def check(self, dataset: Dataset) -> Iterator[Finding]:
        m = self.machine
        by_id = {tx.id: tx for tx in dataset.transactions}
        for tx in dataset.transactions:
            subject = f"transaction:{tx.id}"
            if tx.status is not None and tx.status not in m.states:
                yield self.finding(
                    subject,
                    f"Transaction {tx.id} has unknown status {tx.status!r}.",
                    {"transaction_id": tx.id, "status": tx.status, "known": sorted(m.states)},
                )
            history = tx.status_history
            if history:
                if history[0] not in m.initial:
                    yield self.finding(
                        subject,
                        f"Transaction {tx.id} starts in {history[0]!r}, which is not an "
                        "initial status.",
                        {"transaction_id": tx.id, "history": list(history)},
                    )
                for source, target in itertools.pairwise(history):
                    if not m.allowed(source, target):
                        yield self.finding(
                            subject,
                            f"Transaction {tx.id} moved from {source!r} to {target!r}, which "
                            "is not allowed.",
                            {
                                "transaction_id": tx.id,
                                "from": source,
                                "to": target,
                                "history": list(history),
                            },
                        )
                if tx.status is not None and history[-1] != tx.status:
                    yield self.finding(
                        subject,
                        f"Transaction {tx.id} has status {tx.status!r} but its history ends "
                        f"in {history[-1]!r}.",
                        {"transaction_id": tx.id, "status": tx.status, "history": list(history)},
                    )
            if _is_refund(tx) and tx.parent_id in by_id and tx.status not in m.void:
                parent = by_id[tx.parent_id]
                if parent.status not in m.refundable:
                    yield self.finding(
                        subject,
                        f"Refund {tx.id} targets {parent.id}, whose status {parent.status!r} "
                        "cannot be refunded.",
                        {
                            "transaction_id": tx.id,
                            "parent_id": parent.id,
                            "parent_status": parent.status,
                            "refundable_statuses": sorted(m.refundable),
                        },
                    )


class IncompleteTransactionRule(_TxRule):
    id = "TG005"
    name = "Incomplete transaction"
    severity = Severity.HIGH
    description = (
        "Transactions carry amount, currency, status and account; amounts are positive; "
        "and, when an as-of time is given, nothing stays in flight longer than allowed."
    )
    recommendation = (
        "Complete or cancel the transaction through the normal workflow and add NOT NULL "
        "and CHECK constraints; alert on transactions stuck in flight."
    )

    def __init__(
        self,
        *,
        as_of: datetime | None = None,
        max_in_flight: timedelta = timedelta(hours=24),
        machine: StateMachine = DEFAULT_STATE_MACHINE,
    ) -> None:
        self.as_of = as_of
        self.max_in_flight = max_in_flight
        self.machine = machine

    def check(self, dataset: Dataset) -> Iterator[Finding]:
        for tx in dataset.transactions:
            subject = f"transaction:{tx.id}"
            missing = [
                name
                for name in ("amount", "currency", "status", "account")
                if getattr(tx, name) is None
            ]
            if missing:
                yield self.finding(
                    subject,
                    f"Transaction {tx.id} is missing: {', '.join(missing)}.",
                    {"transaction_id": tx.id, "missing_fields": missing},
                )
            if tx.amount is not None and tx.amount <= ZERO:
                yield self.finding(
                    subject,
                    f"Transaction {tx.id} has non-positive amount {fmt(tx.amount)}.",
                    {"transaction_id": tx.id, "amount": fmt(tx.amount)},
                )
            if (
                self.as_of is not None
                and tx.created_at is not None
                and tx.status in self.machine.in_flight
                and self.as_of - tx.created_at > self.max_in_flight
            ):
                age = self.as_of - tx.created_at
                yield self.finding(
                    subject,
                    f"Transaction {tx.id} has been {tx.status!r} for {age}, longer than "
                    f"{self.max_in_flight}.",
                    {
                        "transaction_id": tx.id,
                        "status": tx.status,
                        "created_at": tx.created_at.isoformat(),
                        "as_of": self.as_of.isoformat(),
                        "max_in_flight_seconds": int(self.max_in_flight.total_seconds()),
                    },
                    severity=Severity.MEDIUM,
                )


class RefundLimitRule(_TxRule):
    id = "TG006"
    name = "Refund limit"
    severity = Severity.CRITICAL
    description = (
        "Refunds of a payment (ignoring failed or cancelled ones) use its currency and never "
        "exceed its amount. A refund whose original payment is unknown cannot be checked and is "
        "reported as medium."
    )
    recommendation = (
        "Link every refund to its original payment, lock that payment while refunding and check "
        "the remaining refundable amount inside the same database transaction."
    )

    def __init__(self, machine: StateMachine = DEFAULT_STATE_MACHINE) -> None:
        self.machine = machine

    def check(self, dataset: Dataset) -> Iterator[Finding]:
        by_id = {tx.id: tx for tx in dataset.transactions}
        refunds: dict[str, list[Transaction]] = defaultdict(list)
        for tx in dataset.transactions:
            if not _is_refund(tx) or tx.status in self.machine.void:
                continue
            if tx.parent_id is None or tx.parent_id not in by_id:
                yield self.finding(
                    f"transaction:{tx.id}",
                    f"Refund {tx.id} does not say which transaction it refunds, so it cannot be "
                    "checked against the original amount."
                    if tx.parent_id is None
                    else f"Refund {tx.id} refunds {tx.parent_id}, which does not exist, so it "
                    "cannot be checked against the original amount.",
                    {
                        "refund_id": tx.id,
                        "parent_id": tx.parent_id,
                        "problem": "parent_not_stated"
                        if tx.parent_id is None
                        else "parent_not_found",
                        "amount": fmt(tx.amount),
                        "currency": tx.currency,
                    },
                    severity=Severity.MEDIUM,
                )
            elif tx.amount is not None:
                refunds[tx.parent_id].append(tx)
        for parent_id, children in sorted(refunds.items()):
            parent = by_id[parent_id]
            if parent.amount is None:
                continue
            # Amounts in different currencies cannot be added: report them, never ignore them.
            foreign = [
                c for c in children if parent.currency and c.currency not in (None, parent.currency)
            ]
            if foreign:
                yield self.finding(
                    f"transaction:{parent_id}",
                    f"Refunds of {parent_id} use another currency than its {parent.currency}, so "
                    "they cannot be checked against its amount.",
                    {
                        "transaction_id": parent_id,
                        "currency": parent.currency,
                        "refund_ids": sorted(c.id for c in foreign),
                        "refund_currencies": sorted({str(c.currency) for c in foreign}),
                    },
                )
            comparable = [c for c in children if c not in foreign]
            amounts: list[Decimal] = [c.amount for c in comparable if c.amount is not None]
            refunded = exact_sum(amounts)
            if refunded > parent.amount:
                yield self.finding(
                    f"transaction:{parent_id}",
                    f"Refunds of {parent_id} total {fmt(refunded)}, more than its amount "
                    f"{fmt(parent.amount)}.",
                    {
                        "transaction_id": parent_id,
                        "amount": fmt(parent.amount),
                        "refunded": fmt(refunded),
                        "refund_ids": sorted(c.id for c in comparable),
                    },
                )


class TransactionPrecisionRule(_TxRule):
    id = "TG007"
    name = "Transaction money format"
    severity = Severity.MEDIUM
    description = (
        "Transactions use a valid ISO 4217 currency code and no more decimal places than the "
        "currency's minor unit allows (the check LG005 applies to postings)."
    )
    recommendation = (
        "Validate the currency code and round, with a documented rounding mode, at the "
        "boundary where the transaction is created."
    )

    def check(self, dataset: Dataset) -> Iterator[Finding]:
        overrides = dict(dataset.currency_exponents)
        for tx in dataset.transactions:
            if tx.currency is None:
                continue  # reported by TG005
            if not is_valid_currency(tx.currency):
                yield self.finding(
                    f"transaction:{tx.id}",
                    f"Transaction {tx.id} uses an invalid currency code {tx.currency!r}.",
                    {"transaction_id": tx.id, "currency": tx.currency},
                )
                continue
            allowed = currency_exponent(tx.currency, overrides)
            if tx.amount is not None and exceeds_precision(tx.amount, allowed):
                yield self.finding(
                    f"transaction:{tx.id}",
                    f"Transaction {tx.id} amount {fmt(tx.amount)} has "
                    f"{decimal_places(tx.amount)} decimal place(s); {tx.currency} allows "
                    f"{allowed}.",
                    {
                        "transaction_id": tx.id,
                        "amount": fmt(tx.amount),
                        "currency": tx.currency,
                        "decimal_places": decimal_places(tx.amount),
                        "allowed_decimal_places": allowed,
                    },
                )


def transaction_rules(
    *,
    as_of: datetime | None = None,
    machine: StateMachine = DEFAULT_STATE_MACHINE,
    idempotency_scope: tuple[str, ...] = (),
    max_in_flight: timedelta = timedelta(hours=24),
) -> list[Rule]:
    return [
        DuplicateTransactionRule(),
        IdempotencyRule(idempotency_scope),
        IdentifierConsistencyRule(),
        StateConsistencyRule(machine),
        IncompleteTransactionRule(as_of=as_of, max_in_flight=max_in_flight, machine=machine),
        RefundLimitRule(machine),
        TransactionPrecisionRule(),
    ]
