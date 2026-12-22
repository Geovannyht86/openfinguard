"""Synthetic demo data: a clean set of books plus deliberately planted defects.

All names, accounts and amounts are invented. ``openfinguard demo`` audits both
datasets and checks that

* the clean dataset produces no findings, and
* the defective dataset produces exactly the findings listed in
  :data:`EXPECTED_FINDINGS` - every planted defect is detected and nothing
  else is reported.
"""

from __future__ import annotations

import copy
from datetime import UTC, datetime
from typing import Any

#: Reference time used for staleness checks, so the demo is reproducible.
DEMO_AS_OF = datetime(2026, 1, 15, 12, 0, tzinfo=UTC)

_ACCOUNTS = [
    ("1000", "asset", "Cash"),
    ("1200", "asset", "Loans receivable"),
    ("2000", "liability", "Customer wallets"),
    ("3000", "equity", "Owner equity"),
    ("4000", "income", "Fee income"),
    ("4100", "income", "Interest income"),
    ("5000", "expense", "Operating expenses"),
]


def _entry(
    entry_id: str,
    lines: list[tuple[str, str, str]],
    *,
    currency: str = "USD",
    reverses: str | None = None,
    description: str = "",
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """lines: (account, side, amount)."""
    header: dict[str, Any] = {"id": entry_id, "date": "2026-01-10", "description": description}
    if reverses:
        header["reverses"] = reverses
    postings = [
        {
            "id": f"{entry_id}-{n}",
            "entry_id": entry_id,
            "account": account,
            "currency": currency,
            "side": side,
            "amount": amount,
        }
        for n, (account, side, amount) in enumerate(lines, start=1)
    ]
    return header, postings


def clean_document() -> dict[str, Any]:
    """A small, internally consistent set of books."""
    entries: list[dict[str, Any]] = []
    postings: list[dict[str, Any]] = []
    for header, lines in [
        _entry(
            "E1",
            [("1000", "debit", "10000.00"), ("3000", "credit", "10000.00")],
            description="Owner capital",
        ),
        _entry(
            "E2",
            [("1200", "debit", "1000.00"), ("1000", "credit", "1000.00")],
            description="Loan L1 disbursed",
        ),
        _entry(
            "E3",
            [
                ("1000", "debit", "260.00"),
                ("1200", "credit", "200.00"),
                ("4100", "credit", "60.00"),
            ],
            description="Loan L1 payment",
        ),
        _entry(
            "E4",
            [("1000", "debit", "15.50"), ("4000", "credit", "15.50")],
            description="Fee charged",
        ),
        _entry(
            "E5",
            [("4000", "debit", "15.50"), ("1000", "credit", "15.50")],
            reverses="E4",
            description="Fee waived",
        ),
        _entry(
            "E6", [("5000", "debit", "120.25"), ("1000", "credit", "120.25")], description="Hosting"
        ),
        _entry(
            "E7",
            [("1000", "debit", "5000"), ("3000", "credit", "5000")],
            currency="JPY",
            description="Capital in JPY",
        ),
        _entry(
            "E8",
            [("1000", "debit", "150.00"), ("2000", "credit", "150.00")],
            description="Wallet W1 funded",
        ),
    ]:
        entries.append(header)
        postings.extend(lines)

    def tx(tx_id: str, amount: str, status: str, history: str, **extra: Any) -> dict[str, Any]:
        record = {
            "id": tx_id,
            "amount": amount,
            "currency": "USD",
            "status": status,
            "account": "C-001",
            "status_history": history,
            "created_at": "2026-01-15T08:00:00+00:00",
        }
        record.update(extra)
        return record

    transactions = [
        tx("T1", "100.00", "settled", "pending>authorized>captured>settled", idempotency_key="K1"),
        tx(
            "T2",
            "40.00",
            "settled",
            "pending>settled",
            kind="refund",
            parent_id="T1",
            idempotency_key="K2",
        ),
        tx("T3", "75.00", "pending", "pending", idempotency_key="K3"),
        tx("T4", "25.00", "failed", "pending>failed", idempotency_key="K4"),
    ]
    tables = {
        "loans": [
            {
                "id": "L1",
                "principal": "1000.00",
                "currency": "USD",
                "status": "active",
                "outstanding_principal": "800.00",
            }
        ],
        "loan_payments": [
            {
                "id": "LP1",
                "loan_id": "L1",
                "amount": "260.00",
                "principal": "200.00",
                "interest": "60.00",
            }
        ],
        "wallets": [{"id": "W1", "currency": "USD", "balance": "150.00"}],
        "wallet_movements": [
            {"id": "M1", "wallet_id": "W1", "amount": "200.00", "currency": "USD"},
            {"id": "M2", "wallet_id": "W1", "amount": "-50.00", "currency": "USD"},
        ],
    }
    return {
        "openfinguard_dataset": 1,
        "description": "OpenFinGuard demo - synthetic clean books",
        "accounts": [{"code": c, "type": t, "currency": None} for c, t, _ in _ACCOUNTS],
        "entries": entries,
        "postings": postings,
        "transactions": transactions,
        "tables": tables,
    }


#: (rule id, subject) of every finding the defective dataset must produce.
EXPECTED_FINDINGS: dict[tuple[str, str], str] = {
    ("LG002", "entry:E10"): "unbalanced entry (100.00 debit vs 90.00 credit)",
    ("LG001", "entry:E11"): "entry with a single posting",
    ("LG002", "entry:E11"): "the single-posting entry is also unbalanced",
    ("LG007", "ledger:USD"): "ledger-level imbalance caused by E10 and E11",
    ("AC001", "ledger:USD"): "accounting equation broken by the same imbalance",
    ("LG003", "posting:E12-1"): "posting with both a debit and a credit",
    ("LG004", "posting:E99-1"): "posting whose entry does not exist",
    ("LG004", "posting:E99-2"): "second posting of the missing entry",
    ("LG004", "posting:E14-1"): "posting to an account outside the chart of accounts",
    ("AC001", "account:9999"): "posted account with no type",
    ("LG005", "posting:E15-1"): "USD amount with 3 decimals",
    ("LG005", "posting:E15-2"): "USD amount with 3 decimals (counterpart)",
    ("LG005", "posting:E16-1"): "JPY amount with decimals",
    ("LG005", "posting:E16-2"): "JPY amount with decimals (counterpart)",
    ("LG006", "entry:E17"): "reversal that does not mirror the original",
    ("LG006", "entry:E18"): "reversal of an entry that does not exist",
    ("LG006", "entry:E4"): "entry reversed twice",
    ("AC002", "account:4000"): "income account with a net debit balance",
    ("TG001", "transaction:T10"): "duplicate transaction id",
    ("TG002", "idempotency_key:K-RETRY"): "retried request executed twice",
    ("TG002", "idempotency_key:K-CONFLICT"): "idempotency key reused with another amount",
    ("TG003", "transaction:T15 "): "identifier with trailing whitespace",
    ("TG003", "transaction:t16"): "identifiers that differ only by case",
    ("TG003", "transaction:T17"): "refund of a transaction that does not exist",
    ("TG004", "transaction:T18"): "illegal transition pending -> captured",
    ("TG004", "transaction:T19"): "unknown status",
    ("TG004", "transaction:T20"): "refund of a failed payment",
    ("TG005", "transaction:T21"): "missing currency and account",
    ("TG005", "transaction:T22"): "pending for three days",
    ("TG005", "transaction:T24"): "zero amount",
    ("TG006", "transaction:T23"): "refunds exceed the payment",
    ("TG006", "transaction:T17"): "refund that cannot be checked: its payment does not exist",
    ("DQ001", "transactions:T30"): "amount that is not a decimal",
    ("LN001", "loan_payment:LP2"): "payment allocation does not add up",
    ("LN002", "loan:L2"): "reported outstanding principal disagrees with payments",
    ("LN002", "loan:L3"): "closed loan with outstanding principal",
    ("LN003", "loan_payment:LP3"): "payment for an unknown loan",
    ("WL001", "wallet:W2"): "wallet balance differs from its movements",
    ("WL002", "wallet:W3"): "negative wallet balance",
    ("LG006", "entry:E22"): "two entries that reverse each other",
    ("LG008", "posting:E21-1"): "posting loaded twice",
    ("LG008", "posting:E21-2"): "posting loaded twice (counterpart)",
    ("TG007", "transaction:T25"): "USD transaction with 3 decimals",
    ("LN004", "loan_payment:LP4"): "loan payment recorded twice",
    ("WL004", "wallet_movement:M7"): "wallet movement recorded twice",
    ("WL003", "wallet_movement:M5"): "movement for an unknown wallet",
    ("WL003", "wallet_movement:M6"): "movement in another currency than its wallet",
}


def defective_document() -> dict[str, Any]:
    """The clean books plus one planted defect per line of EXPECTED_FINDINGS."""
    doc = clean_document()
    doc["description"] = "OpenFinGuard demo - synthetic books with planted defects"
    entries: list[dict[str, Any]] = doc["entries"]
    postings: list[dict[str, Any]] = doc["postings"]

    def add(
        header: dict[str, Any], lines: list[dict[str, Any]], *, header_exists: bool = True
    ) -> None:
        if header_exists:
            entries.append(header)
        postings.extend(lines)

    add(*_entry("E10", [("1000", "debit", "100.00"), ("4000", "credit", "90.00")]))
    add(*_entry("E11", [("1000", "debit", "50.00")]))
    h12, l12 = _entry(
        "E12", [("1000", "debit", "30.00"), ("5000", "debit", "10.00"), ("1000", "credit", "10.00")]
    )
    l12[0] = {
        **{k: v for k, v in l12[0].items() if k not in {"side", "amount"}},
        "debit": "30.00",
        "credit": "30.00",
    }
    add(h12, l12)
    add(
        *_entry("E99", [("5000", "debit", "5.00"), ("1000", "credit", "5.00")]), header_exists=False
    )
    add(*_entry("E14", [("9999", "debit", "7.00"), ("1000", "credit", "7.00")]))
    add(*_entry("E15", [("5000", "debit", "10.005"), ("1000", "credit", "10.005")]))
    add(*_entry("E16", [("1000", "debit", "100.5"), ("3000", "credit", "100.5")], currency="JPY"))
    add(*_entry("E17", [("1000", "debit", "100.00"), ("5000", "credit", "100.00")], reverses="E6"))
    add(*_entry("E18", [("5000", "debit", "1.00"), ("1000", "credit", "1.00")], reverses="E404"))
    add(*_entry("E19", [("4000", "debit", "15.50"), ("1000", "credit", "15.50")], reverses="E4"))
    add(*_entry("E20", [("4000", "debit", "500.00"), ("1000", "credit", "500.00")]))
    h21, l21 = _entry("E21", [("5000", "debit", "4.00"), ("1000", "credit", "4.00")])
    add(h21, l21 + l21)
    add(*_entry("E22", [("5000", "debit", "3.00"), ("1000", "credit", "3.00")], reverses="E23"))
    add(*_entry("E23", [("1000", "debit", "3.00"), ("5000", "credit", "3.00")], reverses="E22"))

    def tx(
        tx_id: str, amount: str | None, status: str | None, history: str | None, **extra: Any
    ) -> dict[str, Any]:
        record: dict[str, Any] = {
            "id": tx_id,
            "amount": amount,
            "currency": "USD",
            "status": status,
            "account": "C-002",
            "created_at": "2026-01-15T09:00:00+00:00",
        }
        if history is not None:
            record["status_history"] = history
        record.update(extra)
        return record

    doc["transactions"].extend(
        [
            tx("T10", "10.00", "settled", "pending>settled"),
            tx("T10", "10.00", "failed", "pending>failed"),
            tx("T11", "20.00", "settled", "pending>settled", idempotency_key="K-RETRY"),
            tx("T12", "20.00", "settled", "pending>settled", idempotency_key="K-RETRY"),
            tx("T13", "30.00", "settled", "pending>settled", idempotency_key="K-CONFLICT"),
            tx("T14", "300.00", "settled", "pending>settled", idempotency_key="K-CONFLICT"),
            tx("T15 ", "5.00", "settled", "pending>settled"),
            tx("t16", "6.00", "settled", "pending>settled"),
            tx("T16", "6.00", "settled", "pending>settled"),
            tx("T17", "7.00", "settled", "pending>settled", kind="refund", parent_id="T404"),
            tx("T18", "8.00", "captured", "pending>captured"),
            tx("T19", "9.00", "teleported", None),
            tx(
                "T20",
                "10.00",
                "settled",
                "pending>settled",
                kind="refund",
                parent_id="T4",
                account="C-001",
            ),
            tx("T21", "11.00", "settled", "pending>settled", currency=None, account=None),
            tx("T22", "12.00", "pending", "pending", created_at="2026-01-12T09:00:00+00:00"),
            tx("T23", "50.00", "settled", "pending>authorized>captured>settled"),
            tx("R1", "30.00", "settled", "pending>settled", kind="refund", parent_id="T23"),
            tx("R2", "30.00", "settled", "pending>settled", kind="refund", parent_id="T23"),
            tx("T24", "0.00", "settled", "pending>settled"),
            tx("T30", "abc", "settled", "pending>settled"),
            tx("T25", "10.005", "settled", "pending>settled"),
        ]
    )
    tables = doc["tables"]
    tables["loans"] += [
        {
            "id": "L2",
            "principal": "500.00",
            "currency": "USD",
            "status": "active",
            "outstanding_principal": "500.00",
        },
        {
            "id": "L3",
            "principal": "300.00",
            "currency": "USD",
            "status": "closed",
            "outstanding_principal": "300.00",
        },
    ]
    tables["loan_payments"] += [
        {
            "id": "LP2",
            "loan_id": "L2",
            "amount": "125.00",
            "principal": "100.00",
            "interest": "20.00",
        },
        {
            "id": "LP3",
            "loan_id": "L404",
            "amount": "50.00",
            "principal": "40.00",
            "interest": "10.00",
        },
    ]
    interest_only = {"id": "LP4", "loan_id": "L1", "amount": "5.00", "principal": "0"}
    tables["loan_payments"] += [{**interest_only, "interest": "5.00"}] * 2
    tables["wallets"] += [
        {"id": "W2", "currency": "USD", "balance": "80.00"},
        {"id": "W3", "currency": "USD", "balance": "-20.00"},
        {"id": "W4", "currency": "EUR", "balance": "10.00"},
        {"id": "W5", "currency": "USD", "balance": "20.00"},
    ]
    tables["wallet_movements"] += [
        {"id": "M3", "wallet_id": "W2", "amount": "100.00", "currency": "USD"},
        {"id": "M4", "wallet_id": "W3", "amount": "-20.00", "currency": "USD"},
        {"id": "M5", "wallet_id": "W404", "amount": "5.00", "currency": "USD"},
        {"id": "M6", "wallet_id": "W4", "amount": "10.00", "currency": "USD"},
        {"id": "M7", "wallet_id": "W5", "amount": "10.00", "currency": "USD"},
        {"id": "M7", "wallet_id": "W5", "amount": "10.00", "currency": "USD"},
    ]
    return copy.deepcopy(doc)
