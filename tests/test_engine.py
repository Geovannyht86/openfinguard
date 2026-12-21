import pytest
from hypothesis import given
from hypothesis import strategies as st

from openfinguard import Dataset, Engine, Finding, Limits, Rule, Severity, default_rules
from openfinguard.engine import AuditReport
from openfinguard.registry import select_rules

from .conftest import tx


class Many(Rule):
    id = "T-MANY"
    name = "many"

    def check(self, dataset):
        for i in range(10):
            yield self.finding(f"s{i}", "m")


class Crash(Rule):
    id = "T-CRASH"

    def check(self, dataset):
        raise RuntimeError("boom password=hunter2")


class Quiet(Rule):
    id = "T-QUIET"

    def check(self, dataset):
        return []


def test_crashing_rule_marks_audit_incomplete_and_redacts():
    report = Engine([Crash(), Quiet()]).run(Dataset.build())
    assert not report.complete
    assert report.errors[0].rule_id == "T-CRASH"
    assert "hunter2" not in report.errors[0].error
    assert [r.status for r in report.runs] == ["error", "passed"]


def test_findings_are_capped_and_marked_truncated():
    report = Engine([Many()], Limits(max_findings_per_rule=3)).run(Dataset.build())
    assert len(report.findings) == 3
    assert report.truncated
    assert report.runs[0].truncated


def test_cap_equal_to_count_is_not_truncation():
    report = Engine([Many()], Limits(max_findings_per_rule=10)).run(Dataset.build())
    assert len(report.findings) == 10
    assert not report.truncated
    assert report.complete
    assert report.incomplete_reasons == ()


# OFG-002-01: a truncated audit is incomplete (fail-closed), whatever the threshold.


class LowThenCritical(Rule):
    """Visible findings are harmless; the one past the cap is critical."""

    id = "T-HIDDEN"

    def check(self, dataset):
        yield self.finding("a", "m", severity=Severity.INFO)
        yield self.finding("b", "m", severity=Severity.LOW)
        yield self.finding("c", "m", severity=Severity.CRITICAL)


def test_truncated_audit_is_incomplete():
    report = Engine([Many()], Limits(max_findings_per_rule=3)).run(Dataset.build())
    assert not report.errors
    assert not report.complete
    assert report.incomplete_reasons == ("findings_truncated",)


@pytest.mark.parametrize("threshold", list(Severity))
def test_truncation_hides_critical_finding_so_audit_cannot_pass(threshold):
    report = Engine([LowThenCritical()], Limits(max_findings_per_rule=2)).run(Dataset.build())
    assert [f.severity for f in report.findings] == [Severity.LOW, Severity.INFO]
    assert report.max_severity() is Severity.LOW  # the critical one was never seen
    assert not report.complete
    from openfinguard.audit import status_of

    assert status_of(report, threshold) == "incomplete"


def test_errors_and_truncation_are_both_reported():
    report = Engine([Many(), Crash()], Limits(max_findings_per_rule=1)).run(Dataset.build())
    assert report.incomplete_reasons == ("rule_error", "findings_truncated")
    assert [r.truncated for r in report.runs] == [True, False]


def test_truncation_in_one_rule_makes_whole_audit_incomplete():
    report = Engine([Quiet(), Many()], Limits(max_findings_per_rule=9)).run(Dataset.build())
    assert [r.truncated for r in report.runs] == [False, True]
    assert not report.complete


def test_duplicate_and_missing_ids_rejected():
    with pytest.raises(ValueError, match="duplicate"):
        Engine([Quiet(), Quiet()])

    class NoId(Rule):
        pass

    with pytest.raises(ValueError, match="without an id"):
        Engine([NoId()])


def test_record_limit_enforced():
    data = Dataset.build(transactions=[tx("a"), tx("b")])
    with pytest.raises(ValueError, match="limit"):
        Engine([Quiet()], Limits(max_records=1)).run(data)


@pytest.mark.parametrize(
    "field",
    [
        "max_records",
        "max_findings_per_rule",
        "max_input_bytes",
        "max_field_length",
        "statement_timeout_ms",
    ],
)
def test_limits_must_be_positive(field):
    with pytest.raises(ValueError, match=field):
        Limits(**{field: 0})


def test_fail_threshold_and_counts():
    report = Engine([Many()]).run(Dataset.build())
    assert report.max_severity() is Severity.HIGH
    assert report.fails(Severity.HIGH)
    assert not report.fails(Severity.CRITICAL)
    assert report.counts()["high"] == 10
    assert list(report.counts()) == ["critical", "high", "medium", "low", "info"]


def test_empty_report_never_fails():
    report = Engine([Quiet()]).run(Dataset.build())
    assert report.max_severity() is None
    assert not report.fails(Severity.INFO)


def test_findings_sorted_by_severity_then_rule():
    class Two(Rule):
        id = "T-TWO"

        def check(self, dataset):
            yield self.finding("b", "low", severity=Severity.LOW)
            yield self.finding("a", "crit", severity=Severity.CRITICAL)

    report = Engine([Two()]).run(Dataset.build())
    assert [f.severity for f in report.findings] == [Severity.CRITICAL, Severity.LOW]


def test_source_date_epoch_makes_reports_reproducible(monkeypatch):
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "0")
    report = Engine([Quiet()]).run(Dataset.build())
    assert report.generated_at == "1970-01-01T00:00:00+00:00"


def test_fingerprint_is_stable_and_sensitive():
    a = Dataset.build(transactions=[tx("T1", "1.00")])
    b = Dataset.build(transactions=[tx("T1", "1.00")])
    c = Dataset.build(transactions=[tx("T1", "1.01")])
    assert a.fingerprint() == b.fingerprint() != c.fingerprint()


def test_finding_fingerprint_depends_on_evidence():
    f1 = Finding("R", Severity.LOW, "s", "m", "r", {"a": 1})
    f2 = Finding("R", Severity.LOW, "s", "other message", "r", {"a": 1})
    f3 = Finding("R", Severity.LOW, "s", "m", "r", {"a": 2})
    assert f1.fingerprint == f2.fingerprint != f3.fingerprint


def test_severity_parse():
    assert Severity.parse(" High ") is Severity.HIGH
    with pytest.raises(ValueError, match="unknown severity"):
        Severity.parse("urgent")


def test_default_rule_ids_unique():
    ids = [r.id for r in default_rules()]
    assert len(ids) == len(set(ids))
    assert all(r.description and r.recommendation and r.name for r in default_rules())


def test_select_rules():
    rules = default_rules()
    assert {r.id[:2] for r in select_rules(rules, only=["LG"])} == {"LG"}
    assert "LG002" not in {r.id for r in select_rules(rules, exclude=["lg002"])}
    assert [r.id for r in select_rules(rules, only=["TG001", "LG007"])] == ["LG007", "TG001"]
    with pytest.raises(ValueError, match="no rule matches"):
        select_rules(rules, only=["ZZ"])


def test_report_is_immutable():
    report = Engine([Quiet()]).run(Dataset.build())
    assert isinstance(report, AuditReport)
    with pytest.raises(AttributeError):
        report.findings = ()  # type: ignore[misc]


def test_dataset_tables_are_read_only():
    data = Dataset.build(tables={"t": [{"a": 1}]})
    with pytest.raises(TypeError):
        data.tables["t"][0]["a"] = 2  # type: ignore[index]
    with pytest.raises(TypeError):
        data.tables["u"] = ()  # type: ignore[index]


class Endless(Rule):
    id = "T-ENDLESS"

    def check(self, dataset):
        i = 0
        while True:  # adversarial: a rule that never stops yielding
            yield self.finding(f"s{i}", "m", severity=Severity.INFO)
            i += 1


def test_endless_rule_is_cut_at_the_cap_and_audit_is_incomplete():
    report = Engine([Endless()], Limits(max_findings_per_rule=5)).run(Dataset.build())
    assert len(report.findings) == 5
    assert report.incomplete_reasons == ("findings_truncated",)


@given(
    severities=st.lists(st.sampled_from(list(Severity)), max_size=12),
    cap=st.integers(min_value=1, max_value=12),
    threshold=st.sampled_from(list(Severity)),
)
def test_status_is_never_pass_or_fail_when_findings_were_dropped(severities, cap, threshold):
    from openfinguard.audit import status_of

    class Mixed(Rule):
        id = "T-MIXED"

        def check(self, dataset):
            for i, severity in enumerate(severities):
                yield self.finding(f"s{i}", "m", severity=severity)

    report = Engine([Mixed()], Limits(max_findings_per_rule=cap)).run(Dataset.build())
    status = status_of(report, threshold)
    if len(severities) > cap:
        assert status == "incomplete"
        assert len(report.findings) == cap
    else:
        worst = max(severities, default=None)
        assert status == ("fail" if worst is not None and worst >= threshold else "pass")
