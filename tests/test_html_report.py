"""The HTML report: complete, inert whatever the data says, and self-contained."""

import base64
import hashlib
import re
from html.parser import HTMLParser

import pytest
from hypothesis import given
from hypothesis import strategies as st

from openfinguard import Dataset, Engine, Limits, Rule, Severity, default_rules, parse_dataset
from openfinguard.demo import DEMO_AS_OF, clean_document, defective_document
from openfinguard.html_report import render_html

HOSTILE = "<script>alert(1)</script>\"'><img src=x onerror=alert(1)></style>&lt;\x1b\u202e\u200b"


class Page(HTMLParser):
    """Collects what a browser would see."""

    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.tags, self.attrs, self.text = [], [], []
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        self.attrs += [(tag, k, v) for k, v in attrs]

    def handle_data(self, data):
        self.text.append(data)

    @property
    def visible(self):
        return "".join(self.text)


class Custom(Rule):
    id = "T-1"
    name = "custom"
    module = "Test"

    def __init__(self, *findings, crash=None, name="custom"):
        self.args, self.crash, self.name = findings, crash, name

    def check(self, dataset):
        for args in self.args:
            yield self.finding(*args, recommendation=self.crash or "fix")
        if self.crash:
            raise RuntimeError(self.crash)


def demo(document, **options):
    report = Engine(default_rules(as_of=DEMO_AS_OF)).run(parse_dataset(document, source="demo"))
    return report, render_html(report, **options)


SAFE_TAGS = {
    "html",
    "head",
    "meta",
    "title",
    "style",
    "body",
    "a",
    "div",
    "svg",
    "path",
    "rect",
    "circle",
    "h1",
    "h2",
    "h3",
    "h4",
    "fieldset",
    "legend",
    "label",
    "input",
    "span",
    "main",
    "section",
    "strong",
    "p",
    "ul",
    "li",
    "dl",
    "dt",
    "dd",
    "table",
    "thead",
    "tbody",
    "tr",
    "th",
    "td",
    "article",
    "header",
    "code",
    "footer",
}


def assert_inert(html):
    page = Page(html)
    assert set(page.tags) <= SAFE_TAGS
    for tag, name, value in page.attrs:
        assert not name.startswith("on"), (tag, name)
        assert name not in {"src", "style", "srcset", "action", "formaction"}
        if name == "href":
            assert value == "#findings"
    assert "http://" not in re.sub(r"[^<>]*(?=<)", "", html)
    return page


@pytest.mark.parametrize("lang", ["en", "es"])
def test_demo_report_shows_every_finding_with_its_evidence(lang):
    report, html = demo(defective_document(), lang=lang)
    page = assert_inert(html)
    assert page.tags.count("article") == len(report.findings) == 47
    for finding in report.findings:
        assert finding.fingerprint in page.visible
        assert finding.subject in page.visible
        for value in finding.evidence.values():
            if isinstance(value, str) and value != "T15 ":
                assert value in page.visible
    assert report.dataset_fingerprint in page.visible
    assert f'<html lang="{lang}">' in html


def test_verdicts_are_unmistakable():
    _, clean = demo(clean_document())
    assert '<section class="verdict pass">' in clean
    assert "<strong>PASS</strong>" in clean
    assert "No findings." in clean
    assert "<article" not in clean
    _, failed = demo(defective_document())
    assert "<strong>FAIL</strong>" in failed
    empty = render_html(Engine(default_rules()).run(Dataset.build()))
    assert "<strong>INCOMPLETE</strong>" in empty
    assert "This is not a pass" in empty
    assert "No rule had data to check" in empty
    assert "They did not pass" in empty


def test_truncation_errors_and_input_notes_are_visible():
    document = defective_document()
    document["currency_exponents"] = {"USD": 4}
    document["transactions"][0]["idempotancy_key"] = "typo"
    report = Engine(
        [*default_rules(), Custom(crash="db password=hunter2 <b>")],
        Limits(max_findings_per_rule=1),
    ).run(parse_dataset(document))
    html = render_html(report, Severity.CRITICAL)
    assert "A rule reached its finding limit" in html
    assert "A rule stopped with an error" in html
    assert "RuntimeError: db password=*** &lt;b&gt;" in html
    assert "hunter2" not in html
    assert "Findings (Truncated)" in html
    assert "USD = 4" in html
    assert "transactions.idempotancy_key" in html
    assert "Critical and above" in html


def test_hostile_data_is_inert_and_visible():
    evidence = {
        HOSTILE: HOSTILE,
        "nested": [{"a": HOSTILE, "b": None}, {"a": 1, "b": True}],
        "mixed": [{"x": 1}, HOSTILE, []],
        "padded": " x ",
        "empty": "",
        "text null": "null",
        "map": {"k": [1, 2]},
    }
    rule = Custom((HOSTILE, HOSTILE, evidence), crash=HOSTILE, name=HOSTILE)
    html = render_html(Engine([rule]).run(Dataset.build(source=HOSTILE)))
    page = assert_inert(html)
    assert "script" not in page.tags
    assert "<script>alert(1)</script>" in page.visible  # shown as text
    for invisible in ("\x1b", "\u202e", "\u200b"):
        assert invisible not in html
    assert "\\u001b" in page.visible
    assert "\\u202e" in page.visible
    assert '" x "' in page.visible
    assert '"null"' in page.visible


@given(st.text(max_size=80))
def test_any_text_is_escaped(value):
    html = render_html(Engine([Custom((value, value, {value: value}))]).run(Dataset.build()))
    page = Page(html)
    assert set(page.tags) <= SAFE_TAGS
    assert page.tags.count("article") == 1
    if value.isprintable():
        assert value in page.visible


def test_policy_allows_only_this_style_sheet():
    _, html = demo(clean_document())
    (style,) = re.findall(r"<style>(.*?)</style>", html, re.DOTALL)
    digest = base64.b64encode(hashlib.sha256(style.encode()).digest()).decode()
    (policy,) = re.findall(r'Content-Security-Policy" content="([^"]+)"', html)
    assert policy == (
        f"default-src 'none'; style-src 'sha256-{digest}'; base-uri 'none'; form-action 'none'"
    )
    assert "url(" not in style
    assert "@import" not in style


def test_filters_cannot_hide_findings_in_print():
    _, html = demo(defective_document())
    style = re.search(r"<style>(.*?)</style>", html, re.DOTALL)[1]
    screen = style[style.index("@media screen{") : style.index("@media (max-width")]
    assert style.count(".finding:not(") == screen.count(".finding:not(") == len(Severity)
    assert "Critical (15)" in html
    assert "All (47)" in html


def test_one_severity_needs_no_filter_and_plain_findings_render():
    html = render_html(Engine([Custom(("s", "m"))]).run(Dataset.build()))
    assert 'name="show"' not in html
    assert "<h4>Evidence</h4>" not in html


def test_html_is_deterministic(monkeypatch):
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "0")
    assert demo(defective_document())[1] == demo(defective_document())[1]
