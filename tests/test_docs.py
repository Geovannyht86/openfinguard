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
