from decimal import Decimal
from textwrap import dedent

import pytest

from openfinguard import Account, Dataset, Engine, RecordInvariant, Severity, Violation, invariant
from openfinguard.invariants import load_invariant_file
from openfinguard.library import accounting, library_rules, loans, wallets

from .conftest import books, entry, run, subjects, tx


@invariant("APP001", severity=Severity.MEDIUM, recommendation="fix it", requires=("transactions",))
def only_usd(ds):
    """Only USD is supported."""
    for t in ds.transactions:
        if t.currency != "USD":
            yield Violation(f"transaction:{t.id}", "not USD", {"currency": t.currency})


def test_function_invariant_metadata_and_findings():
    assert only_usd.id == "APP001"
    assert only_usd.description == "Only USD is supported."
    data = Dataset.build(transactions=[tx("T1"), tx("T2", currency="EUR")])
    [f] = run(only_usd, data)
    assert (f.rule_id, f.module, f.severity, f.recommendation) == (
        "APP001",
        "InvariantGuard",
        Severity.MEDIUM,
        "fix it",
    )
    assert f.evidence == {"currency": "EUR"}


def test_function_invariant_is_not_applicable_without_its_data():
    report = Engine([only_usd]).run(Dataset.build())
    assert [r.status for r in report.runs] == ["not_applicable"]


def test_violation_can_override_severity():
    @invariant("APP002")
    def rule(ds):
        yield Violation("x", "bad", severity=Severity.LOW)

    [f] = run(rule, Dataset.build())
    assert f.severity is Severity.LOW


def test_invariant_yielding_wrong_type_makes_audit_incomplete():
    @invariant("APP003")
    def broken(ds):
        yield "not a violation"

    report = Engine([broken]).run(Dataset.build())
    assert not report.complete
    assert "expected Violation" in report.errors[0].error


def test_invariant_requires_id():
    with pytest.raises(ValueError, match="id"):
        invariant("")(lambda ds: [])
    with pytest.raises(ValueError, match="id"):
        RecordInvariant("", collection="transactions", predicate=bool, message="m")


def test_record_invariant_over_builtin_collection():
    rule = RecordInvariant(
        "APP010",
        collection="transactions",
        predicate=lambda t: t.amount <= Decimal(100),
        message="amount above limit",
        evidence=lambda t: {"amount": str(t.amount)},
    )
    [f] = run(rule, Dataset.build(transactions=[tx("T1", "50"), tx("T2", "500")]))
    assert f.subject == "transactions:T2"
    assert f.evidence == {"collection": "transactions", "record_id": "T2", "amount": "500"}


def test_record_invariant_over_extra_table_and_rows_without_id():
    rule = RecordInvariant(
        "APP011",
        collection="limits",
        predicate=lambda r: r["max"] > 0,
        message="limit must be positive",
    )
    data = Dataset.build(tables={"limits": [{"id": "a", "max": 1}, {"max": 0}]})
    assert subjects(run(rule, data)) == ["limits:#1"]
    assert not rule.applies(Dataset.build())


def test_record_invariant_uses_account_code_as_id():
    rule = RecordInvariant(
        "APP012", collection="accounts", predicate=lambda a: a.type is not None, message="untyped"
    )
    assert subjects(run(rule, Dataset.build(accounts=[Account("1000")]))) == ["accounts:1000"]


def test_load_invariant_file(tmp_path):
    file = tmp_path / "my_rules.py"
    file.write_text(
        dedent("""
        from openfinguard import RecordInvariant, Violation, invariant

        positive = RecordInvariant("X001", collection="transactions",
                                   predicate=lambda t: t.amount > 0, message="positive")

        @invariant("X002")
        def nothing(ds):
            return []
    """)
    )
    rules = load_invariant_file(file)
    assert sorted(r.id for r in rules) == ["X001", "X002"]


def test_load_invariant_file_errors(tmp_path):
    empty = tmp_path / "empty.py"
    empty.write_text("x = 1\n")
    with pytest.raises(ValueError, match="no invariants"):
        load_invariant_file(empty)
    with pytest.raises(ValueError, match=r"\.py"):
        load_invariant_file(tmp_path / "missing.py")


# Library packs ------------------------------------------------------------


def test_library_rule_ids_are_unique_and_namespaced():
    ids = [r.id for r in library_rules()]
    assert len(ids) == len(set(ids))
    assert {i[:2] for i in ids} == {"LN", "WL", "AC"}


def loans_ds(loans_rows, payments):
    return Dataset.build(tables={"loans": loans_rows, "loan_payments": payments})


def test_loans_clean_portfolio():
    data = loans_ds(
        [
            {
                "id": "L1",
                "principal": "1000.00",
                "status": "active",
                "outstanding_principal": "800.00",
            },
            {"id": "L2", "principal": "100.00", "status": "closed"},
        ],
        [
            {
                "id": "P1",
                "loan_id": "L1",
                "amount": "260.00",
                "principal": "200.00",
                "interest": "55.00",
                "fees": "5.00",
            },
            {
                "id": "P2",
                "loan_id": "L2",
                "amount": "100.00",
                "principal": "100.00",
                "interest": "0",
            },
        ],
    )
    for rule in loans.RULES:
        assert run(rule, data) == [], rule.id


def test_ln001_allocation_and_invalid_amounts():
    data = loans_ds(
        [],
        [
            {
                "id": "P1",
                "loan_id": "L1",
                "amount": "100.00",
                "principal": "80.00",
                "interest": "10.00",
            },
            {"id": "P2", "loan_id": "L1", "amount": "1,00", "principal": "1", "interest": "0"},
            {"id": "P3", "loan_id": "L1", "principal": "1", "interest": "0"},
        ],
    )
    findings = run(loans.payment_allocation, data)
    by_subject = {f.subject: f for f in findings}
    assert by_subject["loan_payment:P1"].evidence["difference"] == "10.00"
    assert "Invalid amount" in by_subject["loan_payment:P2"].message
    assert "Missing amount" in by_subject["loan_payment:P3"].message


def test_ln002_overpaid_mismatch_and_closed():
    data = loans_ds(
        [
            {"id": "L1", "principal": "100", "status": "active"},
            {"id": "L2", "principal": "100", "status": "active", "outstanding_principal": "100"},
            {"id": "L3", "principal": "100", "status": "closed"},
        ],
        [
            {"id": "P1", "loan_id": "L1", "amount": "150", "principal": "150", "interest": "0"},
            {"id": "P2", "loan_id": "L2", "amount": "50", "principal": "50", "interest": "0"},
        ],
    )
    messages = {f.subject + " " + f.message for f in run(loans.outstanding_principal, data)}
    assert any("L1" in m and "overpaid by 50" in m for m in messages)
    assert any("L2" in m and "reports outstanding 100" in m for m in messages)
    assert any("L3" in m and "closed" in m for m in messages)
    assert any("L1" in m and "closed" in m for m in messages) is False


def test_ln003_orphan_payment():
    data = loans_ds(
        [{"id": "L1", "principal": "1"}],
        [{"id": "P1", "loan_id": "L9", "amount": "1", "principal": "1", "interest": "0"}],
    )
    assert subjects(run(loans.orphan_payments, data)) == ["loan_payment:P1"]


def wallet_ds(wallet_rows, movements):
    return Dataset.build(tables={"wallets": wallet_rows, "wallet_movements": movements})


def test_wallet_rules():
    data = wallet_ds(
        [
            {"id": "W1", "currency": "USD", "balance": "150.00"},
            {"id": "W2", "currency": "USD", "balance": "10.00"},
            {"id": "W3", "currency": "USD", "balance": "-5.00"},
            {"id": "W4", "currency": "USD", "balance": "-5.00", "allow_negative": "true"},
            {"id": "W5", "currency": "EUR", "balance": "0"},
        ],
        [
            {"id": "M1", "wallet_id": "W1", "amount": "200.00", "currency": "USD"},
            {"id": "M2", "wallet_id": "W1", "amount": "-50.00", "currency": "USD"},
            {"id": "M3", "wallet_id": "W3", "amount": "-5.00", "currency": "USD"},
            {"id": "M4", "wallet_id": "W4", "amount": "-5.00", "currency": "USD"},
            {"id": "M5", "wallet_id": "W9", "amount": "1.00", "currency": "USD"},
            {"id": "M6", "wallet_id": "W5", "amount": "0", "currency": "USD"},
        ],
    )
    assert subjects(run(wallets.balance_reconciles, data)) == ["wallet:W2"]
    assert subjects(run(wallets.no_negative_balance, data)) == ["wallet:W3"]
    assert subjects(run(wallets.movement_consistency, data)) == [
        "wallet_movement:M5",
        "wallet_movement:M6",
    ]


def test_wallet_invalid_amounts_are_reported_not_crashing():
    data = wallet_ds(
        [{"id": "W1", "currency": "USD", "balance": 1.5}],
        [{"id": "M1", "wallet_id": "W1", "amount": "NaN", "currency": "USD"}],
    )
    findings = run(wallets.balance_reconciles, data)
    assert {f.subject for f in findings} == {"wallet:W1", "wallet_movement:M1"}


CHART = [
    Account("1000", "asset"),
    Account("2000", "liability"),
    Account("3000", "equity"),
    Account("4000", "income"),
    Account("5000", "expense"),
    Account("1990", "asset", contra=True),
]


def test_accounting_equation_holds_for_balanced_books():
    data = books(
        entry("E1", ("1000", "debit", "100"), ("3000", "credit", "100")),
        entry("E2", ("5000", "debit", "30"), ("1000", "credit", "30")),
        entry("E3", ("1000", "debit", "50"), ("4000", "credit", "50")),
        entry("E4", ("5000", "debit", "5"), ("1990", "credit", "5")),
        accounts=CHART,
    )
    assert run(accounting.accounting_equation, data) == []
    assert run(accounting.normal_balance, data) == []  # 1990 is contra: exempt


def test_accounting_equation_detects_untyped_and_imbalance():
    data = books(
        entry("E1", ("1000", "debit", "100"), ("3000", "credit", "90")),
        entry("E2", ("7777", "debit", "1"), ("1000", "credit", "1")),
        accounts=[*CHART, Account("7777", "mystery")],
    )
    findings = run(accounting.accounting_equation, data)
    assert subjects(findings) == ["account:7777", "ledger:USD"]


def test_normal_balance_wrong_side():
    data = books(entry("E1", ("4000", "debit", "10"), ("1000", "credit", "10")), accounts=CHART)
    assert subjects(run(accounting.normal_balance, data)) == ["account:1000", "account:4000"]
