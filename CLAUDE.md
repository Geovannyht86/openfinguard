# CLAUDE.md - working notes for AI coding agents

Read `docs/knowledge/HANDOFF.md` first; it says what was done last and what is next.
Use `graphify-out/GRAPH_REPORT.md` and `graphify query`/`explain` on
`graphify-out/graph.json` to find code instead of reading whole files.

## Project

OpenFinGuard: Python 3.12+ library and CLI that checks financial integrity of
data. Owner: Geovanny Hernández. Licence Apache-2.0. Independent project: never
copy code, documents, credentials or data from any proprietary system or private
repository, including the owner's other professional projects.

## Commands

```bash
pip install -e ".[postgres]" pytest pytest-cov hypothesis ruff mypy mutmut build
ruff check . && ruff format --check . && mypy
pytest -m "not postgres and not packaging"           # fast
OPENFINGUARD_TEST_DSN=... OPENFINGUARD_REQUIRE_POSTGRES=1 pytest --cov   # full
mutmut run --max-children 4 && python scripts/mutation_gate.py
openfinguard demo                                    # must print "PASSED"
python scripts/update_golden.py                      # only after intended message/evidence changes
graphify update .                                    # refresh the code graph (no LLM needed)
```

## Rules that must not be broken

- Money is `Decimal`. Use `money.parse_amount`, `exact_sum`, `exact_sub`,
  `copy_negate()`/`copy_abs()` (unary minus and `abs()` round in the default context).
  Never `float`.
- The engine and guards never write; only `adapters/` may import a DB driver
  (enforced by `tests/test_security.py`). Adapters only `SELECT`.
- SQL identifiers go through `security.is_safe_identifier` and `psycopg.sql.Identifier`;
  values are bound parameters. No free-form SQL in config.
- Never print or store DSNs or passwords; use `security.redact` / `safe_error_message`.
- A crashing rule makes the audit incomplete (exit 3). Never swallow errors into a pass.
- A new rule or message needs its Spanish version in `i18n.py` (`tests/test_i18n.py` fails
  otherwise). HTML output has no scripts and every value goes through `html_report._text`.
- Suppressions, filters and policy must be visible in every report format.
- Do not delete, skip or weaken tests to get green. PostgreSQL tests must
  not be silently skipped (CI sets `OPENFINGUARD_REQUIRE_POSTGRES=1`).
- No fabricated metrics, users, stars or testimonials in docs. Do not claim the
  tool is a certification or audit.
- Do not merge to `main` or publish to PyPI without the owner's review.

## Layout

`src/openfinguard/`: `money` (exact arithmetic), `model` (frozen dataclasses),
`engine` (Rule, Engine, AuditReport, Limits), `findings`, `loader` (JSON/rows ->
Dataset, DQ issues), `ledger` (LG), `transaction` (TG), `invariants`
(InvariantGuard), `library/` (LN/WL/AC packs), `quality` (DQ001), `registry`,
`audit`, `html_report`, `sarif` (renderers), `i18n` (Spanish), `config` (policy and
suppressions), `cycles`, `cli`, `demo`, `security`, `adapters/postgres`.
