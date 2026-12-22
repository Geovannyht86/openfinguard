# Dataset format (JSON and CSV)

`openfinguard audit --input FILE` and `openfinguard validate FILE` read one JSON
object. Every key is optional; unknown top-level keys are rejected so typos do
not silently disable checks. A key repeated inside one object is rejected too,
because JSON parsers would keep only the last value.

```json
{
  "openfinguard_dataset": 1,
  "description": "free text",
  "currency_exponents": {"XTS": 4},
  "accounts": [{"code": "1000", "type": "asset", "currency": "USD", "contra": false}],
  "entries": [{"id": "E1", "date": "2026-01-31", "description": "...", "reverses": null}],
  "postings": [
    {"id": "P1", "entry_id": "E1", "account": "1000", "currency": "USD", "debit": "10.00", "credit": "0"},
    {"id": "P2", "entry_id": "E1", "account": "4000", "currency": "USD", "side": "credit", "amount": "10.00"}
  ],
  "transactions": [{
    "id": "T1", "idempotency_key": "K1", "amount": "10.00", "currency": "USD",
    "status": "settled", "account": "C-1", "kind": "payment", "parent_id": null,
    "created_at": "2026-01-31T10:00:00+00:00",
    "status_history": ["pending", "authorized", "captured", "settled"]
  }],
  "tables": {"loans": [], "loan_payments": [], "wallets": [], "wallet_movements": []}
}
```

## Fields

**accounts** - `code` (required), `type` (`asset`, `liability`, `equity`, `income`,
`expense`), `currency`, `contra` (boolean; exempts the account from `AC002`).

**entries** - `id` (required), `date`, `description`, `reverses` (id of the entry this one reverses).

**postings** - `entry_id`, `account`, `currency` (required), `id` (defaults to
`#<index>`), and either `debit` / `credit` or `side` (`debit`/`credit`) + `amount`.
`side` cannot be combined with a non-zero `debit` or `credit`. Without `side`, a non-zero
`amount` must equal the `debit` or the `credit`; if it does not, the posting is reported by
`DQ001` and is not audited. Zeros in unused columns are accepted.
Both `debit` and `credit` are kept, so a line carrying both is detected (`LG003`).

**transactions** - `id` (required), `idempotency_key`, `amount`, `currency`,
`status`, `account`, `kind` (default `payment`; `refund`, in any case, enables refund checks),
`parent_id`, `created_at` (ISO 8601; naive times are treated as UTC),
`status_history` (list, or a string such as `"pending>settled"`).

**tables** - any extra tables as lists of objects. The invariant packs use
`loans`, `loan_payments`, `wallets` and `wallet_movements` (see
[invariants.md](invariants.md)); your own invariants can use any name.

## Amounts

Amounts must be exact: JSON numbers are read as decimals exactly as written
(`0.1` stays `0.1`), and strings must be plain decimals such as `"-1250.75"`.
`NaN`, `Infinity`, exponent notation (`"1e5"`), thousands separators (`"1,000"`)
and decimal commas (`"12,50"`) are rejected, and so are amounts of more than 1,000 digits.

## Invalid records

A record that cannot be read (missing required field, invalid amount, wrong
type, string longer than 512 characters) is excluded from the other rules and
reported as a `DQ001` finding. Excluding a record can cause follow-on findings
(for example an entry left with a single line); fix the `DQ001` findings first. An audit with unreadable records never passes: if
nothing else fails, it is `incomplete` (exit 3), even when `DQ001` is excluded.

Structural problems (not JSON, wrong shape, unknown keys, over the size or
record limits) stop the command with exit code 2.

## Limits

| Limit | Default | CLI option |
|---|---:|---|
| input file size | 256 MiB | - |
| records per dataset | 5,000,000 | `--max-records` |
| findings kept per rule | 1,000 | `--max-findings-per-rule` |
| string field length | 512 | - |

When a rule reaches its finding limit the audit is **incomplete** (exit 3,
`status: "incomplete"`, `incomplete_reasons: ["findings_truncated"]`) and the
rule is listed in `truncated_rules`. The findings past the limit were never
seen, so the report cannot say "pass" or "fail" at any `--fail-on` threshold.
Raise the limit, or fix the reported problems, and audit again.

## CSV

`--input` also accepts a directory with one CSV file per collection or table:

```
exports/
  accounts.csv   entries.csv   postings.csv   transactions.csv   # built-in collections
  wallets.csv    wallet_movements.csv                             # anything else is a table
```

* The first line has the field names above. An empty cell means "no value".
* UTF-8, with or without a byte order mark; separated by `,`, or by `;` as spreadsheets
  export in many countries. Amounts still need a decimal point: `12,50` is reported as
  unreadable, never guessed.
* `status_history` is written as `pending>authorized>settled`.
* A line with more or fewer values than the header stops the audit (exit 2). Repeated
  column names do too.
* Files that do not end in `.csv` are not read.

Example: [examples/datasets/shop_csv](../examples/datasets/shop_csv).
