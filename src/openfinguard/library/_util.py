"""Helpers shared by the invariant packs."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterator, Mapping
from decimal import Decimal
from typing import Any

from openfinguard.findings import Severity
from openfinguard.invariants import Violation
from openfinguard.model import Dataset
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


def duplicate_ids(ds: Dataset, tables: Mapping[str, str]) -> Iterator[Violation]:
    """Ids that appear more than once. ``tables`` maps table name -> subject prefix."""
    for table, prefix in tables.items():
        ids = Counter(text(row, "id") for row in ds.tables.get(table, ()))
        for row_id, times in ids.items():
            if row_id is not None and times > 1:
                yield Violation(
                    f"{prefix}:{row_id}",
                    f"Id {row_id} appears {times} times in {table}",
                    {"table": table, "id": row_id, "occurrences": times},
                )
