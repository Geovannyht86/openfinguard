# Graph Report - openfinguard  (2026-12-21)

## Corpus Check
- 78 files · ~36,390 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 4 file(s) not represented in the graph (top: (none) 2, .toml 1, .typed 1)

## Summary
- 933 nodes · 2479 edges · 43 communities (36 shown, 7 thin omitted)
- Extraction: 87% EXTRACTED · 13% INFERRED · 0% AMBIGUOUS · INFERRED: 331 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `4989ba65`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- invariants.py
- .build
- cli.py
- run
- test_cli.py
- openfinguard/__init__.py
- pytest
- test_packaging.py
- with
- Decisions
- test_postgres.py
- safe_error_message
- attributes
- postgres.py
- test_security.py
- AdapterError
- Dataset format (JSON)
- body
- Contributor Covenant Code of Conduct
- README.md
- Custom invariants (InvariantGuard)
- Last session: OFG-001 (2026-12-21)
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
- Dataset
- Changelog
- Auditing PostgreSQL
- Pending work and risks
- PULL_REQUEST_TEMPLATE.md
- Examples
- openfinguard
- Report format and exit codes
- PROJECT_STATE.md

## God Nodes (most connected - your core abstractions)
1. `run()` - 95 edges
2. `Dataset` - 83 edges
3. `Severity` - 54 edges
4. `Finding` - 51 edges
5. `tx()` - 48 edges
6. `Rule` - 40 edges
7. `ds()` - 40 edges
8. `books()` - 31 edges
9. `fmt()` - 29 edges
10. `exact_sum()` - 26 edges

## Surprising Connections (you probably didn't know these)
- `D-004 Keep both debit and credit on postings` --references--> `Posting`  [INFERRED]
  docs/knowledge/DECISIONS.md → src/openfinguard/model.py
- `Running them` --references--> `Rule`  [INFERRED]
  docs/invariants.md → src/openfinguard/engine.py
- `Added` --references--> `RecordInvariant`  [INFERRED]
  CHANGELOG.md → src/openfinguard/invariants.py
- `Qué verifica` --references--> `RecordInvariant`  [INFERRED]
  README.es.md → src/openfinguard/invariants.py
- `What it checks` --references--> `RecordInvariant`  [INFERRED]
  README.md → src/openfinguard/invariants.py

## Import Cycles
- None detected.

## Communities (43 total, 7 thin omitted)

### Community 0 - "invariants.py"
Cohesion: 0.05
Nodes (51): Adding a rule, one_currency_per_customer(), suspense_is_empty(), FunctionInvariant, _has_collection(), invariant(), wrap(), Violation (+43 more)

### Community 1 - ".build"
Cohesion: 0.06
Nodes (65): load_invariant_file(), ReversalConsistencyRule, _freeze_tables(), books(), D(), entry(), posting(), subjects() (+57 more)

### Community 2 - "cli.py"
Cohesion: 0.05
Nodes (39): Extension points, code_id(), main(), _md_escape(), render_json(), render_markdown(), render_terminal(), report_to_dict() (+31 more)

### Community 3 - "run"
Cohesion: 0.09
Nodes (58): Transaction, DuplicateTransactionRule, IdempotencyRule, IdentifierConsistencyRule, IncompleteTransactionRule, _normalise_id(), RefundLimitRule, StateConsistencyRule (+50 more)

### Community 4 - "test_cli.py"
Cohesion: 0.05
Nodes (35): demo_findings(), main(), clean_document(), defective_document(), _entry(), clean_file(), cli(), defective_file() (+27 more)

### Community 5 - "openfinguard/__init__.py"
Cohesion: 0.05
Nodes (31): Benchmarks, Recorded results, Architecture, Data flow of `openfinguard audit`, Modules (`src/openfinguard/`), Engine, Limits, RuleError (+23 more)

### Community 6 - "pytest"
Cohesion: 0.11
Nodes (17): _now(), RuleRun, Crash, Many, Quiet, test_cap_equal_to_count_is_not_truncation(), test_crashing_rule_marks_audit_incomplete_and_redacts(), test_duplicate_and_missing_ids_rejected() (+9 more)

### Community 7 - "test_packaging.py"
Cohesion: 0.06
Nodes (23): main(), synthetic(), concurrency, cancel-in-progress, group, env, DEV_DEPS, PIP_DISABLE_PIP_VERSION_CHECK (+15 more)

### Community 8 - "with"
Cohesion: 0.07
Nodes (41): OPENFINGUARD_REQUIRE_POSTGRES, OPENFINGUARD_TEST_DSN, POSTGRES_DB, POSTGRES_PASSWORD, POSTGRES_USER, jobs, lint, mutation (+33 more)

### Community 9 - "Decisions"
Cohesion: 0.12
Nodes (16): D-001 Zero runtime dependencies for the core, D-002 Money is `Decimal` with an inexact-trapping context, D-003 Precision check by value, not by scale, D-004 Keep both debit and credit on postings, D-005 Unreadable records become findings (`DQ001`), D-006 Crashing rules make the audit incomplete (exit 3), D-007 Read-only PostgreSQL by configuration, verification and construction, D-008 Exceeding a row limit is an error, not truncation (+8 more)

### Community 10 - "test_postgres.py"
Cohesion: 0.15
Nodes (17): load_from_postgres(), postgres_dsn(), require_postgres(), test_dataset_tables_are_read_only(), test_severity_parse(), dsn(), mapping_doc(), schema() (+9 more)

### Community 11 - "safe_error_message"
Cohesion: 0.15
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
Cohesion: 0.21
Nodes (4): AdapterError, _describe(), _import_psycopg(), ReadOnlyPostgres

### Community 16 - "Dataset format (JSON)"
Cohesion: 0.40
Nodes (5): Amounts, Dataset format (JSON), Fields, Invalid records, Limits

### Community 17 - "body"
Cohesion: 0.14
Nodes (13): description, label, options, body, attributes, id, type, validations (+5 more)

### Community 18 - "Contributor Covenant Code of Conduct"
Cohesion: 0.17
Nodes (12): 1. Correction, 2. Warning, 3. Temporary Ban, 4. Permanent Ban, Attribution, Contributor Covenant Code of Conduct, Enforcement, Enforcement Guidelines (+4 more)

### Community 20 - "Custom invariants (InvariantGuard)"
Cohesion: 0.25
Nodes (8): Built-in packs, Custom invariants (InvariantGuard), Digital wallets (`WL`), Function invariants, Generic accounting (`AC`), Loans (`LN`), Record invariants, Running them

### Community 21 - "Last session: OFG-001 (2026-12-21)"
Cohesion: 0.33
Nodes (5): Gotchas, Handoff, Last session: OFG-001 (2026-12-21), Next steps (in order), Where things are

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
Cohesion: 0.33
Nodes (5): Coverage, Mutation testing, PostgreSQL tests are never silently skipped, Regenerating the golden file, Testing

### Community 30 - "Roadmap"
Cohesion: 0.40
Nodes (5): 0.1.x - stabilise the foundation, 0.2 - scale and scope, 0.3 - more sources and controls, Later, Roadmap

### Community 31 - "Security policy"
Cohesion: 0.40
Nodes (5): Reporting a vulnerability, Scope, Security design, Security policy, Supported versions

### Community 32 - "Dataset"
Cohesion: 0.08
Nodes (21): Rule, _canonical(), Finding, _record_id(), RecordInvariant, _records(), BalancedEntryRule, DoubleEntryRule (+13 more)

### Community 33 - "Changelog"
Cohesion: 0.50
Nodes (4): [0.1.0] - not yet released (candidate prepared 2026-12-21, pending review), Added, Changelog, [Unreleased]

### Community 34 - "Auditing PostgreSQL"
Cohesion: 0.50
Nodes (4): Auditing PostgreSQL, Current limitations, Mapping file, Security model

### Community 35 - "Pending work and risks"
Cohesion: 0.50
Nodes (3): Pending (tracked as GitHub issues where noted), Pending work and risks, Risks

### Community 36 - "PULL_REQUEST_TEMPLATE.md"
Cohesion: 0.50
Nodes (3): Checklist, How it was tested, What and why

### Community 41 - "Report format and exit codes"
Cohesion: 0.50
Nodes (3): Exit codes, JSON report (`openfinguard.report/v1`), Report format and exit codes

## Knowledge Gaps
- **1 isolated node(s):** `openfinguard`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 314 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **7 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Dataset` connect `Dataset` to `invariants.py`, `.build`, `cli.py`, `run`, `openfinguard/__init__.py`, `pytest`, `test_postgres.py`, `postgres.py`?**
  _High betweenness centrality (0.110) - this node is a cross-community bridge._
- **Are the 39 inferred relationships involving `Dataset` (e.g. with `Benchmarks` and `Data flow of `openfinguard audit``) actually correct?**
  _`Dataset` has 39 INFERRED edges - model-reasoned connections that need verification._
- **What connects `openfinguard` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `invariants.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05112560488112771 - nodes in this community are weakly interconnected._
- **Why does `jobs` connect `with` to `test_packaging.py`?**
  _High betweenness centrality (0.077) - this node is a cross-community bridge._
- **Are the 32 inferred relationships involving `Severity` (e.g. with `Modules (`src/openfinguard/`)` and `render_json()`) actually correct?**
  _`Severity` has 32 INFERRED edges - model-reasoned connections that need verification._
- **Should `.build` be split into smaller, more focused modules?**
  _Cohesion score 0.06172839506172839 - nodes in this community are weakly interconnected._