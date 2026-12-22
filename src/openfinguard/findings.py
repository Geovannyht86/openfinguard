"""Findings: what a rule reports, with evidence that can be reproduced."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import IntEnum
from typing import Any


class Severity(IntEnum):
    """Ordered severity. Compare with ``>=``: ``Severity.HIGH >= Severity.LOW``."""

    INFO = 0
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4

    @classmethod
    def parse(cls, text: str) -> Severity:
        try:
            return cls[text.strip().upper()]
        except KeyError:
            names = ", ".join(s.name.lower() for s in cls)
            raise ValueError(f"unknown severity {text!r}; expected one of: {names}") from None

    @property
    def label(self) -> str:
        return self.name.lower()


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), default=str, allow_nan=False)


@dataclass(frozen=True, slots=True)
class Finding:
    """A single integrity problem.

    ``evidence`` holds the exact values the rule used to decide (amounts are
    decimal strings), so anyone can re-check the finding against the source.
    """

    rule_id: str
    severity: Severity
    subject: str
    message: str
    recommendation: str
    evidence: Mapping[str, Any] = field(default_factory=dict)
    module: str = ""

    @property
    def fingerprint(self) -> str:
        """Stable id: same rule, subject and evidence give the same fingerprint."""
        payload = _canonical([self.rule_id, self.subject, dict(self.evidence)])
        return hashlib.sha256(payload.encode()).hexdigest()[:16]

    def to_dict(self) -> dict[str, Any]:
        return {
            "fingerprint": self.fingerprint,
            "rule_id": self.rule_id,
            "module": self.module,
            "severity": self.severity.label,
            "subject": self.subject,
            "message": self.message,
            "evidence": json.loads(_canonical(dict(self.evidence))),
            "recommendation": self.recommendation,
        }
