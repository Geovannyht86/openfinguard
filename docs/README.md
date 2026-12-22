# OpenFinGuard documentation

| Document | Contents |
|---|---|
| [quickstart-developers.md](quickstart-developers.md) | From install to a check in CI ([español](quickstart-developers.es.md)) |
| [quickstart-control.md](quickstart-control.md) | For control, accounting and audit owners ([español](quickstart-control.es.md)) |
| [api.md](api.md) | Using it from Python |
| [troubleshooting.md](troubleshooting.md) | Symptoms, causes and fixes |
| [rules.md](rules.md) | Every built-in rule: ID, module, severity, what it checks ([español](rules.es.md)) |
| [data-format.md](data-format.md) | The dataset format, JSON or CSV, read by `audit --input` and `validate` |
| [configuration.md](configuration.md) | Policy and suppressions: states, idempotency scope, accepted findings with expiry |
| [performance.md](performance.md) | Measured time and memory, partial audits, what each rule needs to see |
| [postgresql.md](postgresql.md) | Auditing PostgreSQL: mapping file, read-only model, limits |
| [invariants.md](invariants.md) | Writing custom invariants and using the loan, wallet and accounting packs |
| [report-format.md](report-format.md) | Exit codes, the JSON schema `openfinguard.report/v2`, the HTML report and languages |
| [testing.md](testing.md) | How the project is tested: suites, PostgreSQL, mutation testing, coverage |
| [knowledge/](knowledge/) | Compact project memory: state, architecture, decisions, pending work, handoff |

Spanish: [README.es.md](../README.es.md), both quick starts and the
[rule reference](rules.es.md). The other documents are in English for now.
