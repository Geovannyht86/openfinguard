"""A directory of CSV files gives the same audit as the JSON document, and nothing is guessed."""

import csv
import io
import json
from decimal import Decimal
from pathlib import Path

import pytest

from openfinguard import Engine, Limits, default_rules, load_dataset_file
from openfinguard.cli import EXIT_USAGE, main
from openfinguard.demo import DEMO_AS_OF, defective_document
from openfinguard.loader import InputError

EXAMPLES = Path(__file__).parent.parent / "examples" / "datasets"


def write(directory, **files):
    for name, text in files.items():
        (directory / f"{name}.csv").write_bytes(text.encode())
    return directory


def test_same_findings_as_json(tmp_path):
    document = defective_document()
    collections = {k: v for k, v in document.items() if isinstance(v, list)} | document["tables"]
    for name, rows in collections.items():
        columns = list(dict.fromkeys(k for row in rows for k in row))
        with (tmp_path / f"{name}.csv").open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, columns)
            writer.writeheader()
            for row in rows:
                history = row.get("status_history")
                writer.writerow(
                    row
                    | ({"status_history": ">".join(history)} if isinstance(history, list) else {})
                )
    (tmp_path / "doc.json").write_text(json.dumps(document))
    engine = Engine(default_rules(as_of=DEMO_AS_OF))
    from_csv = engine.run(load_dataset_file(tmp_path))
    from_json = engine.run(load_dataset_file(tmp_path / "doc.json"))
    assert from_csv.record_count == from_json.record_count
    assert [(f.rule_id, f.subject) for f in from_csv.findings] == [
        (f.rule_id, f.subject) for f in from_json.findings
    ]


def test_example_directory_matches_the_json_example():
    engine = Engine(default_rules())
    report = engine.run(load_dataset_file(EXAMPLES / "shop_csv"))
    same = engine.run(load_dataset_file(EXAMPLES / "ecommerce_payments.json"))
    assert [f.rule_id for f in report.findings] == ["AC001", "LG002", "LG007", "TG002"]
    assert report.findings == same.findings
    assert report.dataset_source == "csv:shop_csv"


def test_spreadsheet_exports(tmp_path):
    write(
        tmp_path,
        Transactions="\ufeffid ;amount;account\r\nT1;0.10;ñ\r\n\r\nT2;12,50;\r\n",
        limits="a,b\nx,\n",
    )
    (tmp_path / "notes.txt").write_text("ignored")
    dataset = load_dataset_file(tmp_path)
    (tx,) = dataset.transactions
    assert (tx.id, tx.amount, tx.account) == ("T1", Decimal("0.10"), "ñ")
    assert [i.record_id for i in dataset.issues] == ["T2"]  # decimal comma: reported, not guessed
    assert dict(dataset.tables["limits"][0]) == {"a": "x", "b": None}


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("", "unique column names"),
        ("id,id\n1,2\n", "unique column names"),
        ("id,,amount\n", "unique column names"),
        ("id,amount\nT1,1,000\n", "line 2: 3 values for 2 columns"),
        ("id,amount\nT1\n", "line 2: 1 values for 2 columns"),
        ('id\n"open\n', "not valid CSV"),
        ('id\n"a"b\n', "not valid CSV"),
    ],
)
def test_malformed_files_are_input_errors(tmp_path, text, message):
    with pytest.raises(InputError, match=message):
        load_dataset_file(write(tmp_path, transactions=text))


def test_limits_and_names(tmp_path):
    with pytest.raises(InputError, match=r"has no \.csv files"):
        load_dataset_file(tmp_path)
    write(tmp_path, transactions="id\n1\n2\n", wallets="id\n1\n")
    assert load_dataset_file(tmp_path, limits=Limits(max_records=3)).record_count == 3
    with pytest.raises(InputError, match="more than 2 records"):
        load_dataset_file(tmp_path, limits=Limits(max_records=2))
    with pytest.raises(InputError, match="limit is 10"):
        load_dataset_file(tmp_path, limits=Limits(max_input_bytes=10))
    write(tmp_path, TRANSACTIONS="id\n3\n")
    if len(list(tmp_path.iterdir())) == 3:  # case-sensitive file system
        with pytest.raises(InputError, match="two files for 'transactions'"):
            load_dataset_file(tmp_path)


def test_unreadable_files(tmp_path):
    (tmp_path / "transactions.csv").write_bytes(b"id\n\xff\n")
    with pytest.raises(InputError, match="not UTF-8"):
        load_dataset_file(tmp_path)
    (tmp_path / "transactions.csv").unlink()
    (tmp_path / "transactions.csv").mkdir()
    with pytest.raises(InputError, match=r"cannot read transactions\.csv"):
        load_dataset_file(tmp_path)


def test_report_never_lands_in_the_input_directory(tmp_path):
    source = write(tmp_path, transactions="id\n1\n") / "transactions.csv"
    for name in ("transactions.csv", "report.csv"):
        err = io.StringIO()
        code = main(["audit", "-i", str(tmp_path), "-o", str(tmp_path / name)], err=err)
        assert (code, "inside the input directory" in err.getvalue()) == (EXIT_USAGE, True)
    assert source.read_text() == "id\n1\n"
    assert not (tmp_path / "report.csv").exists()
