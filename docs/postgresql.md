# Auditing PostgreSQL

```bash
pip install "openfinguard[postgres]"
export OPENFINGUARD_DSN="host=db.internal dbname=ledger user=ofg_auditor"   # password via ~/.pgpass or PGPASSWORD
openfinguard audit --postgres mapping.toml --format json --output report.json
```

A complete example (schema, synthetic data, read-only role and mapping) is in
[examples/postgres/](../examples/postgres/).

## Mapping file

The mapping tells OpenFinGuard which tables and columns hold each logical field.
It is TOML and **cannot contain SQL or credentials**: only table names, column
names and limits.

```toml
[connection]
dsn_env = "OPENFINGUARD_DSN"   # name of the environment variable holding the DSN
schema = "accounting"           # default schema for every source (default: public)
statement_timeout_ms = 30000    # enforced by the server for each query
max_rows = 1000000              # per table; more rows is an error, not a truncation
connect_timeout_s = 10

[collections.postings]          # built-in collections: accounts, entries, postings, transactions
table = "journal_lines"
schema = "ledger"               # optional per-source override
columns = { id = "line_id", entry_id = "journal_id", account = "account_code", currency = "ccy", debit = "dr", credit = "cr" }

[tables.wallets]                # any extra table, for invariant packs or your own invariants
table = "customer_wallets"
columns = { id = "wallet_id", currency = "currency", balance = "balance" }

[currency_exponents]            # optional, for non-ISO or custom units
XTS = 4
```

Logical field names per collection are those of the [dataset format](data-format.md).
Only mapped fields are read. Values are converted as in JSON input: `numeric`
columns arrive as exact decimals; `real`/`double precision` columns are reported
as `DQ001` findings, because binary floating point cannot hold money exactly.

## Filters

A source can be limited to a period, an entity or both. Conditions are structured, not SQL,
and all of them must hold:

```toml
[collections.transactions]
table = "payments"
columns = { id = "payment_id", amount = "amount", currency = "ccy", status = "state", created_at = "created_at" }
filters = [
  { column = "created_at", from = 2026-01-01, before = 2026-02-01 },  # from <= x < before
  { column = "company_id", in = ["CO-1", "CO-2"] },
  { column = "is_test", equals = false },
]
```

* `column` is a real column of the table; it does not have to be mapped.
* Values are text, integers, booleans or dates, and always travel as bound parameters. A date
  means midnight UTC. A date with a time needs an offset.
* Rows where a `from`/`before` column is null **are read**: skipping them would leave them
  unaudited in every period.
* The report lists the filters in force. What they leave out was not audited: a refund in
  February is not seen by an audit of January. [performance.md](performance.md) says which
  rules lose meaning on partial data. Filter related tables consistently.

## Security model

| Control | How |
|---|---|
| Read-only session | the connection sets `default_transaction_read_only=on`, uses `READ ONLY` transactions, and checks `SHOW transaction_read_only` before reading; if it is not `on`, nothing is read |
| One snapshot | every table is read in the same `REPEATABLE READ` transaction, so concurrent writes cannot make entries and postings disagree |
| No SQL injection | queries are built with `psycopg.sql.Identifier`; every table, schema and column name must also match `^[A-Za-z_][A-Za-z0-9_$]{0,62}$`; every value (filters, row limit) is a bound parameter; the mapping has no free-form SQL (no `where`, no `query`) |
| Credentials | the DSN comes only from the environment variable named in `dsn_env`; the mapping file rejects `dsn`, `password`, `url` and `uri` keys; passwords and tokens are redacted from every error message (a connection string that cannot be parsed is not quoted at all); the report names only the database |
| Resource limits | server-side `statement_timeout`, per-table `max_rows` (exceeding it fails the audit), total record limit, connect timeout |
| Safe errors | database errors are reduced to one redacted line; the CLI never prints tracebacks; database failures exit with code 3 |

Defence in depth: give OpenFinGuard its own role with `SELECT` only on the
audited tables, ideally on a replica.

```sql
CREATE ROLE ofg_auditor LOGIN;
GRANT USAGE ON SCHEMA ledger TO ofg_auditor;
GRANT SELECT ON ledger.journal_lines, ledger.journal_entries TO ofg_auditor;
```

## Current limitations

* The rows that match are held in memory (up to `max_rows` per table).
* Only PostgreSQL is supported. Other databases can be audited by exporting to
  the JSON format.
