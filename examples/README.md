# Examples

All data here is synthetic.

| Path | What it shows | Run |
|---|---|---|
| `datasets/ecommerce_payments.json` | A small shop: card payments, a refund, the journal. Two deliberate defects: journal entry `JE-1003` books VAT of 9.05 instead of 9.50, and the retry `pay_502_retry` executed the same checkout twice. | `openfinguard audit -i examples/datasets/ecommerce_payments.json` |
| `datasets/shop_csv/` | The same shop as a directory of CSV files | `openfinguard audit -i examples/datasets/shop_csv` |
| `openfinguard.toml` | Policy, and a suppression that accepts the duplicate charge until a date | `openfinguard audit -i examples/datasets/shop_csv --config examples/openfinguard.toml` |
| `invariants/business_rules.py` | Custom invariants: a large-payment threshold and one currency per customer | `openfinguard audit -i examples/datasets/ecommerce_payments.json --invariants examples/invariants/business_rules.py --rules BIZ` |
| `library_usage.py` | Building a dataset in Python, adding an invariant, rendering Markdown | `python examples/library_usage.py` |
| `postgres/schema.sql` + `postgres/mapping.toml` | A tiny ledger in PostgreSQL with a partial reversal, a read-only role, and the mapping | see below |

Expected result for the e-commerce dataset: 4 critical findings (`LG002` on
`JE-1003`, the ledger-level `LG007` and `AC001` caused by it, and `TG002` on
`checkout-502`), exit code 1.

## PostgreSQL

```bash
psql "host=localhost dbname=postgres user=postgres" -f examples/postgres/schema.sql
export OPENFINGUARD_DSN="host=localhost dbname=postgres user=postgres"
openfinguard audit --postgres examples/postgres/mapping.toml
```

Expected: `LG006` on entry `E3` (it reverses only 70.00 of `E2`'s 80.00). In
real use, connect as the read-only `ofg_auditor` role the script creates.

To produce the demo datasets as files: `openfinguard demo --write-dataset demo.json`
(add `--dataset clean` for the clean version).
