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
