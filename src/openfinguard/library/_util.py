"""Helpers shared by the invariant packs."""

from __future__ import annotations

from collections.abc import Mapping
from decimal import Decimal
from typing import Any

from openfinguard.findings import Severity
from openfinguard.invariants import Violation
from openfinguard.money import MoneyError, parse_amount


def amount_field(
    row: Mapping[str, Any], key: str, subject: str, problems: list[Violation]
) -> Decimal | None:
    """Read ``row[key]`` as money; record a violation (not a crash) if it is invalid."""
    if row.get(key) is None:
        problems.append(
            Violation(subject, f"Missing amount field {key!r}", {"field": key}, Severity.HIGH)
        )
        return None
    try:
        return parse_amount(row[key])
    except MoneyError as exc:
        problems.append(
            Violation(
                subject,
                f"Invalid amount in field {key!r}: {exc}",
                {"field": key, "value": repr(row[key])[:80]},
                Severity.HIGH,
            )
        )
        return None


def text(row: Mapping[str, Any], key: str) -> str | None:
    value = row.get(key)
    return None if value is None else str(value)
