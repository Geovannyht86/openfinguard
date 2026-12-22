"""AuditGuard: render audit reports as JSON, Markdown or terminal text."""

from __future__ import annotations

import json
from typing import Any

from openfinguard.engine import AuditReport
from openfinguard.findings import Severity

REPORT_SCHEMA = "openfinguard.report/v2"

_COLORS = {
    Severity.CRITICAL: "\033[1;31m",
    Severity.HIGH: "\033[31m",
    Severity.MEDIUM: "\033[33m",
    Severity.LOW: "\033[36m",
    Severity.INFO: "\033[2m",
}
_RESET = "\033[0m"


def status_of(report: AuditReport, fail_on: Severity) -> str:
    return report.status(fail_on)


def report_to_dict(report: AuditReport, fail_on: Severity = Severity.LOW) -> dict[str, Any]:
    return {
        "schema": REPORT_SCHEMA,
        "tool": {"name": "openfinguard", "version": report.tool_version},
        "generated_at": report.generated_at,
        "status": report.status(fail_on),
        "complete": not report.incomplete_reasons_at(fail_on),
        "incomplete_reasons": list(report.incomplete_reasons_at(fail_on)),
        "fail_on": fail_on.label,
        "dataset": {
            "source": report.dataset_source,
            "sha256": report.dataset_fingerprint,
            "records": report.record_count,
            "unreadable_records": report.unreadable_records,
            "currency_exponents": dict(sorted(report.currency_exponents.items())),
        },
        "summary": {
            "findings": len(report.findings),
            "by_severity": report.counts(),
            "rules_run": sum(1 for r in report.runs if r.status in {"passed", "failed"}),
            "rules_not_applicable": sorted(
                r.rule_id for r in report.runs if r.status == "not_applicable"
            ),
            "truncated_rules": sorted(r.rule_id for r in report.runs if r.truncated),
        },
        "errors": [{"rule_id": e.rule_id, "error": e.error} for e in report.errors],
        "rules": [
            {
                "rule_id": r.rule_id,
                "status": r.status,
                "findings": r.findings,
                "truncated": r.truncated,
            }
            for r in report.runs
        ],
        "findings": [f.to_dict() for f in report.findings],
        "disclaimer": report.disclaimer,
    }


def render_json(report: AuditReport, fail_on: Severity = Severity.LOW) -> str:
    return json.dumps(report_to_dict(report, fail_on), indent=2, ensure_ascii=False) + "\n"


def _md_escape(text: str) -> str:
    out = "".join(c if c.isprintable() or c.isspace() else "?" for c in text)
    out = out.replace("\\", "\\\\")
    for char in "|`*_[]<>":
        out = out.replace(char, "\\" + char)
    return " ".join(out.split())


def render_markdown(report: AuditReport, fail_on: Severity = Severity.LOW) -> str:
    data = report_to_dict(report, fail_on)
    lines = [
        "# OpenFinGuard audit report",
        "",
        f"- **Status:** {data['status'].upper()} (fail on: {fail_on.label} and above)",
        f"- **Tool version:** {report.tool_version}",
        f"- **Generated at:** {report.generated_at}",
        f"- **Dataset:** {_md_escape(report.dataset_source)} - {report.record_count} records",
        f"- **Dataset SHA-256:** `{report.dataset_fingerprint}`",
        "",
        "## Summary",
        "",
        "| Severity | Findings |",
        "|---|---:|",
    ]
    lines += [f"| {sev} | {count} |" for sev, count in data["summary"]["by_severity"].items()]
    lines += ["", f"Rules run: {data['summary']['rules_run']}."]
    if data["summary"]["rules_not_applicable"]:
        lines.append(
            "Not applicable (no data to inspect): "
            + ", ".join(data["summary"]["rules_not_applicable"])
            + "."
        )
    if data["summary"]["truncated_rules"]:
        lines.append(
            "**Truncated, audit incomplete** (finding limit reached; unseen findings may exist): "
            + ", ".join(data["summary"]["truncated_rules"])
            + "."
        )
    if report.errors:
        lines += ["", "## Errors (audit incomplete)", ""]
        lines += [f"- `{e.rule_id}`: {_md_escape(e.error)}" for e in report.errors]
    lines += ["", "## Findings", ""]
    if not report.findings:
        lines.append("No findings.")
    for f in report.findings:
        evidence = json.dumps(f.to_dict()["evidence"], indent=2, ensure_ascii=False)
        lines += [
            f"### {f.severity.label.upper()} {f.rule_id} - {_md_escape(f.subject)}",
            "",
            f"- **Module:** {f.module}",
            f"- **Finding:** {_md_escape(f.message)}",
            f"- **Recommendation:** {_md_escape(f.recommendation)}",
            f"- **Fingerprint:** `{f.fingerprint}`",
            "",
            "```json",
            evidence.replace("```", "'''"),
            "```",
            "",
        ]
    lines += ["---", "", f"_{report.disclaimer}_", ""]
    return "\n".join(lines)


def _sanitize_terminal(text: str) -> str:
    # Strip control characters from data so it cannot inject terminal escapes.
    return "".join(c if c.isprintable() else "?" for c in text)


def render_terminal(
    report: AuditReport, fail_on: Severity = Severity.LOW, *, color: bool = False
) -> str:
    def paint(sev: Severity, text: str) -> str:
        return f"{_COLORS[sev]}{text}{_RESET}" if color else text

    status = report.status(fail_on)
    source = _sanitize_terminal(report.dataset_source)
    out = [
        f"OpenFinGuard {report.tool_version} - audit of {source}",
        f"Records: {report.record_count}   SHA-256: {report.dataset_fingerprint[:16]}...",
        "",
    ]
    for f in report.findings:
        out.append(
            f"{paint(f.severity, f'[{f.severity.label.upper():8}]')} {f.rule_id} "
            f"{_sanitize_terminal(f.subject)}"
        )
        out.append(f"    {_sanitize_terminal(f.message)}")
        out.append(f"    -> {_sanitize_terminal(f.recommendation)}")
    for e in report.errors:
        out.append(f"[ERROR   ] {e.rule_id} {_sanitize_terminal(e.error)}")
    if report.findings or report.errors:
        out.append("")
    counts = ", ".join(f"{k}: {v}" for k, v in report.counts().items() if v)
    out.append(f"Findings: {len(report.findings)}" + (f" ({counts})" if counts else ""))
    if report.truncated:
        truncated = ", ".join(sorted(r.rule_id for r in report.runs if r.truncated))
        out.append(
            f"Audit incomplete: {truncated} hit the finding limit; unseen findings may exist."
        )
    out.append(f"Result: {status.upper()} (fail on {fail_on.label} and above)")
    out.append(report.disclaimer)
    return "\n".join(out) + "\n"
