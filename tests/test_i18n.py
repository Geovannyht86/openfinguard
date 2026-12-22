"""Languages change words, never facts: same evidence, fingerprints, amounts and verdict."""

import json
import re

import pytest

from openfinguard import Dataset, Engine, Finding, Severity, default_rules, parse_dataset
from openfinguard.audit import render_json, render_markdown, render_terminal, report_to_dict
from openfinguard.demo import DEMO_AS_OF, defective_document
from openfinguard.i18n import _MESSAGES_ES, _RULES_ES, LABELS, LANGUAGES, localize, localize_rule

# One record per message that the demo does not already produce.
EXTRA = {
    "accounts": [
        {"code": "A", "type": "asset"},
        {"code": "A", "type": "income"},
        {"code": "L", "type": "liability"},
        {},
        {"code": " "},
        {"code": 1.5},
        {"code": "x" * 600},
        {"code": "C", "contra": "maybe"},
        "text",
    ],
    "entries": [{"id": "SELF", "reverses": "SELF"}, {"id": "DUP"}, {"id": "DUP"}],
    "postings": [
        {"id": "1", "entry_id": "DUP", "account": "L", "currency": "usd", "debit": "-1"},
        {"id": "2", "entry_id": "DUP", "account": "L", "currency": "USD", "debit": "5"},
        {"id": "2", "entry_id": "DUP", "account": "L", "currency": "USD", "debit": "6"},
        {"id": "3", "entry_id": "DUP", "account": "L", "currency": "USD"},
        {
            "id": "4",
            "entry_id": "E",
            "account": "A",
            "currency": "USD",
            "side": "left",
            "amount": "1",
        },
        {"id": "5", "entry_id": "E", "account": "A", "currency": "USD", "side": "debit"},
        {"id": "6", "entry_id": "E", "account": "A", "currency": "USD", "amount": "1"},
        {
            "id": "7",
            "entry_id": "E",
            "account": "A",
            "currency": "USD",
            "side": "debit",
            "amount": "1",
            "credit": "1",
        },
        {"id": "8", "entry_id": "E", "account": "A", "currency": "USD", "debit": True},
        {"id": "9", "entry_id": "E", "account": "A", "currency": "USD", "debit": 0.1},
        {"id": "10", "entry_id": "E", "account": "A", "currency": "USD", "debit": []},
        {"id": "11", "entry_id": "E", "account": "A", "currency": "USD", "debit": 10**2000},
        {
            "id": "12",
            "entry_id": "E",
            "account": "A",
            "currency": "USD",
            "debit": "1",
            "amount": "2",
        },
    ],
    "transactions": [
        {"id": "D", "amount": "1", "currency": "USD", "status": "settled", "account": "a"},
        {"id": "D", "amount": "2", "currency": "USD", "status": "settled", "account": "a"},
        {"id": "OWN", "parent_id": "OWN"},
        {"id": "C1", "parent_id": "C2"},
        {"id": "C2", "parent_id": "C1", "currency": "xx"},
        {"id": "R", "kind": "refund", "parent_id": "D", "currency": "EUR", "amount": "1"},
        {"id": "NOPARENT", "kind": "refund", "amount": "1"},
        {"id": "H1", "status": "settled", "status_history": ["captured"]},
        {"id": "BAD1", "created_at": "yesterday"},
        {"id": "BAD2", "status_history": 5},
    ],
    "tables": {
        "loan_payments": [
            {"id": "P", "loan_id": "L", "amount": "x", "principal": "9", "interest": "0"},
            {"id": "Q", "loan_id": "L", "interest": "0"},
        ],
        "loans": [{"id": "L", "principal": "5"}, {"id": "M", "principal": "z"}],
        "wallets": [{"id": "W"}, {"id": "W", "balance": "1,0"}],
        "wallet_movements": [{"id": "V", "wallet_id": "W"}],
    },
}


def run(document):
    return Engine(default_rules(as_of=DEMO_AS_OF)).run(parse_dataset(document))


@pytest.fixture(scope="module")
def findings():
    return [*run(defective_document()).findings, *run(EXTRA).findings]


def shape(message):
    return re.sub(r"\S*\d\S*|'[^']*'", "?", message)


def test_every_built_in_message_has_a_spanish_version(findings):
    untranslated = [f.message for f in findings if localize(f, "es")[0] == f.message]
    assert untranslated == []
    # Far more than one message per rule: the fixture reaches the variants too.
    assert len({(f.rule_id, shape(f.message)) for f in findings}) > 60


def test_spanish_text_has_no_untranslated_problem(findings):
    english = re.compile(
        r"\b(must|is required|amount|cannot|not allowed|both|digits|contradicts)\b"
    )
    for finding in findings:
        message, recommendation = localize(finding, "es")
        quoted = re.sub(r"'[^']*'", "", message)
        assert not english.search(quoted), message
        assert recommendation != finding.recommendation


def test_spanish_messages_keep_ids_and_amounts(findings):
    for finding in findings:
        spanish = localize(finding, "es")[0]
        subject = finding.subject.split(":", 1)[1]
        if not subject.startswith("t16"):  # that subject is a normalised id
            assert subject.strip() in spanish, spanish
        # Every amount with decimals in the English text appears, or its evidence does.
        for amount in re.findall(r"\d+\.\d+", finding.message.split(" like ")[0]):
            assert amount in spanish or finding.rule_id == "LN001", (finding.message, spanish)


def test_catalogues_are_complete():
    rules = {r.id for r in default_rules()}
    assert set(_RULES_ES) == set(_MESSAGES_ES) == rules
    assert set(LABELS) == set(LANGUAGES)
    assert set(LABELS["en"]) == set(LABELS["es"])
    for rule in default_rules():
        described = rule.describe()
        spanish = localize_rule(described, "es")
        assert all(spanish[k] != described[k] for k in ("name", "description", "recommendation"))
        assert all(spanish[k] == described[k] for k in ("id", "module", "severity"))
        assert localize_rule(described, "en") == described


def test_language_changes_only_words():
    report = run(defective_document())
    en, es = (json.loads(render_json(report, lang=lang)) for lang in LANGUAGES)
    assert (en["language"], es["language"]) == ("en", "es")
    translated = {"message", "recommendation"}
    for a, b in zip(en.pop("findings"), es.pop("findings"), strict=True):
        assert {k: v for k, v in a.items() if k not in translated} == {
            k: v for k, v in b.items() if k not in translated
        }
        assert a["message"] != b["message"]
    for data in (en, es):
        del data["language"], data["disclaimer"]
    assert en == es


def test_custom_rules_are_shown_as_written():
    custom = Finding("LG002", Severity.HIGH, "s", "my message", "my advice", {"entry_id": "E"})
    assert localize(custom, "es") == ("my message", "my advice")
    rule = {"id": "LG002", "name": "n", "description": "mine", "recommendation": "r"}
    assert localize_rule(rule, "es") == rule


def test_unexpected_evidence_falls_back_to_the_original_message():
    advice = next(r for r in default_rules() if r.id == "LG002").recommendation
    odd = Finding("LG002", Severity.HIGH, "s", "original", advice, {})
    message, recommendation = localize(odd, "es")
    assert message == "original"
    assert recommendation.startswith("Ubique la línea")


def test_reports_in_spanish():
    report = run(defective_document())
    terminal = render_terminal(report, lang="es")
    assert "Resultado: NO APROBADA (falla desde baja o superior)" in terminal
    assert "El asiento E10 está descuadrado en USD: débitos 100.00, créditos 90.00." in terminal
    assert "No es una auditoría financiera" in terminal
    markdown = render_markdown(report, lang="es")
    assert markdown.startswith("# Informe de auditoría de OpenFinGuard")
    assert "| Crítica | 15 |" in markdown
    empty = render_terminal(Engine([]).run(Dataset.build()), lang="es")
    assert "Resultado: INCOMPLETA" in empty
    assert "Ninguna regla tuvo datos que revisar" in empty
    assert report_to_dict(report, lang="es")["status"] == "fail"  # machine values never change
