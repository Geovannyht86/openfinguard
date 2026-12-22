# Graph Report - openfinguard  (2026-12-22)

## Corpus Check
- 103 files · ~66,215 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 9 file(s) not represented in the graph (top: .csv 4, (none) 2, .toml 2)

## Summary
- 1399 nodes · 3780 edges · 81 communities (70 shown, 11 thin omitted)
- Extraction: 86% EXTRACTED · 14% INFERRED · 0% AMBIGUOUS · INFERRED: 534 edges (avg confidence: 0.91)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `6052875f`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Dataset
- .build
- cli.py
- run
- defective_document
- openfinguard/__init__.py
- pytest
- json
- with
- Decisions
- test_postgres.py
- CLAUDE.md - working notes for AI coding agents
- attributes
- postgres.py
- test_security.py
- AdapterError
- Dataset format (JSON)
- body
- Contributor Covenant Code of Conduct
- README.md
- Custom invariants (InvariantGuard)
- test_money.py
- OpenFinGuard
- OpenFinGuard
- updates
- test_config.py
- Contributing to OpenFinGuard
- contact_links
- test_docs.py
- test_fail_closed.py
- Roadmap
- Security policy
- Rule
- [Unreleased] - 0.2.0.dev0
- Auditing PostgreSQL
- Report OFG-001 - OpenFinGuard v0.1.0 foundation
- PULL_REQUEST_TEMPLATE.md
- Examples
- openfinguard
- Report format and exit codes
- PROJECT_STATE.md
- AuditReport
- json
- Severity
- i18n.py
- safe_error_message
- test_cli.py
- invariant
- pytest
- html_report.py
- re
- loader.py
- docs/README.md
- main
- OFG-001.md
- InputError
- _Reader
- audit.py
- .complete
- ci.yml
- test
- .to_dict
- Earlier session: OFG-001 (2026-12-21)
- postgres
- require_postgres
- _parser
- Quick start for control and audit
- Inicio rápido para control y auditoría
- Quick start for developers
- Inicio rápido para desarrolladores
- jobs
- Performance and large data
- on
- audit
- business_rules.py
- library_usage.py
- accounting_equation
- Engine
- test_find_cycles_matches_a_naive_search

## God Nodes (most connected - your core abstractions)
1. `run()` - 98 edges
2. `Dataset` - 97 edges
3. `Severity` - 65 edges
4. `Finding` - 65 edges
5. `Rule` - 50 edges
6. `tx()` - 48 edges
7. `ds()` - 40 edges
8. `AuditReport` - 38 edges
9. `fmt()` - 33 edges
10. `books()` - 32 edges

## Surprising Connections (you probably didn't know these)
- `Changed (OFG-003, fail-closed audits)` --references--> `Rule`  [INFERRED]
  CHANGELOG.md → src/openfinguard/engine.py
- `Running them` --references--> `Rule`  [INFERRED]
  docs/invariants.md → src/openfinguard/engine.py
- `Function invariants` --references--> `Violation`  [INFERRED]
  docs/invariants.md → src/openfinguard/invariants.py
- `Added` --references--> `RecordInvariant`  [INFERRED]
  CHANGELOG.md → src/openfinguard/invariants.py
- `3. Functionality` --references--> `RecordInvariant`  [INFERRED]
  docs/reports/OFG-001.md → src/openfinguard/invariants.py

## Import Cycles
- None detected.

## Communities (81 total, 11 thin omitted)

### Community 0 - "Dataset"
Cohesion: 0.09
Nodes (16): Modules (`src/openfinguard/`), find_cycles(), Finding, FunctionInvariant, _has_collection(), wrap(), _record_id(), RecordInvariant (+8 more)

### Community 1 - ".build"
Cohesion: 0.06
Nodes (84): BalancedEntryRule, DoubleEntryRule, ledger_rules(), _LedgerRule, MonetaryPrecisionRule, OrphanPostingRule, PostingSideRule, ReversalConsistencyRule (+76 more)

### Community 2 - "cli.py"
Cohesion: 0.18
Nodes (15): _build_rules(), _built_in_tables(), _check_output(), cmd_audit(), cmd_demo(), cmd_rules(), cmd_validate(), _exit_code() (+7 more)

### Community 3 - "run"
Cohesion: 0.09
Nodes (54): Transaction, DuplicateTransactionRule, IdempotencyRule, IdentifierConsistencyRule, IncompleteTransactionRule, RefundLimitRule, StateConsistencyRule, StateMachine (+46 more)

### Community 4 - "defective_document"
Cohesion: 0.06
Nodes (24): demo_findings(), clean_document(), defective_document(), _entry(), clean_file(), defective_file(), audit(), test_clean_demo_has_no_findings_and_every_rule_runs() (+16 more)

### Community 5 - "openfinguard/__init__.py"
Cohesion: 0.15
Nodes (11): Architecture, Data flow of `openfinguard audit`, Limits, RuleError, _count(), _entry(), parse_dataset(), _records() (+3 more)

### Community 6 - "pytest"
Cohesion: 0.06
Nodes (34): Coverage, Mutation testing, PostgreSQL tests are never silently skipped, Regenerating the golden file, Testing, _now(), Crash, Endless (+26 more)

### Community 7 - "json"
Cohesion: 0.05
Nodes (20): main(), synthetic(), child(), main(), code_id(), main(), evaluate(), main() (+12 more)

### Community 8 - "with"
Cohesion: 0.20
Nodes (17): lint, package, runs-on, steps, steps, runs-on, steps, steps (+9 more)

### Community 9 - "Decisions"
Cohesion: 0.08
Nodes (24): D-001 Zero runtime dependencies for the core, D-002 Money is `Decimal` with an inexact-trapping context, D-003 Precision check by value, not by scale, D-004 Keep both debit and credit on postings, D-005 Unreadable records become findings (`DQ001`), D-006 Crashing rules make the audit incomplete (exit 3), D-007 Read-only PostgreSQL by configuration, verification and construction, D-008 Exceeding a row limit is an error, not truncation (+16 more)

### Community 10 - "test_postgres.py"
Cohesion: 0.23
Nodes (13): load_from_postgres(), MappingConfig, parse_mapping(), mapping_doc(), test_audit_does_not_modify_data(), test_empty_tables_are_not_a_pass(), read(), test_float_columns_are_reported_not_trusted() (+5 more)

### Community 11 - "CLAUDE.md - working notes for AI coding agents"
Cohesion: 0.40
Nodes (4): CLAUDE.md - working notes for AI coding agents, Commands, Layout, Project

### Community 12 - "attributes"
Cohesion: 0.12
Nodes (15): description, label, options, placeholder, render, value, body, attributes (+7 more)

### Community 13 - "postgres.py"
Cohesion: 0.18
Nodes (8): _check_identifier(), Filter, _filters(), load_mapping_file(), MappingError, _positive_int(), _source(), is_safe_identifier()

### Community 14 - "test_security.py"
Cohesion: 0.16
Nodes (15): redact(), base_mapping(), test_engine_and_guards_do_not_touch_databases(), test_malformed_dsn_never_leaks_the_password(), test_mapping_cannot_hold_credentials(), test_mapping_validation(), test_no_write_sql_anywhere_in_the_package(), test_redact_keeps_useful_context() (+7 more)

### Community 15 - "AdapterError"
Cohesion: 0.14
Nodes (13): AdapterError, build_select(), _describe(), _dsn_secrets(), _import_psycopg(), ReadOnlyPostgres, Source, _lines() (+5 more)

### Community 16 - "Dataset format (JSON)"
Cohesion: 0.33
Nodes (6): Amounts, CSV, Dataset format (JSON and CSV), Fields, Invalid records, Limits

### Community 17 - "body"
Cohesion: 0.14
Nodes (13): description, label, options, body, attributes, id, type, validations (+5 more)

### Community 18 - "Contributor Covenant Code of Conduct"
Cohesion: 0.17
Nodes (12): 1. Correction, 2. Warning, 3. Temporary Ban, 4. Permanent Ban, Attribution, Contributor Covenant Code of Conduct, Enforcement, Enforcement Guidelines (+4 more)

### Community 20 - "Custom invariants (InvariantGuard)"
Cohesion: 0.22
Nodes (9): Built-in packs, Custom invariants (InvariantGuard), Digital wallets (`WL`), Function invariants, Generic accounting (`AC`), Limits of the isolation, Loans (`LN`), Record invariants (+1 more)

### Community 21 - "test_money.py"
Cohesion: 0.08
Nodes (42): Rules that must not be broken, Adding a rule, D-017 `decimal_places()` reads the representation, not arithmetic (OFG-002), currency_exponent(), decimal_places(), exact_sub(), exact_sum(), exceeds_precision() (+34 more)

### Community 22 - "OpenFinGuard"
Cohesion: 0.25
Nodes (8): Common uses, Design principles, Known limits, OpenFinGuard, Project, Three verdicts, never a silent pass, Try it in two minutes, What it checks

### Community 23 - "OpenFinGuard"
Cohesion: 0.25
Nodes (8): Límites conocidos, OpenFinGuard, Principios de diseño, Proyecto, Pruébelo en dos minutos, Qué verifica, Tres resultados, nunca una aprobación silenciosa, Usos frecuentes

### Community 24 - "updates"
Cohesion: 0.29
Nodes (6): interval, updates, directory, package-ecosystem, schedule, version

### Community 25 - "test_config.py"
Cohesion: 0.10
Nodes (30): apply_suppressions(), AuditConfig, ConfigError, load_config_file(), _names(), _only(), parse_config(), _state_machine() (+22 more)

### Community 26 - "Contributing to OpenFinGuard"
Cohesion: 0.33
Nodes (6): Before opening a pull request, Commit and PR, Contributing to OpenFinGuard, Development setup, Ground rules, Style

### Community 27 - "contact_links"
Cohesion: 0.33
Nodes (5): blank_issues_enabled, contact_links, about, name, url

### Community 28 - "test_docs.py"
Cohesion: 0.21
Nodes (7): _anchors(), test_configuration_example_is_valid(), test_numbers_in_the_readmes(), test_python_examples_in_readme_run(), test_quickstart_rule_works(), test_relative_links_and_images_exist(), test_scope_table_has_every_rule_once()

### Community 29 - "test_fail_closed.py"
Cohesion: 0.09
Nodes (28): found(), line(), payment(), test_ambiguous_posting_sides_are_reported(), test_an_audit_that_checked_nothing_is_not_a_pass(), test_duplicate_json_keys_are_rejected(), test_duplicate_posting_with_other_amount(), test_engine_without_rules_is_incomplete() (+20 more)

### Community 30 - "Roadmap"
Cohesion: 0.40
Nodes (5): 0.1.x - stabilise the foundation, 0.2 - scale and scope, 0.3 - more sources and controls, Later, Roadmap

### Community 31 - "Security policy"
Cohesion: 0.40
Nodes (5): Reporting a vulnerability, Scope, Security design, Security policy, Supported versions

### Community 32 - "Rule"
Cohesion: 0.12
Nodes (8): Rule, library_rules(), DataQualityRule, default_rules(), select_rules(), test_select_rules(), test_library_rule_ids_are_unique_and_namespaced(), test_data_quality_applies_to_any_typed_collection()

### Community 33 - "[Unreleased] - 0.2.0.dev0"
Cohesion: 0.18
Nodes (11): [0.1.0] - not yet released (candidate prepared 2026-12-21, pending review), Added, Added (OFG-003), Added (OFG-003, integrations), Added (OFG-003, reports and CLI), Changed (OFG-003, fail-closed audits), Changelog, Documentation (OFG-003) (+3 more)

### Community 34 - "Auditing PostgreSQL"
Cohesion: 0.40
Nodes (5): Auditing PostgreSQL, Current limitations, Filters, Mapping file, Security model

### Community 35 - "Report OFG-001 - OpenFinGuard v0.1.0 foundation"
Cohesion: 0.14
Nodes (14): 10. Community, 11. Pending risks, 12. Roadmap, 13. Claude for Open Source, 1. Summary, 2. Architecture implemented, 3. Functionality, 4. Test evidence (+6 more)

### Community 36 - "PULL_REQUEST_TEMPLATE.md"
Cohesion: 0.50
Nodes (3): Checklist, How it was tested, What and why

### Community 41 - "Report format and exit codes"
Cohesion: 0.33
Nodes (6): Exit codes, HTML report, JSON report (`openfinguard.report/v2`), Languages, Report format and exit codes, SARIF report

### Community 43 - "AuditReport"
Cohesion: 0.16
Nodes (14): Python API, Extension points, _disclaimer(), render_json(), render_terminal(), report_to_dict(), _sanitize_terminal(), status_of() (+6 more)

### Community 44 - "json"
Cohesion: 0.18
Nodes (11): Crash, Evil, Quiet, report(), test_json_report_structure(), test_markdown_escapes_data(), test_markdown_for_clean_report(), test_status_values() (+3 more)

### Community 45 - "Severity"
Cohesion: 0.12
Nodes (3): _check_finding(), Severity, _normalise_id()

### Community 46 - "i18n.py"
Cohesion: 0.13
Nodes (24): _ac001(), _ac002(), _amount_problem(), _built_in(), _cycle(), _dq001(), _duplicate(), _duration() (+16 more)

### Community 47 - "safe_error_message"
Cohesion: 0.17
Nodes (8): load_invariant_file(), safe_error_message(), test_rule_class_without_an_instance_is_an_error(), test_rules_in_lists_are_found_once(), test_load_invariant_file(), test_load_invariant_file_errors(), test_safe_error_message_is_single_line_bounded_and_redacted(), test_error_messages_are_cut_at_500_characters()

### Community 48 - "test_cli.py"
Cohesion: 0.13
Nodes (27): cli(), _max_findings_per_rule(), test_audit_clean_passes(), test_audit_defective_fails_with_findings(), test_cap_equal_to_largest_rule_is_complete(), test_clean_audit_with_tiny_cap_still_passes(), test_crashing_invariant_exits_incomplete(), test_custom_invariants() (+19 more)

### Community 49 - "invariant"
Cohesion: 0.18
Nodes (15): invariant(), Violation, normal_balance(), orphan_payments(), outstanding_principal(), payment_allocation(), unique_loan_records(), amount_field() (+7 more)

### Community 50 - "pytest"
Cohesion: 0.12
Nodes (11): test_dataset_tables_are_read_only(), test_severity_parse(), test_invariant_requires_id(), test_file_errors(), test_invalid_postings_become_issues(), test_invalid_transaction_fields(), test_record_limit_applies_before_parsing(), test_structural_errors() (+3 more)

### Community 51 - "html_report.py"
Cohesion: 0.20
Nodes (11): RuleRun, _escape_sequence(), _finding(), _radios(), render_html(), _rule_row(), _scalar(), _severity() (+3 more)

### Community 52 - "re"
Cohesion: 0.18
Nodes (13): localize(), localize_rule(), findings(), run(), shape(), test_catalogues_are_complete(), test_custom_rules_are_shown_as_written(), test_every_built_in_message_has_a_spanish_version() (+5 more)

### Community 53 - "loader.py"
Cohesion: 0.18
Nodes (8): _net_by_account(), _totals_by_currency(), UniqueLedgerIdRule, _account(), _exponents(), Account, Posting, is_valid_currency()

### Community 54 - "docs/README.md"
Cohesion: 0.30
Nodes (4): Configuration file, Suppressions, OpenFinGuard documentation, Troubleshooting

### Community 55 - "main"
Cohesion: 0.17
Nodes (13): main(), test_help(), test_progress_only_for_people(), test_terminal_color_only_on_tty(), test_unknown_option_is_usage_error(), test_version(), run(), test_console_that_cannot_encode_the_data_still_gets_valid_json() (+5 more)

### Community 56 - "OFG-001.md"
Cohesion: 0.13
Nodes (10): Benchmarks, Recorded results, Pending (tracked as GitHub issues where noted), Pending work and risks, Risks, Checks, Compatibility, Defects found by reproducing them (+2 more)

### Community 57 - "InputError"
Cohesion: 0.22
Nodes (8): _csv_rows(), InputError, _load_csv_directory(), load_dataset_file(), _reject_constant(), _unique_keys(), test_exponent_bomb_is_a_finding_not_a_gigabyte_string(), test_huge_json_integer_is_an_input_error()

### Community 58 - "_Reader"
Cohesion: 0.20
Nodes (4): _posting(), _Reader, _RecordError, _transaction()

### Community 59 - "audit.py"
Cohesion: 0.26
Nodes (7): _fence(), _md_escape(), notes_of(), render_markdown(), _suppression_dict(), suppression_text(), Suppression

### Community 60 - ".complete"
Cohesion: 0.18
Nodes (8): Changed (OFG-002), D-016 Truncated audits are incomplete (fail-closed), exit 3 (OFG-002), 1. Starting state (verified on GitHub), 2. Defects reproduced on v0.1.0 (`bb86d1a`), 3. Changes, 4. Evidence, 5. Observations, Report OFG-002 - Fail-closed truncation and exact monetary precision

### Community 61 - "ci.yml"
Cohesion: 0.20
Nodes (9): concurrency, cancel-in-progress, group, env, DEV_DEPS, PIP_DISABLE_PIP_VERSION_CHECK, name, permissions (+1 more)

### Community 62 - "test"
Cohesion: 0.20
Nodes (10): OPENFINGUARD_REQUIRE_POSTGRES, OPENFINGUARD_TEST_DSN, test, python-version, fail-fast, matrix, env, runs-on (+2 more)

### Community 63 - ".to_dict"
Cohesion: 0.31
Nodes (3): _finding_dict(), _canonical(), _result()

### Community 64 - "Earlier session: OFG-001 (2026-12-21)"
Cohesion: 0.25
Nodes (7): Earlier session: OFG-001 (2026-12-21), Gotchas, Handoff, Last session: OFG-003 (2026-12-22), Next steps (in order), Previous session: OFG-002 (2026-12-21), Where things are

### Community 65 - "postgres"
Cohesion: 0.25
Nodes (8): POSTGRES_DB, POSTGRES_PASSWORD, POSTGRES_USER, env, image, options, ports, postgres

### Community 66 - "require_postgres"
Cohesion: 0.29
Nodes (4): postgres_dsn(), require_postgres(), dsn(), schema()

### Community 67 - "_parser"
Cohesion: 0.40
Nodes (3): _parser(), language_option(), output_options()

### Community 68 - "Quick start for control and audit"
Cohesion: 0.33
Nodes (6): Accept a finding for a time, Get your first report, How to read a finding, Quick start for control and audit, What it does not prove, What you get

### Community 69 - "Inicio rápido para control y auditoría"
Cohesion: 0.33
Nodes (6): Aceptar un hallazgo por un tiempo, Cómo leer un hallazgo, Inicio rápido para control y auditoría, Lo que no demuestra, Qué obtiene, Su primer informe

### Community 70 - "Quick start for developers"
Cohesion: 0.33
Nodes (6): 1. Install and look, 2. Give it your data, 3. Add a rule of your own, 4. Run it in CI, 5. Use it from Python, Quick start for developers

### Community 71 - "Inicio rápido para desarrolladores"
Cohesion: 0.33
Nodes (6): 1. Instale y mire, 2. Entregue sus datos, 3. Agregue una regla propia, 4. Ejecútelo en CI, 5. Úselo desde Python, Inicio rápido para desarrolladores

### Community 72 - "jobs"
Cohesion: 0.33
Nodes (6): jobs, mutation, security, needs, runs-on, runs-on

### Community 73 - "Performance and large data"
Cohesion: 0.40
Nodes (5): Measured, Performance and large data, What each rule needs to see, What to do with more data than memory, Why there is no streaming mode yet

### Community 74 - "on"
Cohesion: 0.40
Nodes (5): on, pull_request, push, workflow_dispatch, branches

### Community 75 - "audit"
Cohesion: 0.40
Nodes (3): audit(), run(), rule_file()

## Knowledge Gaps
- **1 isolated node(s):** `openfinguard`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 462 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **11 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Dataset` connect `Dataset` to `.build`, `cli.py`, `run`, `openfinguard/__init__.py`, `pytest`, `test_postgres.py`, `postgres.py`, `Rule`, `AuditReport`, `Severity`, `invariant`, `loader.py`, `OFG-001.md`, `InputError`, `Quick start for developers`, `Inicio rápido para desarrolladores`, `Performance and large data`, `accounting_equation`, `Engine`?**
  _High betweenness centrality (0.098) - this node is a cross-community bridge._
- **Are the 49 inferred relationships involving `Dataset` (e.g. with `Benchmarks` and `Python API`) actually correct?**
  _`Dataset` has 49 INFERRED edges - model-reasoned connections that need verification._
- **What connects `openfinguard` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Dataset` be split into smaller, more focused modules?**
  _Cohesion score 0.09125188536953242 - nodes in this community are weakly interconnected._
- **Why does `Rule` connect `Rule` to `Dataset`, `.build`, `cli.py`, `run`, `defective_document`, `openfinguard/__init__.py`, `pytest`, `Custom invariants (InvariantGuard)`, `test_money.py`, `test_config.py`, `[Unreleased] - 0.2.0.dev0`, `AuditReport`, `json`, `Severity`, `safe_error_message`, `invariant`, `loader.py`, `Engine`?**
  _High betweenness centrality (0.082) - this node is a cross-community bridge._
- **Are the 39 inferred relationships involving `Severity` (e.g. with `Modules (`src/openfinguard/`)` and `render_json()`) actually correct?**
  _`Severity` has 39 INFERRED edges - model-reasoned connections that need verification._
- **Should `.build` be split into smaller, more focused modules?**
  _Cohesion score 0.06329350261389097 - nodes in this community are weakly interconnected._