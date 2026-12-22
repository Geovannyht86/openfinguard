"""SARIF 2.1.0 output, for code-scanning tools and dashboards that already read it.

SARIF has no verdict: an incomplete audit is reported with ``executionSuccessful: false``
and a notification per reason, but many viewers do not show them. Gate on the exit code.
"""

from __future__ import annotations

import json
from typing import Any
from urllib.parse import quote

from openfinguard.engine import AuditReport
from openfinguard.findings import Finding, Severity
from openfinguard.i18n import LABELS, localize, localize_rule

_SCHEMA = "https://docs.oasis-open.org/sarif/sarif/v2.1.0/os/schemas/sarif-schema-2.1.0.json"
_LEVELS = {
    Severity.CRITICAL: "error",
    Severity.HIGH: "error",
    Severity.MEDIUM: "warning",
    Severity.LOW: "note",
    Severity.INFO: "note",
}
_EXIT_CODES = {"pass": 0, "fail": 1, "incomplete": 3}


def _result(finding: Finding, uri: str, lang: str) -> dict[str, Any]:
    message, recommendation = localize(finding, lang)
    data = finding.to_dict()
    text = f"{message} {recommendation}".strip()
    return {
        "ruleId": finding.rule_id,
        "level": _LEVELS[finding.severity],
        "message": {"text": text or finding.rule_id},
        "locations": [
            {
                # Records have no line number; viewers such as GitHub require a file.
                "physicalLocation": {
                    "artifactLocation": {"uri": uri},
                    "region": {"startLine": 1},
                },
                "logicalLocations": [{"fullyQualifiedName": finding.subject, "kind": "resource"}],
            }
        ],
        "partialFingerprints": {"openfinguard/v1": finding.fingerprint},
        "properties": {"severity": data["severity"], "evidence": data["evidence"]},
    }


def render_sarif(
    report: AuditReport,
    fail_on: Severity = Severity.LOW,
    *,
    lang: str = "en",
    artifact: str | None = None,
) -> str:
    """``artifact`` is the path of the audited file, relative to the repository root."""
    t = LABELS[lang]
    uri = quote((artifact or report.dataset_source).replace("\\", "/"), safe="/", errors="replace")
    rules = []
    for run in report.runs:
        rule = localize_rule(run.rule, lang) if run.rule else {}
        text = rule.get("description") or rule.get("name") or run.rule_id
        described: dict[str, Any] = {
            "id": run.rule_id,
            "shortDescription": {"text": rule.get("name") or run.rule_id},
            "fullDescription": {"text": text},
            "help": {"text": rule.get("recommendation") or text},
            "properties": {"module": rule.get("module", ""), "status": run.status},
        }
        if rule.get("severity"):
            level = _LEVELS[Severity.parse(rule["severity"])]
            described["defaultConfiguration"] = {"level": level}
        rules.append(described)
    results = [_result(f, uri, lang) for f in report.findings]
    for s in report.suppressed:
        reason = f"{s.suppression.reason} ({s.suppression.approved_by}, {s.suppression.expires})"
        accepted = {"kind": "external", "status": "accepted", "justification": reason}
        results.append({**_result(s.finding, uri, lang), "suppressions": [accepted]})
    reasons = report.incomplete_reasons_at(fail_on)
    notifications: list[dict[str, Any]] = [
        {
            "level": "error",
            "message": {"text": e.error},
            "associatedRule": {"id": e.rule_id},
        }
        for e in report.errors
    ]
    notifications += [{"level": "error", "message": {"text": t[f"reason_{r}"]}} for r in reasons]
    status = report.status(fail_on)
    log = {
        "$schema": _SCHEMA,
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "OpenFinGuard",
                        "semanticVersion": report.tool_version.replace(".dev", "-dev."),
                        "informationUri": "https://github.com/Geovannyht86/openfinguard",
                        "rules": rules,
                    }
                },
                "invocations": [
                    {
                        "executionSuccessful": not reasons,
                        "exitCode": _EXIT_CODES[status],
                        "toolExecutionNotifications": notifications,
                    }
                ],
                "results": results,
                "properties": {
                    "status": status,
                    "dataset_sha256": report.dataset_fingerprint,
                    "disclaimer": t["disclaimer"] if lang != "en" else report.disclaimer,
                },
            }
        ],
    }
    return json.dumps(log, indent=2, ensure_ascii=False) + "\n"
