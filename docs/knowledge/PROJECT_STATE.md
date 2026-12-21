# Project state

Last updated: 2026-12-21 (OFG-001). "Verified" means checked by running it.

| Area | State | Evidence |
|---|---|---|
| Package | v0.1.0 candidate, installable (`pip install .`), not on PyPI | `tests/test_packaging.py`: sdist + wheel build, clean-venv install, CLI runs (verified) |
| Modules | LedgerGuard 7 rules, TransactionGuard 6, InvariantGuard engine + 8 pack rules, AuditGuard 3 formats, DQ001 | `openfinguard rules` lists 22 rules (verified) |
| CLI | `--help`, `--version`, `audit`, `validate`, `rules`, `demo` | `tests/test_cli.py` (verified) |
| Demo | 40/40 planted defects, 0 unexpected, clean books 0 findings | `openfinguard demo` (verified) |
| Tests | 330+ tests incl. Hypothesis properties, real PostgreSQL 16, packaging | local run with PostgreSQL 16 (verified); see HANDOFF for counts |
| Coverage | 98% branch coverage overall; money/ledger/transaction/engine/findings 100% | `pytest --cov` (verified) |
| Mutation | 873 mutants on money/ledger/transaction: 872 killed, 1 equivalent survivor | `mutmut run` + `scripts/mutation_gate.py` (verified) |
| Static checks | `ruff check`, `ruff format --check`, `mypy --strict` clean | verified |
| Dependencies | `pip-audit`: no known vulnerabilities in runtime (+postgres extra) or dev env | verified 2026-12-21 |
| CI | GitHub Actions workflow: lint, tests (3.12/3.13 + PostgreSQL service), mutation gate, package, pip-audit | see HANDOFF for the first run result |
| Docs | README (EN) and README.es.md (ES), docs/ (EN), community files | present |
| Graph | `graphify-out/` code+docs graph, plus domain graph from `scripts/build_knowledge_graph.py` | generated |

Not done / not claimed: PyPI release, final GitHub release, external users or
contributors (none yet), Claude for Open Source eligibility (not assessed; it
depends on future verifiable usage and maintenance).
