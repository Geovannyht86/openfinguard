"""AuditGuard: render audit reports as JSON, Markdown or terminal text (see also html_report)."""

from __future__ import annotations

import itertools
import json
import re
from collections import Counter
from collections.abc import Mapping
from typing import Any

from openfinguard.engine import AuditReport, Suppression
from openfinguard.findings import Finding, Severity
from openfinguard.i18n import LABELS, localize, localize_rule

REPORT_SCHEMA = "openfinguard.report/v2"

_COLORS = {
    Severity.CRITICAL: "\033[1;31m",
    Severity.HIGH: "\033[31m",
    Severity.MEDIUM: "\033[33m",
    Severity.LOW: "\033[36m",
    Severity.INFO: "\033[2m",
}
_STATUS_COLORS = {"pass": "\033[1;32m", "fail": "\033[1;31m", "incomplete": "\033[1;33m"}
_RESET = "\033[0m"


def status_of(report: AuditReport, fail_on: Severity) -> str:
    return report.status(fail_on)


def _truncated_rules(report: AuditReport) -> list[str]:
    return sorted(r.rule_id for r in report.runs if r.truncated)


def notes_of(report: AuditReport, t: Mapping[str, str]) -> list[tuple[str, str]]:
    """Facts about the input and the policy that change how the result should be read."""
    notes = []
    if report.filters:
        notes.append((t["filters"], "; ".join(report.filters)))
    if report.policy:
        notes.append((t["policy"], "; ".join(report.policy)))
    if report.suppressed:
        notes.append((t["suppressed"], str(len(report.suppressed))))
    if report.inactive_suppressions:
        stale = [
            f"{s.suppression.rule} {s.suppression.fingerprint} ({t[s.why]})"
            for s in report.inactive_suppressions
        ]
        notes.append((t["inactive_suppressions"], ", ".join(stale)))
    if report.currency_exponents:
        pairs = sorted(report.currency_exponents.items())
        notes.append((t["overrides"], ", ".join(f"{k} = {v}" for k, v in pairs)))
    if report.ignored_fields:
        notes.append((t["ignored_fields"], ", ".join(report.ignored_fields)))
    return notes


def _disclaimer(report: AuditReport, lang: str) -> str:
    return report.disclaimer if lang == "en" else LABELS[lang]["disclaimer"]


def _finding_dict(finding: Finding, lang: str) -> dict[str, Any]:
    message, recommendation = localize(finding, lang)
    return {**finding.to_dict(), "message": message, "recommendation": recommendation}


def _suppression_dict(s: Suppression) -> dict[str, str]:
    return {
        "rule": s.rule,
        "fingerprint": s.fingerprint,
        "reason": s.reason,
        "approved_by": s.approved_by,
        "expires": s.expires.isoformat(),
    }


def suppression_text(s: Suppression, t: Mapping[str, str]) -> str:
    return f"{s.reason} ({t['approved_by']} {s.approved_by}, {t['until']} {s.expires})"


def report_to_dict(
    report: AuditReport, fail_on: Severity = Severity.LOW, *, lang: str = "en"
) -> dict[str, Any]:
    """The JSON report. ``lang`` changes only messages, recommendations and the disclaimer."""
    return {
        "schema": REPORT_SCHEMA,
        "tool": {"name": "openfinguard", "version": report.tool_version},
        "generated_at": report.generated_at,
        "language": lang,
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
            "ignored_fields": list(report.ignored_fields),
            "filters": list(report.filters),
        },
        "policy": list(report.policy),
        "summary": {
            "findings": len(report.findings),
            "suppressed": len(report.suppressed),
            "by_severity": report.counts(),
            "rules_run": sum(1 for r in report.runs if r.status in {"passed", "failed"}),
            "rules_not_applicable": sorted(
                r.rule_id for r in report.runs if r.status == "not_applicable"
            ),
            "truncated_rules": _truncated_rules(report),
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
        "findings": [_finding_dict(f, lang) for f in report.findings],
        "suppressed_findings": [
            {**_finding_dict(s.finding, lang), "suppression": _suppression_dict(s.suppression)}
            for s in report.suppressed
        ],
        "inactive_suppressions": [
            {**_suppression_dict(s.suppression), "why": s.why} for s in report.inactive_suppressions
        ],
        "disclaimer": _disclaimer(report, lang),
    }


def render_json(report: AuditReport, fail_on: Severity = Severity.LOW, *, lang: str = "en") -> str:
    return (
        json.dumps(report_to_dict(report, fail_on, lang=lang), indent=2, ensure_ascii=False) + "\n"
    )


def _md_escape(text: str) -> str:
    out = "".join(c if c.isprintable() or c.isspace() else "?" for c in text)
    out = out.replace("\\", "\\\\").replace("&", "&amp;")
    for char in "|`*_[]<>~":
        out = out.replace(char, "\\" + char)
    return " ".join(out.split())


def _fence(text: str) -> str:
    """A code fence longer than any run of backticks in ``text``, so data cannot close it."""
    longest = max((len(run) for run in re.findall(r"`+", text)), default=0)
    return "`" * max(3, longest + 1)


def render_markdown(
    report: AuditReport, fail_on: Severity = Severity.LOW, *, lang: str = "en"
) -> str:
    t = LABELS[lang]
    data = report_to_dict(report, fail_on, lang=lang)
    summary = data["summary"]
    lines = [
        f"# {t['markdown_title']}",
        "",
        f"- **{t['status']}:** {t[f'status_{data["status"]}']} "
        f"({t['fail_on'].lower()} {t[fail_on.label].lower()} {t['and_above']})",
        f"- **{t['tool_version']}:** {report.tool_version}",
        f"- **{t['generated_at']}:** {report.generated_at}",
        f"- **{t['dataset']}:** {_md_escape(report.dataset_source)}",
        f"- **{t['records']}:** {report.record_count}",
        f"- **{t['unreadable_records']}:** {report.unreadable_records}",
        f"- **SHA-256:** `{report.dataset_fingerprint}`",
        *(f"- **{label}:** {_md_escape(value)}" for label, value in notes_of(report, t)),
        *(
            f"- **{t['status_incomplete']}:** {t[f'reason_{r}']}"
            for r in data["incomplete_reasons"]
        ),
        "",
        f"## {t['summary']}",
        "",
        f"| {t['severity']} | {t['findings']} |",
        "|---|---:|",
    ]
    lines += [f"| {t[sev]} | {count} |" for sev, count in summary["by_severity"].items()]
    lines += ["", f"{t['rules_run']}: {summary['rules_run']}."]
    if summary["rules_not_applicable"]:
        lines.append(f"{t['not_applicable']}: {', '.join(summary['rules_not_applicable'])}.")
    if summary["truncated_rules"]:
        lines.append(f"**{t['truncated']}:** {', '.join(summary['truncated_rules'])}.")
    if report.errors:
        lines += ["", f"## {t['errors']}", ""]
        lines += [f"- `{e.rule_id}`: {_md_escape(e.error)}" for e in report.errors]
    lines += ["", f"## {t['findings']}", ""]
    if not report.findings:
        lines.append(t["no_findings"])
    for f in data["findings"]:
        evidence = json.dumps(f["evidence"], indent=2, ensure_ascii=False)
        fence = _fence(evidence)
        lines += [
            f"### {t[f['severity']].upper()} {f['rule_id']} - {_md_escape(f['subject'])}",
            "",
            f"- **{t['module']}:** {f['module']}",
            f"- **{t['message']}:** {_md_escape(f['message'])}",
            f"- **{t['recommendation']}:** {_md_escape(f['recommendation'])}",
            f"- **{t['fingerprint']}:** `{f['fingerprint']}`",
            "",
            f"{fence}json",
            evidence,
            fence,
            "",
        ]
    if report.suppressed:
        lines += [f"## {t['suppressed']}", ""]
        lines += [
            f"- `{s.finding.rule_id}` `{s.finding.fingerprint}` "
            f"{_md_escape(localize(s.finding, lang)[0])} "
            f"**{_md_escape(suppression_text(s.suppression, t))}**"
            for s in report.suppressed
        ]
        lines.append("")
    lines += ["---", "", f"_{data['disclaimer']}_", ""]
    return "\n".join(lines)


def _sanitize_terminal(text: str) -> str:
    # Strip control characters from data so it cannot inject terminal escapes.
    return "".join(c if c.isprintable() else "?" for c in text)


def render_terminal(
    report: AuditReport,
    fail_on: Severity = Severity.LOW,
    *,
    color: bool = False,
    lang: str = "en",
) -> str:
    """Findings grouped by rule, then a summary: the verdict is the last thing on screen."""
    t = LABELS[lang]

    def paint(code: str, text: str) -> str:
        return f"{code}{text}{_RESET}" if color else text

    status = report.status(fail_on)
    out = [
        f"OpenFinGuard {report.tool_version} - {t['audit_of']} "
        f"{_sanitize_terminal(report.dataset_source)}",
        f"{t['records']}: {report.record_count}   SHA-256: {report.dataset_fingerprint[:16]}...",
        "",
    ]
    names = {r.rule_id: localize_rule(r.rule, lang)["name"] for r in report.runs if r.rule}
    localized = [(f, *localize(f, lang)) for f in report.findings]
    # Findings arrive sorted by severity and rule, so each group is contiguous.
    for (severity, rule_id, advice), group in itertools.groupby(
        localized, key=lambda item: (item[0].severity, item[0].rule_id, item[2])
    ):
        members = list(group)
        label = paint(_COLORS[severity], f"[{t[severity.label].upper():8}]")
        out.append(f"{label} {rule_id} {names.get(rule_id, '')} ({len(members)})")
        for finding, message, _ in members:
            out.append(f"  {_sanitize_terminal(finding.subject)}")
            out.append(f"      {_sanitize_terminal(message)}")
        if advice:
            out.append(f"  -> {_sanitize_terminal(advice)}")
        out.append("")
    if report.suppressed:
        out.append(f"{t['suppressed']}:")
    for s in report.suppressed:
        out.append(f"  {s.finding.rule_id} {_sanitize_terminal(s.finding.subject)}")
        out.append(f"      {_sanitize_terminal(localize(s.finding, lang)[0])}")
        out.append(f"      {_sanitize_terminal(suppression_text(s.suppression, t))}")
    if report.suppressed:
        out.append("")
    for e in report.errors:
        out.append(f"[{t['error'].upper():8}] {e.rule_id} {_sanitize_terminal(e.error)}")
    if report.errors:
        out.append("")

    counts = {s: n for s, n in report.counts().items() if n}
    width = max((len(t[s]) for s in counts), default=0)
    out.append(f"{t['findings']}: {len(report.findings)}")
    for name, count in counts.items():
        label = paint(_COLORS[Severity.parse(name)], f"{t[name]:{width}}")
        out.append(f"  {label}  {count:>5}")
    by_status = Counter(r.status for r in report.runs)
    out.append(
        f"{t['rules']}: "
        + ", ".join(
            f"{by_status[s]} {t[s].lower()}"
            for s in ("passed", "failed", "error", "not_applicable")
            if by_status[s]
        )
    )
    if report.unreadable_records:
        out.append(f"{t['unreadable_records']}: {report.unreadable_records}")
    for label, value in notes_of(report, t):
        out.append(f"{label}: {_sanitize_terminal(value)}")
    if report.truncated:
        out.append(f"{t['truncated']}: {', '.join(_truncated_rules(report))}")
    verdict = paint(_STATUS_COLORS[status], t[f"status_{status}"])
    out.append(
        f"{t['result']}: {verdict} ({t['fail_on'].lower()} {t[fail_on.label].lower()} "
        f"{t['and_above']})"
    )
    out += [f"  {t[f'reason_{reason}']}" for reason in report.incomplete_reasons_at(fail_on)]
    out.append(_disclaimer(report, lang))
    return "\n".join(out) + "\n"
