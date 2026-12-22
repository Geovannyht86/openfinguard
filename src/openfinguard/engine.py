"""The validation engine: runs rules over a dataset and collects a report.

The engine never writes to the inspected data. Rule failures (exceptions) are
captured as :class:`RuleError` and mark the audit as *incomplete*. So does an
audit in which no rule had anything to check, or whose unreadable records
nobody reported. A rule that reaches ``Limits.max_findings_per_rule`` also
makes the audit incomplete (fail-closed): findings past the limit were never
seen, so neither "pass" nor "fail at this threshold" can be stated. An
incomplete audit must never be read as a clean one.
"""

from __future__ import annotations

import os
import time
from collections import Counter
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from typing import Any, ClassVar

from openfinguard.findings import Finding, Severity
from openfinguard.model import Dataset
from openfinguard.security import safe_error_message


@dataclass(frozen=True, slots=True)
class Limits:
    """Resource limits that protect the auditing process itself."""

    max_records: int = 5_000_000
    max_findings_per_rule: int = 1_000
    max_input_bytes: int = 256 * 1024 * 1024
    max_field_length: int = 512
    statement_timeout_ms: int = 60_000

    def __post_init__(self) -> None:
        for name in (
            "max_records",
            "max_findings_per_rule",
            "max_input_bytes",
            "max_field_length",
            "statement_timeout_ms",
        ):
            if getattr(self, name) <= 0:
                raise ValueError(f"{name} must be positive")


class Rule:
    """Base class for every check.

    Subclasses set the class attributes and implement :meth:`check`, yielding
    :class:`Finding` objects (use :meth:`finding` to build them).
    """

    id: ClassVar[str] = ""
    name: ClassVar[str] = ""
    module: ClassVar[str] = ""
    severity: ClassVar[Severity] = Severity.HIGH
    description: ClassVar[str] = ""
    recommendation: ClassVar[str] = ""

    def applies(self, dataset: Dataset) -> bool:
        """Return False when the dataset has nothing this rule can inspect."""
        return True

    def check(self, dataset: Dataset) -> Iterable[Finding]:
        raise NotImplementedError

    def finding(
        self,
        subject: str,
        message: str,
        evidence: Mapping[str, Any] | None = None,
        *,
        severity: Severity | None = None,
        recommendation: str | None = None,
    ) -> Finding:
        return Finding(
            rule_id=self.id,
            severity=self.severity if severity is None else severity,
            subject=subject,
            message=message,
            recommendation=self.recommendation if recommendation is None else recommendation,
            evidence=dict(evidence or {}),
            module=self.module,
        )

    def describe(self) -> dict[str, str]:
        return {
            "id": self.id,
            "name": self.name,
            "module": self.module,
            "severity": self.severity.label,
            "description": self.description,
            "recommendation": self.recommendation,
        }


@dataclass(frozen=True, slots=True)
class RuleError:
    """A rule that crashed. The audit is incomplete when any of these exist."""

    rule_id: str
    error: str


@dataclass(frozen=True, slots=True)
class RuleRun:
    rule_id: str
    status: str  # "passed", "failed", "not_applicable", "error"
    findings: int = 0
    truncated: bool = False
    seconds: float = 0.0
    #: ``Rule.describe()``, so a report can explain what was checked.
    rule: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class Suppression:
    """An accepted finding: who accepted it, why, and the last day it is accepted."""

    fingerprint: str
    rule: str
    reason: str
    approved_by: str
    expires: date


@dataclass(frozen=True, slots=True)
class SuppressedFinding:
    finding: Finding
    suppression: Suppression


@dataclass(frozen=True, slots=True)
class InactiveSuppression:
    suppression: Suppression
    why: str  # "expired" or "unmatched"


@dataclass(frozen=True, slots=True)
class AuditReport:
    """Result of one audit run."""

    tool_version: str
    generated_at: str
    dataset_source: str
    dataset_fingerprint: str
    record_count: int
    findings: tuple[Finding, ...]
    runs: tuple[RuleRun, ...]
    errors: tuple[RuleError, ...] = ()
    #: Input records excluded because they could not be read (see rule ``DQ001``).
    unreadable_records: int = 0
    #: Minor-unit overrides supplied with the data: they relax or tighten LG005/TG007.
    currency_exponents: Mapping[str, int] = field(default_factory=dict)
    #: Input fields nothing reads, as ``collection.field``: often a mistyped name.
    ignored_fields: tuple[str, ...] = ()
    #: Row filters used to read the data: anything outside them was not audited.
    filters: tuple[str, ...] = ()
    #: Business policy that replaced the defaults (see :mod:`openfinguard.config`).
    policy: tuple[str, ...] = ()
    #: Findings accepted until a date. They do not count for the verdict.
    suppressed: tuple[SuppressedFinding, ...] = ()
    inactive_suppressions: tuple[InactiveSuppression, ...] = ()
    disclaimer: str = field(
        default=(
            "OpenFinGuard reports automated integrity checks on the data it was given. "
            "It is not a financial audit, an accounting opinion or a regulatory certification."
        )
    )

    @property
    def complete(self) -> bool:
        """True only if something was checked and every rule reported every finding."""
        return not self.incomplete_reasons

    @property
    def truncated(self) -> bool:
        return any(run.truncated for run in self.runs)

    @property
    def incomplete_reasons(self) -> tuple[str, ...]:
        """Why the audit is incomplete at any threshold.

        ``rule_error``, ``findings_truncated``, ``nothing_checked`` (no rule had data
        to inspect) and ``unreadable_records`` (records were excluded and ``DQ001``,
        the rule that reports them, did not run).
        """
        reasons = []
        if self.errors:
            reasons.append("rule_error")
        if self.truncated:
            reasons.append("findings_truncated")
        evaluated = {run.rule_id for run in self.runs if run.status != "not_applicable"}
        if not evaluated:
            reasons.append("nothing_checked")
        if self.unreadable_records and "DQ001" not in evaluated:
            reasons.append("unreadable_records")
        return tuple(reasons)

    def incomplete_reasons_at(self, fail_on: Severity) -> tuple[str, ...]:
        """Reasons that prevent a verdict at this threshold.

        Unreadable records were never checked, so an audit that has them can fail but
        cannot pass, even if ``fail_on`` is above the severity of ``DQ001``.
        """
        reasons = [r for r in self.incomplete_reasons if r != "unreadable_records"]
        if self.unreadable_records and not self.fails(fail_on):
            reasons.append("unreadable_records")
        return tuple(reasons)

    def status(self, fail_on: Severity = Severity.LOW) -> str:
        """The verdict at this threshold: ``incomplete``, ``fail`` or ``pass``."""
        if self.incomplete_reasons_at(fail_on):
            return "incomplete"
        return "fail" if self.fails(fail_on) else "pass"

    def counts(self) -> dict[str, int]:
        counter = Counter(f.severity.label for f in self.findings)
        return {s.label: counter.get(s.label, 0) for s in sorted(Severity, reverse=True)}

    def max_severity(self) -> Severity | None:
        return max((f.severity for f in self.findings), default=None)

    def fails(self, threshold: Severity) -> bool:
        """True if any finding is at or above ``threshold``."""
        worst = self.max_severity()
        return worst is not None and worst >= threshold


def _now() -> str:
    # Honour SOURCE_DATE_EPOCH so reports can be byte-for-byte reproducible.
    epoch = os.environ.get("SOURCE_DATE_EPOCH")
    if epoch and epoch.isdigit():
        moment = datetime.fromtimestamp(int(epoch), tz=UTC)
    else:
        moment = datetime.now(tz=UTC)
    return moment.replace(microsecond=0).isoformat()


def _check_finding(item: object) -> None:
    """Reject, inside the rule's error handling, what a report could not show later."""
    if not isinstance(item, Finding):
        raise TypeError(f"a rule must yield Finding objects, got {type(item).__name__}")
    if not isinstance(item.severity, Severity):
        raise TypeError(f"severity must be a Severity, got {type(item.severity).__name__}")
    for name in ("subject", "message", "recommendation"):
        if not isinstance(getattr(item, name), str):
            raise TypeError(f"finding {name} must be a string")
    _ = item.fingerprint  # raises if the evidence cannot be serialised


class Engine:
    """Runs a set of rules over a dataset."""

    def __init__(self, rules: Sequence[Rule], limits: Limits | None = None) -> None:
        ids = [rule.id for rule in rules]
        duplicates = sorted(i for i, n in Counter(ids).items() if n > 1)
        if duplicates:
            raise ValueError(f"duplicate rule ids: {', '.join(duplicates)}")
        missing = [type(rule).__name__ for rule in rules if not rule.id]
        if missing:
            raise ValueError(f"rules without an id: {', '.join(missing)}")
        self.rules: tuple[Rule, ...] = tuple(rules)
        self.limits = limits or Limits()

    def _collect(self, findings: Iterable[Finding], collected: list[Finding]) -> bool:
        """Append findings to ``collected``; True if the limit cut the rule short."""
        for item in findings:
            if len(collected) >= self.limits.max_findings_per_rule:
                return True
            _check_finding(item)
            collected.append(item)
        return False

    def run(
        self, dataset: Dataset, *, progress: Callable[[int, int, str], None] | None = None
    ) -> AuditReport:
        """Audit ``dataset``. ``progress(position, total, rule_id)`` is called before each rule."""
        from openfinguard import __version__  # noqa: PLC0415 - avoids an import cycle

        if dataset.record_count > self.limits.max_records:
            raise ValueError(
                f"dataset has {dataset.record_count} records; limit is {self.limits.max_records}"
            )
        # Hashed before any rule runs, so it identifies the data as it was given.
        dataset_fingerprint = dataset.fingerprint()
        findings: list[Finding] = []
        runs: list[RuleRun] = []
        errors: list[RuleError] = []
        for position, rule in enumerate(self.rules, start=1):
            if progress is not None:
                progress(position, len(self.rules), rule.id)
            start = time.perf_counter()
            described: dict[str, str] = {}
            produced: list[Finding] = []
            truncated = False
            failed = False
            try:
                described = rule.describe()
                if not rule.applies(dataset):
                    runs.append(RuleRun(rule.id, "not_applicable", rule=described))
                    continue
                truncated = self._collect(rule.check(dataset), produced)
            except (Exception, SystemExit) as exc:  # a rule must not end the process
                errors.append(RuleError(rule.id, safe_error_message(exc)))
                failed = True
            # Findings reported before a crash are real: keep them.
            findings.extend(produced)
            runs.append(
                RuleRun(
                    rule.id,
                    "error" if failed else "failed" if produced else "passed",
                    findings=len(produced),
                    truncated=truncated,
                    seconds=time.perf_counter() - start,
                    rule=described,
                )
            )
        findings.sort(key=lambda f: (-f.severity, f.rule_id, f.subject))
        return AuditReport(
            tool_version=__version__,
            generated_at=_now(),
            dataset_source=dataset.source,
            dataset_fingerprint=dataset_fingerprint,
            record_count=dataset.record_count,
            findings=tuple(findings),
            runs=tuple(runs),
            errors=tuple(errors),
            unreadable_records=len(dataset.issues),
            currency_exponents=dict(dataset.currency_exponents),
            ignored_fields=dataset.ignored_fields,
            filters=dataset.filters,
        )
