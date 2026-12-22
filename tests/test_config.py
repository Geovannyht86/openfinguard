"""Suppressions and policy: explicit, traceable, expiring, and never a way to a false pass."""

import io
import json
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pytest

from openfinguard import (
    Dataset,
    Engine,
    Limits,
    Rule,
    Severity,
    default_rules,
    load_dataset_file,
    parse_dataset,
)
from openfinguard.audit import render_json, render_markdown, render_terminal
from openfinguard.cli import EXIT_FINDINGS, EXIT_INCOMPLETE, EXIT_OK, EXIT_USAGE, main
from openfinguard.config import ConfigError, load_config_file, parse_config
from openfinguard.html_report import render_html

TODAY = date(2026, 6, 15)
BOOKS = {
    "entries": [{"id": "E1"}],
    "postings": [
        {"id": "1", "entry_id": "E1", "account": "A", "currency": "USD", "debit": "10"},
        {"id": "2", "entry_id": "E1", "account": "B", "currency": "USD", "credit": "9"},
    ],
}


def audit(document=BOOKS, limits=None, extra=()):
    return Engine([*default_rules(), *extra], limits).run(parse_dataset(document))


def entry(finding, **changes):
    return {
        "fingerprint": finding.fingerprint,
        "rule": finding.rule_id,
        "reason": "Known rounding, fixed in <July>",
        "approved_by": "Controller",
        "expires": TODAY,
        **changes,
    }


def suppress(report, *entries, today=TODAY):
    return parse_config({"suppressions": list(entries)}).apply(report, today=today)


def test_suppressed_finding_leaves_the_verdict_but_stays_in_every_report():
    before = audit()
    assert {f.rule_id for f in before.findings} == {"LG002", "LG007"}
    after = suppress(before, *(entry(f) for f in before.findings))
    assert before.status() == "fail"  # the original report is untouched
    assert after.status() == "pass"
    assert after.findings == ()
    assert [s.finding for s in after.suppressed] == list(before.findings)
    data = json.loads(render_json(after))
    assert data["summary"]["suppressed"] == 2
    assert data["suppressed_findings"][0]["evidence"]["difference"] == "1"
    assert data["suppressed_findings"][0]["suppression"] == {
        "rule": "LG002",
        "fingerprint": before.findings[0].fingerprint,
        "reason": "Known rounding, fixed in <July>",
        "approved_by": "Controller",
        "expires": "2026-06-15",
    }
    for lang, words in (
        ("en", ("Suppressed findings", "accepted by Controller, until 2026-06-15")),
        ("es", ("Hallazgos suprimidos", "aceptado por Controller, hasta 2026-06-15")),
    ):
        for render in (render_terminal, render_markdown, render_html):
            text = render(after, lang=lang)
            assert all(w in text for w in words), (render, lang)
    html = render_html(after)
    assert "<July>" not in html
    assert html.count("<article") == 2


def test_suppression_ends_the_day_after_it_expires():
    report = audit()
    entries = [entry(f) for f in report.findings]
    after = suppress(report, *entries, today=TODAY + timedelta(days=1))
    assert after.status() == "fail"
    assert after.findings == report.findings
    assert [s.why for s in after.inactive_suppressions] == ["expired", "expired"]
    assert "(expired)" in render_terminal(after)
    assert json.loads(render_json(after))["inactive_suppressions"][0]["why"] == "expired"


def test_expiry_uses_the_real_clock(monkeypatch):
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "0")
    report = audit()
    yesterday = datetime.now(tz=UTC).date() - timedelta(days=1)
    entries = [entry(f, expires=yesterday) for f in report.findings]
    assert parse_config({"suppressions": entries}).apply(report).status() == "fail"


def test_changed_amounts_are_a_new_finding():
    old = audit()
    changed = json.loads(json.dumps(BOOKS))
    changed["postings"][1]["credit"] = "8"
    after = suppress(audit(changed), *(entry(f) for f in old.findings))
    assert after.status() == "fail"
    assert [s.why for s in after.inactive_suppressions] == ["unmatched", "unmatched"]


def test_fingerprint_must_belong_to_the_rule():
    report = audit()
    first, second = report.findings
    after = suppress(report, entry(first, rule=second.rule_id))
    assert after.findings == report.findings
    assert after.suppressed == ()


def test_suppressions_never_turn_an_incomplete_audit_into_a_pass():
    class Crash(Rule):
        id = "X"

        def check(self, dataset):
            raise RuntimeError("boom")

    crashed = audit(extra=[Crash()])
    truncated = audit({"transactions": [{"id": "T"}, {"id": "U"}]}, Limits(max_findings_per_rule=1))
    unreadable = audit({**BOOKS, "accounts": [{}]})
    for report, reason in (
        (crashed, "rule_error"),
        (truncated, "findings_truncated"),
        (unreadable, "unreadable_records"),
    ):
        accepted = [entry(f) for f in report.findings if f.rule_id != "DQ001"]
        after = suppress(report, *accepted)
        assert after.status(Severity.CRITICAL) == "incomplete"
        assert reason in after.incomplete_reasons_at(Severity.CRITICAL)
    nothing = suppress(Engine(default_rules()).run(Dataset.build()))
    assert nothing.status() == "incomplete"


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"rule": "DQ001"}, "DQ001 cannot be suppressed"),
        ({"fingerprint": "abc"}, "16 hex digits"),
        ({"fingerprint": "0123456789abcdef\n"}, "16 hex digits"),
        ({"reason": " "}, "reason must be a non-empty string"),
        ({"approved_by": 1}, "approved_by must be a non-empty string"),
        ({"expires": "2027-01-01"}, "must be a date without quotes"),
        ({"expires": datetime(2027, 1, 1, tzinfo=UTC)}, "must be a date without quotes"),
        ({"extra": 1}, "unknown keys"),
    ],
)
def test_invalid_suppressions_stop_the_audit(changes, message):
    good = entry(audit().findings[0])
    with pytest.raises(ConfigError, match=message):
        parse_config({"suppressions": [{**good, **changes}]})
    for key in good:
        with pytest.raises(ConfigError, match=f"missing.*{key}"):
            parse_config({"suppressions": [{k: v for k, v in good.items() if k != key}]})
    with pytest.raises(ConfigError, match="suppressed twice"):
        parse_config({"suppressions": [good, good]})


STATES = {
    "initial": ["new"],
    "refundable": ["paid"],
    "void": ["void"],
    "in_flight": ["new"],
    "transitions": {"new": ["paid", "void"], "paid": [], "void": []},
}


def test_policy_changes_the_rules_and_is_reported():
    base = {"currency": "USD", "amount": "5", "idempotency_key": "K", "status_history": []}
    document = {
        "transactions": [
            {**base, "id": "1", "account": "a", "status": "paid"},
            {**base, "id": "2", "account": "b", "status": "new", "created_at": "2026-06-14"},
        ]
    }
    as_of = datetime(2026, 6, 15, 12, tzinfo=UTC)
    default = Engine(default_rules(as_of=as_of)).run(parse_dataset(document))
    assert {f.rule_id for f in default.findings} == {"TG002", "TG004"}
    config = parse_config(
        {
            "transactions": {
                "idempotency_scope": ["account"],
                "max_in_flight_hours": 48,
                "states": STATES,
            }
        }
    )
    report = config.apply(Engine(config.rules(as_of=as_of)).run(parse_dataset(document)))
    assert report.status() == "pass"
    assert "transactions.idempotency_scope = ['account']" in report.policy
    assert "transactions.states.transitions.new = ['paid', 'void']" in report.policy
    assert json.loads(render_json(report))["policy"] == list(report.policy)
    for render in (render_terminal, render_markdown, render_html):
        assert "Policy in force" in render(report)
        assert "in_flight_hours = 48" in render(report).replace("\\", "")
    strict = parse_config({"transactions": {"max_in_flight_hours": 1, "states": STATES}})
    stale = Engine(strict.rules(as_of=as_of)).run(parse_dataset(document))
    assert "TG005" in {f.rule_id for f in stale.findings}


@pytest.mark.parametrize(
    ("transactions", "message"),
    [
        ({"idempotency_scope": ["color"]}, "unsupported idempotency scope"),
        ({"idempotency_scope": "account"}, "must be a list"),
        ({"max_in_flight_hours": 0}, "from 1 to 8784"),
        ({"max_in_flight_hours": True}, "from 1 to 8784"),
        ({"states": {"initial": ["new"]}}, "needs 'initial' and a 'transitions'"),
        ({"states": {**STATES, "initial": []}}, "needs 'initial' and a 'transitions'"),
        ({"states": {**STATES, "void": ["gone"]}}, "have no line in 'transitions'"),
        ({"states": {**STATES, "other": []}}, "unknown keys"),
        ({"typo": 1}, "unknown keys"),
        ("x", "must be a table"),
    ],
)
def test_invalid_policy_stops_the_audit(transactions, message):
    with pytest.raises(ConfigError, match=message):
        parse_config({"transactions": transactions})


def test_config_file_errors(tmp_path):
    with pytest.raises(ConfigError, match=r"cannot read none\.toml"):
        load_config_file(tmp_path / "none.toml")
    file = tmp_path / "c.toml"
    for content, message in (
        (b"a = ", "not valid TOML"),
        (b"\xff", "not valid TOML"),
        (b"a = 1", "c.toml: configuration: unknown keys"),
        (b"[suppressions]", "written as"),
    ):
        file.write_bytes(content)
        with pytest.raises(ConfigError, match=message):
            load_config_file(file)


def test_cli_with_config(tmp_path):
    def run(*args):
        out, err = io.StringIO(), io.StringIO()
        return main(list(args), out=out, err=err), out.getvalue(), err.getvalue()

    data, config = tmp_path / "books.json", tmp_path / "openfinguard.toml"
    data.write_text(json.dumps(BOOKS))
    config.write_text("")
    command = ("audit", "-i", str(data), "--config", str(config))
    assert run(*command)[0] == EXIT_FINDINGS
    lines = [
        f'[[suppressions]]\nfingerprint = "{f.fingerprint}"\nrule = "{f.rule_id}"\n'
        'reason = "r"\napproved_by = "a"\nexpires = 9999-12-31\n'
        for f in audit().findings
    ]
    config.write_text("\n".join(lines))
    code, out, _ = run(*command)
    assert code == EXIT_OK
    assert "Suppressed findings: 2" in out
    assert run(*command, "--max-findings-per-rule", "1")[0] == EXIT_OK
    data.write_text(json.dumps({**BOOKS, "accounts": [{}]}))
    assert run(*command, "--fail-on", "critical")[0] == EXIT_INCOMPLETE
    config.write_text("nope = 1")
    code, _, err = run(*command)
    assert (code, "unknown keys" in err) == (EXIT_USAGE, True)
    assert run(*command, "-o", str(config))[0] == EXIT_USAGE  # never overwrite the policy


def test_example_config():
    root = Path(__file__).parent.parent / "examples"
    report = Engine(default_rules()).run(load_dataset_file(root / "datasets" / "shop_csv"))
    after = load_config_file(root / "openfinguard.toml").apply(report, today=TODAY)
    assert [s.finding.rule_id for s in after.suppressed] == ["TG002"]
    assert after.status() == "fail"


def test_used_suppressions_are_not_listed_as_inactive():
    report = audit()
    first, _ = report.findings
    unused = entry(first, fingerprint="0" * 16)
    after = suppress(report, entry(first), unused)
    assert [s.finding for s in after.suppressed] == [first]
    assert [s.suppression.fingerprint for s in after.inactive_suppressions] == ["0" * 16]


def test_today_is_the_utc_date(monkeypatch):
    seen = []

    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            seen.append(tz)
            return datetime(2026, 1, 1, tzinfo=tz)

    monkeypatch.setattr("openfinguard.config.datetime", Clock)
    parse_config({}).apply(audit())
    assert seen == [UTC]


@pytest.mark.parametrize(
    ("document", "message"),
    [
        (
            {"suppressions": {}},
            "suppressions must be written as [[suppressions]] tables",
        ),
        ({"suppressions": ["x"]}, "suppressions[1] must be a table"),
        ({"transactions": []}, "[transactions] must be a table"),
        (
            {"transactions": {"idempotency_scope": [1]}},
            "transactions.idempotency_scope must be a list of non-empty strings",
        ),
        (
            {"transactions": {"max_in_flight_hours": 8785}},
            "transactions.max_in_flight_hours must be an integer from 1 to 8784",
        ),
        ({"transactions": {"states": 1}}, "[transactions.states] must be a table"),
        (
            {"transactions": {"states": {**STATES, "void": "x"}}},
            "[transactions.states].void must be a list of non-empty strings",
        ),
        (
            {"transactions": {"states": {"initial": ["new"], "transitions": {"new": " "}}}},
            "[transactions.states].transitions.new must be a list of non-empty strings",
        ),
        (
            {"transactions": {"states": {"initial": ["new"], "transitions": ["new"]}}},
            "[transactions.states] needs 'initial' and a 'transitions' table",
        ),
        (
            {"transactions": {"states": {"initial": ["new"], "transitions": {"new": ["b", "a"]}}}},
            "[transactions.states]: ['a', 'b'] have no line in 'transitions' "
            "(use [] for a final state)",
        ),
    ],
)
def test_messages_say_where_the_problem_is(document, message):
    with pytest.raises(ConfigError) as caught:
        parse_config(document)
    assert str(caught.value) == message


def test_smallest_state_machine_and_longest_wait():
    states = {"initial": ["new"], "transitions": {"new": []}}
    config = parse_config({"transactions": {"max_in_flight_hours": 8784, "states": states}})
    assert "transactions.states.void = []" in config.policy
    assert config.rule_options["max_in_flight"] == timedelta(days=366)


def test_engine_copies_what_the_report_must_show():
    report = Engine(default_rules()).run(Dataset(filters=("t: a = 1",)))
    assert report.filters == ("t: a = 1",)
    assert report.runs[1].status == "not_applicable"
    assert report.runs[1].rule["name"] == "Double entry"

    class Broken(Rule):
        id = "X"

        def describe(self):
            raise RuntimeError("boom")

    (run,) = Engine([Broken()]).run(Dataset.build()).runs
    assert (run.status, run.rule) == ("error", {})


ORPHAN_REFUND = {
    "transactions": [
        {
            "id": "R1",
            "kind": "refund",
            "amount": "5.00",
            "currency": "USD",
            "status": "settled",
            "account": "A",
        }
    ]
}


def test_orphan_refund_thresholds_and_suppression():
    report = audit(ORPHAN_REFUND)
    assert [(f.rule_id, f.severity) for f in report.findings] == [("TG006", Severity.MEDIUM)]
    assert report.status(Severity.LOW) == report.status(Severity.MEDIUM) == "fail"
    assert report.status(Severity.HIGH) == "pass"
    assert suppress(report, entry(report.findings[0])).status() == "pass"


def test_suppressed_orphan_refund_does_not_hide_an_unreadable_record():
    rows = [*ORPHAN_REFUND["transactions"], {"id": "R2", "kind": "refund", "amount": "ten"}]
    report = audit({"transactions": rows})
    [orphan] = [f for f in report.findings if f.rule_id == "TG006"]
    assert suppress(report, entry(orphan)).status(Severity.CRITICAL) == "incomplete"
