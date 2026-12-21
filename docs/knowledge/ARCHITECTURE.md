# Architecture

Status of each statement: verified against the code on branch `ofg-001/foundation`.

```
          input                       core (stdlib only)                         output
 ┌───────────────────────┐   ┌──────────────────────────────────────────┐   ┌──────────────────┐
 │ JSON file  ──loader──►│   │ Dataset (frozen)                         │   │ AuditGuard       │
 │ PostgreSQL ─adapter──►│──►│   │                                      │──►│ terminal / JSON / │
 │ Python API ──────────►│   │ Engine.run(rules) ─► AuditReport         │   │ Markdown + exit  │
 └───────────────────────┘   │   rules: DQ001, LedgerGuard (LG),        │   │ codes 0/1/2/3    │
                             │   TransactionGuard (TG), InvariantGuard  │   └──────────────────┘
                             │   (custom + LN/WL/AC packs)              │
                             └──────────────────────────────────────────┘
```

## Modules (`src/openfinguard/`)

| Module | Responsibility | Depends on |
|---|---|---|
| `money` | exact parsing, ISO 4217 exponents, `exact_sum`/`exact_sub`, `fmt` | stdlib |
| `model` | `Account`, `JournalEntry`, `Posting`, `Transaction`, `DataIssue`, `Dataset` (+ SHA-256 fingerprint) | money |
| `findings` | `Severity`, `Finding` (+ fingerprint) | stdlib |
| `security` | `redact`, `safe_error_message`, `is_safe_identifier` | stdlib |
| `engine` | `Rule` base, `Limits`, `Engine`, `AuditReport`, `RuleRun`, `RuleError` | findings, model, security |
| `loader` | untrusted JSON/rows -> `Dataset`; `InputError`; record issues | engine.Limits, model, money |
| `quality` | `DQ001` | engine |
| `ledger` | LedgerGuard `LG001`-`LG007` | engine, money |
| `transaction` | TransactionGuard `TG001`-`TG006`, `StateMachine` | engine, money |
| `invariants` | InvariantGuard: `invariant`, `FunctionInvariant`, `RecordInvariant`, `load_invariant_file` | engine |
| `library/` | packs `loans` (LN), `wallets` (WL), `accounting` (AC) | invariants, money |
| `registry` | `default_rules`, `select_rules` | all guards |
| `audit` | renderers, report schema `openfinguard.report/v1` | engine |
| `adapters/postgres` | read-only loader from PostgreSQL (optional psycopg) | loader, security |
| `cli` | argparse CLI; exit codes | everything above |
| `demo` | synthetic clean/defective books and `EXPECTED_FINDINGS` | stdlib |

Separation rule (enforced by `tests/test_security.py`): only `adapters/` may import
a database driver, and no module contains write SQL.

## Data flow of `openfinguard audit`

1. CLI parses args, builds `Limits` and selects rules (`--rules`, `--exclude`, `--invariants`).
2. Loader (or adapter, then loader) validates input into an immutable `Dataset`;
   record problems are stored as `DataIssue`.
3. `Engine.run` checks the record limit, runs each rule (`applies` -> `check`),
   caps findings per rule, captures exceptions as `RuleError`, sorts findings.
4. Renderer writes the report; exit code from completeness and `--fail-on`.

## Extension points

* New rule: subclass `Rule` or use `@invariant` / `RecordInvariant`.
* New input: produce a mapping shaped like the JSON format and call `parse_dataset`.
* New output: consume `AuditReport` / `report_to_dict`.
