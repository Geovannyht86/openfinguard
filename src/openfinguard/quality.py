"""DQ001: records that could not be loaded are findings, not silent drops."""

from __future__ import annotations

from collections.abc import Iterator

from openfinguard.engine import Rule
from openfinguard.findings import Finding, Severity
from openfinguard.model import Dataset


class DataQualityRule(Rule):
    id = "DQ001"
    name = "Unreadable record"
    module = "Core"
    severity = Severity.HIGH
    description = (
        "Every input record can be read: required fields are present and amounts are exact "
        "decimals. Records that fail are excluded from the other checks and reported here."
    )
    recommendation = (
        "Fix the record at the source. Until then, results of other rules may be affected "
        "by the excluded record."
    )

    def applies(self, dataset: Dataset) -> bool:
        # Rows of extra tables are validated by the invariants that read them, not here.
        return bool(
            dataset.issues
            or dataset.accounts
            or dataset.entries
            or dataset.postings
            or dataset.transactions
        )

    def check(self, dataset: Dataset) -> Iterator[Finding]:
        for issue in dataset.issues:
            label = issue.record_id if issue.record_id is not None else f"#{issue.index}"
            yield self.finding(
                f"{issue.collection}:{label}",
                f"{issue.collection} record {label}: field '{issue.field}' {issue.problem}.",
                {
                    "collection": issue.collection,
                    "index": issue.index,
                    "record_id": issue.record_id,
                    "field": issue.field,
                    "problem": issue.problem,
                },
            )
