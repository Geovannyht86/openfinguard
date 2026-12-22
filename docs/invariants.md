# Custom invariants (InvariantGuard)

An invariant is a property your data must always satisfy. OpenFinGuard runs
invariants exactly like built-in rules: same engine, same report, same exit codes.

## Function invariants

```python
from decimal import Decimal
from openfinguard import Severity, Violation, invariant


@invariant(
    "APP001",  # unique id; use your own prefix
    name="Daily limit",
    severity=Severity.HIGH,
    recommendation="Block the account and review the payments.",
    requires=("transactions",),  # not applicable (instead of passing) if absent
)
def daily_limit(ds):
    """No customer pays more than 5,000 per day."""
    totals = {}
    for t in ds.transactions:
        if t.kind == "payment" and t.amount is not None and t.created_at is not None:
            key = (t.account, t.created_at.date())
            totals[key] = totals.get(key, Decimal(0)) + t.amount
    for (account, day), total in sorted(totals.items()):
        if total > Decimal("5000"):
            yield Violation(
                f"account:{account}",
                f"{account} paid {total} on {day}",
                {"account": account, "day": day.isoformat(), "total": str(total)},
            )
```

A `Violation` may set its own `severity`. Yielding anything other than a
`Violation`, or raising, marks the audit **incomplete** (exit code 3).

## Record invariants

```python
from openfinguard import RecordInvariant

positive_balance = RecordInvariant(
    "APP002",
    collection="wallets",  # a built-in collection or any extra table
    predicate=lambda row: Decimal(str(row["balance"])) >= 0,
    message="Wallet balance is negative",
    evidence=lambda row: {"balance": str(row["balance"])},
)
```

`requires=("a", "b")` needs every collection; `requires_any=("a", "b")` needs one.

## Limits of the isolation

An invariant that raises, or even calls `sys.exit()`, becomes a rule error and the
audit is incomplete. That is error handling, **not a sandbox**: a Python file can read
files, open connections, end the process with `os._exit()` or loop forever. Run only
code you trust, and give the CI job a time limit (for example `timeout 10m openfinguard ...`).

## Running them

From the CLI, put invariants in a Python file (module-level `Rule` objects are collected):

```bash
openfinguard audit --input books.json --invariants my_invariants.py
```

Rules inside module-level lists (`RULES = [...]`) are collected too. A `Rule` class
with an `id` that is never instantiated is an error, because it would silently not run.

Loading a file **executes it**: only load invariant files you trust.
See [examples/invariants/business_rules.py](../examples/invariants/business_rules.py).

From Python: `Engine([*default_rules(), daily_limit, positive_balance]).run(dataset)`.

## Built-in packs

They run automatically when their tables are present, and are reported as
*not applicable* otherwise.

### Loans (`LN`)

Tables: `loans` (`id`, `principal`, `currency`, `status`, optional
`outstanding_principal`) and `loan_payments` (`id`, `loan_id`, `amount`,
`principal`, `interest`, optional `fees`).

* `LN001` payment allocation: principal + interest + fees = amount.
* `LN002` outstanding principal = principal - principal repaid; not negative,
  equal to the reported balance, zero for `closed` loans.
* `LN003` every payment belongs to an existing loan.
* `LN004` loan ids and payment ids are unique.

### Digital wallets (`WL`)

Tables: `wallets` (`id`, `currency`, `balance`, optional `allow_negative`) and
`wallet_movements` (`id`, `wallet_id`, `amount` signed, `currency`).

* `WL001` stored balance = sum of movements.
* `WL002` no negative balance unless `allow_negative` is true.
* `WL003` movements reference an existing wallet in the same currency.
* `WL004` wallet ids and movement ids are unique.

### Generic accounting (`AC`)

Needs typed `accounts` and `postings`.

* `AC001` accounting equation per currency (assets + expenses = liabilities +
  equity + income, in debit/credit terms) and every posted account has a type.
* `AC002` accounts carry their normal balance (contra accounts exempt).

These packs encode common conventions, not universal law: if your domain
differs (for example interest capitalised into principal), write your own
invariant instead.
