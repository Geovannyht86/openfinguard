"""OpenFinGuard: verify the financial, accounting and transactional integrity of data.

The public API is re-exported here. The core has no runtime dependencies; the
PostgreSQL adapter needs the optional ``postgres`` extra (``psycopg``).

OpenFinGuard reports findings about data. It is not a financial audit, an
accounting certification or a regulatory certification.
"""

from openfinguard.engine import AuditReport, Engine, Limits, Rule, RuleError
from openfinguard.findings import Finding, Severity
from openfinguard.invariants import RecordInvariant, Violation, invariant
from openfinguard.loader import load_dataset_file, parse_dataset
from openfinguard.model import (
    Account,
    DataIssue,
    Dataset,
    JournalEntry,
    Posting,
    Transaction,
)
from openfinguard.registry import default_rules

__version__ = "0.2.0.dev0"

__all__ = [
    "Account",
    "AuditReport",
    "DataIssue",
    "Dataset",
    "Engine",
    "Finding",
    "JournalEntry",
    "Limits",
    "Posting",
    "RecordInvariant",
    "Rule",
    "RuleError",
    "Severity",
    "Transaction",
    "Violation",
    "__version__",
    "default_rules",
    "invariant",
    "load_dataset_file",
    "parse_dataset",
]
