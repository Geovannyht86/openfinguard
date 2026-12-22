"""SARIF 2.1.0: the parts that viewers require, and no hidden incomplete audit."""

import io
import json
from datetime import date

from openfinguard import Dataset, Engine, Rule, default_rules, parse_dataset
from openfinguard.cli import EXIT_FINDINGS, main
from openfinguard.config import apply_suppressions
from openfinguard.demo import DEMO_AS_OF, defective_document
from openfinguard.engine import Suppression
from openfinguard.sarif import render_sarif


def sarif(report, **options):
    (run,) = json.loads(render_sarif(report, **options))["runs"]
    return run


def test_every_finding_is_a_result():
    report = Engine(default_rules(as_of=DEMO_AS_OF)).run(parse_dataset(defective_document()))
    run = sarif(report, artifact="exports/my books.json")
    assert len(run["results"]) == len(report.findings) == 47
    ids = {r["id"] for r in run["tool"]["driver"]["rules"]}
    for result, finding in zip(run["results"], report.findings, strict=True):
        assert result["ruleId"] in ids
        assert result["message"]["text"].startswith(finding.message)
        assert result["partialFingerprints"] == {"openfinguard/v1": finding.fingerprint}
        assert result["properties"]["evidence"] == finding.to_dict()["evidence"]
        (location,) = result["locations"]
        assert location["physicalLocation"]["artifactLocation"]["uri"] == "exports/my%20books.json"
        assert location["logicalLocations"][0]["fullyQualifiedName"] == finding.subject
    assert {r["level"] for r in run["results"]} == {"error", "warning"}
    assert run["invocations"][0] == {
        "executionSuccessful": True,
        "exitCode": 1,
        "toolExecutionNotifications": [],
    }
    assert "está descuadrado" in render_sarif(report, lang="es")


def test_incomplete_audit_is_not_a_successful_execution():
    class Crash(Rule):
        id = "X-1"

        def check(self, dataset):
            raise RuntimeError("boom password=hunter2")

    run = sarif(Engine([Crash()]).run(Dataset.build()))
    invocation = run["invocations"][0]
    assert (invocation["executionSuccessful"], invocation["exitCode"]) == (False, 3)
    texts = [n["message"]["text"] for n in invocation["toolExecutionNotifications"]]
    assert texts[0] == "RuntimeError: boom password=***"
    assert "stopped with an error" in texts[1]
    assert run["properties"]["status"] == "incomplete"
    assert run["tool"]["driver"]["rules"][0]["shortDescription"]["text"] == "X-1"


def test_suppressed_findings_are_marked_not_removed():
    report = Engine(default_rules()).run(parse_dataset({"transactions": [{"id": "T"}]}))
    (finding,) = report.findings
    accepted = Suppression(finding.fingerprint, finding.rule_id, "why", "who", date.max)
    run = sarif(apply_suppressions(report, (accepted,)))
    (result,) = run["results"]
    assert result["suppressions"] == [
        {"kind": "external", "status": "accepted", "justification": "why (who, 9999-12-31)"}
    ]
    assert run["invocations"][0]["exitCode"] == 0


def test_cli(tmp_path):
    defective_file = tmp_path / "d.json"
    defective_file.write_text(json.dumps(defective_document()))
    out = io.StringIO()
    code = main(["audit", "-i", str(defective_file), "--format", "sarif"], out=out)
    assert code == EXIT_FINDINGS
    log = json.loads(out.getvalue())
    assert log["version"] == "2.1.0"
    out = io.StringIO()
    assert main(["demo", "--format", "sarif"], out=out, err=io.StringIO()) == 0
    assert "demo%3Adefective" in out.getvalue()


def test_file_names_that_are_not_text():
    report = Engine(default_rules()).run(parse_dataset({"transactions": [{"id": "T"}]}))
    (result,) = sarif(report, artifact="\udcff.json")["results"]
    uri = result["locations"][0]["physicalLocation"]["artifactLocation"]["uri"]
    assert uri == "%3F.json"
