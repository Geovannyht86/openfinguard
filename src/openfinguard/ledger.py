"""LedgerGuard: double-entry bookkeeping controls."""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator
from decimal import Decimal

from openfinguard.cycles import find_cycles
from openfinguard.engine import Rule
from openfinguard.findings import Finding, Severity
from openfinguard.model import Account, Dataset, Posting
from openfinguard.money import (
    ZERO,
    currency_exponent,
    decimal_places,
    exact_sub,
    exact_sum,
    exceeds_precision,
    fmt,
    is_valid_currency,
)

MODULE = "LedgerGuard"


def postings_by_entry(postings: Iterable[Posting]) -> dict[str, list[Posting]]:
    grouped: dict[str, list[Posting]] = defaultdict(list)
    for posting in postings:
        grouped[posting.entry_id].append(posting)
    return grouped


def _totals_by_currency(postings: Iterable[Posting]) -> dict[str, tuple[Decimal, Decimal]]:
    """(total debit, total credit) per currency, in currency order."""
    lines: dict[str, list[Posting]] = defaultdict(list)
    for p in postings:
        lines[p.currency].append(p)
    return {
        currency: (exact_sum(p.debit for p in group), exact_sum(p.credit for p in group))
        for currency, group in sorted(lines.items())
    }


class _LedgerRule(Rule):
    module = MODULE

    def applies(self, dataset: Dataset) -> bool:
        return bool(dataset.postings or dataset.entries)


class DoubleEntryRule(_LedgerRule):
    id = "LG001"
    name = "Double entry"
    severity = Severity.HIGH
    description = (
        "Every journal entry needs at least one debit line and one credit line "
        "(at least two postings)."
    )
    recommendation = (
        "Post the missing counterpart line, or void the entry through a proper reversal."
    )

    def check(self, dataset: Dataset) -> Iterator[Finding]:
        grouped = postings_by_entry(dataset.postings)
        entry_ids = [e.id for e in dataset.entries] or sorted(grouped)
        for entry_id in entry_ids:
            lines = grouped.get(entry_id, [])
            has_debit = any(p.debit > 0 for p in lines)
            has_credit = any(p.credit > 0 for p in lines)
            if len(lines) < 2 or not (has_debit and has_credit):
                yield self.finding(
                    f"entry:{entry_id}",
                    f"Entry {entry_id} is not double entry: {len(lines)} posting(s), "
                    f"debit side {'present' if has_debit else 'missing'}, "
                    f"credit side {'present' if has_credit else 'missing'}.",
                    {
                        "entry_id": entry_id,
                        "posting_count": len(lines),
                        "has_debit": has_debit,
                        "has_credit": has_credit,
                        "posting_ids": [p.id for p in lines],
                    },
                )


class BalancedEntryRule(_LedgerRule):
    id = "LG002"
    name = "Balanced entry"
    severity = Severity.CRITICAL
    description = "In every journal entry, total debits equal total credits in each currency."
    recommendation = (
        "Find the line with the wrong amount or side and correct it with an adjusting "
        "entry; never edit posted lines in place."
    )

    def check(self, dataset: Dataset) -> Iterator[Finding]:
        for entry_id, lines in sorted(postings_by_entry(dataset.postings).items()):
            for currency, (debits, credits) in _totals_by_currency(lines).items():
                if debits != credits:
                    yield self.finding(
                        f"entry:{entry_id}",
                        f"Entry {entry_id} is unbalanced in {currency}: debits {fmt(debits)} "
                        f"vs credits {fmt(credits)}.",
                        {
                            "entry_id": entry_id,
                            "currency": currency,
                            "total_debit": fmt(debits),
                            "total_credit": fmt(credits),
                            "difference": fmt(exact_sub(debits, credits)),
                            "posting_ids": [p.id for p in lines if p.currency == currency],
                        },
                    )


class PostingSideRule(_LedgerRule):
    id = "LG003"
    name = "Posting side"
    severity = Severity.HIGH
    description = (
        "Each posting is either a debit or a credit: exactly one side is positive, the other "
        "is zero, and no amount is negative."
    )
    recommendation = (
        "Split lines that carry both a debit and a credit, remove zero lines and express "
        "negative amounts as the opposite side."
    )

    def check(self, dataset: Dataset) -> Iterator[Finding]:
        for p in dataset.postings:
            problems: list[str] = []
            if p.debit < 0 or p.credit < 0:
                problems.append("negative amount")
            if p.debit != 0 and p.credit != 0:
                problems.append("both debit and credit are non-zero")
            if p.debit == 0 and p.credit == 0:
                problems.append("both debit and credit are zero")
            if problems:
                yield self.finding(
                    f"posting:{p.id}",
                    f"Posting {p.id} in entry {p.entry_id}: {'; '.join(problems)}.",
                    {
                        "posting_id": p.id,
                        "entry_id": p.entry_id,
                        "debit": fmt(p.debit),
                        "credit": fmt(p.credit),
                        "problems": problems,
                    },
                )


class OrphanPostingRule(_LedgerRule):
    id = "LG004"
    name = "Orphan movements"
    severity = Severity.HIGH
    description = (
        "Every posting belongs to an existing journal entry and to an account in the chart "
        "of accounts (each check runs only when that reference data is provided)."
    )
    recommendation = (
        "Restore the missing entry header or account, or move the posting to the right "
        "entry; add a foreign key so the database rejects orphans."
    )

    def check(self, dataset: Dataset) -> Iterator[Finding]:
        entry_ids = {e.id for e in dataset.entries}
        account_codes = {a.code for a in dataset.accounts}
        for p in dataset.postings:
            if dataset.entries and p.entry_id not in entry_ids:
                yield self.finding(
                    f"posting:{p.id}",
                    f"Posting {p.id} references entry {p.entry_id}, which does not exist.",
                    {"posting_id": p.id, "missing_entry_id": p.entry_id},
                )
            if dataset.accounts and p.account not in account_codes:
                yield self.finding(
                    f"posting:{p.id}",
                    f"Posting {p.id} references account {p.account}, which is not in the "
                    "chart of accounts.",
                    {"posting_id": p.id, "entry_id": p.entry_id, "missing_account": p.account},
                )


class MonetaryPrecisionRule(_LedgerRule):
    id = "LG005"
    name = "Monetary precision"
    severity = Severity.MEDIUM
    description = (
        "Amounts use a valid ISO 4217 currency code and no more decimal places than the "
        "currency's minor unit allows (e.g. 2 for USD, 0 for JPY, 3 for KWD)."
    )
    recommendation = (
        "Round at the boundary where the amount is created, with an explicit and documented "
        "rounding mode, and store amounts in a fixed-scale decimal column."
    )

    def check(self, dataset: Dataset) -> Iterator[Finding]:
        overrides = dict(dataset.currency_exponents)
        for p in dataset.postings:
            if not is_valid_currency(p.currency):
                yield self.finding(
                    f"posting:{p.id}",
                    f"Posting {p.id} uses an invalid currency code {p.currency!r}.",
                    {"posting_id": p.id, "currency": p.currency},
                )
                continue
            allowed = currency_exponent(p.currency, overrides)
            for side, amount in (("debit", p.debit), ("credit", p.credit)):
                if exceeds_precision(amount, allowed):
                    yield self.finding(
                        f"posting:{p.id}",
                        f"Posting {p.id} {side} {fmt(amount)} has {decimal_places(amount)} "
                        f"decimal place(s); {p.currency} allows {allowed}.",
                        {
                            "posting_id": p.id,
                            "side": side,
                            "amount": fmt(amount),
                            "currency": p.currency,
                            "decimal_places": decimal_places(amount),
                            "allowed_decimal_places": allowed,
                        },
                    )


def _net_by_account(lines: Iterable[Posting]) -> dict[tuple[str, str], Decimal]:
    """Net debit-minus-credit per (account, currency)."""
    parts: dict[tuple[str, str], list[Decimal]] = defaultdict(list)
    for p in lines:
        parts[(p.account, p.currency)].append(p.debit)
        parts[(p.account, p.currency)].append(p.credit.copy_negate())
    return {key: exact_sum(values) for key, values in parts.items()}


class ReversalConsistencyRule(_LedgerRule):
    id = "LG006"
    name = "Reversal consistency"
    severity = Severity.HIGH
    description = (
        "A reversal references an existing entry other than itself, reverses it at most once, "
        "mirrors it exactly (same accounts and currencies with debits and credits swapped), and "
        "chains of reversals never form a cycle."
    )
    recommendation = (
        "Generate reversals from the original entry's lines instead of re-keying them, and "
        "enforce one reversal per entry with a unique constraint."
    )

    def check(self, dataset: Dataset) -> Iterator[Finding]:
        entries = {e.id: e for e in dataset.entries}
        grouped = postings_by_entry(dataset.postings)
        reversed_by: dict[str, list[str]] = defaultdict(list)
        for entry in dataset.entries:
            if entry.reverses is None:
                continue
            target = entry.reverses
            subject = f"entry:{entry.id}"
            if target == entry.id:
                yield self.finding(
                    subject,
                    f"Entry {entry.id} claims to reverse itself.",
                    {"entry_id": entry.id, "reverses": target},
                )
                continue
            if target not in entries:
                yield self.finding(
                    subject,
                    f"Entry {entry.id} reverses entry {target}, which does not exist.",
                    {"entry_id": entry.id, "reverses": target},
                )
                continue
            reversed_by[target].append(entry.id)
            original = _net_by_account(grouped.get(target, []))
            reversal = _net_by_account(grouped.get(entry.id, []))
            mismatches = []
            for key in sorted(set(original) | set(reversal)):
                expected = original.get(key, ZERO).copy_negate()
                actual = reversal.get(key, ZERO)
                if expected != actual:
                    mismatches.append(
                        {
                            "account": key[0],
                            "currency": key[1],
                            "expected_net": fmt(expected),
                            "actual_net": fmt(actual),
                        }
                    )
            if mismatches:
                yield self.finding(
                    subject,
                    f"Entry {entry.id} does not mirror entry {target} "
                    f"({len(mismatches)} account/currency mismatch(es)).",
                    {"entry_id": entry.id, "reverses": target, "mismatches": mismatches},
                )
        for target, reversals in sorted(reversed_by.items()):
            if len(reversals) > 1:
                yield self.finding(
                    f"entry:{target}",
                    f"Entry {target} is reversed {len(reversals)} times.",
                    {"entry_id": target, "reversed_by": sorted(reversals)},
                )
        for cycle in find_cycles({e.id: e.reverses for e in dataset.entries if e.reverses}):
            yield self.finding(
                f"entry:{cycle[0]}",
                f"Entries reverse each other in a cycle: {' -> '.join([*cycle, cycle[0]])}.",
                {"entry_id": cycle[0], "cycle": cycle},
            )


class TrialBalanceRule(_LedgerRule):
    id = "LG007"
    name = "Trial balance"
    severity = Severity.CRITICAL
    description = "Across the whole ledger, total debits equal total credits in each currency."
    recommendation = (
        "Run LG002 and LG004 to locate the unbalanced or orphan lines that cause the "
        "ledger-level difference."
    )

    def check(self, dataset: Dataset) -> Iterator[Finding]:
        for currency, (debits, credits) in _totals_by_currency(dataset.postings).items():
            if debits != credits:
                yield self.finding(
                    f"ledger:{currency}",
                    f"Ledger does not balance in {currency}: debits {fmt(debits)} vs credits "
                    f"{fmt(credits)}.",
                    {
                        "currency": currency,
                        "total_debit": fmt(debits),
                        "total_credit": fmt(credits),
                        "difference": fmt(exact_sub(debits, credits)),
                    },
                )


class UniqueLedgerIdRule(_LedgerRule):
    id = "LG008"
    name = "Duplicate ledger records"
    severity = Severity.CRITICAL
    description = (
        "Entry ids are unique, posting ids are unique within their entry, and the chart of "
        "accounts has one consistent definition per account code and currency."
    )
    recommendation = (
        "Find out whether the record was loaded or posted twice: a duplicated balanced entry "
        "still balances but doubles the amounts. Remove the copy at the source and add a "
        "unique constraint."
    )

    def check(self, dataset: Dataset) -> Iterator[Finding]:
        for entry_id, times in sorted(Counter(e.id for e in dataset.entries).items()):
            if times > 1:
                yield self.finding(
                    f"entry:{entry_id}",
                    f"Entry id {entry_id} appears {times} times.",
                    {"collection": "entries", "entry_id": entry_id, "occurrences": times},
                )
        copies: dict[tuple[str, str], list[Posting]] = defaultdict(list)
        for p in dataset.postings:
            copies[(p.entry_id, p.id)].append(p)
        for (entry_id, posting_id), lines in sorted(copies.items()):
            if len(lines) > 1:
                # Compared by value: 10.0 and 10.00 are the same amount.
                identical = len(set(lines)) == 1
                yield self.finding(
                    f"posting:{posting_id}",
                    f"Posting {posting_id} appears {len(lines)} times in entry {entry_id} with "
                    f"{'identical' if identical else 'different'} content.",
                    {
                        "collection": "postings",
                        "posting_id": posting_id,
                        "entry_id": entry_id,
                        "occurrences": len(lines),
                        "identical": identical,
                        "debits": [fmt(p.debit) for p in lines],
                        "credits": [fmt(p.credit) for p in lines],
                    },
                )
        accounts: dict[str, list[Account]] = defaultdict(list)
        for a in dataset.accounts:
            accounts[a.code].append(a)
        for code, rows in sorted(accounts.items()):
            repeated = len({a.currency for a in rows}) < len(rows)
            conflicting = len({(a.type, a.contra) for a in rows}) > 1
            if repeated or conflicting:
                yield self.finding(
                    f"account:{code}",
                    f"Account {code} is defined {len(rows)} times"
                    f"{' with conflicting types' if conflicting else ''}.",
                    {
                        "collection": "accounts",
                        "account": code,
                        "occurrences": len(rows),
                        "conflicting": conflicting,
                        "types": [a.type for a in rows],
                        "currencies": [a.currency for a in rows],
                    },
                    severity=Severity.HIGH,
                )


def ledger_rules() -> list[Rule]:
    return [
        DoubleEntryRule(),
        BalancedEntryRule(),
        PostingSideRule(),
        OrphanPostingRule(),
        MonetaryPrecisionRule(),
        ReversalConsistencyRule(),
        TrialBalanceRule(),
        UniqueLedgerIdRule(),
    ]
