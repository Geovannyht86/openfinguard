# Graph Report - openfinguard  (2026-12-22)

## Corpus Check
- 103 files · ~67,415 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 9 file(s) not represented in the graph (top: .csv 4, (none) 2, .toml 2)

## Summary
- 1413 nodes · 3782 edges · 81 communities (67 shown, 14 thin omitted)
- Extraction: 86% EXTRACTED · 14% INFERRED · 0% AMBIGUOUS · INFERRED: 539 edges (avg confidence: 0.91)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `3c1ed856`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Dataset
- run
- cli.py
- run
- defective_document
- loader.py
- .run
- bench_memory.py
- with
- Decisions
- test_postgres.py
- exact_sum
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
- engine.py
- test_fail_closed.py
- Roadmap
- Security policy
- invariants.py
- audit.py
- Auditing PostgreSQL
- Report OFG-001 - OpenFinGuard v0.1.0 foundation
- PULL_REQUEST_TEMPLATE.md
- Examples
- openfinguard
- Report format and exit codes
- PROJECT_STATE.md
- Severity
- json
- safe_error_message
- i18n.py
- safe_error_message
- test_cli.py
- invariant
- pytest
- html_report.py
- build_knowledge_graph.py
- test_i18n.py
- docs/README.md
- main
- OFG-001.md
- require_postgres
- CLAUDE.md - working notes for AI coding agents
- test_library_status_matches_the_cli
- test_plain_rule_yielding_something_else_is_a_rule_error
- ci.yml
- test
- Earlier session: OFG-001 (2026-12-21)
- postgres
- test_html_report.py
- test_mutation_gate.py
- Quick start for control and audit
- Inicio rápido para control y auditoría
- Quick start for developers
- Inicio rápido para desarrolladores
- jobs
- Performance and large data
- on
- audit
- find_cycles
- _check_finding
- test_docs.py
- Page
- .to_dict
- clean_file

## God Nodes (most connected - your core abstractions)
1. `run()` - 103 edges
2. `Dataset` - 89 edges
3. `Finding` - 58 edges
4. `Severity` - 58 edges
5. `tx()` - 53 edges
6. `Rule` - 50 edges
7. `ds()` - 45 edges
8. `AuditReport` - 38 edges
9. `fmt()` - 33 edges
10. `books()` - 32 edges

## Surprising Connections (you probably didn't know these)
- `Previous session: OFG-002 (2026-12-21)` --references--> `decimal_places()`  [INFERRED]
  docs/knowledge/HANDOFF.md → src/openfinguard/money.py
- `Changed (OFG-003, fail-closed audits)` --references--> `Rule`  [INFERRED]
  CHANGELOG.md → src/openfinguard/engine.py
- `Running them` --references--> `Rule`  [INFERRED]
  docs/invariants.md → src/openfinguard/engine.py
- `Why there is no streaming mode yet` --references--> `Dataset`  [INFERRED]
  docs/performance.md → src/openfinguard/model.py
- `2. Give it your data` --references--> `Dataset`  [INFERRED]
  docs/quickstart-developers.md → src/openfinguard/model.py

## Import Cycles
- None detected.

## Communities (81 total, 14 thin omitted)

### Community 0 - "Dataset"
Cohesion: 0.11
Nodes (13): Adding a rule, Rule, Finding, postings_by_entry(), _totals_by_currency(), Dataset, fmt(), DataQualityRule (+5 more)

### Community 1 - "run"
Cohesion: 0.06
Nodes (85): BalancedEntryRule, DoubleEntryRule, ledger_rules(), _LedgerRule, MonetaryPrecisionRule, OrphanPostingRule, PostingSideRule, ReversalConsistencyRule (+77 more)

### Community 2 - "cli.py"
Cohesion: 0.12
Nodes (21): _build_rules(), _built_in_tables(), _check_output(), cmd_audit(), cmd_demo(), cmd_rules(), cmd_validate(), _limits() (+13 more)

### Community 3 - "run"
Cohesion: 0.08
Nodes (60): DuplicateTransactionRule, IdempotencyRule, IdentifierConsistencyRule, IncompleteTransactionRule, _normalise_id(), RefundLimitRule, StateConsistencyRule, StateMachine (+52 more)

### Community 4 - "defective_document"
Cohesion: 0.17
Nodes (8): clean_document(), defective_document(), _entry(), audit(), test_clean_demo_has_no_findings_and_every_rule_runs(), test_demo_documents_are_deterministic(), test_each_planted_defect_is_detected_and_nothing_else(), test_report_fingerprints_are_reproducible()

### Community 5 - "loader.py"
Cohesion: 0.05
Nodes (37): Architecture, Data flow of `openfinguard audit`, Extension points, Modules (`src/openfinguard/`), one_currency_per_customer(), suspense_is_empty(), Limits, RuleError (+29 more)

### Community 6 - ".run"
Cohesion: 0.07
Nodes (29): Coverage, Mutation testing, PostgreSQL tests are never silently skipped, Regenerating the golden file, Testing, _now(), Crash, Endless (+21 more)

### Community 7 - "bench_memory.py"
Cohesion: 0.09
Nodes (14): main(), synthetic(), child(), main(), evaluate(), main(), parse_results(), _parser() (+6 more)

### Community 8 - "with"
Cohesion: 0.20
Nodes (17): lint, package, runs-on, steps, steps, runs-on, steps, steps (+9 more)

### Community 9 - "Decisions"
Cohesion: 0.04
Nodes (44): [0.1.0] - not yet released (candidate prepared 2026-12-21, pending review), Added, Added (OFG-003), Added (OFG-003, integrations), Added (OFG-003, reports and CLI), Changed (OFG-002), Changed (OFG-003, fail-closed audits), Changed (refunds without original payment, #19) (+36 more)

### Community 10 - "test_postgres.py"
Cohesion: 0.23
Nodes (13): load_from_postgres(), MappingConfig, parse_mapping(), mapping_doc(), test_audit_does_not_modify_data(), test_empty_tables_are_not_a_pass(), read(), test_float_columns_are_reported_not_trusted() (+5 more)

### Community 11 - "exact_sum"
Cohesion: 0.18
Nodes (8): _net_by_account(), accounting_equation(), _balances(), normal_balance(), exact_sum(), test_exact_sum_does_not_round_beyond_default_context_precision(), test_exact_sum_of_nothing_is_zero(), test_exact_sum_refuses_to_round()

### Community 12 - "attributes"
Cohesion: 0.12
Nodes (15): description, label, options, placeholder, render, value, body, attributes (+7 more)

### Community 13 - "postgres.py"
Cohesion: 0.13
Nodes (11): AdapterError, _check_identifier(), _describe(), _dsn_secrets(), Filter, _filters(), _import_psycopg(), load_mapping_file() (+3 more)

### Community 14 - "test_security.py"
Cohesion: 0.14
Nodes (16): is_safe_identifier(), redact(), base_mapping(), test_engine_and_guards_do_not_touch_databases(), test_malformed_dsn_never_leaks_the_password(), test_mapping_cannot_hold_credentials(), test_mapping_validation(), test_no_write_sql_anywhere_in_the_package() (+8 more)

### Community 15 - "AdapterError"
Cohesion: 0.21
Nodes (9): build_select(), ReadOnlyPostgres, Source, _lines(), test_all_tables_come_from_one_snapshot(), test_lost_connection_is_an_adapter_error(), test_missing_column_names_the_table_and_column(), test_rows_with_equal_first_column_have_a_stable_order() (+1 more)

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
Nodes (38): Rules that must not be broken, D-017 `decimal_places()` reads the representation, not arithmetic (OFG-002), currency_exponent(), decimal_places(), exact_sub(), exceeds_precision(), is_valid_currency(), MoneyError (+30 more)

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
Cohesion: 0.14
Nodes (23): load_config_file(), parse_config(), audit(), entry(), suppress(), test_changed_amounts_are_a_new_finding(), test_cli_with_config(), test_config_file_errors() (+15 more)

### Community 26 - "Contributing to OpenFinGuard"
Cohesion: 0.33
Nodes (6): Before opening a pull request, Commit and PR, Contributing to OpenFinGuard, Development setup, Ground rules, Style

### Community 27 - "contact_links"
Cohesion: 0.33
Nodes (5): blank_issues_enabled, contact_links, about, name, url

### Community 28 - "engine.py"
Cohesion: 0.10
Nodes (8): apply_suppressions(), ConfigError, _names(), _only(), _state_machine(), _suppression(), InactiveSuppression, SuppressedFinding

### Community 29 - "test_fail_closed.py"
Cohesion: 0.09
Nodes (31): found(), line(), payment(), test_agreeing_or_zero_filled_posting_amounts_are_read(), test_ambiguous_posting_sides_are_reported(), test_an_audit_that_checked_nothing_is_not_a_pass(), test_contradictory_posting_amount_in_csv(), test_contradictory_posting_amount_never_passes() (+23 more)

### Community 30 - "Roadmap"
Cohesion: 0.40
Nodes (5): 0.1.x - stabilise the foundation, 0.2 - scale and scope, 0.3 - more sources and controls, Later, Roadmap

### Community 31 - "Security policy"
Cohesion: 0.40
Nodes (5): Reporting a vulnerability, Scope, Security design, Security policy, Supported versions

### Community 32 - "invariants.py"
Cohesion: 0.24
Nodes (4): _has_collection(), _record_id(), RecordInvariant, _records()

### Community 33 - "audit.py"
Cohesion: 0.13
Nodes (17): _disclaimer(), _fence(), _finding_dict(), _md_escape(), render_json(), render_markdown(), report_to_dict(), _sanitize_terminal() (+9 more)

### Community 34 - "Auditing PostgreSQL"
Cohesion: 0.40
Nodes (5): Auditing PostgreSQL, Current limitations, Filters, Mapping file, Security model

### Community 35 - "Report OFG-001 - OpenFinGuard v0.1.0 foundation"
Cohesion: 0.11
Nodes (16): Benchmarks, Recorded results, 10. Community, 11. Pending risks, 12. Roadmap, 13. Claude for Open Source, 1. Summary, 2. Architecture implemented (+8 more)

### Community 36 - "PULL_REQUEST_TEMPLATE.md"
Cohesion: 0.50
Nodes (3): Checklist, How it was tested, What and why

### Community 41 - "Report format and exit codes"
Cohesion: 0.33
Nodes (6): Exit codes, HTML report, JSON report (`openfinguard.report/v2`), Languages, Report format and exit codes, SARIF report

### Community 43 - "Severity"
Cohesion: 0.17
Nodes (8): Python API, 4. Evidence, render_terminal(), status_of(), _exit_code(), AuditReport, Severity, render_sarif()

### Community 44 - "json"
Cohesion: 0.16
Nodes (14): Crash, Evil, Quiet, report(), test_json_report_structure(), test_markdown_escapes_data(), test_markdown_for_clean_report(), test_status_values() (+6 more)

### Community 45 - "safe_error_message"
Cohesion: 0.40
Nodes (3): safe_error_message(), test_safe_error_message_is_single_line_bounded_and_redacted(), test_error_messages_are_cut_at_500_characters()

### Community 46 - "i18n.py"
Cohesion: 0.13
Nodes (24): _ac001(), _ac002(), _amount_problem(), _built_in(), _cycle(), _dq001(), _duplicate(), _duration() (+16 more)

### Community 47 - "safe_error_message"
Cohesion: 0.29
Nodes (5): load_invariant_file(), test_rule_class_without_an_instance_is_an_error(), test_rules_in_lists_are_found_once(), test_load_invariant_file(), test_load_invariant_file_errors()

### Community 48 - "test_cli.py"
Cohesion: 0.12
Nodes (28): cli(), _max_findings_per_rule(), test_audit_clean_passes(), test_audit_defective_fails_with_findings(), test_cap_equal_to_largest_rule_is_complete(), test_clean_audit_with_tiny_cap_still_passes(), test_crashing_invariant_exits_incomplete(), test_custom_invariants() (+20 more)

### Community 49 - "invariant"
Cohesion: 0.15
Nodes (16): FunctionInvariant, invariant(), wrap(), Violation, orphan_payments(), outstanding_principal(), payment_allocation(), unique_loan_records() (+8 more)

### Community 50 - "pytest"
Cohesion: 0.11
Nodes (11): test_dataset_tables_are_read_only(), test_severity_parse(), test_invariant_requires_id(), test_file_errors(), test_invalid_postings_become_issues(), test_invalid_transaction_fields(), test_record_limit_applies_before_parsing(), test_structural_errors() (+3 more)

### Community 51 - "html_report.py"
Cohesion: 0.15
Nodes (14): notes_of(), suppression_text(), RuleRun, _escape_sequence(), _finding(), _radios(), render_html(), _rule_row() (+6 more)

### Community 53 - "test_i18n.py"
Cohesion: 0.21
Nodes (9): findings(), run(), shape(), test_catalogues_are_complete(), test_every_built_in_message_has_a_spanish_version(), test_language_changes_only_words(), test_spanish_messages_keep_ids_and_amounts(), test_spanish_text_has_no_untranslated_problem() (+1 more)

### Community 54 - "docs/README.md"
Cohesion: 0.30
Nodes (4): Configuration file, Suppressions, OpenFinGuard documentation, Troubleshooting

### Community 55 - "main"
Cohesion: 0.20
Nodes (12): main(), test_help(), test_terminal_color_only_on_tty(), test_unknown_option_is_usage_error(), test_version(), run(), test_console_that_cannot_encode_the_data_still_gets_valid_json(), test_demo_outputs_must_differ() (+4 more)

### Community 56 - "OFG-001.md"
Cohesion: 0.20
Nodes (8): Pending (tracked as GitHub issues where noted), Pending work and risks, Risks, Checks, Compatibility, Defects found by reproducing them, Not done, OFG-003 evidence report

### Community 57 - "require_postgres"
Cohesion: 0.29
Nodes (4): postgres_dsn(), require_postgres(), dsn(), schema()

### Community 58 - "CLAUDE.md - working notes for AI coding agents"
Cohesion: 0.40
Nodes (4): CLAUDE.md - working notes for AI coding agents, Commands, Layout, Project

### Community 61 - "ci.yml"
Cohesion: 0.20
Nodes (9): concurrency, cancel-in-progress, group, env, DEV_DEPS, PIP_DISABLE_PIP_VERSION_CHECK, name, permissions (+1 more)

### Community 62 - "test"
Cohesion: 0.20
Nodes (10): OPENFINGUARD_REQUIRE_POSTGRES, OPENFINGUARD_TEST_DSN, test, python-version, fail-fast, matrix, env, runs-on (+2 more)

### Community 64 - "Earlier session: OFG-001 (2026-12-21)"
Cohesion: 0.25
Nodes (7): Earlier session: OFG-001 (2026-12-21), Gotchas, Handoff, Last session: OFG-003 (2026-12-22), Next steps (in order), Previous session: OFG-002 (2026-12-21), Where things are

### Community 65 - "postgres"
Cohesion: 0.25
Nodes (8): POSTGRES_DB, POSTGRES_PASSWORD, POSTGRES_USER, env, image, options, ports, postgres

### Community 66 - "test_html_report.py"
Cohesion: 0.16
Nodes (11): assert_inert(), Custom, demo(), test_demo_report_shows_every_finding_with_its_evidence(), test_filters_cannot_hide_findings_in_print(), test_hostile_data_is_inert_and_visible(), test_html_is_deterministic(), test_one_severity_needs_no_filter_and_plain_findings_render() (+3 more)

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

### Community 80 - "find_cycles"
Cohesion: 0.40
Nodes (3): find_cycles(), test_find_cycles(), test_find_cycles_matches_a_naive_search()

### Community 84 - "test_docs.py"
Cohesion: 0.21
Nodes (7): _anchors(), test_configuration_example_is_valid(), test_numbers_in_the_readmes(), test_python_examples_in_readme_run(), test_quickstart_rule_works(), test_relative_links_and_images_exist(), test_scope_table_has_every_rule_once()

## Knowledge Gaps
- **1 isolated node(s):** `openfinguard`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 465 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **14 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Dataset` connect `Dataset` to `run`, `cli.py`, `run`, `loader.py`, `.run`, `test_postgres.py`, `exact_sum`, `postgres.py`, `engine.py`, `invariants.py`, `Report OFG-001 - OpenFinGuard v0.1.0 foundation`, `Severity`, `invariant`, `Quick start for developers`, `Inicio rápido para desarrolladores`, `Performance and large data`?**
  _High betweenness centrality (0.123) - this node is a cross-community bridge._
- **Are the 38 inferred relationships involving `Dataset` (e.g. with `Benchmarks` and `Python API`) actually correct?**
  _`Dataset` has 38 INFERRED edges - model-reasoned connections that need verification._
- **What connects `openfinguard` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Dataset` be split into smaller, more focused modules?**
  _Cohesion score 0.10887949260042283 - nodes in this community are weakly interconnected._
- **Why does `Rule` connect `Dataset` to `run`, `cli.py`, `run`, `loader.py`, `.run`, `Decisions`, `Custom invariants (InvariantGuard)`, `engine.py`, `invariants.py`, `Severity`, `json`, `safe_error_message`, `invariant`, `test_html_report.py`?**
  _High betweenness centrality (0.089) - this node is a cross-community bridge._
- **Are the 20 inferred relationships involving `Finding` (e.g. with `Modules (`src/openfinguard/`)` and `_finding_dict()`) actually correct?**
  _`Finding` has 20 INFERRED edges - model-reasoned connections that need verification._
- **Should `run` be split into smaller, more focused modules?**
  _Cohesion score 0.062070181625815554 - nodes in this community are weakly interconnected._