"""OFG-003: ways in which an audit used to pass although something was wrong or unseen.

Every case here returned exit 0 / ``pass`` (or lost the report) before the fix.
"""

import io
import json

import pytest
from hypothesis import given
from hypothesis import strategies as st

from openfinguard import Dataset, Engine, Rule, Severity, parse_dataset
from openfinguard.cli import EXIT_FINDINGS, EXIT_INCOMPLETE, EXIT_OK, EXIT_USAGE, main
from openfinguard.cycles import find_cycles
from openfinguard.invariants import load_invariant_file
from openfinguard.loader import InputError, load_dataset_file


def line(pid, account, *, debit=None, credit=None, entry="E1", **extra):
    row = {"id": pid, "entry_id": entry, "account": account, "currency": "USD", **extra}
    if debit:
        row["debit"] = debit
    if credit:
        row["credit"] = credit
    return row


def payment(tx_id, **extra):
    base = {"id": tx_id, "amount": "10.00", "currency": "USD", "status": "settled", "account": "A"}
    return {**base, **extra}


BALANCED = [line("1", "A", debit="10"), line("2", "B", credit="10")]
BALANCED_E2 = [
    line("3", "A", debit="10", entry="E2"),
    line("4", "B", credit="10", entry="E2"),
]
UNREADABLE = [line("3", "A", debit="ten"), line("4", "B", credit="ten")]


@pytest.fixture
def audit(tmp_path):
    def run(doc, *args):
        path = tmp_path / "data.json"
        path.write_text(doc if isinstance(doc, str) else json.dumps(doc))
        out, err = io.StringIO(), io.StringIO()
        argv = ["audit", "-i", str(path), "--format", "json", *map(str, args)]
        code = main(argv, out=out, err=err)
        return code, json.loads(out.getvalue()) if out.getvalue() else None, err.getvalue()

    return run


def found(report):
    return {(f["rule_id"], f["subject"]) for f in report["findings"]}


@pytest.fixture
def rule_file(tmp_path):
    def write(body):
        path = tmp_path / "rules.py"
        path.write_text("import sys\nfrom openfinguard import *\n" + body)
        return path

    return write


# --- Nothing was checked ---------------------------------------------------------------


@pytest.mark.parametrize(
    ("doc", "args"),
    [
        ({}, ()),
        ({"postings": [], "transactions": []}, ()),
        ({"postings": BALANCED}, ("--exclude", "LG,TG,LN,WL,AC,DQ")),
        ({"postings": BALANCED}, ("--rules", "LN")),
        ({"tables": {"loan_paymentz": [{"id": "1"}]}}, ()),
    ],
)
def test_an_audit_that_checked_nothing_is_not_a_pass(audit, doc, args):
    code, report, _ = audit(doc, *args)
    assert code == EXIT_INCOMPLETE
    assert report["status"] == "incomplete"
    assert report["complete"] is False
    assert report["incomplete_reasons"] == ["nothing_checked"]


def test_engine_without_rules_is_incomplete():
    assert Engine([]).run(Dataset.build()).incomplete_reasons == ("nothing_checked",)


# --- Records that could not be read ----------------------------------------------------


@pytest.mark.parametrize(
    "args", [("--rules", "LG"), ("--exclude", "DQ"), ("--fail-on", "critical")]
)
def test_unreadable_records_never_pass(audit, args):
    code, report, _ = audit({"postings": BALANCED + UNREADABLE}, *args)
    assert code == EXIT_INCOMPLETE
    assert report["incomplete_reasons"] == ["unreadable_records"]
    assert report["dataset"]["unreadable_records"] == 2


def test_unreadable_records_still_fail_at_the_default_threshold(audit):
    code, report, _ = audit({"postings": BALANCED + UNREADABLE})
    assert code == EXIT_FINDINGS
    assert report["complete"] is True
    # With DQ001 excluded, a real finding is still a failure and not "incomplete".
    code, report, _ = audit({"postings": BALANCED[:1] + UNREADABLE}, "--exclude", "DQ")
    assert (code, report["incomplete_reasons"]) == (EXIT_FINDINGS, [])
    code, report, _ = audit({"postings": BALANCED})
    assert (code, report["dataset"]["unreadable_records"]) == (EXIT_OK, 0)


def test_library_status_matches_the_cli():
    class Quiet(Rule):
        id = "T-QUIET"

        def check(self, dataset):
            return []

    report = Engine([Quiet()]).run(parse_dataset({"postings": UNREADABLE}))
    assert report.status() == "incomplete"
    assert not report.complete
    assert Engine([Quiet()]).run(Dataset.build()).status(Severity.INFO) == "pass"


def test_dataset_hash_covers_unreadable_records_and_overrides():
    plain = parse_dataset({"postings": BALANCED}).fingerprint()
    assert parse_dataset({"postings": BALANCED + UNREADABLE}).fingerprint() != plain
    relaxed = parse_dataset({"postings": BALANCED, "currency_exponents": {"USD": 9}})
    assert relaxed.fingerprint() != plain


def test_precision_overrides_are_disclosed_in_the_report(audit):
    _, report, _ = audit({"postings": BALANCED, "currency_exponents": {"USD": 4}})
    assert report["dataset"]["currency_exponents"] == {"USD": 4}


# --- Input that silently lost or ignored data ------------------------------------------


def test_duplicate_json_keys_are_rejected(audit):
    lost = json.dumps([line("9", "A", debit="5")])
    code, _, err = audit(f'{{"postings": {lost}, "postings": {json.dumps(BALANCED)}}}')
    assert code == EXIT_USAGE
    assert "duplicate key 'postings'" in err


@pytest.mark.parametrize(
    ("row", "problem"),
    [
        (line("1", "A", credit="10", side="debit", amount="10"), "cannot be combined"),
        (line("1", "A", amount="10"), "is required when 'amount' is given"),
    ],
)
def test_ambiguous_posting_sides_are_reported(row, problem):
    dataset = parse_dataset({"postings": [row]})
    assert dataset.postings == ()
    assert problem in dataset.issues[0].problem


def test_side_with_empty_opposite_columns_is_fine():
    row = line("1", "A", side="credit", amount="10") | {"debit": "0.00", "credit": None}
    assert parse_dataset({"postings": [row]}).issues == ()


CONTRADICTORY = line("1", "A", debit="10.00", credit="0", amount="99.00")


@pytest.mark.parametrize(
    ("money", "field"),
    [
        ({"amount": "99.00", "debit": "10.00"}, "amount"),
        ({"amount": "99.00", "debit": "0", "credit": "10.00"}, "amount"),
        ({"amount": "-10.00", "debit": "10.00"}, "amount"),
        ({"amount": "10.01", "debit": "10.00"}, "amount"),
        ({"amount": "ten", "debit": "10.00"}, "amount"),
        ({"amount": "0", "debit": "0"}, "side"),
        ({"amount": "99.00", "debit": "0", "credit": "0"}, "side"),
        ({"amount": "0", "side": "debit", "debit": "10.00"}, "side"),
    ],
)
def test_contradictory_posting_amounts_are_unreadable(money, field):
    dataset = parse_dataset({"postings": [line("1", "A", **money)]})
    assert dataset.postings == ()
    assert [i.field for i in dataset.issues] == [field]


@pytest.mark.parametrize(
    ("money", "expected"),
    [
        ({"amount": "10.0", "debit": "10.00", "credit": "0.00"}, ("10.00", "0")),
        ({"amount": "10.00", "credit": "10.00"}, ("0", "10.00")),
        ({"amount": "0.00", "debit": "10.00"}, ("10.00", "0")),
        ({"amount": None, "debit": "10.00"}, ("10.00", "0")),
        ({"amount": "10.00", "side": "debit", "debit": "0.00", "credit": "0"}, ("10.00", "0")),
    ],
)
def test_agreeing_or_zero_filled_posting_amounts_are_read(money, expected):
    dataset = parse_dataset({"postings": [line("1", "A", **money)]})
    assert dataset.issues == ()
    assert [(str(p.debit), str(p.credit)) for p in dataset.postings] == [expected]


@pytest.mark.parametrize("args", [(), ("--fail-on", "critical"), ("--exclude", "DQ")])
def test_contradictory_posting_amount_never_passes(audit, args):
    rows = [CONTRADICTORY, line("2", "B", credit="10.00"), *BALANCED_E2]
    code, report, _ = audit({"postings": rows}, *args)
    assert code != EXIT_OK
    assert report["status"] != "pass"
    assert report["dataset"]["unreadable_records"] == 1


def test_contradictory_posting_amount_in_csv(tmp_path):
    (tmp_path / "postings.csv").write_text(
        "id,entry_id,account,currency,side,amount,debit,credit\n"
        "1,E1,A,USD,,99.00,10.00,\n"
        "2,E1,B,USD,credit,10.00,0.00,\n"
    )
    dataset = load_dataset_file(tmp_path)
    assert [(i.record_id, i.field) for i in dataset.issues] == [("1", "amount")]
    assert [p.id for p in dataset.postings] == ["2"]


def test_exponent_bomb_is_a_finding_not_a_gigabyte_string(tmp_path):
    path = tmp_path / "bomb.json"
    path.write_text(
        '{"postings": [{"id": "1", "entry_id": "E", "account": "A", "currency": "USD", '
        '"debit": 1e999999999, "credit": 1e-999999999}]}'
    )
    assert "more than 1000 digits" in load_dataset_file(path).issues[0].problem


def test_huge_json_integer_is_an_input_error(tmp_path):
    path = tmp_path / "int.json"
    path.write_text('{"postings": [{"id": ' + "9" * 5000 + "}]}")
    with pytest.raises(InputError, match="not valid JSON"):
        load_dataset_file(path)


# --- Guards ----------------------------------------------------------------------------


def test_postings_loaded_twice_balance_but_are_reported(audit):
    code, report, _ = audit({"postings": BALANCED + BALANCED})
    assert code == EXIT_FINDINGS
    assert found(report) == {("LG008", "posting:1"), ("LG008", "posting:2")}
    assert report["findings"][0]["evidence"] == {
        "collection": "postings",
        "posting_id": "1",
        "entry_id": "E1",
        "occurrences": 2,
        "identical": True,
        "debits": ["10", "10"],
        "credits": ["0", "0"],
    }


def test_posting_ids_may_repeat_across_entries(audit):
    second = [
        line("1", "A", debit="5", entry="E2"),
        line("2", "B", credit="5", entry="E2"),
    ]
    code, _, _ = audit({"postings": BALANCED + second})
    assert code == EXIT_OK


def test_duplicate_headers_and_conflicting_accounts(audit):
    code, report, _ = audit(
        {
            "entries": [{"id": "E1"}, {"id": "E1"}],
            "accounts": [
                {"code": "A", "type": "asset", "currency": "USD"},
                {"code": "A", "type": "asset", "currency": "EUR"},
                {"code": "B", "type": "asset", "currency": "USD"},
                {"code": "B", "type": "income", "currency": "EUR"},
            ],
            "postings": BALANCED,
        },
        "--rules",
        "LG008",
    )
    assert code == EXIT_FINDINGS
    assert [(f["subject"], f["severity"], f["message"]) for f in report["findings"]] == [
        ("entry:E1", "critical", "Entry id E1 appears 2 times."),
        ("account:B", "high", "Account B is defined 2 times with conflicting types."),
    ]


def test_same_account_and_currency_twice(audit):
    _, report, _ = audit(
        {"accounts": [{"code": "A", "type": "asset"}] * 2, "postings": BALANCED},
        "--rules",
        "LG008",
    )
    assert report["findings"][0]["message"] == "Account A is defined 2 times."
    assert report["findings"][0]["evidence"]["conflicting"] is False


def test_duplicate_posting_with_other_amount(audit):
    _, report, _ = audit({"postings": [*BALANCED, line("1", "A", debit="11")]}, "--rules", "LG008")
    assert "different content" in report["findings"][0]["message"]
    assert report["findings"][0]["evidence"]["debits"] == ["10", "11"]


def test_entries_that_reverse_each_other(audit):
    code, report, _ = audit(
        {
            "entries": [{"id": "E2", "reverses": "E1"}, {"id": "E1", "reverses": "E2"}],
            "postings": [
                *BALANCED,
                line("3", "A", credit="10", entry="E2"),
                line("4", "B", debit="10", entry="E2"),
            ],
        }
    )
    assert code == EXIT_FINDINGS
    (finding,) = report["findings"]
    assert finding["message"] == "Entries reverse each other in a cycle: E1 -> E2 -> E1."
    assert finding["evidence"] == {"entry_id": "E1", "cycle": ["E1", "E2"]}


def test_transactions_that_are_each_others_parent(audit):
    _, report, _ = audit(
        {"transactions": [payment("T2", parent_id="T1"), payment("T1", parent_id="T2")]}
    )
    (finding,) = report["findings"]
    assert finding["rule_id"] == "TG003"
    assert finding["message"] == (
        "Transactions are each other's parent in a cycle: T1 -> T2 -> T1."
    )
    assert finding["evidence"] == {"transaction_id": "T1", "cycle": ["T1", "T2"]}


@pytest.mark.parametrize(
    ("refs", "cycles"),
    [
        ({}, []),
        ({"a": "b", "b": "c"}, []),
        ({"a": "a"}, []),  # reported separately as a self reference
        ({"c": "a", "a": "b", "b": "c", "x": "a", "y": "y"}, [["a", "b", "c"]]),
        ({"z": "w", "w": "z", "b": "a", "a": "b"}, [["a", "b"], ["w", "z"]]),
    ],
)
def test_find_cycles(refs, cycles):
    assert find_cycles(refs) == cycles


@given(st.dictionaries(st.integers(0, 12).map(str), st.integers(0, 12).map(str)))
def test_find_cycles_matches_a_naive_search(refs):
    naive = set()
    for start in refs:
        seen, node = [], start
        while node in refs and node not in seen:
            seen.append(node)
            node = refs[node]
        if node == start and len(seen) > 1:
            naive.add(frozenset(seen))
    assert {frozenset(c) for c in find_cycles(refs)} == naive
    assert find_cycles(refs) == find_cycles(dict(reversed(refs.items())))


def test_transaction_currency_and_precision(audit):
    _, report, _ = audit(
        {
            "transactions": [
                payment("T1", amount="10.005"),
                payment("T2", currency="usd"),
                payment("T3", currency="JPY", amount="10"),
                payment("T4", currency=None),
            ]
        },
        "--rules",
        "TG007",
    )
    assert [(f["message"], f["evidence"]) for f in report["findings"]] == [
        (
            "Transaction T1 amount 10.005 has 3 decimal place(s); USD allows 2.",
            {
                "transaction_id": "T1",
                "amount": "10.005",
                "currency": "USD",
                "decimal_places": 3,
                "allowed_decimal_places": 2,
            },
        ),
        (
            "Transaction T2 uses an invalid currency code 'usd'.",
            {"transaction_id": "T2", "currency": "usd"},
        ),
    ]
    assert {f["severity"] for f in report["findings"]} == {"medium"}


def test_transaction_precision_honours_overrides(audit):
    doc = {"transactions": [payment("T1", amount="10.005")], "currency_exponents": {"USD": 3}}
    assert audit(doc, "--rules", "TG007")[0] == EXIT_OK


def test_refund_kind_is_case_insensitive(audit):
    _, report, _ = audit(
        {
            "transactions": [
                payment("T1"),
                payment("R", kind=" REFUND ", parent_id="T1", amount="99"),
            ]
        }
    )
    assert found(report) == {("TG006", "transaction:T1")}


def test_refunds_in_another_currency_are_not_added_up(audit):
    doc = {
        "transactions": [
            payment("T1"),
            payment("R1", kind="refund", parent_id="T1", currency="JPY", amount="1000"),
            payment("R2", kind="refund", parent_id="T1", currency=None, amount="4"),
            payment("R3", kind="refund", parent_id="T1", amount="7"),
        ]
    }
    _, report, _ = audit(doc, "--rules", "TG006")
    assert [(f["message"], f["evidence"]) for f in report["findings"]] == [
        (
            "Refunds of T1 use another currency than its USD, so they cannot be checked "
            "against its amount.",
            {
                "transaction_id": "T1",
                "currency": "USD",
                "refund_ids": ["R1"],
                "refund_currencies": ["JPY"],
            },
        ),
        (
            "Refunds of T1 total 11, more than its amount 10.00.",
            {
                "transaction_id": "T1",
                "amount": "10.00",
                "refunded": "11",
                "refund_ids": ["R2", "R3"],
            },
        ),
    ]


def test_equal_amounts_with_another_scale_are_the_same_payload(audit):
    _, report, _ = audit(
        {
            "transactions": [
                payment("T1", amount="10.0", idempotency_key="K"),
                payment("T2", amount="10.00", idempotency_key="K"),
            ]
        }
    )
    assert report["findings"][0]["evidence"]["kind"] == "duplicate_execution"


def test_invisible_characters_in_identifiers(audit):
    _, report, _ = audit({"transactions": [payment("T1"), payment("T1\u200b")]})
    assert found(report) == {("TG003", "transaction:T1\u200b"), ("TG003", "transaction:t1")}


@pytest.mark.parametrize(
    ("tables", "rules", "expected"),
    [
        (
            {
                "loan_payments": [
                    {
                        "id": "P",
                        "loan_id": "L",
                        "amount": "10",
                        "principal": "5",
                        "interest": "1",
                        "fees": "4,0",
                    }
                ],
                "loans": [{"id": "L", "principal": "5"}],
            },
            "LN",
            {("LN001", "loan_payment:P")},
        ),
        (
            {"loans": [{"id": "L", "principal": "5", "outstanding_principal": "99,0"}]},
            "LN",
            {("LN002", "loan:L")},
        ),
        (
            {"loans": [{"id": "L", "principal": "5", "status": " CLOSED"}]},
            "LN",
            {("LN002", "loan:L")},
        ),
        (
            {
                "loans": [{"id": "L", "principal": "5"}],
                "loan_payments": [{"id": "P", "loan_id": "L", "principal": "x"}],
            },
            "LN002",
            {("LN002", "loan_payment:P")},
        ),
        (
            {"loans": [{"principal": "5"}], "loan_payments": [{"id": "P"}]},
            "LN003",
            {("LN003", "loan_payment:P")},
        ),
        ({"loans": [{"id": "L"}, {"id": "L"}]}, "LN004", {("LN004", "loan:L")}),
        ({"wallets": [{"id": "W", "balance": "-1,0"}]}, "WL002", {("WL002", "wallet:W")}),
        (
            {"wallets": [{"balance": "0"}], "wallet_movements": [{"id": "M"}]},
            "WL003",
            {("WL003", "wallet_movement:M")},
        ),
        (
            {"wallet_movements": [{"id": "M"}, {"id": "M"}, {"id": None}, {"id": None}]},
            "WL004",
            {("WL004", "wallet_movement:M")},
        ),
    ],
)
def test_pack_rules_report_what_they_cannot_evaluate(audit, tables, rules, expected):
    code, report, _ = audit({"tables": tables}, "--rules", rules)
    assert code == EXIT_FINDINGS
    assert found(report) == expected


# --- Custom rules ----------------------------------------------------------------------


def test_a_rule_cannot_end_the_audit_with_success(audit, rule_file):
    body = "@invariant('X1')\ndef r(ds):\n    sys.exit(0)\n    yield\n"
    code, report, _ = audit({"postings": BALANCED}, "--invariants", rule_file(body))
    assert code == EXIT_INCOMPLETE
    assert report["errors"] == [{"rule_id": "X1", "error": "SystemExit: 0"}]


@pytest.mark.parametrize("body", ["sys.exit(0)\n", "raise KeyError('z')\n", "def broken(:\n"])
def test_invariant_file_that_cannot_be_loaded_is_a_usage_error(audit, rule_file, body):
    code, _, err = audit({"postings": BALANCED}, "--invariants", rule_file(body))
    assert code == EXIT_USAGE
    assert "cannot load rules.py" in err


def test_rule_class_without_an_instance_is_an_error(rule_file):
    body = (
        "class Forgotten(Rule):\n    id = 'X9'\n"
        "class Base(Rule):\n    pass\n"
        "@invariant('X1')\ndef r(ds):\n    return []\n"
    )
    with pytest.raises(ValueError, match=r"never instantiated.*Forgotten"):
        load_invariant_file(rule_file(body))


def test_rules_in_lists_are_found_once(rule_file):
    body = (
        "class A(Rule):\n    id = 'X1'\n"
        "@invariant('X2')\ndef r(ds):\n    return []\n"
        "alias = r\nRULES = [A(), r]\n"
    )
    assert sorted(r.id for r in load_invariant_file(rule_file(body))) == ["X1", "X2"]


def test_lowercase_rule_ids_can_be_selected(audit, rule_file):
    body = "@invariant('app1')\ndef r(ds):\n    yield Violation('a', 'b')\n"
    code, report, _ = audit(
        {"postings": BALANCED}, "--invariants", rule_file(body), "--rules", "APP1"
    )
    assert code == EXIT_FINDINGS
    assert found(report) == {("app1", "a")}


def test_findings_before_a_crash_are_kept(audit, rule_file):
    body = (
        "@invariant('X1')\ndef r(ds):\n    yield Violation('a', 'b')\n    raise RuntimeError('x')\n"
    )
    code, report, _ = audit({"postings": BALANCED}, "--invariants", rule_file(body))
    assert code == EXIT_INCOMPLETE
    assert found(report) == {("X1", "a")}
    assert report["rules"][-1] == {
        "rule_id": "X1",
        "status": "error",
        "findings": 1,
        "truncated": False,
    }


@pytest.mark.parametrize(
    "violation",
    [
        "Violation('a', 'b', {1: 1, 'a': 2})",
        "Violation('a', 'b', {'x': float('nan')})",
        "Violation('a', 'b', loop)",
        "Violation(1, 'b')",
        "Violation('a', None)",
        "Violation('a', 'b', severity='high')",
        "'not a violation'",
    ],
)
def test_unreportable_findings_are_rule_errors(audit, rule_file, violation):
    body = f"loop = {{}}\nloop['x'] = loop\n@invariant('X1')\ndef r(ds):\n    yield {violation}\n"
    code, report, _ = audit({"postings": BALANCED}, "--invariants", rule_file(body))
    assert code == EXIT_INCOMPLETE
    assert report["incomplete_reasons"] == ["rule_error"]


def test_plain_rule_yielding_something_else_is_a_rule_error():
    class Wrong(Rule):
        id = "T-WRONG"

        def check(self, dataset):
            return ["text"]

    assert "Finding" in Engine([Wrong()]).run(Dataset.build()).errors[0].error


# --- Output ----------------------------------------------------------------------------


@pytest.mark.parametrize("fmt", ["json", "markdown", "terminal"])
def test_lone_surrogates_do_not_lose_the_report(tmp_path, fmt):
    data, target = tmp_path / "d.json", tmp_path / "report"
    data.write_text(json.dumps({"transactions": [payment("T1", status="\ud800")]}))
    argv = ["audit", "-i", str(data), "--format", fmt, "-o", str(target)]
    assert main(argv) == EXIT_FINDINGS
    text = target.read_text(encoding="utf-8")
    assert "TG004" in text
    if fmt == "json":
        assert json.loads(text)["findings"][0]["evidence"]["status"] == "\ud800"


def test_console_that_cannot_encode_the_data_still_gets_valid_json(tmp_path):
    data = tmp_path / "d.json"
    data.write_text(json.dumps({"transactions": [payment("T1", status="\U0001f600é")]}))
    raw = io.BytesIO()
    stream = io.TextIOWrapper(raw, encoding="ascii")
    assert main(["audit", "-i", str(data), "--format", "json"], out=stream) == EXIT_FINDINGS
    stream.flush()
    assert json.loads(raw.getvalue())["findings"][0]["evidence"]["status"] == "\U0001f600é"
    assert main(["audit", "-i", str(data)], out=stream) == EXIT_FINDINGS


def test_output_never_overwrites_the_input(tmp_path):
    data = tmp_path / "d.json"
    data.write_text(json.dumps({"postings": BALANCED}))
    link = tmp_path / "link.json"
    link.symlink_to(data)
    before = data.read_bytes()
    for target in (data, link):
        err = io.StringIO()
        assert main(["audit", "-i", str(data), "-o", str(target)], err=err) == EXIT_USAGE
        assert "would overwrite the input" in err.getvalue()
    assert data.read_bytes() == before


@pytest.mark.parametrize("target", ["missing/report.json", "."])
def test_unwritable_output_fails_before_the_audit(tmp_path, target):
    err = io.StringIO()
    code = main(["audit", "-i", "does-not-matter.json", "-o", str(tmp_path / target)], err=err)
    assert code == EXIT_USAGE
    assert "cannot write" in err.getvalue()


def test_demo_outputs_must_differ(tmp_path):
    target = str(tmp_path / "x.json")
    err = io.StringIO()
    assert main(["demo", "-o", target, "--write-dataset", target], err=err) == EXIT_USAGE
