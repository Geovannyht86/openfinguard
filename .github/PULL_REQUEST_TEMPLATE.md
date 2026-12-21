## What and why

<!-- What does this change, and which problem or issue does it address? (Fixes #...) -->

## How it was tested

<!-- Commands you ran and anything you checked by hand. -->

## Checklist

- [ ] `ruff check .`, `ruff format --check .` and `mypy` pass
- [ ] `pytest` passes (PostgreSQL tests included if the adapter changed)
- [ ] New or changed rules have tests that detect the defect with exact evidence and pass clean data
- [ ] Mutation gate run if `money.py`, `ledger.py` or `transaction.py` changed
- [ ] `docs/rules.md`, `CHANGELOG.md` and the golden file updated when behaviour changed
- [ ] Only synthetic data; no credentials, real financial or personal data
- [ ] I have the right to contribute this code under Apache-2.0
