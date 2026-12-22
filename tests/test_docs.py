"""Code examples in the READMEs must run."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize("readme", ["README.md", "README.es.md"])
def test_python_examples_in_readme_run(readme, capsys):
    blocks = re.findall(r"```python\n(.*?)```", (ROOT / readme).read_text(), re.DOTALL)
    assert blocks
    for block in blocks:
        exec(compile(block, readme, "exec"), {})  # noqa: S102 - our own documentation
    assert '"status": "pass"' in capsys.readouterr().out


def test_rules_doc_is_up_to_date():
    import io

    from openfinguard.cli import main

    out = io.StringIO()
    main(["rules", "--format", "markdown"], out=out)
    assert out.getvalue() in (ROOT / "docs" / "rules.md").read_text()
    out = io.StringIO()
    assert main(["rules", "--format", "markdown", "--lang", "es"], out=out) == 0
    assert out.getvalue() in (ROOT / "docs" / "rules.es.md").read_text()


def test_configuration_example_is_valid():
    import tomllib

    from openfinguard.config import parse_config

    (block,) = re.findall(
        r"```toml\n(.*?)```", (ROOT / "docs" / "configuration.md").read_text(), re.DOTALL
    )
    config = parse_config(tomllib.loads(block))
    assert len(config.suppressions) == 1
    assert config.rule_options["idempotency_scope"] == ("account",)


def test_scope_table_has_every_rule_once():
    from openfinguard import default_rules

    text = (ROOT / "docs" / "performance.md").read_text()
    table = text[text.index("| Scope |") : text.index("## Why there is no streaming")]
    assert sorted(re.findall(r"\b[A-Z]{2}\d{3}\b", table)) == sorted(r.id for r in default_rules())


DOCS = sorted(
    p for p in [*ROOT.glob("*.md"), *(ROOT / "docs").rglob("*.md"), ROOT / "examples/README.md"]
)


def _anchors(path):
    headings = re.findall(r"^#+ (.+)$", path.read_text(), re.MULTILINE)
    return {re.sub(r"[^\w\- ]", "", h.lower()).replace(" ", "-") for h in headings}


@pytest.mark.parametrize("doc", DOCS, ids=lambda p: str(p.relative_to(ROOT)))
def test_relative_links_and_images_exist(doc):
    text = re.sub(r"```.*?```", "", doc.read_text(), flags=re.DOTALL)
    targets = re.findall(r"\]\(([^)\s]+)\)", text) + re.findall(r'src="([^"]+)"', text)
    for target in targets:
        if re.match(r"[a-z]+:", target):
            continue
        name, _, anchor = target.partition("#")
        file = (doc.parent / name).resolve() if name else doc
        assert file.exists(), target
        if anchor:
            assert anchor in _anchors(file), target


@pytest.mark.parametrize(
    ("doc", "rule", "count"),
    [("quickstart-developers.md", "SHOP", 1), ("quickstart-developers.es.md", "TIENDA", 1)],
)
def test_quickstart_rule_works(doc, rule, count, tmp_path):
    import io
    import json

    from openfinguard.cli import main

    (code,) = re.findall(r"```python\n(.*?)```", (ROOT / "docs" / doc).read_text(), re.DOTALL)
    file = tmp_path / "rules.py"
    file.write_text(code)
    shop = str(ROOT / "examples" / "datasets" / "shop_csv")
    out = io.StringIO()
    args = ["audit", "-i", shop, "--invariants", str(file), "--rules", rule, "--format", "json"]
    assert main(args, out=out) == 1
    assert len(json.loads(out.getvalue())["findings"]) == count


def test_api_example_runs(monkeypatch, capsys):
    monkeypatch.chdir(ROOT)
    (code,) = re.findall(r"```python\n(.*?)```", (ROOT / "docs/api.md").read_text(), re.DOTALL)
    exec(compile(code, "api.md", "exec"), {})  # noqa: S102 - our own documentation
    assert capsys.readouterr().out.startswith("fail\n")


def test_numbers_in_the_readmes():
    from openfinguard import default_rules
    from openfinguard.demo import EXPECTED_FINDINGS

    for readme in ("README.md", "README.es.md"):
        text = (ROOT / readme).read_text()
        assert re.search(rf"\b{len(default_rules())} (integrity rules|reglas)", text)
        assert re.search(rf"\b{len(EXPECTED_FINDINGS)} (planted defects|defectos)", text)
