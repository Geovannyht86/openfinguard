"""Integration tests against a real PostgreSQL server.

They need ``OPENFINGUARD_TEST_DSN`` pointing to a database where the test may
create a schema (CI uses a service container). Without it they are skipped
*with a visible reason*; with ``OPENFINGUARD_REQUIRE_POSTGRES=1`` (set in CI)
a missing server is a failure, never a silent skip.
"""

from __future__ import annotations

import io
import json
import uuid
from datetime import date, datetime

import pytest

from openfinguard import Engine, default_rules
from openfinguard.adapters.postgres import (
    AdapterError,
    MappingError,
    ReadOnlyPostgres,
    Source,
    load_from_postgres,
    parse_mapping,
)
from openfinguard.audit import render_json, render_markdown, render_terminal
from openfinguard.cli import EXIT_FINDINGS, EXIT_INCOMPLETE, EXIT_USAGE, main
from openfinguard.html_report import render_html

from .conftest import require_postgres

pytestmark = pytest.mark.postgres
psycopg = pytest.importorskip("psycopg")

SCHEMA_SQL = """
CREATE TABLE {s}.accounts (code text PRIMARY KEY, kind text, contra boolean DEFAULT false);
CREATE TABLE {s}.journal (id uuid PRIMARY KEY, posted_on date, memo text, reverses uuid);
CREATE TABLE {s}.lines (
    line_id bigint PRIMARY KEY, journal_id uuid, account_code text, ccy char(3),
    dr numeric(20, 4) NOT NULL DEFAULT 0, cr numeric(20, 4) NOT NULL DEFAULT 0,
    float_amount double precision
);
CREATE TABLE {s}.payments (
    id text PRIMARY KEY, idem text, amount numeric(18, 2), ccy char(3), state text,
    acct text, kind text DEFAULT 'payment', parent text, created timestamptz, history text[]
);
CREATE TABLE {s}.wallets (id text PRIMARY KEY, currency text, balance numeric(18, 2));
CREATE TABLE {s}.wallet_movements (id text PRIMARY KEY, wallet_id text, amount numeric(18, 2), currency text);
"""

E1 = uuid.UUID(int=1)
E2 = uuid.UUID(int=2)
E3 = uuid.UUID(int=3)


@pytest.fixture(scope="module")
def dsn():
    return require_postgres()


@pytest.fixture(scope="module")
def schema(dsn):
    name = f"ofg_test_{uuid.uuid4().hex[:8]}"
    with psycopg.connect(dsn, autocommit=True) as conn:
        conn.execute(f'CREATE SCHEMA "{name}"')
        for statement in SCHEMA_SQL.format(s=f'"{name}"').split(";"):
            if statement.strip():
                conn.execute(statement)
        conn.execute(
            f'INSERT INTO "{name}".accounts VALUES (%s, %s), (%s, %s)',
            ("1000", "asset", "4000", "income"),
        )
        conn.execute(
            f'INSERT INTO "{name}".journal VALUES (%s, %s, %s, NULL), (%s, %s, %s, NULL), '
            f"(%s, %s, %s, %s)",
            (E1, "2026-01-02", "sale", E2, "2026-01-03", "broken", E3, "2026-01-04", "rev", E1),
        )
        conn.execute(
            f'INSERT INTO "{name}".lines (line_id, journal_id, account_code, ccy, dr, cr) VALUES '
            "(1, %s, '1000', 'USD', 100.00, 0), (2, %s, '4000', 'USD', 0, 100.00), "
            "(3, %s, '1000', 'USD', 10.00, 0), (4, %s, '4000', 'USD', 0, 9.99), "
            "(5, %s, '4000', 'USD', 100.00, 0), (6, %s, '1000', 'USD', 0, 100.00)",
            (E1, E1, E2, E2, E3, E3),
        )
        conn.execute(
            f'INSERT INTO "{name}".payments VALUES '
            "('T1', 'K1', 10.00, 'USD', 'settled', 'A', 'payment', NULL, now(), ARRAY['pending','settled']), "
            "('T2', 'K1', 10.00, 'USD', 'settled', 'A', 'payment', NULL, now(), ARRAY['pending','settled'])"
        )
        conn.execute(f'INSERT INTO "{name}".wallets VALUES (%s, %s, %s)', ("W1", "USD", "5.00"))
        conn.execute(
            f'INSERT INTO "{name}".wallet_movements VALUES (%s, %s, %s, %s)',
            ("M1", "W1", "7.00", "USD"),
        )
    yield name
    with psycopg.connect(dsn, autocommit=True) as conn:
        conn.execute(f'DROP SCHEMA "{name}" CASCADE')


def mapping_doc(schema, **extra_conn):
    return {
        "connection": {"schema": schema, "dsn_env": "OFG_TEST_DSN", **extra_conn},
        "collections": {
            "accounts": {
                "table": "accounts",
                "columns": {"code": "code", "type": "kind", "contra": "contra"},
            },
            "entries": {
                "table": "journal",
                "columns": {
                    "id": "id",
                    "date": "posted_on",
                    "description": "memo",
                    "reverses": "reverses",
                },
            },
            "postings": {
                "table": "lines",
                "columns": {
                    "id": "line_id",
                    "entry_id": "journal_id",
                    "account": "account_code",
                    "currency": "ccy",
                    "debit": "dr",
                    "credit": "cr",
                },
            },
            "transactions": {
                "table": "payments",
                "columns": {
                    "id": "id",
                    "idempotency_key": "idem",
                    "amount": "amount",
                    "currency": "ccy",
                    "status": "state",
                    "account": "acct",
                    "kind": "kind",
                    "parent_id": "parent",
                    "created_at": "created",
                    "status_history": "history",
                },
            },
        },
        "tables": {
            "wallets": {
                "table": "wallets",
                "columns": {"id": "id", "currency": "currency", "balance": "balance"},
            },
            "wallet_movements": {
                "table": "wallet_movements",
                "columns": {
                    "id": "id",
                    "wallet_id": "wallet_id",
                    "amount": "amount",
                    "currency": "currency",
                },
            },
        },
    }


def test_load_and_audit_real_database(dsn, schema):
    mapping = parse_mapping(mapping_doc(schema))
    dataset = load_from_postgres(mapping, environ={"OFG_TEST_DSN": dsn})
    assert dataset.issues == ()
    assert len(dataset.postings) == 6
    assert dataset.postings[0].debit == psycopg.types.numeric.Decimal("100.0000")
    assert dataset.transactions[0].status_history == ("pending", "settled")
    assert dataset.source.startswith("postgresql:")
    assert "@" not in dataset.source
    report = Engine(default_rules()).run(dataset)
    found = {(f.rule_id, f.subject) for f in report.findings}
    assert ("LG002", f"entry:{E2}") in found
    assert ("LG006", f"entry:{E3}") not in found  # E3 mirrors E1 exactly
    assert ("TG002", "idempotency_key:K1") in found
    assert ("WL001", "wallet:W1") in found
    assert report.complete


def test_session_is_read_only(dsn, schema):
    with ReadOnlyPostgres(dsn, statement_timeout_ms=5000) as db:
        with pytest.raises(psycopg.errors.ReadOnlySqlTransaction), db.conn.cursor() as cur:
            cur.execute(f'INSERT INTO "{schema}".accounts VALUES (%s, %s)', ("9", "asset"))
        db.conn.rollback()
        # Even an attempt to switch the transaction back to read-write is refused or ineffective.
        with db.conn.cursor() as cur:
            cur.execute("SHOW default_transaction_read_only")
            assert cur.fetchone()[0] == "on"
    with psycopg.connect(dsn) as conn:
        assert conn.execute(f'SELECT count(*) FROM "{schema}".accounts').fetchone()[0] == 2


def test_audit_does_not_modify_data(dsn, schema):
    def snapshot():
        with psycopg.connect(dsn) as conn:
            return [
                conn.execute(f'SELECT * FROM "{schema}".{t} ORDER BY 1').fetchall()
                for t in ("accounts", "journal", "lines", "payments", "wallets")
            ]

    before = snapshot()
    load_from_postgres(parse_mapping(mapping_doc(schema)), environ={"OFG_TEST_DSN": dsn})
    assert snapshot() == before


def test_statement_timeout_is_enforced(dsn):
    with ReadOnlyPostgres(dsn, statement_timeout_ms=100) as db, db.conn.cursor() as cur:
        with pytest.raises(psycopg.errors.QueryCanceled):
            cur.execute("SELECT pg_sleep(2)")


def test_row_limit_is_an_error_not_truncation(dsn, schema):
    mapping = parse_mapping(mapping_doc(schema, max_rows=3))
    with pytest.raises(AdapterError, match="more than 3 rows"):
        load_from_postgres(mapping, environ={"OFG_TEST_DSN": dsn})


def test_missing_table_error_is_redacted(dsn, schema):
    doc = mapping_doc(schema)
    doc["collections"]["accounts"]["table"] = "no_such_table"
    with pytest.raises(AdapterError) as info:
        load_from_postgres(parse_mapping(doc), environ={"OFG_TEST_DSN": dsn})
    assert "no_such_table" in str(info.value)
    password = psycopg.conninfo.conninfo_to_dict(dsn).get("password")
    if password:
        assert password not in str(info.value)


def test_bad_credentials_are_not_echoed(dsn):
    info = psycopg.conninfo.conninfo_to_dict(dsn)
    info["password"] = "wrong-Pa55word-xyz"
    info["connect_timeout"] = 5
    bad = psycopg.conninfo.make_conninfo(**info)
    with pytest.raises(AdapterError) as err:
        ReadOnlyPostgres(bad, statement_timeout_ms=1000)
    assert "wrong-Pa55word-xyz" not in str(err.value)


def test_missing_dsn_env(schema):
    with pytest.raises(MappingError, match="OFG_TEST_DSN"):
        load_from_postgres(parse_mapping(mapping_doc(schema)), environ={})


def test_float_columns_are_reported_not_trusted(dsn, schema):
    doc = mapping_doc(schema)
    doc["collections"] = {
        "postings": {
            "table": "lines",
            "columns": {
                "id": "line_id",
                "entry_id": "journal_id",
                "account": "account_code",
                "currency": "ccy",
                "debit": "float_amount",
            },
        }
    }
    with psycopg.connect(dsn, autocommit=True) as conn:
        conn.execute(f'UPDATE "{schema}".lines SET float_amount = 0.1 WHERE line_id = 1')
    dataset = load_from_postgres(parse_mapping(doc), environ={"OFG_TEST_DSN": dsn})
    assert any("floating point" in i.problem for i in dataset.issues)


def test_cli_against_postgres(dsn, schema, tmp_path, monkeypatch):
    mapping = tmp_path / "mapping.toml"
    lines = [
        f'[connection]\nschema = "{schema}"\ndsn_env = "OFG_TEST_DSN"\n',
        '[collections.postings]\ntable = "lines"\n',
        '[collections.postings.columns]\nid = "line_id"\nentry_id = "journal_id"\n'
        'account = "account_code"\ncurrency = "ccy"\ndebit = "dr"\ncredit = "cr"\n',
    ]
    mapping.write_text("\n".join(lines))
    monkeypatch.setenv("OFG_TEST_DSN", dsn)
    out, err = io.StringIO(), io.StringIO()
    code = main(["audit", "--postgres", str(mapping), "--format", "json"], out=out, err=err)
    assert code == EXIT_FINDINGS, err.getvalue()
    assert {f["rule_id"] for f in json.loads(out.getvalue())["findings"]} >= {"LG002", "LG007"}

    monkeypatch.setenv(
        "OFG_TEST_DSN",
        dsn.replace("dbname=", "dbname=nope_")
        if "dbname=" in dsn
        else dsn.rsplit("/", 1)[0] + "/no_such_db_ofg",
    )
    err = io.StringIO()
    code = main(["audit", "--postgres", str(mapping)], out=io.StringIO(), err=err)
    assert code == EXIT_INCOMPLETE
    assert "database error" in err.getvalue()

    monkeypatch.delenv("OFG_TEST_DSN")
    code = main(["audit", "--postgres", str(mapping)], out=io.StringIO(), err=io.StringIO())
    assert code == EXIT_USAGE


def _lines(schema):
    return Source("lines", "lines", {"journal_id": "journal_id", "line_id": "line_id"}, schema)


def test_all_tables_come_from_one_snapshot(dsn, schema):
    with ReadOnlyPostgres(dsn, statement_timeout_ms=5000) as db:
        before = db.fetch(_lines(schema), 100)
        with psycopg.connect(dsn, autocommit=True) as other:
            other.execute(f'DELETE FROM "{schema}".lines')
        assert db.fetch(_lines(schema), 100) == before


def test_rows_with_equal_first_column_have_a_stable_order(dsn, schema):
    with ReadOnlyPostgres(dsn, statement_timeout_ms=5000) as db:
        first = db.fetch(_lines(schema), 100)
    with psycopg.connect(dsn, autocommit=True) as conn:  # same data, other physical order
        conn.execute(
            f'CREATE TABLE "{schema}".copy AS SELECT * FROM "{schema}".lines ORDER BY line_id DESC'
        )
    source = Source("lines", "copy", dict(_lines(schema).columns), schema)
    with ReadOnlyPostgres(dsn, statement_timeout_ms=5000) as db:
        assert db.fetch(source, 100) == first


def test_lost_connection_is_an_adapter_error(dsn, schema):
    with ReadOnlyPostgres(dsn, statement_timeout_ms=5000) as db:
        with psycopg.connect(dsn, autocommit=True) as admin:
            admin.execute("SELECT pg_terminate_backend(%s)", (db.conn.info.backend_pid,))
        with pytest.raises(AdapterError, match="cannot read"):
            db.fetch(_lines(schema), 100)


def test_empty_tables_are_not_a_pass(dsn, schema):
    with psycopg.connect(dsn, autocommit=True) as conn:
        conn.execute(f'TRUNCATE "{schema}".wallets, "{schema}".wallet_movements')
    doc = mapping_doc(schema)
    del doc["collections"]
    dataset = load_from_postgres(parse_mapping(doc), environ={"OFG_TEST_DSN": dsn})
    assert Engine(default_rules()).run(dataset).incomplete_reasons == ("nothing_checked",)


def test_missing_column_names_the_table_and_column(dsn, schema):
    source = Source("lines", "lines", {"id": "no_such_column"}, schema)
    with ReadOnlyPostgres(dsn, statement_timeout_ms=5000) as db:
        with pytest.raises(AdapterError, match=r"lines.*no_such_column"):
            db.fetch(source, 10)


def test_filters_are_bound_and_reported(dsn, schema):
    with psycopg.connect(dsn, autocommit=True) as conn:
        conn.execute(f"CREATE TABLE {schema}.pays (id text, amt numeric, at timestamptz, org text)")
        conn.execute(
            f"INSERT INTO {schema}.pays VALUES"
            " ('before', 1, '2026-01-01T00:59:59+01', 'CO'), ('first', 1, '2026-01-01T00:00Z', 'CO'),"
            " ('last', 1, '2026-01-31T23:59:59Z', 'PE'), ('after', 1, '2026-02-01T00:00Z', 'CO'),"
            " ('undated', 1, NULL, 'CO'), ('other', 1, '2026-01-05T00:00Z', 'x'' OR true --')"
        )

    def read(*filters):
        doc = {
            "connection": {"schema": schema},
            "collections": {
                "transactions": {
                    "table": "pays",
                    "columns": {"id": "id", "amount": "amt", "created_at": "at"},
                    "filters": list(filters),
                }
            },
        }
        dataset = load_from_postgres(parse_mapping(doc), dsn=dsn)
        return sorted(t.id for t in dataset.transactions), dataset

    january = {"column": "at", "from": date(2026, 1, 1), "before": date(2026, 2, 1)}
    # A row without a date is kept: it cannot be shown to be outside the range.
    ids, dataset = read(january, {"column": "org", "in": ["CO", "PE"]})
    assert ids == ["first", "last", "undated"]
    assert dataset.filters == (
        "transactions: at >= 2026-01-01",
        "transactions: at < 2026-02-01",
        "transactions: org in ['CO', 'PE']",
    )
    report = Engine(default_rules()).run(dataset)
    assert report.filters == dataset.filters
    for render in (render_terminal, render_markdown, render_html, render_json):
        assert "org in" in render(report)
    assert read({"column": "org", "equals": "x' OR true --"})[0] == ["other"]
    assert read({"column": "org", "equals": "'; DROP TABLE pays; --"})[0] == []
    with pytest.raises(AdapterError, match="cannot read"):
        read({"column": "at", "from": "not a date"})
    with pytest.raises(AdapterError, match="cannot read"):
        read({"column": "missing", "equals": 1})


@pytest.mark.parametrize(
    ("bad", "message"),
    [
        ({"column": "a; --", "equals": 1}, "not a plain SQL identifier"),
        ({"equals": 1}, "not a plain SQL identifier"),
        ({"column": "a"}, "needs 'column' and any of"),
        ({"column": "a", "sql": "1=1"}, "needs 'column' and any of"),
        ({"column": "a", "equals": 1.5}, "must be text, integer"),
        ({"column": "a", "equals": ["x"]}, "must be text, integer"),
        ({"column": "a", "in": "x"}, "must be a list of text"),
        ({"column": "a", "in": []}, "would read nothing"),
        ({"column": "a", "from": datetime(2026, 1, 1)}, "needs a time zone"),
        ("a = 1", "must be a table"),
    ],
)
def test_invalid_filters(bad, message):
    doc = {"collections": {"accounts": {"columns": {"code": "c"}, "filters": [bad]}}}
    with pytest.raises(MappingError, match=message):
        parse_mapping(doc)
    doc["collections"]["accounts"]["filters"] = "a = 1"
    with pytest.raises(MappingError, match="must be a list of tables"):
        parse_mapping(doc)
