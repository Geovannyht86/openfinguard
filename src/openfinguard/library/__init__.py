"""Ready-made invariant packs built on InvariantGuard.

Each pack only runs when its tables are present in the dataset (otherwise its
rules are reported as *not applicable*):

* :mod:`~openfinguard.library.loans` - tables ``loans`` and ``loan_payments``.
* :mod:`~openfinguard.library.wallets` - tables ``wallets`` and ``wallet_movements``.
* :mod:`~openfinguard.library.accounting` - typed chart of accounts plus postings.
"""

from openfinguard.engine import Rule
from openfinguard.library import accounting, loans, wallets


def library_rules() -> list[Rule]:
    return [*loans.RULES, *wallets.RULES, *accounting.RULES]


__all__ = ["accounting", "library_rules", "loans", "wallets"]
