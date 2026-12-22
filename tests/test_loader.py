import json
from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import UUID

import pytest

from openfinguard import Limits, load_dataset_file, parse_dataset
from openfinguard.loader import InputError


def test_minimal_document():
    ds = parse_dataset(
        {
            "postings": [
                {"entry_id": "E1", "account": "1000", "currency": "USD", "debit": "1.00"},
                {
                    "entry_id": "E1",
                    "account": "4000",
                    "currency": "USD",
                    "side": "credit",
                    "amount": "1.00",
                },
            ]
        }
    )
    assert [p.debit for p in ds.postings] == [Decimal("1.00"), Decimal(0)]
    assert [p.credit for p in ds.postings] == [Decimal(0), Decimal("1.00")]
    assert [p.id for p in ds.postings] == ["#0", "#1"]
    assert ds.issues == ()


def test_json_numbers_are_read_as_exact_decimals(tmp_path):
    file = tmp_path / "d.json"
    file.write_text('{"transactions": [{"id": "T1", "amount": 0.1, "currency": "USD"}]}')
    [t] = load_dataset_file(file).transactions
    assert t.amount == Decimal("0.1")  # not 0.1000000000000000055511151231257827


@pytest.mark.parametrize(
    ("record", "field"),
    [
        ({"entry_id": "E1", "account": "1", "currency": "USD", "debit": "1,5"}, "debit"),
        ({"account": "1", "currency": "USD", "debit": "1"}, "entry_id"),
        ({"entry_id": " ", "account": "1", "currency": "USD", "debit": "1"}, "entry_id"),
        (
            {"entry_id": "E1", "account": "1", "currency": "USD", "side": "up", "amount": "1"},
            "side",
        ),
        ({"entry_id": "E1", "account": "1", "currency": "USD", "side": "debit"}, "amount"),
        ({"entry_id": "E1", "account": ["1"], "currency": "USD", "debit": "1"}, "account"),
        ({"entry_id": "E1", "account": True, "currency": "USD", "debit": "1"}, "account"),
    ],
)
def test_invalid_postings_become_issues(record, field):
    ds = parse_dataset({"postings": [record]})
    assert ds.postings == ()
    [issue] = ds.issues
    assert (issue.collection, issue.field) == ("postings", field)


def test_non_object_record_is_an_issue():
    ds = parse_dataset({"transactions": ["T1"]})
    assert ds.issues[0].problem == "record is not an object"


def test_transaction_fields():
    [t] = parse_dataset(
        {
            "transactions": [
                {
                    "id": 7,
                    "amount": "1.00",
                    "created_at": "2026-01-01T10:00:00",
                    "status_history": "pending>settled",
                    "kind": "refund",
                    "parent_id": "T0",
                }
            ]
        }
    ).transactions
    assert t.id == "7"
    assert t.created_at == datetime(2026, 1, 1, 10, tzinfo=UTC)
    assert t.status_history == ("pending", "settled")
    assert (t.kind, t.parent_id) == ("refund", "T0")


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("created_at", "yesterday"),
        ("created_at", 5),
        ("status_history", [1, 2]),
        ("amount", "ten"),
        ("id", "x" * 600),
    ],
)
def test_invalid_transaction_fields(field, value):
    record = {"id": "T1", field: value}
    ds = parse_dataset({"transactions": [record]})
    assert ds.issues[0].field == field


def test_database_native_types_are_accepted():
    [e] = parse_dataset({"entries": [{"id": UUID(int=1), "date": date(2026, 1, 2)}]}).entries
    assert e.id == "00000000-0000-0000-0000-000000000001"
    assert e.date == "2026-01-02"
    [t] = parse_dataset(
        {"transactions": [{"id": "T", "created_at": datetime(2026, 1, 1)}]}
    ).transactions
    assert t.created_at.tzinfo is UTC


def test_accounts_and_contra_flag():
    ds = parse_dataset(
        {"accounts": [{"code": "1", "contra": "true"}, {"code": "2", "contra": "maybe"}]}
    )
    assert ds.accounts[0].contra is True
    assert ds.issues[0].field == "contra"


@pytest.mark.parametrize(
    ("document", "message"),
    [
        ([], "JSON object"),
        ({"ledger": []}, "unknown top-level"),
        ({"openfinguard_dataset": 2}, "format version"),
        ({"postings": {}}, "must be a list"),
        ({"tables": []}, "'tables' must be"),
        ({"tables": {"t": [1]}}, "list of objects"),
        ({"tables": {"": []}}, "table names"),
        ({"currency_exponents": {"USD": "2"}}, "currency_exponents"),
        ({"currency_exponents": {"USD": 99}}, "currency_exponents"),
    ],
)
def test_structural_errors(document, message):
    with pytest.raises(InputError, match=message):
        parse_dataset(document)


def test_record_limit_applies_before_parsing():
    with pytest.raises(InputError, match="limit"):
        parse_dataset(
            {"transactions": [{"id": "a"}, {"id": "b"}], "tables": {"t": [{}]}},
            limits=Limits(max_records=2),
        )


def test_file_errors(tmp_path):
    with pytest.raises(InputError, match="cannot read"):
        load_dataset_file(tmp_path / "missing.json")
    bad = tmp_path / "bad.json"
    bad.write_text("{not json")
    with pytest.raises(InputError, match="not valid JSON"):
        load_dataset_file(bad)
    nan = tmp_path / "nan.json"
    nan.write_text('{"transactions": [{"id": "T", "amount": NaN}]}')
    with pytest.raises(InputError, match="NaN"):
        load_dataset_file(nan)
    big = tmp_path / "big.json"
    big.write_text(json.dumps({"transactions": []}) + " " * 100)
    with pytest.raises(InputError, match="limit"):
        load_dataset_file(big, limits=Limits(max_input_bytes=50))
    deep = tmp_path / "deep.json"
    deep.write_text("[" * 100_000 + "]" * 100_000)
    with pytest.raises(InputError, match="nested too deeply"):
        load_dataset_file(deep)
    binary = tmp_path / "bin.json"
    binary.write_bytes(b"\xff\xfe\x00")
    with pytest.raises(InputError):
        load_dataset_file(binary)


def test_source_label_has_no_directory(tmp_path):
    file = tmp_path / "books.json"
    file.write_text("{}")
    assert load_dataset_file(file).source == "file:books.json"
