"""Turn untrusted input (JSON, CSV files, database rows) into a validated :class:`Dataset`.

Two kinds of problems are distinguished:

* **Structural errors** (not JSON, wrong top-level shape, file too large,
  too many records) raise :class:`InputError`: nothing can be audited.
* **Record-level problems** (an amount that is not a decimal, a missing id)
  become :class:`~openfinguard.model.DataIssue` entries. They are reported as
  findings by rule ``DQ001`` so the rest of the data can still be audited.
"""

from __future__ import annotations

import csv
import json
from collections.abc import Callable, Iterator, Mapping
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any
from uuid import UUID

from openfinguard.engine import Limits
from openfinguard.model import Account, DataIssue, Dataset, JournalEntry, Posting, Transaction
from openfinguard.money import ZERO, MoneyError, is_valid_currency, parse_amount

FORMAT_VERSION = 1
_MAX_IGNORED = 100  # enough to notice; hostile input could have one per record
_TOP_LEVEL = {
    "openfinguard_dataset",
    "description",
    "currency_exponents",
    "accounts",
    "entries",
    "postings",
    "transactions",
    "tables",
}


#: Logical fields each built-in collection understands.
COLLECTION_FIELDS: dict[str, frozenset[str]] = {
    "accounts": frozenset({"code", "type", "currency", "contra"}),
    "entries": frozenset({"id", "date", "description", "reverses"}),
    "postings": frozenset(
        {"id", "entry_id", "account", "currency", "debit", "credit", "side", "amount"}
    ),
    "transactions": frozenset(
        {
            "id",
            "idempotency_key",
            "amount",
            "currency",
            "status",
            "account",
            "kind",
            "parent_id",
            "created_at",
            "status_history",
        }
    ),
}


class InputError(ValueError):
    """The input cannot be read as an OpenFinGuard dataset at all."""


def _unique_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """JSON parsers keep the last of two equal keys; here that would silently drop data."""
    record = dict(pairs)
    if len(record) != len(pairs):
        seen: set[str] = set()
        repeated = next(key for key, _ in pairs if key in seen or seen.add(key))  # type: ignore[func-returns-value]
        raise InputError(f"duplicate key {repeated[:80]!r} in a JSON object")
    return record


class _RecordError(ValueError):
    def __init__(self, field: str, problem: str) -> None:
        super().__init__(problem)
        self.field = field
        self.problem = problem


class _Reader:
    """Reads one record, enforcing types and limits."""

    def __init__(self, record: Mapping[str, Any], limits: Limits) -> None:
        self.record = record
        self.limits = limits

    def text(self, key: str, *, required: bool = False) -> str | None:
        value = self.record.get(key)
        if value is None:
            if required:
                raise _RecordError(key, "is required")
            return None
        if isinstance(value, bool) or not isinstance(value, str | int | UUID | date):
            raise _RecordError(key, f"must be a string, got {type(value).__name__}")
        text = value.isoformat() if isinstance(value, date) else str(value)
        if len(text) > self.limits.max_field_length:
            raise _RecordError(key, f"is longer than {self.limits.max_field_length} characters")
        if required and not text.strip():
            raise _RecordError(key, "must not be empty")
        return text

    def amount(self, key: str, *, default: Decimal | None = None) -> Decimal | None:
        value = self.record.get(key)
        if value is None:
            return default
        try:
            return parse_amount(value)
        except MoneyError as exc:
            raise _RecordError(key, str(exc)) from None

    def boolean(self, key: str) -> bool:
        value = self.record.get(key, False)
        if isinstance(value, bool):
            return value
        if isinstance(value, str) and value.lower() in {"true", "false"}:
            return value.lower() == "true"
        raise _RecordError(key, "must be a boolean")

    def timestamp(self, key: str) -> datetime | None:
        value = self.record.get(key)
        if value is None:
            return None
        if isinstance(value, datetime):
            moment = value
        elif isinstance(value, str):
            try:
                moment = datetime.fromisoformat(value)
            except ValueError:
                raise _RecordError(key, "must be an ISO 8601 timestamp") from None
        else:
            raise _RecordError(key, "must be an ISO 8601 timestamp")
        return moment if moment.tzinfo else moment.replace(tzinfo=UTC)

    def text_list(self, key: str) -> tuple[str, ...]:
        value = self.record.get(key)
        if value is None:
            return ()
        if isinstance(value, str):
            # Accept "pending>authorized>captured" as a compact history.
            value = [part for part in value.split(">") if part]
        if not isinstance(value, list | tuple) or not all(isinstance(v, str) for v in value):
            raise _RecordError(key, "must be a list of strings")
        return tuple(value)


def _account(r: _Reader) -> Account:
    return Account(
        code=r.text("code", required=True) or "",
        type=r.text("type"),
        currency=r.text("currency"),
        contra=r.boolean("contra"),
    )


def _entry(r: _Reader) -> JournalEntry:
    return JournalEntry(
        id=r.text("id", required=True) or "",
        date=r.text("date"),
        description=r.text("description"),
        reverses=r.text("reverses"),
    )


def _posting(r: _Reader, index: int) -> Posting:
    side = r.text("side")
    if side is not None:
        amount = r.amount("amount")
        if amount is None:
            raise _RecordError("amount", "is required when 'side' is given")
        side = side.lower()
        if side not in {"debit", "credit"}:
            raise _RecordError("side", "must be 'debit' or 'credit'")
        if r.amount("debit") or r.amount("credit"):
            raise _RecordError("side", "cannot be combined with 'debit' or 'credit' amounts")
        debit, credit = (amount, ZERO) if side == "debit" else (ZERO, amount)
    else:
        amount = r.amount("amount")
        debit = r.amount("debit", default=ZERO) or ZERO
        credit = r.amount("credit", default=ZERO) or ZERO
        if amount is not None and not (debit or credit):
            raise _RecordError("side", "is required when 'amount' is given")
        # A zero is how exports fill an unused column; any other amount must agree.
        if amount and amount not in (debit, credit):
            raise _RecordError("amount", "contradicts 'debit' and 'credit'")
    return Posting(
        id=r.text("id") or f"#{index}",
        entry_id=r.text("entry_id", required=True) or "",
        account=r.text("account", required=True) or "",
        currency=r.text("currency", required=True) or "",
        debit=debit,
        credit=credit,
    )


def _transaction(r: _Reader) -> Transaction:
    return Transaction(
        id=r.text("id", required=True) or "",
        idempotency_key=r.text("idempotency_key"),
        amount=r.amount("amount"),
        currency=r.text("currency"),
        status=r.text("status"),
        account=r.text("account"),
        kind=r.text("kind") or "payment",
        parent_id=r.text("parent_id"),
        created_at=r.timestamp("created_at"),
        status_history=r.text_list("status_history"),
    )


def _records(
    name: str,
    rows: object,
    build: Callable[[_Reader, int], Any],
    *,
    limits: Limits,
    issues: list[DataIssue],
    ignored: set[str],
) -> list[Any]:
    if rows is None:
        return []
    if not isinstance(rows, list | tuple | Iterator):
        raise InputError(f"'{name}' must be a list of objects")
    out = []
    known = COLLECTION_FIELDS[name]
    for index, row in enumerate(rows):
        if not isinstance(row, Mapping):
            issues.append(DataIssue(name, index, "*", "record is not an object"))
            continue
        if not known.issuperset(row):
            ignored.update(f"{name}.{key}" for key in row if key not in known)
        try:
            out.append(build(_Reader(row, limits), index))
        except _RecordError as exc:
            raw_id = row.get("id", row.get("code"))
            issues.append(
                DataIssue(
                    name,
                    index,
                    exc.field,
                    exc.problem,
                    None if raw_id is None else str(raw_id)[:100],
                )
            )
    return out


def _tables(raw: object, limits: Limits) -> dict[str, list[dict[str, Any]]]:
    if raw is None:
        return {}
    if not isinstance(raw, Mapping):
        raise InputError("'tables' must be an object of table name -> list of rows")
    tables: dict[str, list[dict[str, Any]]] = {}
    for name, rows in raw.items():
        if not isinstance(name, str) or not name or len(name) > 63:
            raise InputError("table names must be non-empty strings of at most 63 characters")
        if not isinstance(rows, list) or not all(isinstance(row, Mapping) for row in rows):
            raise InputError(f"table '{name}' must be a list of objects")
        tables[name] = [dict(row) for row in rows]
    return tables


def _exponents(raw: object) -> dict[str, int]:
    if raw is None:
        return {}
    if not isinstance(raw, Mapping) or not all(
        is_valid_currency(k) and isinstance(v, int) and not isinstance(v, bool) and 0 <= v <= 18
        for k, v in raw.items()
    ):
        raise InputError("'currency_exponents' must map currency codes like USD to integers 0..18")
    return dict(raw)


def _count(value: object) -> int:
    return len(value) if isinstance(value, list | tuple) else 0


def parse_dataset(
    data: Mapping[str, Any], *, limits: Limits | None = None, source: str = "memory"
) -> Dataset:
    """Validate a decoded document (or rows from an adapter) into a :class:`Dataset`."""
    limits = limits or Limits()
    if not isinstance(data, Mapping):
        raise InputError("dataset must be a JSON object")
    unknown = sorted(set(data) - _TOP_LEVEL)
    if unknown:
        raise InputError(f"unknown top-level keys: {', '.join(unknown)}")
    version = data.get("openfinguard_dataset", FORMAT_VERSION)
    if version != FORMAT_VERSION:
        raise InputError(f"unsupported dataset format version {version!r}")
    raw_tables = data.get("tables")
    total = sum(_count(data.get(k)) for k in ("accounts", "entries", "postings", "transactions"))
    if isinstance(raw_tables, Mapping):
        total += sum(_count(rows) for rows in raw_tables.values())
    if total > limits.max_records:
        raise InputError(f"dataset has {total} records; limit is {limits.max_records}")

    issues: list[DataIssue] = []
    ignored: set[str] = set()
    return Dataset.build(
        accounts=_records(
            "accounts",
            data.get("accounts"),
            lambda r, _: _account(r),
            limits=limits,
            issues=issues,
            ignored=ignored,
        ),
        entries=_records(
            "entries",
            data.get("entries"),
            lambda r, _: _entry(r),
            limits=limits,
            issues=issues,
            ignored=ignored,
        ),
        postings=_records(
            "postings",
            data.get("postings"),
            _posting,
            limits=limits,
            issues=issues,
            ignored=ignored,
        ),
        transactions=_records(
            "transactions",
            data.get("transactions"),
            lambda r, _: _transaction(r),
            limits=limits,
            issues=issues,
            ignored=ignored,
        ),
        tables=_tables(raw_tables, limits),
        issues=issues,
        ignored_fields=tuple(sorted(ignored)[:_MAX_IGNORED]),
        currency_exponents=_exponents(data.get("currency_exponents")),
        source=source,
    )


def _csv_rows(file: Path, limits: Limits, budget: list[int]) -> Iterator[dict[str, str | None]]:
    """Rows of one CSV file. ``budget`` holds the records still allowed, for all files."""
    try:
        with file.open(encoding="utf-8-sig", newline="") as handle:
            head = handle.readline()
            handle.seek(0)
            # Spreadsheets in many countries export ';' because ',' is their decimal mark.
            separator = ";" if ";" in head and "," not in head else ","
            reader = csv.reader(handle, delimiter=separator, strict=True)
            header = [name.strip() for name in next(reader, [])]
            if not header or not all(header) or len(set(header)) != len(header):
                raise InputError(f"{file.name}: the first line must have unique column names")
            for row in reader:
                if not row:
                    continue  # blank line
                if len(row) != len(header):
                    raise InputError(
                        f"{file.name}, line {reader.line_num}: {len(row)} values for "
                        f"{len(header)} columns"
                    )
                budget[0] -= 1
                if budget[0] < 0:
                    raise InputError(f"more than {limits.max_records} records; that is the limit")
                yield {k: v or None for k, v in zip(header, row, strict=True)}
    except UnicodeDecodeError:
        raise InputError(f"{file.name} is not UTF-8 text") from None
    except OSError as exc:
        raise InputError(f"cannot read {file.name}: {exc.strerror}") from None
    except csv.Error as exc:
        raise InputError(f"{file.name} is not valid CSV: {exc}") from None


def _load_csv_directory(directory: Path, limits: Limits) -> Dataset:
    """One ``<collection or table>.csv`` per file; other files are not read."""
    files = sorted(f for f in directory.iterdir() if f.suffix.lower() == ".csv")
    if not files:
        raise InputError(f"{directory.name} has no .csv files")
    size = sum(f.stat().st_size for f in files)
    if size > limits.max_input_bytes:
        raise InputError(f"{directory.name} is {size} bytes; limit is {limits.max_input_bytes}")
    budget = [limits.max_records]
    document: dict[str, Any] = {}
    tables: dict[str, Any] = {}
    for file in files:
        name = file.stem.lower()
        target = document if name in COLLECTION_FIELDS else tables
        if name in target:
            raise InputError(f"{directory.name} has two files for {name!r}")
        rows = _csv_rows(file, limits, budget)
        target[name] = rows if target is document else list(rows)
    return parse_dataset(
        {**document, "tables": tables}, limits=limits, source=f"csv:{directory.name}"
    )


def load_dataset_file(path: str | Path, *, limits: Limits | None = None) -> Dataset:
    """Read a JSON dataset file, or a directory with one CSV file per collection.

    Decimals are read exactly; no value goes through a binary float.
    """
    limits = limits or Limits()
    file = Path(path)
    if file.is_dir():
        return _load_csv_directory(file, limits)
    try:
        size = file.stat().st_size
    except OSError as exc:
        raise InputError(f"cannot read {file.name}: {exc.strerror}") from None
    if size > limits.max_input_bytes:
        raise InputError(f"{file.name} is {size} bytes; limit is {limits.max_input_bytes}")
    try:
        with file.open("rb") as handle:
            raw = handle.read(limits.max_input_bytes + 1)
        document = json.loads(
            raw,
            parse_float=Decimal,
            parse_constant=_reject_constant,
            object_pairs_hook=_unique_keys,
        )
    except (OSError, UnicodeDecodeError) as exc:
        raise InputError(f"cannot read {file.name}: {exc}") from None
    except json.JSONDecodeError as exc:
        raise InputError(f"{file.name} is not valid JSON: {exc.msg} (line {exc.lineno})") from None
    except RecursionError:
        raise InputError(f"{file.name} is nested too deeply") from None
    except InputError as exc:
        raise InputError(f"{file.name}: {exc}") from None
    except ValueError as exc:  # e.g. an integer with thousands of digits
        raise InputError(f"{file.name} is not valid JSON: {exc}") from None
    del raw  # the text is no longer needed: free it before building the dataset
    return parse_dataset(document, limits=limits, source=f"file:{file.name}")


def _reject_constant(name: str) -> object:
    raise InputError(f"JSON constant {name} is not allowed")
