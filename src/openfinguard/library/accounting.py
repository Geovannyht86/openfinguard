"""Generic accounting invariants over a typed chart of accounts.

Needs ``accounts`` with ``type`` in {asset, liability, equity, income, expense}
and the ledger postings.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterator
from decimal import Decimal

from openfinguard.findings import Severity
from openfinguard.invariants import FunctionInvariant, Violation, invariant
from openfinguard.model import Dataset
from openfinguard.money import ZERO, exact_sub, exact_sum, fmt

ACCOUNT_TYPES = ("asset", "liability", "equity", "income", "expense")
_DEBIT_NORMAL = {"asset", "expense"}


def _balances(ds: Dataset) -> dict[tuple[str, str], Decimal]:
    """Net debit-minus-credit balance per (account, currency)."""
    parts: dict[tuple[str, str], list[Decimal]] = defaultdict(list)
    for p in ds.postings:
        parts[(p.account, p.currency)].extend([p.debit, p.credit.copy_negate()])
    return {key: exact_sum(values) for key, values in parts.items()}


@invariant(
    "AC001",
    name="Accounting equation",
    severity=Severity.CRITICAL,
    description=(
        "Per currency: assets + expenses = liabilities + equity + income (in debit/credit "
        "terms), and every posted account has a known type."
    ),
    recommendation="Classify every account and locate the entries that break the equation.",
    requires=("accounts", "postings"),
)
def accounting_equation(ds: Dataset) -> Iterator[Violation]:
    types = {a.code: a.type for a in ds.accounts}
    debit_side: dict[str, list[Decimal]] = defaultdict(list)
    credit_side: dict[str, list[Decimal]] = defaultdict(list)
    untyped: set[str] = set()
    for (account, currency), balance in sorted(_balances(ds).items()):
        kind = types.get(account)
        if kind not in ACCOUNT_TYPES:
            untyped.add(account)
            continue
        if kind in _DEBIT_NORMAL:
            debit_side[currency].append(balance)
        else:
            credit_side[currency].append(balance.copy_negate())
    for account in sorted(untyped):
        yield Violation(
            f"account:{account}",
            f"Account {account} has postings but no valid type",
            {"account": account, "type": types.get(account), "allowed": list(ACCOUNT_TYPES)},
            Severity.HIGH,
        )
    for currency in sorted(set(debit_side) | set(credit_side)):
        left = exact_sum(debit_side[currency])
        right = exact_sum(credit_side[currency])
        if left != right:
            yield Violation(
                f"ledger:{currency}",
                f"Accounting equation fails in {currency}: {fmt(left)} != {fmt(right)}",
                {
                    "currency": currency,
                    "assets_plus_expenses": fmt(left),
                    "liabilities_equity_income": fmt(right),
                    "difference": fmt(exact_sub(left, right)),
                },
            )


@invariant(
    "AC002",
    name="Normal balance",
    severity=Severity.MEDIUM,
    description=(
        "Accounts carry their normal balance: assets and expenses are not net credit, "
        "liabilities, equity and income are not net debit (contra accounts are exempt)."
    ),
    recommendation="Review the account: a wrong-side balance often means a misposted entry.",
    requires=("accounts", "postings"),
)
def normal_balance(ds: Dataset) -> Iterator[Violation]:
    accounts = {a.code: a for a in ds.accounts}
    for (code, currency), balance in sorted(_balances(ds).items()):
        account = accounts.get(code)
        if account is None or account.contra or account.type not in ACCOUNT_TYPES:
            continue
        debit_normal = account.type in _DEBIT_NORMAL
        wrong = balance < ZERO if debit_normal else balance > ZERO
        if wrong:
            yield Violation(
                f"account:{code}",
                f"{account.type.capitalize()} account {code} has a net "
                f"{'credit' if debit_normal else 'debit'} balance of "
                f"{fmt(balance.copy_abs())} {currency}",
                {
                    "account": code,
                    "type": account.type,
                    "currency": currency,
                    "net_debit_minus_credit": fmt(balance),
                },
            )


RULES: list[FunctionInvariant] = [accounting_equation, normal_balance]
