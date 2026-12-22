import io
import json
from pathlib import Path

import pytest

from openfinguard import __version__
from openfinguard.cli import EXIT_FINDINGS, EXIT_INCOMPLETE, EXIT_OK, EXIT_USAGE, main
from openfinguard.demo import clean_document, defective_document

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


def cli(*args):
    out, err = io.StringIO(), io.StringIO()
    code = main(list(args), out=out, err=err)
    return code, out.getvalue(), err.getvalue()


@pytest.fixture
def clean_file(tmp_path):
    file = tmp_path / "clean.json"
    file.write_text(json.dumps(clean_document()))
    return file


@pytest.fixture
def defective_file(tmp_path):
    file = tmp_path / "defective.json"
    file.write_text(json.dumps(defective_document()))
    return file


def test_version(capsys):
    assert main(["--version"]) == EXIT_OK
    assert capsys.readouterr().out.strip() == f"openfinguard {__version__}"


def test_help(capsys):
    assert main(["--help"]) == EXIT_OK
    assert "audit" in capsys.readouterr().out


def test_no_command_prints_help_and_fails():
    code, out, _ = cli()
    assert code == EXIT_USAGE
    assert "usage" in out


def test_unknown_option_is_usage_error(capsys):
    assert main(["audit", "--bogus"]) == EXIT_USAGE


def test_audit_clean_passes(clean_file):
    code, out, _ = cli("audit", "--input", str(clean_file))
    assert code == EXIT_OK, out
    assert "Result: PASS" in out


def test_audit_defective_fails_with_findings(defective_file):
    code, out, _ = cli(
        "audit",
        "--input",
        str(defective_file),
        "--format",
        "json",
        "--as-of",
        "2026-01-15T12:00:00+00:00",
    )
    assert code == EXIT_FINDINGS
    data = json.loads(out)
    assert data["status"] == "fail"
    assert data["summary"]["findings"] == 47


def test_fail_on_threshold(defective_file):
    # The demo has an unreadable transaction: without one, medium findings pass at "high".
    doc = json.loads(defective_file.read_text())
    doc["transactions"] = [t for t in doc["transactions"] if t["amount"] != "abc"]
    readable = defective_file.with_name("readable.json")
    readable.write_text(json.dumps(doc))
    code, _, _ = cli("audit", "-i", str(readable), "--rules", "LG005", "--fail-on", "high")
    assert code == EXIT_OK  # LG005 findings are medium
    code, _, _ = cli("audit", "-i", str(defective_file), "--rules", "LG005", "--fail-on", "high")
    assert code == EXIT_INCOMPLETE
    code, _, _ = cli("audit", "-i", str(defective_file), "--rules", "LG005", "--fail-on", "medium")
    assert code == EXIT_FINDINGS


def test_rule_selection(defective_file):
    _, out, _ = cli("audit", "-i", str(defective_file), "--rules", "TG001", "--format", "json")
    assert {f["rule_id"] for f in json.loads(out)["findings"]} == {"TG001"}
    _, out, _ = cli(
        "audit", "-i", str(defective_file), "--exclude", "LG,TG,DQ,LN,WL,AC", "--format", "json"
    )
    assert json.loads(out)["findings"] == []


def test_output_file_and_markdown(defective_file, tmp_path):
    target = tmp_path / "report.md"
    code, out, _ = cli(
        "audit", "-i", str(defective_file), "--format", "markdown", "-o", str(target)
    )
    assert code == EXIT_FINDINGS
    assert out == ""
    assert target.read_text().startswith("# OpenFinGuard audit report")


def test_custom_invariants(clean_file, tmp_path):
    rules = tmp_path / "rules.py"
    rules.write_text(
        "from openfinguard import RecordInvariant\n"
        "small = RecordInvariant('X100', collection='transactions',\n"
        "    predicate=lambda t: t.amount is None or t.amount < 50, message='too big')\n"
    )
    code, out, _ = cli(
        "audit",
        "-i",
        str(clean_file),
        "--invariants",
        str(rules),
        "--rules",
        "X100",
        "--format",
        "json",
    )
    assert code == EXIT_FINDINGS
    assert {f["subject"] for f in json.loads(out)["findings"]} == {
        "transactions:T1",
        "transactions:T3",
    }


def test_crashing_invariant_exits_incomplete(clean_file, tmp_path):
    rules = tmp_path / "rules.py"
    rules.write_text(
        "from openfinguard import invariant\n"
        "@invariant('X200')\n"
        "def boom(ds):\n"
        "    raise RuntimeError('broken rule')\n"
    )
    code, out, _ = cli("audit", "-i", str(clean_file), "--invariants", str(rules))
    assert code == EXIT_INCOMPLETE
    assert "INCOMPLETE" in out


@pytest.mark.parametrize(
    "args",
    [
        ["audit", "-i", "does-not-exist.json"],
        ["audit", "-i", "x.json", "--fail-on", "urgent"],
        ["audit", "-i", "x.json", "--as-of", "soon"],
        ["audit", "-i", "x.json", "--rules", "NOPE"],
        ["audit", "-i", "x.json", "--max-records", "0"],
        ["validate", "does-not-exist.json"],
    ],
)
def test_usage_errors(args, clean_file):
    args = [str(clean_file) if a == "x.json" else a for a in args]
    code, _, err = cli(*args)
    assert code == EXIT_USAGE
    assert err.startswith("openfinguard: error:")
    assert "Traceback" not in err


def test_validate(clean_file, tmp_path):
    code, out, _ = cli("validate", str(clean_file))
    assert code == EXIT_OK
    assert "Valid." in out
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"transactions": [{"id": "T1", "amount": "1,0"}, {"amount": "1"}]}))
    code, out, _ = cli("validate", str(bad), "--format", "json")
    assert code == EXIT_FINDINGS
    data = json.loads(out)
    assert data["valid"] is False
    assert [i["field"] for i in data["issues"]] == ["amount", "id"]
    code, out, _ = cli("validate", str(bad))
    assert "INVALID transactions T1" in out


@pytest.mark.parametrize("fmt", ["terminal", "json", "markdown"])
def test_rules_listing(fmt):
    code, out, _ = cli("rules", "--format", fmt)
    assert code == EXIT_OK
    for rule_id in ("LG001", "LG007", "TG006", "LN001", "WL003", "AC002", "DQ001"):
        assert rule_id in out


def test_demo_self_check_passes(tmp_path):
    target = tmp_path / "demo.json"
    code, out, err = cli("demo", "--format", "json", "--write-dataset", str(target))
    assert code == EXIT_OK, err
    assert "47/47 planted defects detected" in err
    assert "PASSED" in err
    assert json.loads(out)["summary"]["findings"] == 47
    assert json.loads(target.read_text())["transactions"]


def test_demo_clean():
    code, out, _ = cli("demo", "--dataset", "clean", "--no-color")
    assert code == EXIT_OK
    assert "Result: PASS" in out


def test_demo_self_check_fails_when_detection_breaks(monkeypatch):
    from openfinguard import demo

    monkeypatch.setitem(demo.EXPECTED_FINDINGS, ("LG002", "entry:NOPE"), "never planted")
    code, _, err = cli("demo", "--format", "json")
    assert code == EXIT_INCOMPLETE
    assert "missed: LG002 entry:NOPE" in err


def test_examples_are_runnable():
    code, _, err = cli("validate", str(EXAMPLES / "datasets" / "ecommerce_payments.json"))
    assert code == EXIT_OK, err
    code, out, _ = cli(
        "audit", "-i", str(EXAMPLES / "datasets" / "ecommerce_payments.json"), "--format", "json"
    )
    assert code == EXIT_FINDINGS
    assert json.loads(out)["findings"]


def test_terminal_color_only_on_tty(clean_file, monkeypatch):
    class TTY(io.StringIO):
        def isatty(self):
            return True

    out = TTY()
    monkeypatch.delenv("NO_COLOR", raising=False)
    main(["demo"], out=out, err=io.StringIO())
    assert "\x1b[" in out.getvalue()
    out = TTY()
    monkeypatch.setenv("NO_COLOR", "1")
    main(["demo"], out=out, err=io.StringIO())
    assert "\x1b[" not in out.getvalue()


def test_internal_errors_are_reported_without_traceback(monkeypatch, clean_file):
    import openfinguard.cli as cli_module

    def boom(*a, **k):
        raise RuntimeError("secret password=abc123 leaked?")

    monkeypatch.setattr(cli_module, "load_dataset_file", boom)
    code, _, err = cli("audit", "-i", str(clean_file))
    assert code == EXIT_INCOMPLETE
    assert "abc123" not in err
    assert "internal error" in err


# OFG-002-01: a rule that hits --max-findings-per-rule makes the audit incomplete.


def _max_findings_per_rule(defective_file):
    _, out, _ = cli("audit", "-i", str(defective_file), "--format", "json")
    data = json.loads(out)
    assert data["complete"] is True
    return max(r["findings"] for r in data["rules"])


@pytest.mark.parametrize("fail_on", ["info", "low", "medium", "high", "critical"])
def test_truncated_audit_exits_incomplete_at_every_threshold(defective_file, fail_on):
    code, out, _ = cli(
        "audit", "-i", str(defective_file), "--format", "json",
        "--max-findings-per-rule", "1", "--fail-on", fail_on,
    )  # fmt: skip
    data = json.loads(out)
    assert code == EXIT_INCOMPLETE
    assert data["status"] == "incomplete"
    assert data["complete"] is False
    assert data["incomplete_reasons"] == ["findings_truncated"]
    assert data["summary"]["truncated_rules"]


def test_truncated_audit_with_only_low_visible_findings_does_not_pass(defective_file):
    # Before OFG-002 a truncated audit filtered at "critical" could exit 0.
    code, out, _ = cli(
        "audit", "-i", str(defective_file), "--max-findings-per-rule", "1", "--fail-on", "critical"
    )
    assert code == EXIT_INCOMPLETE
    assert "Result: INCOMPLETE" in out
    assert "Result: PASS" not in out


def test_cap_equal_to_largest_rule_is_complete(defective_file):
    cap = _max_findings_per_rule(defective_file)
    code, out, _ = cli(
        "audit", "-i", str(defective_file), "--format", "json",
        "--max-findings-per-rule", str(cap),
    )  # fmt: skip
    assert code == EXIT_FINDINGS
    assert json.loads(out)["complete"] is True
    code, _, _ = cli("audit", "-i", str(defective_file), "--max-findings-per-rule", str(cap - 1))
    assert code == EXIT_INCOMPLETE


def test_clean_audit_with_tiny_cap_still_passes(clean_file):
    code, out, _ = cli("audit", "-i", str(clean_file), "--max-findings-per-rule", "1")
    assert code == EXIT_OK, out


def test_html_report_in_spanish(defective_file, tmp_path):
    target = tmp_path / "informe.html"
    code, out, _ = cli(
        "audit", "-i", str(defective_file), "--format", "html", "--lang", "es", "-o", str(target)
    )
    assert (code, out) == (EXIT_FINDINGS, "")
    text = target.read_text(encoding="utf-8")
    assert text.startswith("<!DOCTYPE html>")
    assert "NO APROBADA" in text


def test_rules_in_spanish():
    code, out, _ = cli("rules", "--lang", "es", "--format", "markdown")
    assert code == EXIT_OK
    assert out.startswith("| Regla | Módulo | Severidad | Nombre | Qué revisa |")
    assert "| LG001 | LedgerGuard | high | Partida doble |" in out


def test_validate_reports_names_nothing_reads(tmp_path):
    data = tmp_path / "d.json"
    data.write_text(
        json.dumps(
            {
                "transactions": [{"id": "T1", "idempotancy_key": "K"}],
                "tables": {"wallets": [], "invoices": []},
            }
        )
    )
    code, out, _ = cli("validate", str(data))
    assert code == EXIT_OK
    assert "field 'transactions.idempotancy_key' is not used by any check" in out
    assert "no built-in rule reads table 'invoices'" in out
    assert "reads table 'wallets'" not in out
    _, out, _ = cli("validate", str(data), "--format", "json")
    payload = json.loads(out)
    assert payload["ignored_fields"] == ["transactions.idempotancy_key"]
    assert payload["tables_without_built_in_rules"] == ["invoices"]
    _, out, _ = cli("audit", "-i", str(data))
    assert "Fields not used by any check: transactions.idempotancy_key" in out


def test_terminal_groups_findings_and_ends_with_the_verdict(defective_file):
    _, out, _ = cli("audit", "-i", str(defective_file), "--rules", "LG002")
    assert out.count("never edit posted lines in place") == 1
    assert "[CRITICAL] LG002 Balanced entry (2)" in out
    assert "  Critical      2" in out
    assert out.splitlines()[-2] == "Result: FAIL (fails on low and above)"


def test_progress_only_for_people(clean_file):
    class Terminal(io.StringIO):
        def isatty(self):
            return True

    err = Terminal()
    assert main(["audit", "-i", str(clean_file)], out=io.StringIO(), err=err) == EXIT_OK
    assert "checking 1/26 DQ001" in err.getvalue()
    assert err.getvalue().endswith("\r\033[K")
    _, _, quiet = cli("audit", "-i", str(clean_file))
    assert quiet == ""


@pytest.mark.parametrize("command", [["--help"], ["audit", "--help"]])
def test_help_has_examples(command, capsys):
    assert main(command) == EXIT_OK
    out = capsys.readouterr().out
    assert "examples:\n  openfinguard " in out
