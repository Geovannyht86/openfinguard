# Contributing to OpenFinGuard

Thanks for your interest. Contributions of all sizes are welcome: bug reports,
rules, invariant packs, documentation, translations and tests.

## Ground rules

* Be kind; see the [Code of Conduct](CODE_OF_CONDUCT.md).
* Never commit real financial data, personal data or credentials. Tests and
  examples use synthetic data only.
* Only contribute code you have the right to contribute under Apache-2.0. Do
  not copy code or documents from proprietary systems.
* Report security problems privately (see [SECURITY.md](SECURITY.md)).

## Development setup

```bash
git clone https://github.com/Geovannyht86/openfinguard.git
cd openfinguard
python -m venv .venv && . .venv/bin/activate
pip install -e ".[postgres]" pytest pytest-cov hypothesis ruff mypy mutmut build twine pip-audit
pytest -m "not postgres and not packaging"
```

For PostgreSQL tests, see [docs/testing.md](docs/testing.md).

## Before opening a pull request

```bash
ruff check . && ruff format --check .
mypy
pytest                      # set OPENFINGUARD_TEST_DSN to include PostgreSQL
```

If you changed `money`, `ledger`, `transaction`, `cycles`, `quality`, `engine`,
`config` or `security`, also run mutation testing:

```bash
mutmut run --max-children 4 && python scripts/mutation_gate.py
```

## Adding a rule

1. Pick the module (`ledger.py`, `transaction.py`, or a pack under `library/`)
   and the next free ID. IDs are never reused.
2. Subclass `Rule` (or use `@invariant`) with `name`, `severity`, `description`
   and an actionable `recommendation`.
3. Put the values that justify the decision in `evidence`, with amounts as
   strings via `money.fmt`. Do arithmetic with `money.exact_sum` /
   `exact_sub`, never `float`.
4. Add tests: one that detects the defect with exact evidence, one that passes
   clean data, and a property test when the rule has an arithmetic core.
5. If the demo should show it, add a planted defect to `demo.py` and an entry
   in `EXPECTED_FINDINGS`, then run `python scripts/update_golden.py`.
6. Regenerate `docs/rules.md` with `openfinguard rules --format markdown` and add
   a line to `CHANGELOG.md`.

## Style

* Python 3.12+, type hints everywhere (`mypy --strict` must pass).
* `ruff` is the linter and formatter (line length 100).
* User-facing text in English; Spanish documentation lives in `README.es.md`.
* Tests should check behaviour, not implementation details. Do not delete or
  skip a failing test to get a green build; fix the cause or open an issue.

## Commit and PR

* One topic per pull request; describe what and why, and how you tested it.
* Fill in the pull request template checklist.
* Issues labelled `good first issue` are a good place to start.
