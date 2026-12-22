"""Regression: conflicting posting money formats must never create a false PASS.

See https://github.com/Geovannyht86/openfinguard/issues/17.
"""

from __future__ import annotations

import io
import json

import pytest

from openfinguard.cli import main
from openfinguard.loader import load_dataset_file, parse_dataset


def _document(first: dict[str, object]) -> dict[str, object]:
    return {
        "openfinguard_dataset": 1,
        "accounts": [
            {"code": "1000", "type": "asset", "currency": "USD"},
            {"code": "2000", "type": "liability", "currency": "USD"},
        ],
        "entries": [{"id": "E1", "date": "2026-12-21"}],
        "postings": [
            {
                "id": "P1",
                "entry_id": "E1",
                "account": "1000",
                "currency": "USD",
                **first,
            },
            {
                "id": "P2",
                "entry_id": "E1",
                "account": "2000",
                "currency": "USD",
                "debit": "0",
                "credit": "10.00",
            },
        ],
    }


@pytest.mark.parametrize(
    "posting",
    [
        {"amount": "99.00", "debit": "10.00", "credit": "0"},
        {"amount": "99.00", "debit": "0", "credit": "10.00"},
        {"amount": "99.00", "debit": "0", "credit": "0"},
        {"side": "debit", "amount": "10.00", "debit": "0"},
        {"side": "debit", "amount": "10.00", "credit": "0"},
        {"side": "debit", "amount": "10.00", "debit": "0", "credit": "0"},
    ],
)
def test_conflicting_posting_money_is_unreadable(posting: dict[str, object]) -> None:
    dataset = parse_dataset(_document(posting), source="synthetic")
    assert len(dataset.postings) == 1
    assert len(dataset.issues) == 1
    assert dataset.issues[0].field == "side"
    assert dataset.issues[0].record_id == "P1"


@pytest.mark.parametrize(
    "posting",
    [
        {"side": "debit", "amount": "10.00"},
        {"side": "debit", "amount": "10.00", "debit": None, "credit": None},
        {"debit": "10.00", "credit": "0"},
    ],
)
def test_compatible_posting_formats_still_parse(posting: dict[str, object]) -> None:
    dataset = parse_dataset(_document(posting), source="synthetic")
    assert dataset.issues == ()
    assert len(dataset.postings) == 2
    assert str(dataset.postings[0].debit) == "10.00"


def test_cli_does_not_pass_when_money_was_discarded(tmp_path) -> None:
    input_file = tmp_path / "contradictory.json"
    input_file.write_text(
        json.dumps(_document({"amount": "99.00", "debit": "10.00", "credit": "0"})),
        encoding="utf-8",
    )
    out, err = io.StringIO(), io.StringIO()
    exit_code = main(
        ["audit", "--input", str(input_file), "--format", "json"], out=out, err=err
    )
    report = json.loads(out.getvalue())
    assert exit_code != 0
    assert report["status"] != "pass"
    assert report["dataset"]["unreadable_records"] == 1
    assert any(f["rule_id"] == "DQ001" for f in report["findings"])


def test_csv_with_blank_alternative_columns_is_valid(tmp_path) -> None:
    directory = tmp_path / "csv"
    directory.mkdir()
    (directory / "postings.csv").write_text(
        "id,entry_id,account,currency,side,amount,debit,credit\n"
        "P1,E1,1000,USD,debit,10.00,,\n",
        encoding="utf-8",
    )
    dataset = load_dataset_file(directory)
    assert dataset.issues == ()
    assert len(dataset.postings) == 1


def test_csv_with_explicit_zero_alternative_is_invalid(tmp_path) -> None:
    directory = tmp_path / "csv"
    directory.mkdir()
    (directory / "postings.csv").write_text(
        "id,entry_id,account,currency,side,amount,debit,credit\n"
        "P1,E1,1000,USD,debit,10.00,0,\n",
        encoding="utf-8",
    )
    dataset = load_dataset_file(directory)
    assert len(dataset.issues) == 1
    assert dataset.issues[0].field == "side"
