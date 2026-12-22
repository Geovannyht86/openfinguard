# Quick start for developers

[Español](quickstart-developers.es.md)

From nothing to a check that runs in CI. All commands run from a clone of the repository,
with synthetic data.

## 1. Install and look

```bash
pip install .
openfinguard demo --format html --output demo.html
openfinguard audit --input examples/datasets/shop_csv; echo "exit code $?"
```

The shop audit ends with `FAIL` and exit code 1: one entry is unbalanced and one checkout was
charged twice.

## 2. Give it your data

Choose the shortest way:

| You have | Do |
|---|---|
| Tables you can export | one CSV per collection in a directory ([format](data-format.md#csv)) |
| A script or an API | write the [JSON format](data-format.md), or build a `Dataset` in Python |
| PostgreSQL | a [mapping file](postgresql.md) with table and column names, and a read-only role |

You do not need everything. With only `transactions` the ledger rules are *not applicable*.
Check the names first; this shows misspelled fields, which would otherwise disable checks:

```bash
openfinguard validate exports/
```

## 3. Add a rule of your own

```python
# my_rules.py
from decimal import Decimal

from openfinguard import Severity, Violation, invariant


@invariant(
    "SHOP001",
    severity=Severity.HIGH,
    requires=("transactions",),
    recommendation="Ask a second person to approve the payment.",
)
def large_payment(ds):
    """No single payment is above 100."""
    for t in ds.transactions:
        if t.amount is not None and t.amount > Decimal("100"):
            yield Violation(
                f"transaction:{t.id}",
                f"{t.id} moves {t.amount} {t.currency}",
                {"transaction_id": t.id, "amount": str(t.amount)},
            )
```

```bash
openfinguard audit --input examples/datasets/shop_csv --invariants my_rules.py --rules SHOP
```

The file is executed, without a sandbox: load only code you trust. More in
[invariants.md](invariants.md).

## 4. Run it in CI

```yaml
# .github/workflows/integrity.yml
name: Financial integrity
on: [pull_request]
permissions:
  contents: read
jobs:
  audit:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      # Not on PyPI yet. Replace COMMIT with the full SHA you reviewed.
      - run: pip install "git+https://github.com/Geovannyht86/openfinguard@COMMIT"
      - run: openfinguard audit -i test-data/ --fail-on high --format html -o integrity.html
      - uses: actions/upload-artifact@v4
        if: always()   # keep the report when the audit fails, which is when you need it
        with:
          name: integrity-report
          path: integrity.html
```

* Exit codes 1, 2 and 3 all fail the job. Do not turn 3 into a success: it means that
  something was not checked.
* The report contains the evidence, so use synthetic data here or restrict who can
  download the artifact.
* To accept a known finding, add a [suppression](configuration.md#suppressions) with a
  reason and an expiry date, instead of raising `--fail-on`.

## 5. Use it from Python

See [api.md](api.md).
