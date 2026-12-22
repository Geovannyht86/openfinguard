"""Read-only PostgreSQL adapter.

Security properties (each one is covered by tests against a real server):

* The session is forced read-only (``default_transaction_read_only`` and a
  ``READ ONLY`` transaction) and the adapter verifies it before reading.
* Every query is composed with :mod:`psycopg.sql` identifiers; table and column
  names also have to pass a strict identifier allow-list. Values (row limits,
  settings) are always bound parameters. The mapping file cannot contain SQL.
* All tables are read in one ``REPEATABLE READ`` transaction, so concurrent
  writes cannot make entries and postings disagree.
* The DSN is read from an environment variable, never from the mapping file
  or the command line, and is redacted from every error message.
* ``statement_timeout`` and a row limit bound the work done on the server;
  exceeding the row limit is an error, never a silent truncation.

Use a database role that only has ``SELECT`` on the audited tables.
"""

from __future__ import annotations

import contextlib
import itertools
import os
import re
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from openfinguard.engine import Limits
from openfinguard.loader import parse_dataset
from openfinguard.model import Dataset
from openfinguard.security import is_safe_identifier, redact, safe_error_message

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

DEFAULT_DSN_ENV = "OPENFINGUARD_DSN"


class AdapterError(RuntimeError):
    """Database error while reading. Messages are already redacted."""


class MappingError(ValueError):
    """The mapping file (or environment) is invalid. Nothing was read."""


@dataclass(frozen=True, slots=True)
class Source:
    """One table to read: ``SELECT <columns> FROM <schema>.<table>``."""

    name: str
    table: str
    columns: Mapping[str, str]
    schema: str = "public"


@dataclass(frozen=True, slots=True)
class MappingConfig:
    dsn_env: str = DEFAULT_DSN_ENV
    statement_timeout_ms: int = 60_000
    max_rows: int = 1_000_000
    connect_timeout_s: int = 10
    sources: tuple[Source, ...] = ()
    currency_exponents: Mapping[str, int] = field(default_factory=dict)


def _check_identifier(value: object, where: str) -> str:
    if not isinstance(value, str) or not is_safe_identifier(value):
        raise MappingError(
            f"{where}: {value!r} is not a plain SQL identifier "
            "(letters, digits, '_' and '$', starting with a letter or '_')"
        )
    return value


def _positive_int(value: object, where: str, maximum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not 0 < value <= maximum:
        raise MappingError(f"{where} must be an integer between 1 and {maximum}")
    return value


def _source(name: str, raw: object, *, builtin: bool, default_schema: str) -> Source:
    where = f"[{'collections' if builtin else 'tables'}.{name}]"
    if not isinstance(raw, Mapping):
        raise MappingError(f"{where} must be a table")
    unknown = set(raw) - {"table", "schema", "columns"}
    if unknown:
        raise MappingError(f"{where}: unknown keys {sorted(unknown)}")
    table = _check_identifier(raw.get("table", name), f"{where}.table")
    schema = _check_identifier(raw.get("schema", default_schema), f"{where}.schema")
    columns = raw.get("columns")
    if not isinstance(columns, Mapping) or not columns:
        raise MappingError(f"{where}.columns must map logical field names to column names")
    allowed = COLLECTION_FIELDS.get(name) if builtin else None
    clean: dict[str, str] = {}
    for logical, physical in columns.items():
        _check_identifier(logical, f"{where}.columns key")
        if allowed is not None and logical not in allowed:
            raise MappingError(f"{where}: unknown field {logical!r}; allowed: {sorted(allowed)}")
        clean[logical] = _check_identifier(physical, f"{where}.columns.{logical}")
    return Source(name=name, table=table, columns=clean, schema=schema)


def parse_mapping(document: Mapping[str, Any]) -> MappingConfig:
    """Validate a decoded mapping document."""
    unknown = set(document) - {"connection", "collections", "tables", "currency_exponents"}
    if unknown:
        raise MappingError(f"unknown top-level keys in mapping: {sorted(unknown)}")
    connection = document.get("connection", {})
    if not isinstance(connection, Mapping):
        raise MappingError("[connection] must be a table")
    if {"dsn", "password", "url", "uri"} & set(connection):
        raise MappingError(
            "credentials must not be stored in the mapping file; "
            "put the DSN in an environment variable and set connection.dsn_env"
        )
    allowed_conn = {"dsn_env", "statement_timeout_ms", "max_rows", "connect_timeout_s", "schema"}
    if set(connection) - allowed_conn:
        raise MappingError(f"[connection]: unknown keys {sorted(set(connection) - allowed_conn)}")
    dsn_env = connection.get("dsn_env", DEFAULT_DSN_ENV)
    if not isinstance(dsn_env, str) or not is_safe_identifier(dsn_env):
        raise MappingError("connection.dsn_env must be an environment variable name")
    schema = _check_identifier(connection.get("schema", "public"), "connection.schema")

    sources: list[Source] = []
    collections = document.get("collections", {})
    tables = document.get("tables", {})
    if not isinstance(collections, Mapping) or not isinstance(tables, Mapping):
        raise MappingError("[collections] and [tables] must be tables")
    for name, raw in collections.items():
        if name not in COLLECTION_FIELDS:
            raise MappingError(
                f"unknown collection {name!r}; expected one of {sorted(COLLECTION_FIELDS)}"
            )
        sources.append(_source(name, raw, builtin=True, default_schema=schema))
    for name, raw in tables.items():
        _check_identifier(name, "table name")
        if name in COLLECTION_FIELDS:
            raise MappingError(f"{name!r} is a collection; configure it under [collections]")
        sources.append(_source(name, raw, builtin=False, default_schema=schema))
    if not sources:
        raise MappingError("the mapping defines no collections or tables to read")

    exponents = document.get("currency_exponents", {})
    if not isinstance(exponents, Mapping):
        raise MappingError("[currency_exponents] must be a table")
    return MappingConfig(
        dsn_env=dsn_env,
        statement_timeout_ms=_positive_int(
            connection.get("statement_timeout_ms", 60_000), "statement_timeout_ms", 3_600_000
        ),
        max_rows=_positive_int(connection.get("max_rows", 1_000_000), "max_rows", 50_000_000),
        connect_timeout_s=_positive_int(
            connection.get("connect_timeout_s", 10), "connect_timeout_s", 300
        ),
        sources=tuple(sources),
        currency_exponents=dict(exponents),
    )


def load_mapping_file(path: str | Path) -> MappingConfig:
    file = Path(path)
    try:
        with file.open("rb") as handle:
            document = tomllib.load(handle)
    except OSError as exc:
        raise MappingError(f"cannot read mapping {file.name}: {exc.strerror}") from None
    except tomllib.TOMLDecodeError as exc:
        raise MappingError(f"mapping {file.name} is not valid TOML: {exc}") from None
    return parse_mapping(document)


def _import_psycopg() -> Any:
    try:
        import psycopg  # noqa: PLC0415 - optional dependency
    except ImportError:  # pragma: no cover - exercised only without the extra
        raise AdapterError(
            "the PostgreSQL adapter needs psycopg: pip install 'openfinguard[postgres]'"
        ) from None
    return psycopg


def build_select(source: Source, limit: int) -> tuple[Any, tuple[int]]:
    """Compose the SELECT for ``source``. Returns (composed query, parameters)."""
    from psycopg import sql  # noqa: PLC0415

    fields = sql.SQL(", ").join(
        sql.SQL("{} AS {}").format(sql.Identifier(physical), sql.Identifier(logical))
        for logical, physical in source.columns.items()
    )
    query = sql.SQL("SELECT {fields} FROM {table} ORDER BY 1 LIMIT %s").format(
        fields=fields, table=sql.Identifier(source.schema, source.table)
    )
    return query, (limit,)


class ReadOnlyPostgres:
    """A verified read-only session. Use as a context manager."""

    def __init__(self, dsn: str, *, statement_timeout_ms: int, connect_timeout_s: int = 10) -> None:
        self._psycopg = _import_psycopg()
        try:
            self.conn = self._psycopg.connect(
                dsn,
                autocommit=False,
                connect_timeout=connect_timeout_s,
                application_name="openfinguard",
            )
        except self._psycopg.ProgrammingError:
            # The parser quotes the part of the DSN it did not understand: maybe the password.
            raise AdapterError(
                "cannot connect: the connection string is not valid (details withheld because "
                "they may contain the password); quote or percent-encode special characters"
            ) from None
        except self._psycopg.Error as exc:
            message = safe_error_message(exc, _dsn_secrets(dsn))
            raise AdapterError(f"cannot connect: {message}") from None
        try:
            self.conn.read_only = True
            self.conn.isolation_level = self._psycopg.IsolationLevel.REPEATABLE_READ
            with self.conn.cursor() as cur:
                cur.execute(
                    "SELECT set_config('default_transaction_read_only', 'on', false), "
                    "set_config('statement_timeout', %s, false)",
                    (str(statement_timeout_ms),),
                )
            self.conn.commit()
            with self.conn.cursor() as cur:
                cur.execute("SHOW transaction_read_only")
                row = cur.fetchone()
            if row is None or row[0] != "on":
                raise AdapterError("could not put the session in read-only mode; refusing to read")
        except self._psycopg.Error as exc:
            self.close()
            raise AdapterError(f"cannot configure session: {safe_error_message(exc)}") from None
        except AdapterError:
            self.close()
            raise

    def fetch(self, source: Source, max_rows: int) -> list[dict[str, Any]]:
        query, params = build_select(source, max_rows + 1)
        try:
            with self.conn.cursor() as cur:
                cur.execute(query, params)
                names = [d.name for d in cur.description or ()]
                rows = [dict(zip(names, row, strict=True)) for row in cur.fetchall()]
        except self._psycopg.Error as exc:
            with contextlib.suppress(self._psycopg.Error):  # the connection may be gone
                self.conn.rollback()
            raise AdapterError(
                f"cannot read {source.schema}.{source.table}: {safe_error_message(exc)}"
            ) from None
        if len(rows) > max_rows:
            raise AdapterError(
                f"{source.schema}.{source.table} has more than {max_rows} rows; raise "
                "connection.max_rows or audit a narrower view"
            )
        # ORDER BY 1 leaves ties in any order; sort them so that the same data always gives
        # the same dataset hash and finding fingerprints.
        rows = [
            row
            for _, ties in itertools.groupby(rows, key=lambda r: next(iter(r.values())))
            for row in sorted(ties, key=repr)
        ]
        for row in rows:
            for key, value in row.items():
                if isinstance(value, list):
                    row[key] = [str(v) for v in value]
        return rows

    def close(self) -> None:
        with contextlib.suppress(self._psycopg.Error):  # nothing to roll back if it is gone
            self.conn.rollback()
        self.conn.close()

    def __enter__(self) -> ReadOnlyPostgres:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()


def load_from_postgres(
    mapping: MappingConfig,
    *,
    dsn: str | None = None,
    limits: Limits | None = None,
    environ: Mapping[str, str] | None = None,
) -> Dataset:
    """Read every configured source and return a validated dataset."""
    limits = limits or Limits()
    env = os.environ if environ is None else environ
    dsn = dsn if dsn is not None else env.get(mapping.dsn_env)
    if not dsn:
        raise MappingError(f"environment variable {mapping.dsn_env} is not set")
    document: dict[str, Any] = {"tables": {}}
    if mapping.currency_exponents:
        document["currency_exponents"] = dict(mapping.currency_exponents)
    timeout = min(mapping.statement_timeout_ms, limits.statement_timeout_ms)
    total = 0
    with ReadOnlyPostgres(
        dsn, statement_timeout_ms=timeout, connect_timeout_s=mapping.connect_timeout_s
    ) as db:
        for source in mapping.sources:
            rows = db.fetch(source, mapping.max_rows)
            total += len(rows)
            if total > limits.max_records:
                raise AdapterError(f"more than {limits.max_records} records in total")
            if source.name in COLLECTION_FIELDS:
                document[source.name] = rows
            else:
                document["tables"][source.name] = rows
    return parse_dataset(document, limits=limits, source=f"postgresql:{_describe(dsn)}")


def _dsn_secrets(dsn: str) -> set[str]:
    """The password, and the pieces it splits into when a URL has it unencoded."""
    secrets = {str(_import_psycopg().conninfo.conninfo_to_dict(dsn).get("password") or "")}
    if "://" in dsn and "@" in dsn:
        userinfo = dsn.split("://", 1)[1].rpartition("@")[0]
        raw = userinfo.partition(":")[2]
        secrets |= {raw, *re.split(r"[@/:?#]", raw)}
    return {s for s in secrets if len(s) > 2}  # shorter ones would garble every message


def _describe(dsn: str) -> str:
    """Database name for the report, without host or credentials."""
    psycopg = _import_psycopg()
    try:
        info = psycopg.conninfo.conninfo_to_dict(dsn)
    except psycopg.Error:
        return "database"
    return str(info.get("dbname") or "database")


__all__ = [
    "AdapterError",
    "MappingConfig",
    "MappingError",
    "ReadOnlyPostgres",
    "Source",
    "build_select",
    "load_from_postgres",
    "load_mapping_file",
    "parse_mapping",
    "redact",
]
