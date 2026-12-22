"""The built-in rule set and helpers to select from it."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from datetime import datetime, timedelta

from openfinguard.engine import Rule
from openfinguard.ledger import ledger_rules
from openfinguard.library import library_rules
from openfinguard.quality import DataQualityRule
from openfinguard.transaction import DEFAULT_STATE_MACHINE, StateMachine, transaction_rules


def default_rules(
    *,
    as_of: datetime | None = None,
    include_library: bool = True,
    machine: StateMachine = DEFAULT_STATE_MACHINE,
    idempotency_scope: tuple[str, ...] = (),
    max_in_flight: timedelta = timedelta(hours=24),
) -> list[Rule]:
    """All built-in rules: data quality, LedgerGuard, TransactionGuard and the invariant packs."""
    rules: list[Rule] = [
        DataQualityRule(),
        *ledger_rules(),
        *transaction_rules(
            as_of=as_of,
            machine=machine,
            idempotency_scope=idempotency_scope,
            max_in_flight=max_in_flight,
        ),
    ]
    if include_library:
        rules.extend(library_rules())
    return rules


def select_rules(
    rules: Sequence[Rule],
    *,
    only: Iterable[str] = (),
    exclude: Iterable[str] = (),
) -> list[Rule]:
    """Filter rules by id or id prefix (``LG`` selects all LedgerGuard rules)."""
    only = [o.strip().casefold() for o in only if o.strip()]
    exclude = [e.strip().casefold() for e in exclude if e.strip()]
    known = {r.id.casefold() for r in rules}
    for pattern in [*only, *exclude]:
        if not any(rule_id.startswith(pattern) for rule_id in known):
            raise ValueError(f"no rule matches {pattern!r}")
    selected = [r for r in rules if not only or any(r.id.casefold().startswith(o) for o in only)]
    return [r for r in selected if not any(r.id.casefold().startswith(e) for e in exclude)]
