"""Audit configuration: business policy and suppressions, from one reviewable TOML file.

Everything set here narrows or relaxes a check, so everything set here is printed in the
report. The file cannot contain code.
"""

from __future__ import annotations

import dataclasses
import re
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

from openfinguard.engine import (
    AuditReport,
    InactiveSuppression,
    Rule,
    SuppressedFinding,
    Suppression,
)
from openfinguard.registry import default_rules
from openfinguard.transaction import StateMachine

_FINGERPRINT = re.compile(r"[0-9a-f]{16}")
_STATE_SETS = ("initial", "refundable", "void", "in_flight")


class ConfigError(ValueError):
    """The configuration file is invalid. Nothing was audited."""


@dataclass(frozen=True, slots=True)
class AuditConfig:
    #: Keyword arguments for :func:`default_rules`.
    rule_options: Mapping[str, Any] = field(default_factory=dict)
    suppressions: tuple[Suppression, ...] = ()
    #: The policy in force, one line per setting, for the report.
    policy: tuple[str, ...] = ()

    def rules(self, *, as_of: datetime | None = None) -> list[Rule]:
        return default_rules(as_of=as_of, **self.rule_options)

    def apply(self, report: AuditReport, *, today: date | None = None) -> AuditReport:
        """Record the policy in ``report`` and set aside its suppressed findings."""
        report = dataclasses.replace(report, policy=self.policy)
        return apply_suppressions(report, self.suppressions, today=today)


def apply_suppressions(
    report: AuditReport, suppressions: tuple[Suppression, ...], *, today: date | None = None
) -> AuditReport:
    """Move findings with a valid suppression to ``report.suppressed``.

    Only findings are touched: rule errors, truncation and unreadable records still make
    the audit incomplete. A suppression that expired, or that matches nothing, has no
    effect and is listed in ``report.inactive_suppressions``.
    """
    # The real clock, not SOURCE_DATE_EPOCH: a build setting must not revive a suppression.
    today = today or datetime.now(tz=UTC).date()
    valid = {(s.rule, s.fingerprint): s for s in suppressions if today <= s.expires}
    kept, suppressed = [], []
    for finding in report.findings:
        match = valid.get((finding.rule_id, finding.fingerprint))
        if match is None:
            kept.append(finding)
        else:
            suppressed.append(SuppressedFinding(finding, match))
    used = {id(s.suppression) for s in suppressed}
    return dataclasses.replace(
        report,
        findings=tuple(kept),
        suppressed=(*report.suppressed, *suppressed),
        inactive_suppressions=tuple(
            InactiveSuppression(s, "unmatched" if today <= s.expires else "expired")
            for s in suppressions
            if id(s) not in used
        ),
    )


def _only(raw: object, allowed: set[str], where: str) -> Mapping[str, Any]:
    if not isinstance(raw, Mapping):
        raise ConfigError(f"{where} must be a table")
    unknown = set(raw) - allowed
    if unknown:
        raise ConfigError(f"{where}: unknown keys {sorted(unknown)}; allowed: {sorted(allowed)}")
    return raw


def _names(raw: object, where: str) -> list[str]:
    if not isinstance(raw, list) or not all(isinstance(v, str) and v.strip() for v in raw):
        raise ConfigError(f"{where} must be a list of non-empty strings")
    return raw


def _suppression(raw: object, where: str) -> Suppression:
    keys = {"fingerprint", "rule", "reason", "approved_by", "expires"}
    entry = _only(raw, keys, where)
    if missing := keys - set(entry):
        raise ConfigError(f"{where}: missing {sorted(missing)}")
    texts = {k: entry[k] for k in keys - {"expires"}}
    for key, value in texts.items():
        if not isinstance(value, str) or not value.strip():
            raise ConfigError(f"{where}.{key} must be a non-empty string")
    if not _FINGERPRINT.fullmatch(texts["fingerprint"]):
        raise ConfigError(f"{where}.fingerprint must be the 16 hex digits shown in the report")
    if texts["rule"] == "DQ001":
        raise ConfigError(f"{where}: DQ001 cannot be suppressed; those records were never checked")
    expires = entry["expires"]
    if type(expires) is not date:  # a datetime is also a date
        raise ConfigError(f"{where}.expires must be a date without quotes, like 2027-03-31")
    return Suppression(expires=expires, **texts)


def _state_machine(raw: object) -> StateMachine:
    where = "[transactions.states]"
    table = _only(raw, {"transitions", *_STATE_SETS}, where)
    transitions = table.get("transitions")
    if not isinstance(transitions, Mapping) or not transitions or not table.get("initial"):
        raise ConfigError(f"{where} needs 'initial' and a 'transitions' table")
    moves = {
        state: frozenset(_names(targets, f"{where}.transitions.{state}"))
        for state, targets in transitions.items()
    }
    sets = {key: frozenset(_names(table.get(key, []), f"{where}.{key}")) for key in _STATE_SETS}
    named = frozenset().union(*moves.values(), *sets.values())
    if undefined := sorted(named - set(moves)):
        raise ConfigError(
            f"{where}: {undefined} have no line in 'transitions' (use [] for a final state)"
        )
    return StateMachine(transitions=moves, **sets)


def parse_config(document: Mapping[str, Any]) -> AuditConfig:
    """Validate a decoded configuration document."""
    _only(document, {"transactions", "suppressions"}, "configuration")
    options: dict[str, Any] = {}
    policy: list[str] = []

    transactions = _only(
        document.get("transactions", {}),
        {"idempotency_scope", "max_in_flight_hours", "states"},
        "[transactions]",
    )
    if "idempotency_scope" in transactions:
        scope = tuple(_names(transactions["idempotency_scope"], "transactions.idempotency_scope"))
        options["idempotency_scope"] = scope
        policy.append(f"transactions.idempotency_scope = {list(scope)}")
    if "max_in_flight_hours" in transactions:
        hours = transactions["max_in_flight_hours"]
        if type(hours) is not int or not 0 < hours <= 24 * 366:
            raise ConfigError("transactions.max_in_flight_hours must be an integer from 1 to 8784")
        options["max_in_flight"] = timedelta(hours=hours)
        policy.append(f"transactions.max_in_flight_hours = {hours}")
    if "states" in transactions:
        machine = _state_machine(transactions["states"])
        options["machine"] = machine
        for key in _STATE_SETS:
            policy.append(f"transactions.states.{key} = {sorted(getattr(machine, key))}")
        for state, targets in sorted(machine.transitions.items()):
            policy.append(f"transactions.states.transitions.{state} = {sorted(targets)}")

    raw = document.get("suppressions", [])
    if not isinstance(raw, list):
        raise ConfigError("suppressions must be written as [[suppressions]] tables")
    suppressions = tuple(_suppression(s, f"suppressions[{i}]") for i, s in enumerate(raw, 1))
    seen: set[tuple[str, str]] = set()
    for s in suppressions:
        if (s.rule, s.fingerprint) in seen:
            raise ConfigError(f"{s.rule} {s.fingerprint} is suppressed twice")
        seen.add((s.rule, s.fingerprint))

    config = AuditConfig(options, suppressions, tuple(policy))
    try:
        config.rules()
    except ValueError as exc:
        raise ConfigError(str(exc)) from None
    return config


def load_config_file(path: str | Path) -> AuditConfig:
    file = Path(path)
    try:
        with file.open("rb") as handle:
            document = tomllib.load(handle)
    except OSError as exc:
        raise ConfigError(f"cannot read {file.name}: {exc.strerror}") from None
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as exc:
        raise ConfigError(f"{file.name} is not valid TOML: {exc}") from None
    try:
        return parse_config(document)
    except ConfigError as exc:
        raise ConfigError(f"{file.name}: {exc}") from None
