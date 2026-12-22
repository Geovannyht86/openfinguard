"""Exact messages, counters and limits of the code that decides and reports a verdict.

Each test kills mutants that survived the first OFG-003 run of the mutation gate.
"""

from datetime import datetime

import pytest

from openfinguard import (
    Account,
    DataIssue,
    Dataset,
    Engine,
    Finding,
    JournalEntry,
    Limits,
    Posting,
    Rule,
    Severity,
    Transaction,
    __version__,
)
from openfinguard.ledger import UniqueLedgerIdRule
from openfinguard.money import MoneyError, parse_amount
from openfinguard.quality import DataQualityRule
from openfinguard.security import redact, safe_error_message
from openfinguard.transaction import IdentifierConsistencyRule, TransactionPrecisionRule

from .conftest import D


class Yields(Rule):
    id = "T-YIELDS"
    recommendation = "default advice"

    def __init__(self, *items):
        self.items = items

    def check(self, dataset):
        return self.items


def error_of(item):
    return Engine([Yields(item)]).run(Dataset.build()).errors[0].error


def test_messages_for_findings_that_cannot_be_reported():
    assert error_of("x") == "TypeError: a rule must yield Finding objects, got str"
    good = {"rule_id": "T", "severity": Severity.LOW, "subject": "s", "message": "m"}
    assert (
        error_of(Finding(**{**good, "severity": 3}, recommendation="r"))
        == "TypeError: severity must be a Severity, got int"
    )
    assert (
        error_of(Finding(**good, recommendation=None))
        == "TypeError: finding recommendation must be a string"
    )


def test_counts_include_every_severity_with_zero():
    rule = Yields()
    rule.items = (rule.finding("s", "m", severity=Severity.LOW),)
    report = Engine([rule]).run(Dataset.build())
    assert report.counts() == {"critical": 0, "high": 0, "medium": 0, "low": 1, "info": 0}


def test_finding_keeps_a_specific_recommendation():
    assert Yields().finding("s", "m").recommendation == "default advice"
    assert Yields().finding("s", "m", recommendation="other").recommendation == "other"
    assert Yields().describe()["recommendation"] == "default advice"


def test_rule_id_errors_name_the_rules():
    class A(Rule):
        pass

    with pytest.raises(ValueError, match=r"^rules without an id: A$"):
        Engine([A()])
    first, second = Yields(), Yields()
    third, fourth = Yields(), Yields()
    third.id = fourth.id = "A-FIRST"
    with pytest.raises(ValueError, match=r"^duplicate rule ids: A-FIRST, T-YIELDS$"):
        Engine([first, second, third, fourth])


def test_report_metadata(monkeypatch):
    monkeypatch.delenv("SOURCE_DATE_EPOCH", raising=False)
    dataset = Dataset.build(accounts=[Account("1"), Account("2")])
    report = Engine([Yields()], Limits(max_records=2)).run(dataset)  # exactly at the limit
    assert report.tool_version == __version__
    assert report.record_count == 2
    assert datetime.fromisoformat(report.generated_at).utcoffset().total_seconds() == 0
    assert 0 < report.runs[0].seconds < 60


def test_duplicate_ledger_records_evidence():
    dataset = Dataset.build(
        entries=[JournalEntry("E1"), JournalEntry("E1")],
        accounts=[Account("A", "asset", "USD"), Account("A", "income", "EUR")],
        postings=[Posting("1", "E1", "A", "USD")],
    )
    entry, account = UniqueLedgerIdRule().check(dataset)
    assert entry.evidence == {"collection": "entries", "entry_id": "E1", "occurrences": 2}
    assert account.evidence == {
        "collection": "accounts",
        "account": "A",
        "occurrences": 2,
        "conflicting": True,
        "types": ["asset", "income"],
        "currencies": ["USD", "EUR"],
    }


@pytest.mark.parametrize(
    "data",
    [
        {"accounts": [Account("1")]},
        {"entries": [JournalEntry("1")]},
        {"postings": [Posting("1", "E", "A", "USD")]},
        {"transactions": [Transaction("1")]},
        {"issues": [DataIssue("postings", 0, "id", "is required")]},
    ],
)
def test_data_quality_applies_to_any_typed_collection(data):
    assert DataQualityRule().applies(Dataset.build(**data))
    assert not DataQualityRule().applies(Dataset.build(tables={"t": [{"id": 1}]}))


def test_data_quality_labels_records_without_id_by_position():
    issue = DataIssue("postings", 7, "id", "is required")
    (finding,) = DataQualityRule().check(Dataset.build(issues=[issue]))
    assert finding.subject == "postings:#7"
    assert finding.message == "postings record #7: field 'id' is required."


def test_digit_limit_is_inclusive():
    assert parse_amount(D("1E+1000")) == D("1E+1000")
    assert parse_amount(D("1E-1000")) == D("1E-1000")
    for value in (D("1E+1001"), D("1E-1001"), 10**1001):
        with pytest.raises(MoneyError, match="more than 1000 digits"):
            parse_amount(value)


def test_longer_secrets_are_removed_first():
    for secrets in (["xyz", "axyza"], ["axyza", "xyz"]):
        assert redact("axyza", secrets) == "***"
    assert redact("yy zz-long", ["zz", "zz-long", "yy"]) == "*** ***"


def test_error_messages_are_cut_at_500_characters():
    assert safe_error_message(ValueError("x" * 500)) == "ValueError: " + "x" * 500
    assert safe_error_message(ValueError("x" * 501)) == "ValueError: " + "x" * 497 + "..."


def test_parent_cycle_subject_and_later_transactions_are_checked():
    pair = [Transaction("B", parent_id="A"), Transaction("A", parent_id="B")]
    (cycle,) = IdentifierConsistencyRule().check(Dataset.build(transactions=pair))
    assert cycle.subject == "transaction:A"
    rows = [Transaction("1"), Transaction("2", currency="bad"), Transaction("3", currency="xx")]
    found = TransactionPrecisionRule().check(Dataset.build(transactions=rows))
    assert [f.subject for f in found] == ["transaction:2", "transaction:3"]
