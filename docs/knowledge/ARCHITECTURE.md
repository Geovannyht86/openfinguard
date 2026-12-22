# Architecture

Status of each statement: verified against the code of OFG-003 (2026-12-22).

```mermaid
flowchart LR
  J[JSON file] --> L[loader]
  C[CSV directory] --> L
  P[(PostgreSQL)] -->|SELECT only, filters| A[adapters/postgres] --> L
  L --> D[Dataset, frozen]
  D --> E[Engine]
  R[Rules: DQ, LG, TG, LN, WL, AC and custom] --> E
  E --> V[AuditReport]
  F[config: policy and suppressions] --> R
  F --> V
  V --> O[terminal, JSON, Markdown, HTML, SARIF]
  V --> X[exit code 0, 1, 2 or 3]
```

`AuditReport.status(fail_on)` is the only place that decides a verdict. Suppressions are
applied to the finished report, so the engine does not know about them.

## Modules (`src/openfinguard/`)

| Module | Responsibility | Depends on |
|---|---|---|
| `money` | exact parsing, ISO 4217 exponents, `exact_sum`/`exact_sub`, `fmt` | stdlib |
| `model` | `Account`, `JournalEntry`, `Posting`, `Transaction`, `DataIssue`, `Dataset` (+ SHA-256 fingerprint) | money |
| `cycles` | cycles in references between records | stdlib |
| `findings` | `Severity`, `Finding` (+ fingerprint) | stdlib |
| `security` | `redact`, `safe_error_message`, `is_safe_identifier` | stdlib |
| `engine` | `Rule` base, `Limits`, `Engine`, `AuditReport`, `RuleRun`, `RuleError` | findings, model, security |
| `loader` | untrusted JSON, CSV or rows -> `Dataset`; `InputError`; record issues | engine.Limits, model, money |
| `quality` | `DQ001` | engine |
| `ledger` | LedgerGuard `LG001`-`LG008` | engine, money |
| `transaction` | TransactionGuard `TG001`-`TG007`, `StateMachine` | engine, money |
| `invariants` | InvariantGuard: `invariant`, `FunctionInvariant`, `RecordInvariant`, `load_invariant_file` | engine |
| `library/` | packs `loans` (LN), `wallets` (WL), `accounting` (AC) | invariants, money |
| `registry` | `default_rules`, `select_rules` | all guards |
| `config` | policy and suppressions from TOML; `apply_suppressions` | engine, registry, transaction |
| `audit` | terminal, JSON and Markdown; report schema `openfinguard.report/v2` | engine, i18n |
| `html_report` | self-contained HTML, no scripts | audit, engine, i18n |
| `sarif` | SARIF 2.1.0 | engine, i18n |
| `i18n` | labels, rules and messages in Spanish, rebuilt from evidence | findings |
| `adapters/postgres` | read-only loader from PostgreSQL, structured filters (optional psycopg) | loader, security |
| `cli` | argparse CLI; exit codes | everything above |
| `demo` | synthetic clean/defective books and `EXPECTED_FINDINGS` | stdlib |

Separation rule (enforced by `tests/test_security.py`): only `adapters/` may import
a database driver, and no module contains write SQL.

## Data flow of `openfinguard audit`

1. CLI parses args, builds `Limits` and selects rules (`--config`, `--rules`, `--exclude`, `--invariants`).
2. Loader (or adapter, then loader) validates input into an immutable `Dataset`;
   record problems are stored as `DataIssue`.
3. `Engine.run` checks the record limit, runs each rule (`applies` -> `check`),
   caps findings per rule, captures exceptions as `RuleError`, sorts findings.
4. `config` records the policy and moves suppressed findings aside.
5. Renderer writes the report; exit code from completeness and `--fail-on`.

## Extension points

* New rule: subclass `Rule` or use `@invariant` / `RecordInvariant`.
* New input: produce a mapping shaped like the JSON format and call `parse_dataset`.
* New output: consume `AuditReport` / `report_to_dict`.
