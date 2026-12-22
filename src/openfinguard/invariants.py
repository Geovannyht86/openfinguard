"""InvariantGuard: an extensible engine for custom financial invariants.

Two ways to declare an invariant:

1. A function over the whole dataset, decorated with :func:`invariant`, that
   yields :class:`Violation` objects::

       @invariant("APP001", severity=Severity.HIGH, recommendation="...")
       def wallet_never_negative(ds):
           for row in ds.tables.get("wallets", ()):
               if Decimal(row["balance"]) < 0:
                   yield Violation(f"wallet:{row['id']}", "negative balance", {...})

2. A per-record predicate with :class:`RecordInvariant`::

       RecordInvariant("APP002", collection="transactions",
                       predicate=lambda tx: tx.currency == "USD",
                       message="only USD is supported")

Both produce ordinary :class:`~openfinguard.engine.Rule` objects, so they run in
the same engine, report and exit-code logic as the built-in guards.
"""

from __future__ import annotations

import importlib.util
import sys
from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from openfinguard.engine import Rule
from openfinguard.findings import Finding, Severity
from openfinguard.model import Dataset
from openfinguard.security import safe_error_message

MODULE = "InvariantGuard"

_BUILTIN_COLLECTIONS = ("accounts", "entries", "postings", "transactions")


@dataclass(frozen=True, slots=True)
class Violation:
    """One breach of an invariant, with the evidence that proves it."""

    subject: str
    message: str
    evidence: Mapping[str, Any] = field(default_factory=dict)
    severity: Severity | None = None


class FunctionInvariant(Rule):
    """A rule backed by a function ``(Dataset) -> Iterable[Violation]``."""

    module = MODULE

    def __init__(
        self,
        rule_id: str,
        func: Callable[[Dataset], Iterable[Violation]],
        *,
        name: str = "",
        severity: Severity = Severity.HIGH,
        description: str = "",
        recommendation: str = "",
        requires: tuple[str, ...] = (),
        requires_any: tuple[str, ...] = (),
    ) -> None:
        if not rule_id:
            raise ValueError("an invariant needs an id")
        # Instance attributes shadow the ClassVar defaults on purpose.
        self.id = rule_id  # type: ignore[misc]
        self.name = name or func.__name__  # type: ignore[misc]
        self.severity = severity  # type: ignore[misc]
        self.description = description or (func.__doc__ or "").strip()  # type: ignore[misc]
        self.recommendation = recommendation  # type: ignore[misc]
        self.requires = requires
        self.requires_any = requires_any
        self.func = func

    def applies(self, dataset: Dataset) -> bool:
        return all(_has_collection(dataset, name) for name in self.requires) and (
            not self.requires_any or any(_has_collection(dataset, n) for n in self.requires_any)
        )

    def check(self, dataset: Dataset) -> Iterator[Finding]:
        for violation in self.func(dataset):
            if not isinstance(violation, Violation):
                raise TypeError(
                    f"invariant {self.id} yielded {type(violation).__name__}, expected Violation"
                )
            yield self.finding(
                violation.subject,
                violation.message,
                violation.evidence,
                severity=violation.severity,
            )

    def __call__(self, dataset: Dataset) -> Iterable[Violation]:
        return self.func(dataset)


def invariant(
    rule_id: str,
    *,
    name: str = "",
    severity: Severity = Severity.HIGH,
    description: str = "",
    recommendation: str = "",
    requires: tuple[str, ...] = (),
    requires_any: tuple[str, ...] = (),
) -> Callable[[Callable[[Dataset], Iterable[Violation]]], FunctionInvariant]:
    """Decorator that turns a generator function into a rule.

    ``requires`` lists the collections (``"transactions"``) or extra tables
    (``"loans"``) the invariant needs; without them it is reported as not
    applicable rather than silently passing. ``requires_any`` is the same but one
    of the names is enough.
    """

    def wrap(func: Callable[[Dataset], Iterable[Violation]]) -> FunctionInvariant:
        return FunctionInvariant(
            rule_id,
            func,
            name=name,
            severity=severity,
            description=description,
            recommendation=recommendation,
            requires=requires,
            requires_any=requires_any,
        )

    return wrap


def _has_collection(dataset: Dataset, name: str) -> bool:
    if name in _BUILTIN_COLLECTIONS:
        return bool(getattr(dataset, name))
    return bool(dataset.tables.get(name))


def _records(dataset: Dataset, name: str) -> Iterable[Any]:
    if name in _BUILTIN_COLLECTIONS:
        records: Iterable[Any] = getattr(dataset, name)
        return records
    return dataset.tables.get(name, ())


def _record_id(record: Any, index: int) -> str:
    if isinstance(record, Mapping):
        value = record.get("id")
    else:
        value = getattr(record, "id", None) or getattr(record, "code", None)
    return str(value) if value is not None else f"#{index}"


class RecordInvariant(Rule):
    """A predicate that must hold for every record of a collection."""

    module = MODULE

    def __init__(
        self,
        rule_id: str,
        *,
        collection: str,
        predicate: Callable[[Any], bool],
        message: str,
        name: str = "",
        severity: Severity = Severity.HIGH,
        description: str = "",
        recommendation: str = "",
        evidence: Callable[[Any], Mapping[str, Any]] | None = None,
    ) -> None:
        if not rule_id:
            raise ValueError("an invariant needs an id")
        self.id = rule_id  # type: ignore[misc]
        self.name = name or rule_id  # type: ignore[misc]
        self.severity = severity  # type: ignore[misc]
        self.description = description or message  # type: ignore[misc]
        self.recommendation = recommendation  # type: ignore[misc]
        self.collection = collection
        self.predicate = predicate
        self.message = message
        self.evidence_fn = evidence

    def applies(self, dataset: Dataset) -> bool:
        return _has_collection(dataset, self.collection)

    def check(self, dataset: Dataset) -> Iterator[Finding]:
        for index, record in enumerate(_records(dataset, self.collection)):
            if not self.predicate(record):
                record_id = _record_id(record, index)
                evidence: dict[str, Any] = {"collection": self.collection, "record_id": record_id}
                if self.evidence_fn is not None:
                    evidence.update(self.evidence_fn(record))
                yield self.finding(
                    f"{self.collection}:{record_id}",
                    f"{self.message} ({self.collection} {record_id}).",
                    evidence,
                )


def load_invariant_file(path: str | Path) -> list[Rule]:
    """Import a Python file and collect every :class:`Rule` instance it defines.

    This executes the file: only load invariant files you trust, exactly as
    you would only run test files you trust.
    """
    file = Path(path)
    if not file.is_file() or file.suffix != ".py":
        raise ValueError(f"invariant file must be an existing .py file: {file}")
    module_name = f"_openfinguard_user_invariants_{abs(hash(file.resolve()))}"
    spec = importlib.util.spec_from_file_location(module_name, file)
    if spec is None or spec.loader is None:  # pragma: no cover - defensive
        raise ValueError(f"cannot import {file}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    try:
        spec.loader.exec_module(module)
    except (Exception, SystemExit) as exc:  # sys.exit() here must not end the audit as a success
        raise ValueError(f"cannot load {file.name}: {safe_error_message(exc)}") from exc
    finally:
        sys.modules.pop(module_name, None)
    # By identity: a rule bound to two names, or also listed in RULES, is one rule.
    found: dict[int, Rule] = {}
    for value in vars(module).values():
        for item in value if isinstance(value, list | tuple) else (value,):
            if isinstance(item, Rule):
                found.setdefault(id(item), item)
    rules = list(found.values())
    forgotten = [
        name
        for name, value in vars(module).items()
        if isinstance(value, type)
        and issubclass(value, Rule)
        and value.__module__ == module_name
        and value.id
        and not any(isinstance(rule, value) for rule in rules)
    ]
    if forgotten:
        raise ValueError(
            f"{file.name} defines rule classes that are never instantiated, so they would not "
            f"run: {', '.join(forgotten)}. Add e.g. RULES = [{forgotten[0]}()]"
        )
    if not rules:
        raise ValueError(f"{file} defines no invariants (no Rule instances at module level)")
    return rules
