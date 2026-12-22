# Project state

Last updated: 2026-12-22 (OFG-003). "Verified" means checked by running it.

| Area | State | Evidence |
|---|---|---|
| Package | `0.2.0.dev0`, installable (`pip install .`), not on PyPI | `tests/test_packaging.py` (verified) |
| Rules | 26: LedgerGuard 8, TransactionGuard 7, invariant packs 10, DQ001 | `openfinguard rules` (verified) |
| Inputs | JSON, CSV directory, PostgreSQL (read-only, filters), Python | tests (verified) |
| Outputs | terminal, JSON, Markdown, HTML, SARIF; English and Spanish | tests, Chromium, SARIF schema (verified) |
| Policy | configuration file: states, idempotency scope, suppressions with expiry | `tests/test_config.py` (verified) |
| Demo | 46/46 planted defects, 0 unexpected, clean books 0 findings | `openfinguard demo` (verified) |
| Tests | 624 passed, 0 skipped, on 3.12 and 3.13 with PostgreSQL 16 | local run (verified) |
| Coverage | 99% branch coverage; decision modules 100% | `pytest --cov` (verified) |
| Mutation | 1756 mutants, 99.83%, 3 survivors explained | `docs/testing.md` (verified) |
| Performance | 500,004 records: about 8 s and 396 MiB (JSON) | `docs/performance.md` (measured) |
| Static checks | `ruff check`, `ruff format --check`, `mypy --strict` clean | verified |
| CI | lint, tests 3.12/3.13 with PostgreSQL 16, mutation, package, pip-audit | result per commit in each pull request |
| Docs | READMEs and quick starts in English and Spanish; the rest in English | links and examples are tested |

Not done / not claimed: PyPI release, GitHub release, external users or contributors (none
yet), independent review of OFG-003, Claude for Open Source eligibility (not assessed; it
depends on future verifiable usage and maintenance).
