"""Security controls that do not need a database server."""

import ast
import re
from pathlib import Path

import pytest

from openfinguard.adapters.postgres import MappingError, Source, build_select, parse_mapping
from openfinguard.security import is_safe_identifier, redact, safe_error_message

SRC = Path(__file__).resolve().parent.parent / "src" / "openfinguard"


@pytest.mark.parametrize(
    ("text", "secret"),
    [
        ("postgresql://auditor:s3cr3t@db.example:5432/ledger", "s3cr3t"),
        ("postgres://u:p%40ss@h/db", "p%40ss"),
        ("host=db user=a password=s3cr3t dbname=x", "s3cr3t"),
        ("host=db password='with space' dbname=x", "with space"),
        ('token="abc def" other', "abc def"),
        ("API_KEY=zzz123", "zzz123"),
    ],
)
def test_redact_removes_secrets(text, secret):
    cleaned = redact(text)
    assert secret not in cleaned
    assert "***" in cleaned


def test_redact_keeps_useful_context():
    assert redact("postgresql://auditor:x@db/ledger") == "postgresql://auditor:***@db/ledger"
    assert redact("no secrets here") == "no secrets here"


def test_safe_error_message_is_single_line_bounded_and_redacted():
    msg = safe_error_message(RuntimeError("line1\nline2 password=pw " + "x" * 2000))
    assert "\n" not in msg
    assert "pw " not in msg
    assert len(msg) <= len("RuntimeError: ") + 500
    assert safe_error_message(ValueError()) == "ValueError: ValueError"
    assert safe_error_message(ValueError("bad qwerty"), ["qwerty"]) == "ValueError: bad ***"


@pytest.mark.parametrize("name", ["ledger", "_x", "t$1", "A" * 63])
def test_safe_identifiers(name):
    assert is_safe_identifier(name)


@pytest.mark.parametrize(
    "name",
    ["", "1abc", "a b", "a;drop table x", 'a"b', "a.b", "a--", "x" * 64, "tab\x00le", "é"],
)
def test_unsafe_identifiers(name):
    assert not is_safe_identifier(name)


def base_mapping(**overrides):
    doc = {
        "connection": {"dsn_env": "OFG_DSN"},
        "collections": {
            "postings": {"table": "lines", "columns": {"entry_id": "je", "account": "acct"}}
        },
    }
    doc.update(overrides)
    return doc


@pytest.mark.parametrize(
    "payload",
    [
        "lines; DROP TABLE lines",
        'lines" ; DELETE FROM x; --',
        "lines UNION SELECT * FROM pg_shadow",
        "lines/*",
        "pg_catalog.pg_authid",
    ],
)
def test_sql_injection_in_table_name_is_rejected(payload):
    doc = base_mapping(collections={"postings": {"table": payload, "columns": {"id": "id"}}})
    with pytest.raises(MappingError, match="not a plain SQL identifier"):
        parse_mapping(doc)


@pytest.mark.parametrize("payload", ["id; DROP TABLE t", "1) OR (1=1", "id AS x, (SELECT 1)"])
def test_sql_injection_in_column_name_is_rejected(payload):
    doc = base_mapping(collections={"postings": {"table": "t", "columns": {"id": payload}}})
    with pytest.raises(MappingError):
        parse_mapping(doc)


def test_mapping_cannot_hold_credentials():
    for key in ("dsn", "password", "url", "uri"):
        with pytest.raises(MappingError, match="credentials"):
            parse_mapping(base_mapping(connection={key: "postgresql://u:p@h/d"}))


@pytest.mark.parametrize(
    ("doc", "message"),
    [
        ({"sql": "select 1"}, "unknown top-level"),
        ({"connection": {"query": "select 1"}}, "unknown keys"),
        (
            {"collections": {"postings": {"table": "t", "columns": {"id": "id"}, "where": "1=1"}}},
            "unknown keys",
        ),
        (
            {"collections": {"payments": {"table": "t", "columns": {"id": "id"}}}},
            "unknown collection",
        ),
        (
            {"collections": {"postings": {"table": "t", "columns": {"secret": "x"}}}},
            "unknown field",
        ),
        ({"collections": {"postings": {"table": "t"}}}, "columns"),
        ({"collections": {}}, "no collections"),
        (
            {"tables": {"postings": {"table": "t", "columns": {"id": "id"}}}, "collections": {}},
            "is a collection",
        ),
        ({"connection": {"max_rows": 0}}, "max_rows"),
        ({"connection": {"statement_timeout_ms": True}}, "statement_timeout_ms"),
        ({"connection": {"dsn_env": "A-B"}}, "dsn_env"),
        ({"connection": "x"}, "connection"),
        ({"currency_exponents": []}, "currency_exponents"),
        ({"collections": {"postings": "t"}}, "must be a table"),
    ],
)
def test_mapping_validation(doc, message):
    with pytest.raises(MappingError, match=message):
        parse_mapping(base_mapping(**doc))


def test_build_select_quotes_identifiers_and_binds_limit():
    pytest.importorskip("psycopg")
    query, params = build_select(
        Source("postings", "Lines", {"entry_id": "JE", "id": "id"}, "acct"), 11
    )
    rendered = repr(query)
    assert "Identifier('acct', 'Lines')" in rendered
    assert "%s" in rendered
    assert params == (11,)


_WRITE_SQL = re.compile(
    r"\b(INSERT\s+INTO|UPDATE\s+\S+\s+SET|DELETE\s+FROM|MERGE\s+INTO|TRUNCATE\s+\S|"
    r"(DROP|ALTER|CREATE)\s+(TABLE|SCHEMA|INDEX|ROLE|DATABASE|FUNCTION)|GRANT\s+\S|"
    r"COPY\s+\S+\s+(FROM|TO))\b",
    re.IGNORECASE,
)


def test_no_write_sql_anywhere_in_the_package():
    for path in SRC.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                assert not _WRITE_SQL.search(node.value), (path, node.value[:80])


def test_engine_and_guards_do_not_touch_databases():
    """Only the adapters package may import a database driver."""
    for path in SRC.rglob("*.py"):
        if path.parent.name == "adapters":
            continue
        for node in ast.walk(ast.parse(path.read_text())):
            names = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [node.module or ""]
            for name in names:
                assert not name.startswith(("psycopg", "sqlite3", "sqlalchemy")), path
                assert "adapters" not in name or path.name == "cli.py", path


@pytest.mark.parametrize(
    ("dsn", "secrets"),
    [
        ("postgresql://u:p@ssw0rd9@nohost.invalid/db", ["ssw0rd9", "p@ss"]),
        ("host=localhost password=my secret99 dbname=x", ["secret99"]),
        ("postgresql://u:top%zzsecret@h/db", ["zzsecret"]),
        ("postgresql://u:sup3r/xyz9@nohost.invalid/db", ["sup3r", "xyz9"]),
    ],
)
def test_malformed_dsn_never_leaks_the_password(dsn, secrets):
    pytest.importorskip("psycopg")
    from openfinguard.adapters.postgres import AdapterError, ReadOnlyPostgres

    with pytest.raises(AdapterError) as err:
        ReadOnlyPostgres(dsn, statement_timeout_ms=1000, connect_timeout_s=2)
    for secret in secrets:
        assert secret not in str(err.value)
    assert err.value.__cause__ is None


def test_redact_known_secrets_anywhere():
    assert redact("host 'abc@x' and abc", ["abc"]) == "host '***@x' and ***"
    assert redact("postgresql://u:a@b@h/db") == "postgresql://u:***@h/db"
