"""The validation engine: runs rules over a dataset and collects a report.

The engine never writes to the inspected data. Rule failures (exceptions) are
captured as :class:`RuleError` and mark the audit as *incomplete*. A rule
that reaches ``Limits.max_findings_per_rule`` also makes the audit incomplete
(fail-closed): findings past the limit were never seen, so neither "pass" nor
"fail at this threshold" can be stated. An incomplete audit must never be read
as a clean one.
"""

from __future__ import annotations

import os
import time
from collections import Counter
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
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
    disclaimer: str = field(
        default=(
            "OpenFinGuard reports automated integrity checks on the data it was given. "
            "It is not a financial audit, an accounting opinion or a regulatory certification."
        )
    )

    @property
    def complete(self) -> bool:
        """True only if every rule ran to the end and reported every finding."""
        return not self.incomplete_reasons

    @property
    def truncated(self) -> bool:
        return any(run.truncated for run in self.runs)

    @property
    def incomplete_reasons(self) -> tuple[str, ...]:
        """Why the audit is incomplete: ``rule_error`` and/or ``findings_truncated``."""
        reasons = []
        if self.errors:
            reasons.append("rule_error")
        if self.truncated:
            reasons.append("findings_truncated")
        return tuple(reasons)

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

    def _bounded(self, findings: Iterable[Finding]) -> tuple[list[Finding], bool]:
        cap = self.limits.max_findings_per_rule
        collected: list[Finding] = []
        iterator: Iterator[Finding] = iter(findings)
        for item in iterator:
            if len(collected) >= cap:
                return collected, True
            collected.append(item)
        return collected, False

    def run(self, dataset: Dataset) -> AuditReport:
        from openfinguard import __version__  # noqa: PLC0415 - avoids an import cycle

        if dataset.record_count > self.limits.max_records:
            raise ValueError(
                f"dataset has {dataset.record_count} records; limit is {self.limits.max_records}"
            )
        findings: list[Finding] = []
        runs: list[RuleRun] = []
        errors: list[RuleError] = []
        for rule in self.rules:
            start = time.perf_counter()
            try:
                if not rule.applies(dataset):
                    runs.append(RuleRun(rule.id, "not_applicable"))
                    continue
                produced, truncated = self._bounded(rule.check(dataset))
            except Exception as exc:
                errors.append(RuleError(rule.id, safe_error_message(exc)))
                runs.append(RuleRun(rule.id, "error", seconds=time.perf_counter() - start))
                continue
            findings.extend(produced)
            runs.append(
                RuleRun(
                    rule.id,
                    "failed" if produced else "passed",
                    findings=len(produced),
                    truncated=truncated,
                    seconds=time.perf_counter() - start,
                )
            )
        findings.sort(key=lambda f: (-f.severity, f.rule_id, f.subject))
        return AuditReport(
            tool_version=__version__,
            generated_at=_now(),
            dataset_source=dataset.source,
            dataset_fingerprint=dataset.fingerprint(),
            record_count=dataset.record_count,
            findings=tuple(findings),
            runs=tuple(runs),
            errors=tuple(errors),
        )
