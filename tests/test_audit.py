import json

from openfinguard import Dataset, Engine, Rule, Severity
from openfinguard.audit import render_json, render_markdown, render_terminal, report_to_dict


class Evil(Rule):
    id = "T-EVIL"
    name = "evil"
    module = "Test"

    def check(self, dataset):
        yield self.finding(
            "acct|`x`\x1b[2J",
            "msg with | pipe\nand newline \x1b[31m",
            {"amount": "1.00", "note": "```"},
            severity=Severity.CRITICAL,
        )


class Crash(Rule):
    id = "T-CRASH"

    def check(self, dataset):
        raise RuntimeError("db down")


class Quiet(Rule):
    id = "T-QUIET"

    def check(self, dataset):
        return []


def report():
    return Engine([Evil(), Crash()]).run(Dataset.build(source="test"))


def test_json_report_structure():
    data = json.loads(render_json(report()))
    assert data["schema"] == "openfinguard.report/v2"
    assert data["status"] == "incomplete"
    assert data["complete"] is False
    assert data["incomplete_reasons"] == ["rule_error"]
    assert data["summary"]["by_severity"]["critical"] == 1
    finding = data["findings"][0]
    assert set(finding) == {
        "fingerprint",
        "rule_id",
        "module",
        "severity",
        "subject",
        "message",
        "evidence",
        "recommendation",
    }
    assert finding["evidence"] == {"amount": "1.00", "note": "```"}
    assert data["errors"] == [{"rule_id": "T-CRASH", "error": "RuntimeError: db down"}]
    assert "not a financial audit" in data["disclaimer"]


def test_status_values():
    clean = Engine([Quiet()]).run(Dataset.build())
    assert report_to_dict(clean)["status"] == "pass"
    assert report_to_dict(clean)["complete"] is True
    assert report_to_dict(clean)["incomplete_reasons"] == []
    failing = Engine([Evil()]).run(Dataset.build())
    assert report_to_dict(failing)["status"] == "fail"


def test_markdown_escapes_data():
    md = render_markdown(report())
    assert "acct\\|\\`x\\`" in md
    assert "msg with \\| pipe and newline" in md
    assert "## Errors" in md
    # The fence is longer than the ``` in the evidence, which stays exactly as it was.
    body = md.split("````json\n", 1)[1].split("\n````\n", 1)[0]
    assert json.loads(body) == {"amount": "1.00", "note": "```"}
    assert "not a financial audit" in md


def test_markdown_for_clean_report():
    md = render_markdown(Engine([Quiet()]).run(Dataset.build()))
    assert "No findings." in md
    assert "**Status:** PASS" in md


def test_terminal_strips_control_characters():
    text = render_terminal(report())
    assert "\x1b" not in text
    assert "Result: INCOMPLETE" in text
    colored = render_terminal(report(), color=True)
    assert "\x1b[1;31m" in colored


def test_terminal_mentions_truncation():
    from openfinguard import Limits

    class Many(Rule):
        id = "T-MANY"

        def check(self, dataset):
            yield from (self.finding(str(i), "m") for i in range(5))

    report = Engine([Many()], Limits(max_findings_per_rule=2)).run(Dataset.build())
    text = render_terminal(report, Severity.CRITICAL)
    assert "Truncated: T-MANY" in text
    assert "unseen findings may exist" in text
    assert "Result: INCOMPLETE" in text
    md = render_markdown(report, Severity.CRITICAL)
    assert "**Status:** INCOMPLETE" in md
    assert "**Truncated:** T-MANY." in md
    assert "unseen findings may exist" in md
    data = report_to_dict(report, Severity.CRITICAL)
    assert data["status"] == "incomplete"
    assert data["complete"] is False
    assert data["incomplete_reasons"] == ["findings_truncated"]
    assert data["summary"]["truncated_rules"] == ["T-MANY"]
    assert data["rules"] == [
        {"rule_id": "T-MANY", "status": "failed", "findings": 2, "truncated": True}
    ]
