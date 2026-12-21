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


def report():
    return Engine([Evil(), Crash()]).run(Dataset.build(source="test"))


def test_json_report_structure():
    data = json.loads(render_json(report()))
    assert data["schema"] == "openfinguard.report/v1"
    assert data["status"] == "incomplete"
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
    clean = Engine([]).run(Dataset.build())
    assert report_to_dict(clean)["status"] == "pass"
    failing = Engine([Evil()]).run(Dataset.build())
    assert report_to_dict(failing)["status"] == "fail"


def test_markdown_escapes_data():
    md = render_markdown(report())
    assert "acct\\|\\`x\\`" in md
    assert "msg with \\| pipe and newline" in md
    assert "## Errors (audit incomplete)" in md
    # A ``` in the evidence cannot close the code fence early.
    body = md.split("```json", 1)[1].split("```", 1)[0]
    assert "'''" in body
    assert "not a financial audit" in md


def test_markdown_for_clean_report():
    md = render_markdown(Engine([]).run(Dataset.build()))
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

    text = render_terminal(Engine([Many()], Limits(max_findings_per_rule=2)).run(Dataset.build()))
    assert "finding limit" in text
