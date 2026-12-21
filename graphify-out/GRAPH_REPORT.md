# Graph Report - openfinguard  (2026-12-21)

## Corpus Check
- 71 files · ~33,830 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 4 file(s) not represented in the graph (top: (none) 2, .toml 1, .typed 1)

## Summary
- 892 nodes · 2392 edges · 41 communities (32 shown, 9 thin omitted)
- Extraction: 88% EXTRACTED · 12% INFERRED · 0% AMBIGUOUS · INFERRED: 291 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `20d6b2ac`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Dataset
- .build
- cli.py
- run
- test_cli.py
- openfinguard/__init__.py
- pytest
- test_packaging.py
- with
- test_money.py
- test_postgres.py
- safe_error_message
- attributes
- postgres.py
- test_security.py
- AdapterError
- docs/README.md
- body
- Contributor Covenant Code of Conduct
- README.md
- Custom invariants (InvariantGuard)
- OpenFinGuard
- OpenFinGuard
- updates
- .fetch
- Contributing to OpenFinGuard
- contact_links
- pathlib
- Testing
- Roadmap
- Security policy
- _canonical
- Changelog
- Auditing PostgreSQL
- business_rules.py
- PULL_REQUEST_TEMPLATE.md
- Examples
- openfinguard

## God Nodes (most connected - your core abstractions)
1. `run()` - 95 edges
2. `Dataset` - 81 edges
3. `Severity` - 53 edges
4. `Finding` - 50 edges
5. `tx()` - 48 edges
6. `ds()` - 40 edges
7. `Rule` - 38 edges
8. `books()` - 31 edges
9. `fmt()` - 28 edges
10. `exact_sum()` - 25 edges

## Surprising Connections (you probably didn't know these)
- `Running them` --references--> `Rule`  [INFERRED]
  docs/invariants.md → src/openfinguard/engine.py
- `Function invariants` --references--> `Violation`  [INFERRED]
  docs/invariants.md → src/openfinguard/invariants.py
- `Added` --references--> `RecordInvariant`  [INFERRED]
  CHANGELOG.md → src/openfinguard/invariants.py
- `Qué verifica` --references--> `RecordInvariant`  [INFERRED]
  README.es.md → src/openfinguard/invariants.py
- `What it checks` --references--> `RecordInvariant`  [INFERRED]
  README.md → src/openfinguard/invariants.py

## Import Cycles
- None detected.

## Communities (41 total, 9 thin omitted)

### Community 0 - "Dataset"
Cohesion: 0.05
Nodes (39): Adding a rule, Rule, Finding, Severity, FunctionInvariant, _has_collection(), invariant(), wrap() (+31 more)

### Community 1 - ".build"
Cohesion: 0.07
Nodes (66): BalancedEntryRule, DoubleEntryRule, ledger_rules(), MonetaryPrecisionRule, ReversalConsistencyRule, _freeze_tables(), books(), D() (+58 more)

### Community 2 - "cli.py"
Cohesion: 0.06
Nodes (38): _md_escape(), render_json(), render_markdown(), render_terminal(), report_to_dict(), _sanitize_terminal(), status_of(), _build_rules() (+30 more)

### Community 3 - "run"
Cohesion: 0.10
Nodes (56): DuplicateTransactionRule, IdempotencyRule, IdentifierConsistencyRule, IncompleteTransactionRule, RefundLimitRule, StateConsistencyRule, StateMachine, transaction_rules() (+48 more)

### Community 4 - "test_cli.py"
Cohesion: 0.06
Nodes (35): demo_findings(), main(), clean_document(), defective_document(), _entry(), clean_file(), cli(), defective_file() (+27 more)

### Community 5 - "openfinguard/__init__.py"
Cohesion: 0.07
Nodes (23): Benchmarks, Recorded results, suspense_is_empty(), Limits, _account(), _count(), _entry(), _exponents() (+15 more)

### Community 6 - "pytest"
Cohesion: 0.06
Nodes (26): _now(), RuleError, RuleRun, Crash, Many, Quiet, test_cap_equal_to_count_is_not_truncation(), test_crashing_rule_marks_audit_incomplete_and_redacts() (+18 more)

### Community 7 - "test_packaging.py"
Cohesion: 0.06
Nodes (23): main(), synthetic(), concurrency, cancel-in-progress, group, env, DEV_DEPS, PIP_DISABLE_PIP_VERSION_CHECK (+15 more)

### Community 8 - "with"
Cohesion: 0.07
Nodes (41): OPENFINGUARD_REQUIRE_POSTGRES, OPENFINGUARD_TEST_DSN, POSTGRES_DB, POSTGRES_PASSWORD, POSTGRES_USER, jobs, lint, mutation (+33 more)

### Community 9 - "test_money.py"
Cohesion: 0.09
Nodes (28): currency_exponent(), decimal_places(), exceeds_precision(), is_valid_currency(), MoneyError, parse_amount(), test_decimal_places_ignores_trailing_zeros(), test_decimal_places_of_amounts_beyond_default_precision() (+20 more)

### Community 10 - "test_postgres.py"
Cohesion: 0.19
Nodes (12): load_from_postgres(), postgres_dsn(), require_postgres(), dsn(), mapping_doc(), schema(), test_audit_does_not_modify_data(), test_float_columns_are_reported_not_trusted() (+4 more)

### Community 11 - "safe_error_message"
Cohesion: 0.14
Nodes (9): CLAUDE.md - working notes for AI coding agents, Commands, Layout, Project, Rules that must not be broken, redact(), safe_error_message(), test_redact_keeps_useful_context() (+1 more)

### Community 12 - "attributes"
Cohesion: 0.12
Nodes (15): description, label, options, placeholder, render, value, body, attributes (+7 more)

### Community 13 - "postgres.py"
Cohesion: 0.25
Nodes (8): _check_identifier(), load_mapping_file(), MappingConfig, MappingError, parse_mapping(), _positive_int(), _source(), is_safe_identifier()

### Community 14 - "test_security.py"
Cohesion: 0.24
Nodes (10): base_mapping(), test_engine_and_guards_do_not_touch_databases(), test_mapping_cannot_hold_credentials(), test_mapping_validation(), test_no_write_sql_anywhere_in_the_package(), test_redact_removes_secrets(), test_safe_identifiers(), test_sql_injection_in_column_name_is_rejected() (+2 more)

### Community 15 - "AdapterError"
Cohesion: 0.17
Nodes (7): AdapterError, _describe(), _import_psycopg(), ReadOnlyPostgres, test_bad_credentials_are_not_echoed(), test_session_is_read_only(), test_statement_timeout_is_enforced()

### Community 16 - "docs/README.md"
Cohesion: 0.15
Nodes (9): Amounts, Dataset format (JSON), Fields, Invalid records, Limits, OpenFinGuard documentation, Exit codes, JSON report (`openfinguard.report/v1`) (+1 more)

### Community 17 - "body"
Cohesion: 0.14
Nodes (13): description, label, options, body, attributes, id, type, validations (+5 more)

### Community 18 - "Contributor Covenant Code of Conduct"
Cohesion: 0.17
Nodes (12): 1. Correction, 2. Warning, 3. Temporary Ban, 4. Permanent Ban, Attribution, Contributor Covenant Code of Conduct, Enforcement, Enforcement Guidelines (+4 more)

### Community 20 - "Custom invariants (InvariantGuard)"
Cohesion: 0.25
Nodes (8): Built-in packs, Custom invariants (InvariantGuard), Digital wallets (`WL`), Function invariants, Generic accounting (`AC`), Loans (`LN`), Record invariants, Running them

### Community 22 - "OpenFinGuard"
Cohesion: 0.25
Nodes (8): Design principles, Exit codes, Install, OpenFinGuard, Project, Quick start, Use it as a library, What it checks

### Community 23 - "OpenFinGuard"
Cohesion: 0.25
Nodes (8): Códigos de salida, Inicio rápido, Instalación, OpenFinGuard, Principios de diseño, Proyecto, Qué verifica, Uso como biblioteca

### Community 24 - "updates"
Cohesion: 0.29
Nodes (6): interval, updates, directory, package-ecosystem, schedule, version

### Community 25 - ".fetch"
Cohesion: 0.43
Nodes (3): build_select(), Source, test_build_select_quotes_identifiers_and_binds_limit()

### Community 26 - "Contributing to OpenFinGuard"
Cohesion: 0.33
Nodes (6): Before opening a pull request, Commit and PR, Contributing to OpenFinGuard, Development setup, Ground rules, Style

### Community 27 - "contact_links"
Cohesion: 0.33
Nodes (5): blank_issues_enabled, contact_links, about, name, url

### Community 29 - "Testing"
Cohesion: 0.40
Nodes (5): Coverage, Mutation testing, PostgreSQL tests are never silently skipped, Regenerating the golden file, Testing

### Community 30 - "Roadmap"
Cohesion: 0.40
Nodes (5): 0.1.x - stabilise the foundation, 0.2 - scale and scope, 0.3 - more sources and controls, Later, Roadmap

### Community 31 - "Security policy"
Cohesion: 0.40
Nodes (5): Reporting a vulnerability, Scope, Security design, Security policy, Supported versions

### Community 33 - "Changelog"
Cohesion: 0.50
Nodes (4): [0.1.0] - not yet released (candidate prepared 2026-12-21, pending review), Added, Changelog, [Unreleased]

### Community 34 - "Auditing PostgreSQL"
Cohesion: 0.50
Nodes (4): Auditing PostgreSQL, Current limitations, Mapping file, Security model

### Community 36 - "PULL_REQUEST_TEMPLATE.md"
Cohesion: 0.50
Nodes (3): Checklist, How it was tested, What and why

## Knowledge Gaps
- **1 isolated node(s):** `openfinguard`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 285 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **9 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Dataset` connect `Dataset` to `.build`, `cli.py`, `run`, `openfinguard/__init__.py`, `pytest`, `test_postgres.py`, `postgres.py`?**
  _High betweenness centrality (0.121) - this node is a cross-community bridge._
- **Are the 37 inferred relationships involving `Dataset` (e.g. with `Benchmarks` and `load_from_postgres()`) actually correct?**
  _`Dataset` has 37 INFERRED edges - model-reasoned connections that need verification._
- **What connects `openfinguard` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Dataset` be split into smaller, more focused modules?**
  _Cohesion score 0.05333333333333334 - nodes in this community are weakly interconnected._
- **Why does `jobs` connect `with` to `test_packaging.py`?**
  _High betweenness centrality (0.081) - this node is a cross-community bridge._
- **Are the 31 inferred relationships involving `Severity` (e.g. with `render_json()` and `render_markdown()`) actually correct?**
  _`Severity` has 31 INFERRED edges - model-reasoned connections that need verification._
- **Should `.build` be split into smaller, more focused modules?**
  _Cohesion score 0.06641198942109904 - nodes in this community are weakly interconnected._