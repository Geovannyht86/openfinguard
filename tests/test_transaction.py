import itertools
from datetime import UTC, datetime, timedelta

import pytest
from hypothesis import given
from hypothesis import strategies as st

from openfinguard import Dataset, Severity
from openfinguard.transaction import (
    DEFAULT_STATE_MACHINE,
    DuplicateTransactionRule,
    IdempotencyRule,
    IdentifierConsistencyRule,
    IncompleteTransactionRule,
    RefundLimitRule,
    StateConsistencyRule,
    StateMachine,
    transaction_rules,
)

from .conftest import run, subjects, tx

NOW = datetime(2026, 1, 15, 12, tzinfo=UTC)


def ds(*txs):
    return Dataset.build(transactions=list(txs))


def test_clean_transactions_pass_every_rule():
    data = ds(
        tx(
            "T1",
            "100.00",
            idempotency_key="K1",
            status_history=("pending", "authorized", "captured", "settled"),
        ),
        tx(
            "T2",
            "40.00",
            kind="refund",
            parent_id="T1",
            idempotency_key="K2",
            status_history=("pending", "settled"),
        ),
        tx(
            "T3",
            "5.00",
            status="pending",
            created_at=NOW - timedelta(hours=1),
            idempotency_key="K3",
        ),
    )
    for rule in transaction_rules(as_of=NOW):
        assert run(rule, data) == [], rule.id


def test_rules_not_applicable_without_transactions():
    for rule in transaction_rules():
        assert not rule.applies(Dataset.build())


# TG001 -------------------------------------------------------------------


def test_tg001_duplicate_ids():
    [f] = run(DuplicateTransactionRule(), ds(tx("T1"), tx("T1", status="failed"), tx("T2")))
    assert f.subject == "transaction:T1"
    assert f.evidence["occurrences"] == 2
    assert f.evidence["identical_payloads"] is True  # status is not part of the payload


def test_tg001_reports_payload_difference():
    [f] = run(DuplicateTransactionRule(), ds(tx("T1", "1.00"), tx("T1", "2.00")))
    assert f.evidence["identical_payloads"] is False


# TG002 -------------------------------------------------------------------


def test_tg002_retry_executed_twice():
    [f] = run(IdempotencyRule(), ds(tx("T1", idempotency_key="K"), tx("T2", idempotency_key="K")))
    assert f.evidence["kind"] == "duplicate_execution"
    assert f.evidence["transaction_ids"] == ["T1", "T2"]


def test_tg002_key_reused_with_different_payload():
    [f] = run(
        IdempotencyRule(),
        ds(tx("T1", "1.00", idempotency_key="K"), tx("T2", "9.00", idempotency_key="K")),
    )
    assert f.evidence["kind"] == "payload_conflict"
    assert f.severity is Severity.CRITICAL


def test_tg002_same_transaction_listed_twice_is_not_an_idempotency_problem():
    assert (
        run(IdempotencyRule(), ds(tx("T1", idempotency_key="K"), tx("T1", idempotency_key="K")))
        == []
    )


def test_tg002_transactions_without_key_are_ignored():
    assert run(IdempotencyRule(), ds(tx("T1"), tx("T2"))) == []


def test_tg002_scope_allows_same_key_in_different_accounts():
    data = ds(
        tx("T1", idempotency_key="K", account="A"), tx("T2", idempotency_key="K", account="B")
    )
    assert len(run(IdempotencyRule(), data)) == 1
    assert run(IdempotencyRule(scope=("account",)), data) == []


def test_tg002_rejects_unknown_scope():
    with pytest.raises(ValueError, match="scope"):
        IdempotencyRule(scope=("colour",))


# TG003 -------------------------------------------------------------------


def test_tg003_unclean_identifier():
    findings = run(IdentifierConsistencyRule(), ds(tx(" T1"), tx("T2\x00")))
    assert {f.evidence.get("problem") for f in findings} == {"unclean_identifier"}
    assert len(findings) == 2


def test_tg003_case_and_unicode_variants_collide():
    # Fullwidth "Ｔ" normalises to "T" under NFKC.
    findings = run(IdentifierConsistencyRule(), ds(tx("TX-1"), tx("tx-1"), tx("ＴX-1")))
    [collision] = [f for f in findings if "identifiers" in f.evidence]
    assert collision.evidence["identifiers"] == sorted(["TX-1", "tx-1", "ＴX-1"])


def test_tg003_missing_and_self_parent():
    findings = run(
        IdentifierConsistencyRule(), ds(tx("R1", parent_id="T404"), tx("R2", parent_id="R2"))
    )
    assert subjects(findings) == ["transaction:R1", "transaction:R2"]


def test_tg003_child_currency_and_account_must_match_parent():
    findings = run(
        IdentifierConsistencyRule(),
        ds(
            tx("T1", currency="USD", account="A"),
            tx("R1", currency="EUR", account="B", parent_id="T1"),
        ),
    )
    assert sorted(f.evidence["field"] for f in findings) == ["account", "currency"]


def test_tg003_unknown_child_values_are_not_mismatches():
    data = ds(tx("T1"), tx("R1", parent_id="T1", currency=None, account=None))
    assert run(IdentifierConsistencyRule(), data) == []


# TG004 -------------------------------------------------------------------


def test_tg004_unknown_status():
    [f] = run(StateConsistencyRule(), ds(tx("T1", status="teleported")))
    assert f.evidence["status"] == "teleported"


def test_tg004_illegal_transition():
    [f] = run(
        StateConsistencyRule(),
        ds(tx("T1", status="captured", status_history=("pending", "captured"))),
    )
    assert (f.evidence["from"], f.evidence["to"]) == ("pending", "captured")


def test_tg004_terminal_state_cannot_change():
    findings = run(
        StateConsistencyRule(),
        ds(tx("T1", status="settled", status_history=("pending", "failed", "settled"))),
    )
    assert [(f.evidence["from"], f.evidence["to"]) for f in findings] == [("failed", "settled")]


def test_tg004_history_must_start_in_initial_state_and_end_in_current():
    findings = run(
        StateConsistencyRule(),
        ds(tx("T1", status="settled", status_history=("authorized", "captured"))),
    )
    messages = " ".join(f.message for f in findings)
    assert "not an initial status" in messages
    assert "history ends" in messages


def test_tg004_refund_of_unrefundable_payment():
    data = ds(tx("T1", status="failed"), tx("R1", kind="refund", parent_id="T1"))
    [f] = run(StateConsistencyRule(), data)
    assert f.evidence["parent_status"] == "failed"


def test_tg004_failed_refund_of_failed_payment_is_fine():
    data = ds(tx("T1", status="failed"), tx("R1", kind="refund", parent_id="T1", status="failed"))
    assert run(StateConsistencyRule(), data) == []


def test_tg004_custom_state_machine():
    machine = StateMachine(transitions={"new": frozenset({"done"})}, initial=frozenset({"new"}))
    assert machine.states == {"new", "done"}
    data = ds(tx("T1", status="done", status_history=("new", "done")))
    assert run(StateConsistencyRule(machine), data) == []
    assert run(StateConsistencyRule(), data) != []


# TG005 -------------------------------------------------------------------


def test_tg005_missing_fields():
    [f] = run(
        IncompleteTransactionRule(), ds(tx("T1", None, currency=None, status=None, account=None))
    )
    assert f.evidence["missing_fields"] == ["amount", "currency", "status", "account"]


@pytest.mark.parametrize("amount", ["0", "-1.00"])
def test_tg005_non_positive_amount(amount):
    [f] = run(IncompleteTransactionRule(), ds(tx("T1", amount)))
    assert f.evidence["amount"] == amount


def test_tg005_stale_in_flight_transaction():
    rule = IncompleteTransactionRule(as_of=NOW, max_in_flight=timedelta(hours=2))
    data = ds(
        tx("old", status="pending", created_at=NOW - timedelta(hours=3)),
        tx("fresh", status="pending", created_at=NOW - timedelta(hours=1)),
        tx("done", status="settled", created_at=NOW - timedelta(days=30)),
        tx("edge", status="authorized", created_at=NOW - timedelta(hours=2)),
    )
    [f] = run(rule, data)
    assert f.subject == "transaction:old"
    assert f.severity is Severity.MEDIUM


def test_tg005_staleness_needs_as_of():
    data = ds(tx("old", status="pending", created_at=NOW - timedelta(days=365)))
    assert run(IncompleteTransactionRule(), data) == []


# TG006 -------------------------------------------------------------------


def test_tg006_refunds_exceeding_payment():
    data = ds(
        tx("T1", "50.00"),
        tx("R1", "30.00", kind="refund", parent_id="T1"),
        tx("R2", "30.00", kind="refund", parent_id="T1"),
        tx("R3", "99.00", kind="refund", parent_id="T1", status="failed"),
    )
    [f] = run(RefundLimitRule(), data)
    assert f.evidence["refunded"] == "60.00"
    assert f.evidence["refund_ids"] == ["R1", "R2"]


def test_tg006_full_refund_is_allowed():
    data = ds(tx("T1", "50.00"), tx("R1", "50.00", kind="refund", parent_id="T1"))
    assert run(RefundLimitRule(), data) == []


def test_tg006_ignores_amountless_parent():
    data = ds(tx("T1", None), tx("R1", "5", kind="refund", parent_id="T1"))
    assert run(RefundLimitRule(), data) == []


def test_tg006_keeps_checking_after_amountless_parent():
    data = ds(
        tx("T1", None),
        tx("R1", "5", kind="refund", parent_id="T1"),
        tx("T2", "10.00"),
        tx("R2", "11.00", kind="refund", parent_id="T2"),
    )
    assert [f.subject for f in run(RefundLimitRule(), data)] == ["transaction:T2"]


def test_tg006_reports_active_refunds_without_original_transaction():
    data = ds(
        tx("R1", "5.00", kind="refund"),
        tx("R2", None, kind=" Refund ", parent_id="T404", currency=None),
        tx("T1", "50.00"),
        tx("R3", "60.00", kind="refund", parent_id="T1"),
    )
    findings = run(RefundLimitRule(), data)
    assert [(f.subject, f.severity, f.message, f.evidence) for f in findings] == [
        # The limit is still checked, and still critical, for the refunds that have a parent.
        (
            "transaction:T1",
            Severity.CRITICAL,
            "Refunds of T1 total 60.00, more than its amount 50.00.",
            {
                "transaction_id": "T1",
                "amount": "50.00",
                "refunded": "60.00",
                "refund_ids": ["R3"],
            },
        ),
        (
            "transaction:R1",
            Severity.MEDIUM,
            "Refund R1 does not say which transaction it refunds, so it cannot be checked "
            "against the original amount.",
            {
                "refund_id": "R1",
                "parent_id": None,
                "problem": "parent_not_stated",
                "amount": "5.00",
                "currency": "USD",
            },
        ),
        (
            "transaction:R2",
            Severity.MEDIUM,
            "Refund R2 refunds T404, which does not exist, so it cannot be checked against "
            "the original amount.",
            {
                "refund_id": "R2",
                "parent_id": "T404",
                "problem": "parent_not_found",
                "amount": None,
                "currency": None,
            },
        ),
    ]


def test_tg006_orphan_ignores_void_refunds_and_other_kinds():
    data = ds(
        *(
            tx(f"R{i}", "5.00", kind="refund", parent_id="T404", status=status)
            for i, status in enumerate(sorted(DEFAULT_STATE_MACHINE.void))
        ),
        tx("P1", "5.00"),
        tx("P2", "5.00", parent_id="T404"),
    )
    assert DEFAULT_STATE_MACHINE.void
    assert run(RefundLimitRule(), data) == []


def test_tg006_orphan_does_not_replace_tg003_and_its_fingerprint_is_stable():
    orphan = tx("R1", "5.00", kind="refund", parent_id="T404")
    [missing] = run(IdentifierConsistencyRule(), ds(orphan))
    assert missing.severity is Severity.HIGH
    [alone] = run(RefundLimitRule(), ds(orphan))
    [crowded] = run(RefundLimitRule(), ds(tx("T1", "9.00"), orphan))
    assert alone.fingerprint == crowded.fingerprint != missing.fingerprint


def test_tg006_orphans_do_not_depend_on_input_order_or_duplicated_parents():
    rows = [
        tx("R1", "5.00", kind="refund", parent_id="T404", currency="JPY"),
        tx("R2", "6.00", kind="refund"),
        tx("R3", "7.00", kind="refund", parent_id="T1"),
        tx("T1", "9.00"),
        tx("T1", "9.00"),
    ]
    expected = [f.fingerprint for f in run(RefundLimitRule(), ds(*rows))]
    assert len(expected) == 2
    assert [f.fingerprint for f in run(RefundLimitRule(), ds(*reversed(rows)))] == expected


@given(st.lists(st.integers(1, 10_000), min_size=1, max_size=8), st.integers(1, 100_000))
def test_property_refund_limit_matches_arithmetic(refund_cents, payment_cents):
    txs = [tx("T", f"{payment_cents / 100:.2f}")]
    txs += [
        tx(f"R{i}", f"{c / 100:.2f}", kind="refund", parent_id="T")
        for i, c in enumerate(refund_cents)
    ]
    findings = run(RefundLimitRule(), ds(*txs))
    assert bool(findings) is (sum(refund_cents) > payment_cents)


@given(st.lists(st.sampled_from(sorted(DEFAULT_STATE_MACHINE.states)), min_size=1, max_size=6))
def test_property_state_rule_agrees_with_machine(history):
    data = ds(tx("T", status=history[-1], status_history=tuple(history)))
    legal = history[0] in DEFAULT_STATE_MACHINE.initial and all(
        DEFAULT_STATE_MACHINE.allowed(a, b) for a, b in itertools.pairwise(history)
    )
    assert (run(StateConsistencyRule(), data) == []) is legal


@given(st.lists(st.sampled_from(["A", "B", "C"]), min_size=1, max_size=10))
def test_property_idempotency_findings_match_key_reuse(keys):
    data = ds(*[tx(f"T{i}", idempotency_key=k) for i, k in enumerate(keys)])
    reused = {k for k in keys if keys.count(k) > 1}
    assert {f.evidence["idempotency_key"] for f in run(IdempotencyRule(), data)} == reused


# Edge cases found by mutation testing ---------------------------------------


def test_tg002_scope_with_missing_values():
    data = ds(
        tx("T1", idempotency_key="K", account=None),
        tx("T2", idempotency_key="K", account=None),
        tx("T3", idempotency_key="K", account="A"),
        tx("T4", idempotency_key="K", account="A"),
    )
    findings = run(IdempotencyRule(scope=("account",)), data)
    assert sorted(f.evidence["transaction_ids"] for f in findings) == [["T1", "T2"], ["T3", "T4"]]


@pytest.mark.parametrize("field", ["currency", "kind"])
def test_tg002_every_documented_scope_field_is_accepted(field):
    assert IdempotencyRule(scope=(field,)).scope == (field,)


def test_tg002_messages_and_evidence():
    retry = run(IdempotencyRule(), ds(tx("T1", idempotency_key="K"), tx("T2", idempotency_key="K")))
    conflict = run(
        IdempotencyRule(),
        ds(tx("T1", "1.00", idempotency_key="C"), tx("T2", "2.00", idempotency_key="C")),
    )
    assert retry[0].message == (
        "Idempotency key K produced 2 transactions with the same payload: "
        "the request was executed more than once."
    )
    assert conflict[0].message == (
        "Idempotency key C was reused for 2 transactions with different payloads."
    )
    assert conflict[0].evidence == {
        "idempotency_key": "C",
        "transaction_ids": ["T1", "T2"],
        "kind": "payload_conflict",
        "distinct_payloads": 2,
    }


def test_tg003_keeps_checking_after_self_parent_and_reports_exact_evidence():
    findings = run(
        IdentifierConsistencyRule(),
        ds(
            tx("R0", parent_id="R0"),
            tx("T1", currency="USD"),
            tx("R1", currency="EUR", parent_id="T1"),
        ),
    )
    assert [(f.subject, f.message, dict(f.evidence)) for f in findings] == [
        (
            "transaction:R0",
            "Transaction R0 is its own parent.",
            {"transaction_id": "R0", "parent_id": "R0"},
        ),
        (
            "transaction:R1",
            "Transaction R1 has currency EUR but its parent T1 has USD.",
            {
                "transaction_id": "R1",
                "parent_id": "T1",
                "field": "currency",
                "value": "EUR",
                "parent_value": "USD",
            },
        ),
    ]


def test_tg004_messages_and_evidence():
    findings = run(
        StateConsistencyRule(),
        ds(tx("T1", status="settled", status_history=("authorized", "captured"))),
    )
    assert [(f.message, dict(f.evidence)) for f in findings] == [
        (
            "Transaction T1 starts in 'authorized', which is not an initial status.",
            {"transaction_id": "T1", "history": ["authorized", "captured"]},
        ),
        (
            "Transaction T1 has status 'settled' but its history ends in 'captured'.",
            {"transaction_id": "T1", "status": "settled", "history": ["authorized", "captured"]},
        ),
    ]


def test_tg004_history_end_uses_last_element():
    [f] = run(
        StateConsistencyRule(),
        ds(tx("T1", status="pending", status_history=("pending", "authorized", "captured"))),
    )
    assert f.message.endswith("history ends in 'captured'.")


def test_tg005_stale_evidence_and_custom_machine():
    machine = StateMachine(
        transitions={"open": frozenset({"closed"})},
        initial=frozenset({"open"}),
        in_flight=frozenset({"open"}),
    )
    rules = {r.id: r for r in transaction_rules(as_of=NOW, machine=machine)}
    data = ds(tx("T1", status="open", created_at=NOW - timedelta(days=2)))
    [f] = run(rules["TG005"], data)
    assert f.message == (
        "Transaction T1 has been 'open' for 2 days, 0:00:00, longer than 1 day, 0:00:00."
    )
    assert f.evidence == {
        "transaction_id": "T1",
        "status": "open",
        "created_at": "2026-01-13T12:00:00+00:00",
        "as_of": "2026-01-15T12:00:00+00:00",
        "max_in_flight_seconds": 86400,
    }


def test_tg006_keeps_checking_after_unknown_parent():
    data = ds(
        tx("R0", "5", kind="refund", parent_id="A-missing"),
        tx("T1", "10.00"),
        tx("R1", "11.00", kind="refund", parent_id="T1"),
    )
    [f, orphan] = run(RefundLimitRule(), data)
    assert (orphan.subject, orphan.severity) == ("transaction:R0", Severity.MEDIUM)
    assert f.message == "Refunds of T1 total 11.00, more than its amount 10.00."
    assert f.evidence == {
        "transaction_id": "T1",
        "amount": "10.00",
        "refunded": "11.00",
        "refund_ids": ["R1"],
    }


def test_state_machine_includes_initial_states_without_transitions():
    machine = StateMachine(transitions={"a": frozenset({"b"})}, initial=frozenset({"draft"}))
    assert machine.states == {"a", "b", "draft"}


def test_tg001_messages():
    same = run(DuplicateTransactionRule(), ds(tx("T1"), tx("T1")))
    different = run(DuplicateTransactionRule(), ds(tx("T2", "1.00"), tx("T2", "2.00")))
    assert same[0].message == "Transaction id T1 appears 2 times with identical payloads."
    assert different[0].message == "Transaction id T2 appears 2 times with different payloads."
