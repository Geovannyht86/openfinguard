import itertools
from decimal import Decimal

import pytest
from hypothesis import assume, given
from hypothesis import strategies as st

from openfinguard import Account, Dataset, JournalEntry, Severity
from openfinguard.ledger import (
    BalancedEntryRule,
    DoubleEntryRule,
    MonetaryPrecisionRule,
    OrphanPostingRule,
    PostingSideRule,
    ReversalConsistencyRule,
    TrialBalanceRule,
    ledger_rules,
)

from .conftest import books, entry, posting, run, subjects

GOOD = entry("E1", ("1000", "debit", "100.00"), ("4000", "credit", "100.00"))


def test_clean_books_pass_every_ledger_rule():
    ds = books(
        GOOD,
        entry(
            "E2",
            ("5000", "debit", "40.00"),
            ("1000", "credit", "15.00"),
            ("2000", "credit", "25.00"),
        ),
    )
    for rule in ledger_rules():
        assert run(rule, ds) == [], rule.id


def test_ledger_rules_not_applicable_without_ledger_data():
    for rule in ledger_rules():
        assert not rule.applies(Dataset.build())


# LG001 -------------------------------------------------------------------


def test_lg001_single_posting_entry():
    findings = run(DoubleEntryRule(), books(entry("E9", ("1000", "debit", "5.00"))))
    assert subjects(findings) == ["entry:E9"]
    assert findings[0].evidence["posting_count"] == 1
    assert findings[0].evidence["has_credit"] is False


def test_lg001_entry_without_postings():
    ds = Dataset.build(entries=[JournalEntry("E-empty")])
    findings = run(DoubleEntryRule(), ds)
    assert subjects(findings) == ["entry:E-empty"]
    assert findings[0].evidence["posting_count"] == 0


def test_lg001_two_debits_and_no_credit_is_not_double_entry():
    ds = books(entry("E3", ("1000", "debit", "5.00"), ("5000", "debit", "5.00")))
    assert subjects(run(DoubleEntryRule(), ds)) == ["entry:E3"]


def test_lg001_uses_posting_groups_when_no_headers():
    ds = Dataset.build(postings=[posting("X", "1000", debit="1.00")])
    assert subjects(run(DoubleEntryRule(), ds)) == ["entry:X"]


# LG002 -------------------------------------------------------------------


def test_lg002_detects_unbalanced_entry_with_exact_difference():
    ds = books(entry("E1", ("1000", "debit", "100.00"), ("4000", "credit", "99.99")))
    [finding] = run(BalancedEntryRule(), ds)
    assert finding.severity is Severity.CRITICAL
    assert finding.evidence["difference"] == "0.01"
    assert finding.evidence["total_debit"] == "100.00"
    assert finding.evidence["posting_ids"] == ["E1-1", "E1-2"]


def test_lg002_balances_are_checked_per_currency():
    # 100 USD against 100 EUR is not balanced even though the numbers match.
    ds = Dataset.build(
        postings=[
            posting("E1", "1000", debit="100", currency="USD"),
            posting("E1", "4000", credit="100", currency="EUR"),
        ]
    )
    assert sorted(f.evidence["currency"] for f in run(BalancedEntryRule(), ds)) == ["EUR", "USD"]


def test_lg002_one_cent_on_huge_amounts_is_detected():
    big = "9" * 30 + ".00"
    ds = books(entry("E1", ("1000", "debit", big), ("4000", "credit", "9" * 30 + ".01")))
    [finding] = run(BalancedEntryRule(), ds)
    assert finding.evidence["difference"] == "-0.01"


# LG003 -------------------------------------------------------------------


@pytest.mark.parametrize(
    ("debit", "credit", "problem"),
    [
        ("5", "5", "both debit and credit are non-zero"),
        ("0", "0", "both debit and credit are zero"),
        ("-5", "0", "negative amount"),
        ("0", "-5", "negative amount"),
    ],
)
def test_lg003_invalid_posting_sides(debit, credit, problem):
    ds = Dataset.build(postings=[posting("E1", "1000", debit=debit, credit=credit, id="P1")])
    [finding] = run(PostingSideRule(), ds)
    assert problem in finding.evidence["problems"]


def test_lg003_valid_postings_pass():
    assert run(PostingSideRule(), books(GOOD)) == []


# LG004 -------------------------------------------------------------------


def test_lg004_posting_without_entry_header():
    ds = Dataset.build(
        entries=[JournalEntry("E1")],
        postings=[
            posting("E1", "1000", debit=1, id="ok"),
            posting("E404", "1000", debit=1, id="orphan"),
        ],
    )
    [finding] = run(OrphanPostingRule(), ds)
    assert finding.subject == "posting:orphan"
    assert finding.evidence["missing_entry_id"] == "E404"


def test_lg004_posting_to_unknown_account():
    ds = books(GOOD, accounts=[Account("1000", "asset")])
    [finding] = run(OrphanPostingRule(), ds)
    assert finding.evidence["missing_account"] == "4000"


def test_lg004_reference_checks_are_skipped_without_reference_data():
    ds = Dataset.build(postings=[posting("E404", "9999", debit=1)])
    assert run(OrphanPostingRule(), ds) == []


# LG005 -------------------------------------------------------------------


@pytest.mark.parametrize(
    ("amount", "currency", "bad"),
    [
        ("10.00", "USD", False),
        ("10.005", "USD", True),
        ("100", "JPY", False),
        ("100.5", "JPY", True),
        ("1.234", "KWD", False),
        ("1.2345", "KWD", True),
        ("10.500", "USD", False),
    ],
)
def test_lg005_precision_per_currency(amount, currency, bad):
    ds = Dataset.build(postings=[posting("E1", "1000", debit=amount, currency=currency)])
    assert bool(run(MonetaryPrecisionRule(), ds)) is bad


@pytest.mark.parametrize(
    ("amount", "bad"),
    [("1" * 60 + "." + "1" * 30, True), ("1" * 60 + ".12" + "0" * 28, False)],
)
def test_lg005_widest_valid_amount_does_not_crash(amount, bad):
    # OFG-002-02: 90-digit coefficients used to raise decimal.Inexact.
    ds = Dataset.build(postings=[posting("E1", "1000", debit=amount)])
    assert bool(run(MonetaryPrecisionRule(), ds)) is bad


def test_lg005_checks_credit_side_too():
    ds = Dataset.build(postings=[posting("E1", "1000", credit="0.001")])
    [finding] = run(MonetaryPrecisionRule(), ds)
    assert finding.evidence["side"] == "credit"


def test_lg005_invalid_currency_code():
    ds = Dataset.build(postings=[posting("E1", "1000", debit="1", currency="usd")])
    [finding] = run(MonetaryPrecisionRule(), ds)
    assert "invalid currency" in finding.message


def test_lg005_respects_dataset_exponent_override():
    ds = Dataset.build(
        postings=[posting("E1", "1000", debit="1.0001", currency="USD")],
        currency_exponents={"USD": 4},
    )
    assert run(MonetaryPrecisionRule(), ds) == []


# LG006 -------------------------------------------------------------------

ORIGINAL = entry("E1", ("1000", "debit", "50.00"), ("4000", "credit", "50.00"))


def test_lg006_correct_reversal_passes():
    rev = entry("R1", ("4000", "debit", "50.00"), ("1000", "credit", "50.00"), reverses="E1")
    assert run(ReversalConsistencyRule(), books(ORIGINAL, rev)) == []


def test_lg006_reversal_with_wrong_amount():
    rev = entry("R1", ("4000", "debit", "40.00"), ("1000", "credit", "40.00"), reverses="E1")
    [finding] = run(ReversalConsistencyRule(), books(ORIGINAL, rev))
    assert finding.subject == "entry:R1"
    assert {m["account"] for m in finding.evidence["mismatches"]} == {"1000", "4000"}


def test_lg006_reversal_that_repeats_instead_of_mirrors():
    rev = entry("R1", ("1000", "debit", "50.00"), ("4000", "credit", "50.00"), reverses="E1")
    assert subjects(run(ReversalConsistencyRule(), books(ORIGINAL, rev))) == ["entry:R1"]


def test_lg006_reversal_to_other_account():
    rev = entry("R1", ("4100", "debit", "50.00"), ("1000", "credit", "50.00"), reverses="E1")
    [finding] = run(ReversalConsistencyRule(), books(ORIGINAL, rev))
    assert {m["account"] for m in finding.evidence["mismatches"]} == {"4000", "4100"}


def test_lg006_missing_target_and_self_reversal():
    missing = entry("R1", ("4000", "debit", "1"), ("1000", "credit", "1"), reverses="E404")
    selfrev = entry("R2", ("4000", "debit", "1"), ("1000", "credit", "1"), reverses="R2")
    findings = run(ReversalConsistencyRule(), books(missing, selfrev))
    assert subjects(findings) == ["entry:R1", "entry:R2"]


def test_lg006_double_reversal():
    r1 = entry("R1", ("4000", "debit", "50.00"), ("1000", "credit", "50.00"), reverses="E1")
    r2 = entry("R2", ("4000", "debit", "50.00"), ("1000", "credit", "50.00"), reverses="E1")
    [finding] = run(ReversalConsistencyRule(), books(ORIGINAL, r1, r2))
    assert finding.subject == "entry:E1"
    assert finding.evidence["reversed_by"] == ["R1", "R2"]


# LG007 -------------------------------------------------------------------


def test_lg007_trial_balance_detects_orphan_side():
    ds = Dataset.build(
        postings=[
            posting("E1", "1000", debit="10"),
            posting("E1", "4000", credit="10"),
            posting("E2", "1000", debit="3", currency="EUR"),
        ]
    )
    [finding] = run(TrialBalanceRule(), ds)
    assert finding.subject == "ledger:EUR"
    assert finding.evidence["difference"] == "3"


# Properties ---------------------------------------------------------------

amounts = st.decimals(min_value=Decimal("0.01"), max_value=Decimal("1e12"), places=2)


@st.composite
def balanced_entry(draw, entry_id="E"):
    debits = draw(st.lists(amounts, min_size=1, max_size=6))
    total = sum(debits, Decimal(0))
    # Split the total into 1..4 credit lines that add up exactly.
    cuts = sorted(
        draw(st.lists(st.integers(1, int(total * 100) - 1), max_size=3, unique=True))
        if total > Decimal("0.01")
        else []
    )
    points = [Decimal(0), *(Decimal(c) / 100 for c in cuts), total]
    credits = [b - a for a, b in itertools.pairwise(points)]
    lines = [("1000", "debit", str(d)) for d in debits] + [
        ("4000", "credit", str(c)) for c in credits
    ]
    return entry(entry_id, *lines)


@given(balanced_entry())
def test_property_balanced_entries_have_no_balance_findings(e):
    ds = books(e)
    assert run(BalancedEntryRule(), ds) == []
    assert run(TrialBalanceRule(), ds) == []
    assert run(DoubleEntryRule(), ds) == []


@given(balanced_entry(), amounts)
def test_property_any_perturbation_is_detected(e, delta):
    header, lines = e
    first = lines[0]
    broken = [
        first.__class__(
            first.id,
            first.entry_id,
            first.account,
            first.currency,
            first.debit + delta,
            first.credit,
        ),
        *lines[1:],
    ]
    [finding] = run(BalancedEntryRule(), books((header, broken)))
    assert Decimal(finding.evidence["difference"]) == delta


@given(balanced_entry())
def test_property_exact_mirror_is_a_valid_reversal(e):
    header, lines = e
    mirrored = [
        p.__class__(f"R-{p.id}", "R", p.account, p.currency, p.credit, p.debit) for p in lines
    ]
    ds = books(e, (JournalEntry("R", reverses=header.id), mirrored))
    assert run(ReversalConsistencyRule(), ds) == []


@given(balanced_entry(), amounts)
def test_property_non_mirrored_reversal_is_detected(e, delta):
    header, lines = e
    mirrored = [
        p.__class__(f"R-{p.id}", "R", p.account, p.currency, p.credit, p.debit) for p in lines
    ]
    first = mirrored[0]
    assume(first.credit + delta != first.credit)
    mirrored[0] = first.__class__(
        first.id, "R", first.account, first.currency, first.debit, first.credit + delta
    )
    ds = books(e, (JournalEntry("R", reverses=header.id), mirrored))
    assert subjects(run(ReversalConsistencyRule(), ds)) == ["entry:R"]


# Edge cases found by mutation testing ---------------------------------------


def test_lg001_two_credits_and_no_debit_is_not_double_entry():
    ds = books(entry("E4", ("1000", "credit", "5.00"), ("5000", "credit", "5.00")))
    [finding] = run(DoubleEntryRule(), ds)
    assert finding.message == (
        "Entry E4 is not double entry: 2 posting(s), debit side missing, credit side present."
    )
    assert finding.evidence == {
        "entry_id": "E4",
        "posting_count": 2,
        "has_debit": False,
        "has_credit": True,
        "posting_ids": ["E4-1", "E4-2"],
    }


def test_lg005_keeps_checking_after_an_invalid_currency():
    ds = Dataset.build(
        postings=[
            posting("E1", "1000", debit="1", currency="usd", id="bad-ccy"),
            posting("E1", "1000", debit="1.001", currency="USD", id="bad-precision"),
        ]
    )
    findings = run(MonetaryPrecisionRule(), ds)
    assert [f.evidence for f in findings] == [
        {"posting_id": "bad-ccy", "currency": "usd"},
        {
            "posting_id": "bad-precision",
            "side": "debit",
            "amount": "1.001",
            "currency": "USD",
            "decimal_places": 3,
            "allowed_decimal_places": 2,
        },
    ]
    assert findings[0].subject == "posting:bad-ccy"
    assert findings[1].message == (
        "Posting bad-precision debit 1.001 has 3 decimal place(s); USD allows 2."
    )


def test_lg006_keeps_checking_after_self_and_missing_reversals():
    selfrev = entry("R0", ("4000", "debit", "1"), ("1000", "credit", "1"), reverses="R0")
    missing = entry("R1", ("4000", "debit", "1"), ("1000", "credit", "1"), reverses="E404")
    bad = entry("R2", ("4000", "debit", "10"), ("1000", "credit", "10"), reverses="E1")
    findings = run(ReversalConsistencyRule(), books(selfrev, missing, ORIGINAL, bad))
    assert [(f.subject, f.message, dict(f.evidence)) for f in findings[:2]] == [
        ("entry:R0", "Entry R0 claims to reverse itself.", {"entry_id": "R0", "reverses": "R0"}),
        (
            "entry:R1",
            "Entry R1 reverses entry E404, which does not exist.",
            {"entry_id": "R1", "reverses": "E404"},
        ),
    ]
    assert findings[2].subject == "entry:R2"


def test_lg006_reversal_of_entry_without_lines():
    header_only = (JournalEntry("E1"), [])
    rev = entry("R1", ("4000", "debit", "5"), ("1000", "credit", "5"), reverses="E1")
    [finding] = run(ReversalConsistencyRule(), books(header_only, rev))
    assert finding.evidence["mismatches"] == [
        {"account": "1000", "currency": "USD", "expected_net": "0", "actual_net": "-5"},
        {"account": "4000", "currency": "USD", "expected_net": "0", "actual_net": "5"},
    ]


def test_lg006_reversal_without_lines():
    rev = (JournalEntry("R1", reverses="E1"), [])
    [finding] = run(ReversalConsistencyRule(), books(ORIGINAL, rev))
    assert finding.evidence["mismatches"] == [
        {"account": "1000", "currency": "USD", "expected_net": "-50.00", "actual_net": "0"},
        {"account": "4000", "currency": "USD", "expected_net": "50.00", "actual_net": "0"},
    ]


def test_lg002_currency_present_on_one_side_only():
    ds = Dataset.build(postings=[posting("E1", "1000", debit="7", currency="EUR")])
    [finding] = run(BalancedEntryRule(), ds)
    assert finding.evidence == {
        "entry_id": "E1",
        "currency": "EUR",
        "total_debit": "7",
        "total_credit": "0",
        "difference": "7",
        "posting_ids": [ds.postings[0].id],
    }


def test_lg003_lists_every_problem_in_the_message():
    ds = Dataset.build(postings=[posting("E1", "1000", debit="-5", credit="3", id="P1")])
    [finding] = run(PostingSideRule(), ds)
    assert finding.message == (
        "Posting P1 in entry E1: negative amount; both debit and credit are non-zero."
    )


def test_lg004_unknown_account_reports_complete_evidence():
    ds = books(GOOD, accounts=[Account("1000", "asset")])
    [finding] = run(OrphanPostingRule(), ds)
    assert finding.subject == "posting:E1-2"
    assert finding.message == (
        "Posting E1-2 references account 4000, which is not in the chart of accounts."
    )
    assert finding.evidence == {
        "posting_id": "E1-2",
        "entry_id": "E1",
        "missing_account": "4000",
    }


def test_lg007_reports_complete_evidence_for_credit_excess():
    ds = Dataset.build(postings=[posting("E1", "4000", credit="3.25", currency="EUR")])
    [finding] = run(TrialBalanceRule(), ds)
    assert finding.subject == "ledger:EUR"
    assert finding.severity is Severity.CRITICAL
    assert finding.message == "Ledger does not balance in EUR: debits 0 vs credits 3.25."
    assert finding.evidence == {
        "currency": "EUR",
        "total_debit": "0",
        "total_credit": "3.25",
        "difference": "-3.25",
    }
