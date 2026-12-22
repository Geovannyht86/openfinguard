# OpenFinGuard documentation

| Document | Contents |
|---|---|
| [rules.md](rules.md) | Every built-in rule: ID, module, severity, what it checks ([español](rules.es.md)) |
| [data-format.md](data-format.md) | The dataset format, JSON or CSV, read by `audit --input` and `validate` |
| [configuration.md](configuration.md) | Policy and suppressions: states, idempotency scope, accepted findings with expiry |
| [performance.md](performance.md) | Measured time and memory, partial audits, what each rule needs to see |
| [postgresql.md](postgresql.md) | Auditing PostgreSQL: mapping file, read-only model, limits |
| [invariants.md](invariants.md) | Writing custom invariants and using the loan, wallet and accounting packs |
| [report-format.md](report-format.md) | Exit codes, the JSON schema `openfinguard.report/v2`, the HTML report and languages |
| [testing.md](testing.md) | How the project is tested: suites, PostgreSQL, mutation testing, coverage |
| [knowledge/](knowledge/) | Compact project memory: state, architecture, decisions, pending work, handoff |

Spanish: the main overview is available in [README.es.md](../README.es.md); the
detailed documents are in English for now.
