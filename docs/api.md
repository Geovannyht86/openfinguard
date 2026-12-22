# Python API

Everything here is importable from `openfinguard` unless another module is named. Until 1.0,
changes are listed in the [changelog](../CHANGELOG.md).

```python
from openfinguard import Engine, Severity, default_rules, load_dataset_file
from openfinguard.html_report import render_html

dataset = load_dataset_file("examples/datasets/shop_csv")  # or a JSON file
report = Engine(default_rules()).run(dataset)

print(report.status(Severity.HIGH))  # "pass", "fail" or "incomplete"
for finding in report.findings:
    print(finding.rule_id, finding.subject, finding.evidence)

page = render_html(report, Severity.HIGH, lang="es")
```

**Decide with `report.status(fail_on)`.** An empty `report.findings` is not a pass: the audit
may be incomplete.

| Name | Use |
|---|---|
| `load_dataset_file(path, limits=)` | JSON file or CSV directory to `Dataset` |
| `parse_dataset(mapping, limits=, source=)` | the same from a Python mapping, for your own adapters |
| `Dataset.build(accounts=, entries=, postings=, transactions=, tables=)` | build from `Account`, `JournalEntry`, `Posting`, `Transaction` |
| `default_rules(as_of=, machine=, idempotency_scope=, max_in_flight=, include_library=)` | built-in rules, configured |
| `Engine(rules, limits).run(dataset, progress=)` | runs the rules and returns an `AuditReport` |
| `invariant`, `RecordInvariant`, `Violation`, `Rule` | your own rules, see [invariants.md](invariants.md) |
| `Limits(...)` | records, findings per rule, input size, field length, statement timeout |
| `AuditReport` | `status()`, `complete`, `incomplete_reasons`, `findings`, `runs`, `errors`, `suppressed`, `counts()` |
| `openfinguard.audit` | `render_json`, `render_markdown`, `render_terminal`, `report_to_dict` |
| `openfinguard.html_report.render_html`, `openfinguard.sarif.render_sarif` | the other formats |
| `openfinguard.config.load_config_file(path)` | policy and suppressions: `.rules(as_of=)` and `.apply(report)` |
| `openfinguard.adapters.postgres.load_from_postgres(mapping)` | read-only PostgreSQL, needs the `postgres` extra |

`InputError`, `ConfigError` and `MappingError` are `ValueError`: nothing was audited.
`AdapterError` is a failure while reading the database. Messages never contain credentials.
