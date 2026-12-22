# Graph Report - openfinguard  (2026-12-22)

## Corpus Check
- 103 files · ~67,110 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 9 file(s) not represented in the graph (top: .csv 4, (none) 2, .toml 2)

## Summary
- 1409 nodes · 3775 edges · 92 communities (77 shown, 15 thin omitted)
- Extraction: 86% EXTRACTED · 14% INFERRED · 0% AMBIGUOUS · INFERRED: 537 edges (avg confidence: 0.91)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `cdbe712d`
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
- Rule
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
- transaction.py
- test_fail_closed.py
- Roadmap
- Security policy
- Modules (`src/openfinguard/`)
- [Unreleased] - 0.2.0.dev0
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
- test_verdict_details.py
- test_invariants.py
- Endless
- .complete
- ci.yml
- test
- test_csv.py
- Earlier session: OFG-001 (2026-12-21)
- postgres
- test_html_report.py
- Quick start for control and audit
- Inicio rápido para control y auditoría
- Quick start for developers
- Inicio rápido para desarrolladores
- jobs
- Performance and large data
- on
- audit
- openfinguard/__init__.py
- test_truncation_hides_critical_finding_so_audit_cannot_pass
- conftest.py
- Report OFG-002 - Fail-closed truncation and exact monetary precision
- find_cycles
- _check_finding
- InputError
- .build
- test_docs.py
- parse_dataset
- fmt
- Page
- pathlib
- .to_dict
- Mutation testing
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
- `Why there is no streaming mode yet` --references--> `Dataset`  [INFERRED]
  docs/performance.md → src/openfinguard/model.py
- `2. Give it your data` --references--> `Dataset`  [INFERRED]
  docs/quickstart-developers.md → src/openfinguard/model.py
- `2. Entregue sus datos` --references--> `Dataset`  [INFERRED]
  docs/quickstart-developers.es.md → src/openfinguard/model.py
- `Changed (OFG-003, fail-closed audits)` --references--> `Rule`  [INFERRED]
  CHANGELOG.md → src/openfinguard/engine.py
- `Running them` --references--> `Rule`  [INFERRED]
  docs/invariants.md → src/openfinguard/engine.py

## Import Cycles
- None detected.

## Communities (92 total, 15 thin omitted)

### Community 0 - "Dataset"
Cohesion: 0.12
Nodes (13): Finding, _record_id(), _records(), postings_by_entry(), UniqueLedgerIdRule, Dataset, DataQualityRule, _is_refund() (+5 more)

### Community 1 - "run"
Cohesion: 0.12
Nodes (52): BalancedEntryRule, DoubleEntryRule, ledger_rules(), _LedgerRule, MonetaryPrecisionRule, OrphanPostingRule, PostingSideRule, ReversalConsistencyRule (+44 more)

### Community 2 - "cli.py"
Cohesion: 0.12
Nodes (19): _build_rules(), _built_in_tables(), _check_output(), cmd_audit(), cmd_demo(), cmd_rules(), cmd_validate(), _limits() (+11 more)

### Community 3 - "run"
Cohesion: 0.12
Nodes (44): IdempotencyRule, StateConsistencyRule, tx(), ds(), test_property_idempotency_findings_match_key_reuse(), test_property_refund_limit_matches_arithmetic(), test_state_machine_includes_initial_states_without_transitions(), test_tg001_duplicate_ids() (+36 more)

### Community 4 - "defective_document"
Cohesion: 0.15
Nodes (9): clean_document(), defective_document(), _entry(), test_same_findings_as_json(), audit(), test_clean_demo_has_no_findings_and_every_rule_runs(), test_demo_documents_are_deterministic(), test_each_planted_defect_is_detected_and_nothing_else() (+1 more)

### Community 5 - "loader.py"
Cohesion: 0.15
Nodes (8): _count(), _entry(), _exponents(), _posting(), _Reader, _RecordError, JournalEntry, Posting

### Community 6 - ".run"
Cohesion: 0.14
Nodes (14): _now(), Crash, Many, Quiet, test_cap_equal_to_count_is_not_truncation(), test_crashing_rule_marks_audit_incomplete_and_redacts(), test_duplicate_and_missing_ids_rejected(), test_errors_and_truncation_are_both_reported() (+6 more)

### Community 7 - "bench_memory.py"
Cohesion: 0.09
Nodes (13): main(), synthetic(), child(), main(), evaluate(), main(), parse_results(), _parser() (+5 more)

### Community 8 - "with"
Cohesion: 0.20
Nodes (17): lint, package, runs-on, steps, steps, runs-on, steps, steps (+9 more)

### Community 9 - "Decisions"
Cohesion: 0.08
Nodes (25): D-001 Zero runtime dependencies for the core, D-002 Money is `Decimal` with an inexact-trapping context, D-003 Precision check by value, not by scale, D-004 Keep both debit and credit on postings, D-005 Unreadable records become findings (`DQ001`), D-006 Crashing rules make the audit incomplete (exit 3), D-007 Read-only PostgreSQL by configuration, verification and construction, D-008 Exceeding a row limit is an error, not truncation (+17 more)

### Community 10 - "test_postgres.py"
Cohesion: 0.14
Nodes (19): load_from_postgres(), postgres_dsn(), require_postgres(), test_select_rules(), test_severity_parse(), dsn(), mapping_doc(), schema() (+11 more)

### Community 11 - "Rule"
Cohesion: 0.14
Nodes (8): Adding a rule, Rule, _net_by_account(), _totals_by_currency(), exact_sum(), test_exact_sum_does_not_round_beyond_default_context_precision(), test_exact_sum_of_nothing_is_zero(), test_exact_sum_refuses_to_round()

### Community 12 - "attributes"
Cohesion: 0.12
Nodes (15): description, label, options, placeholder, render, value, body, attributes (+7 more)

### Community 13 - "postgres.py"
Cohesion: 0.17
Nodes (11): _check_identifier(), Filter, _filters(), load_mapping_file(), MappingConfig, MappingError, parse_mapping(), _positive_int() (+3 more)

### Community 14 - "test_security.py"
Cohesion: 0.21
Nodes (11): base_mapping(), test_engine_and_guards_do_not_touch_databases(), test_malformed_dsn_never_leaks_the_password(), test_mapping_cannot_hold_credentials(), test_mapping_validation(), test_no_write_sql_anywhere_in_the_package(), test_redact_removes_secrets(), test_safe_identifiers() (+3 more)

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
Nodes (36): D-017 `decimal_places()` reads the representation, not arithmetic (OFG-002), 4. Evidence, currency_exponent(), decimal_places(), exact_sub(), exceeds_precision(), is_valid_currency(), MoneyError (+28 more)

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
Cohesion: 0.07
Nodes (37): apply_suppressions(), ConfigError, load_config_file(), _names(), _only(), parse_config(), _state_machine(), _suppression() (+29 more)

### Community 26 - "Contributing to OpenFinGuard"
Cohesion: 0.33
Nodes (6): Before opening a pull request, Commit and PR, Contributing to OpenFinGuard, Development setup, Ground rules, Style

### Community 27 - "contact_links"
Cohesion: 0.33
Nodes (5): blank_issues_enabled, contact_links, about, name, url

### Community 28 - "transaction.py"
Cohesion: 0.14
Nodes (14): DuplicateTransactionRule, IdentifierConsistencyRule, IncompleteTransactionRule, _normalise_id(), RefundLimitRule, StateMachine, transaction_rules(), TransactionPrecisionRule (+6 more)

### Community 29 - "test_fail_closed.py"
Cohesion: 0.09
Nodes (28): found(), line(), payment(), test_ambiguous_posting_sides_are_reported(), test_an_audit_that_checked_nothing_is_not_a_pass(), test_duplicate_json_keys_are_rejected(), test_duplicate_posting_with_other_amount(), test_engine_without_rules_is_incomplete() (+20 more)

### Community 30 - "Roadmap"
Cohesion: 0.40
Nodes (5): 0.1.x - stabilise the foundation, 0.2 - scale and scope, 0.3 - more sources and controls, Later, Roadmap

### Community 31 - "Security policy"
Cohesion: 0.40
Nodes (5): Reporting a vulnerability, Scope, Security design, Security policy, Supported versions

### Community 32 - "Modules (`src/openfinguard/`)"
Cohesion: 0.28
Nodes (6): Architecture, Data flow of `openfinguard audit`, Extension points, Modules (`src/openfinguard/`), RuleError, RecordInvariant

### Community 33 - "[Unreleased] - 0.2.0.dev0"
Cohesion: 0.17
Nodes (12): [0.1.0] - not yet released (candidate prepared 2026-12-21, pending review), Added, Added (OFG-003), Added (OFG-003, integrations), Added (OFG-003, reports and CLI), Changed (OFG-003, fail-closed audits), Changed (refunds without original payment, #19), Changelog (+4 more)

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
Cohesion: 0.12
Nodes (23): Python API, _disclaimer(), _fence(), _finding_dict(), _md_escape(), notes_of(), render_json(), render_markdown() (+15 more)

### Community 44 - "json"
Cohesion: 0.18
Nodes (11): Crash, Evil, Quiet, report(), test_json_report_structure(), test_markdown_escapes_data(), test_markdown_for_clean_report(), test_status_values() (+3 more)

### Community 45 - "safe_error_message"
Cohesion: 0.13
Nodes (12): CLAUDE.md - working notes for AI coding agents, Commands, Layout, Project, Rules that must not be broken, redact(), safe_error_message(), test_redact_keeps_useful_context() (+4 more)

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
Cohesion: 0.13
Nodes (17): FunctionInvariant, _has_collection(), invariant(), wrap(), Violation, orphan_payments(), outstanding_principal(), payment_allocation() (+9 more)

### Community 50 - "pytest"
Cohesion: 0.16
Nodes (5): test_file_errors(), test_invalid_postings_become_issues(), test_invalid_transaction_fields(), test_record_limit_applies_before_parsing(), test_structural_errors()

### Community 51 - "html_report.py"
Cohesion: 0.12
Nodes (10): RuleRun, _escape_sequence(), _finding(), _radios(), _rule_row(), _scalar(), _severity(), _severity_bar() (+2 more)

### Community 53 - "test_i18n.py"
Cohesion: 0.14
Nodes (13): localize(), localize_rule(), findings(), run(), shape(), test_catalogues_are_complete(), test_custom_rules_are_shown_as_written(), test_every_built_in_message_has_a_spanish_version() (+5 more)

### Community 54 - "docs/README.md"
Cohesion: 0.30
Nodes (4): Configuration file, Suppressions, OpenFinGuard documentation, Troubleshooting

### Community 55 - "main"
Cohesion: 0.20
Nodes (12): main(), test_help(), test_terminal_color_only_on_tty(), test_unknown_option_is_usage_error(), test_version(), run(), test_console_that_cannot_encode_the_data_still_gets_valid_json(), test_demo_outputs_must_differ() (+4 more)

### Community 56 - "OFG-001.md"
Cohesion: 0.20
Nodes (8): Pending (tracked as GitHub issues where noted), Pending work and risks, Risks, Checks, Compatibility, Defects found by reproducing them, Not done, OFG-003 evidence report

### Community 57 - "test_verdict_details.py"
Cohesion: 0.29
Nodes (7): error_of(), test_counts_include_every_severity_with_zero(), test_finding_keeps_a_specific_recommendation(), test_messages_for_findings_that_cannot_be_reported(), test_report_metadata(), test_rule_id_errors_name_the_rules(), Yields

### Community 58 - "test_invariants.py"
Cohesion: 0.13
Nodes (22): subjects(), loans_ds(), only_usd(), test_accounting_equation_detects_untyped_and_imbalance(), test_function_invariant_is_not_applicable_without_its_data(), test_function_invariant_metadata_and_findings(), test_invariant_requires_id(), test_library_rule_ids_are_unique_and_namespaced() (+14 more)

### Community 61 - "ci.yml"
Cohesion: 0.20
Nodes (9): concurrency, cancel-in-progress, group, env, DEV_DEPS, PIP_DISABLE_PIP_VERSION_CHECK, name, permissions (+1 more)

### Community 62 - "test"
Cohesion: 0.20
Nodes (10): OPENFINGUARD_REQUIRE_POSTGRES, OPENFINGUARD_TEST_DSN, test, python-version, fail-fast, matrix, env, runs-on (+2 more)

### Community 63 - "test_csv.py"
Cohesion: 0.29
Nodes (6): test_limits_and_names(), test_malformed_files_are_input_errors(), test_report_never_lands_in_the_input_directory(), test_spreadsheet_exports(), test_unreadable_files(), write()

### Community 64 - "Earlier session: OFG-001 (2026-12-21)"
Cohesion: 0.25
Nodes (7): Earlier session: OFG-001 (2026-12-21), Gotchas, Handoff, Last session: OFG-003 (2026-12-22), Next steps (in order), Previous session: OFG-002 (2026-12-21), Where things are

### Community 65 - "postgres"
Cohesion: 0.25
Nodes (8): POSTGRES_DB, POSTGRES_PASSWORD, POSTGRES_USER, env, image, options, ports, postgres

### Community 66 - "test_html_report.py"
Cohesion: 0.18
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

### Community 76 - "openfinguard/__init__.py"
Cohesion: 0.12
Nodes (6): one_currency_per_customer(), suspense_is_empty(), _account(), _transaction(), Account, Transaction

### Community 77 - "test_truncation_hides_critical_finding_so_audit_cannot_pass"
Cohesion: 0.22
Nodes (5): LowThenCritical, test_empty_report_never_fails(), test_fail_threshold_and_counts(), test_limits_must_be_positive(), test_truncation_hides_critical_finding_so_audit_cannot_pass()

### Community 78 - "conftest.py"
Cohesion: 0.29
Nodes (3): D(), balanced_entry(), test_property_state_rule_agrees_with_machine()

### Community 79 - "Report OFG-002 - Fail-closed truncation and exact monetary precision"
Cohesion: 0.33
Nodes (5): 1. Starting state (verified on GitHub), 2. Defects reproduced on v0.1.0 (`bb86d1a`), 3. Changes, 5. Observations, Report OFG-002 - Fail-closed truncation and exact monetary precision

### Community 80 - "find_cycles"
Cohesion: 0.29
Nodes (3): find_cycles(), test_find_cycles(), test_find_cycles_matches_a_naive_search()

### Community 82 - "InputError"
Cohesion: 0.22
Nodes (7): _csv_rows(), InputError, _load_csv_directory(), load_dataset_file(), _reject_constant(), _unique_keys(), test_huge_json_integer_is_an_input_error()

### Community 83 - ".build"
Cohesion: 0.18
Nodes (6): _freeze_tables(), test_dataset_tables_are_read_only(), test_findings_sorted_by_severity_then_rule(), test_fingerprint_is_stable_and_sensitive(), test_status_is_never_pass_or_fail_when_findings_were_dropped(), test_invariant_yielding_wrong_type_makes_audit_incomplete()

### Community 84 - "test_docs.py"
Cohesion: 0.21
Nodes (7): _anchors(), test_configuration_example_is_valid(), test_numbers_in_the_readmes(), test_python_examples_in_readme_run(), test_quickstart_rule_works(), test_relative_links_and_images_exist(), test_scope_table_has_every_rule_once()

### Community 85 - "parse_dataset"
Cohesion: 0.29
Nodes (5): Limits, parse_dataset(), _records(), _tables(), DataIssue

### Community 86 - "fmt"
Cohesion: 0.27
Nodes (6): accounting_equation(), _balances(), normal_balance(), fmt(), test_fmt_never_reports_negative_zero(), test_fmt_never_uses_exponent_notation()

### Community 90 - "Mutation testing"
Cohesion: 0.33
Nodes (5): Coverage, Mutation testing, PostgreSQL tests are never silently skipped, Regenerating the golden file, Testing

## Knowledge Gaps
- **1 isolated node(s):** `openfinguard`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 465 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **15 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Dataset` connect `Dataset` to `run`, `cli.py`, `loader.py`, `.run`, `test_postgres.py`, `Rule`, `postgres.py`, `transaction.py`, `Modules (`src/openfinguard/`)`, `Report OFG-001 - OpenFinGuard v0.1.0 foundation`, `Severity`, `invariant`, `html_report.py`, `Quick start for developers`, `Inicio rápido para desarrolladores`, `Performance and large data`, `openfinguard/__init__.py`, `InputError`, `.build`, `parse_dataset`, `fmt`?**
  _High betweenness centrality (0.096) - this node is a cross-community bridge._
- **Are the 41 inferred relationships involving `Dataset` (e.g. with `Benchmarks` and `Python API`) actually correct?**
  _`Dataset` has 41 INFERRED edges - model-reasoned connections that need verification._
- **What connects `openfinguard` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Dataset` be split into smaller, more focused modules?**
  _Cohesion score 0.11538461538461539 - nodes in this community are weakly interconnected._
- **Why does `Rule` connect `Rule` to `Dataset`, `run`, `cli.py`, `.run`, `Custom invariants (InvariantGuard)`, `test_config.py`, `transaction.py`, `Modules (`src/openfinguard/`)`, `[Unreleased] - 0.2.0.dev0`, `Severity`, `json`, `safe_error_message`, `invariant`, `html_report.py`, `test_verdict_details.py`, `Endless`, `test_html_report.py`, `openfinguard/__init__.py`, `test_truncation_hides_critical_finding_so_audit_cannot_pass`, `Mutation testing`?**
  _High betweenness centrality (0.074) - this node is a cross-community bridge._
- **Are the 20 inferred relationships involving `Finding` (e.g. with `Modules (`src/openfinguard/`)` and `_finding_dict()`) actually correct?**
  _`Finding` has 20 INFERRED edges - model-reasoned connections that need verification._
- **Should `run` be split into smaller, more focused modules?**
  _Cohesion score 0.11978221415607986 - nodes in this community are weakly interconnected._