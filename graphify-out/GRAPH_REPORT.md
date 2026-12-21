# Graph Report - openfinguard  (2026-12-21)

## Corpus Check
- 79 files · ~39,262 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 4 file(s) not represented in the graph (top: (none) 2, .toml 1, .typed 1)

## Summary
- 986 nodes · 2591 edges · 48 communities (39 shown, 9 thin omitted)
- Extraction: 87% EXTRACTED · 13% INFERRED · 0% AMBIGUOUS · INFERRED: 339 edges (avg confidence: 0.9)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `7334c726`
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
- test_money.py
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
- Rule
- Changelog
- Auditing PostgreSQL
- Report OFG-001 - OpenFinGuard v0.1.0 foundation
- PULL_REQUEST_TEMPLATE.md
- Examples
- openfinguard
- Report format and exit codes
- PROJECT_STATE.md
- Severity
- json
- build_knowledge_graph.py
- load_invariant_file

## God Nodes (most connected - your core abstractions)
1. `run()` - 98 edges
2. `Dataset` - 81 edges
3. `Severity` - 49 edges
4. `Finding` - 48 edges
5. `tx()` - 48 edges
6. `ds()` - 40 edges
7. `Rule` - 39 edges
8. `books()` - 32 edges
9. `fmt()` - 31 edges
10. `exact_sum()` - 26 edges

## Surprising Connections (you probably didn't know these)
- `Running them` --references--> `Rule`  [INFERRED]
  docs/invariants.md → src/openfinguard/engine.py
- `Mutation testing` --references--> `fmt()`  [INFERRED]
  docs/testing.md → src/openfinguard/money.py
- `Added` --references--> `RecordInvariant`  [INFERRED]
  CHANGELOG.md → src/openfinguard/invariants.py
- `Qué verifica` --references--> `RecordInvariant`  [INFERRED]
  README.es.md → src/openfinguard/invariants.py
- `What it checks` --references--> `RecordInvariant`  [INFERRED]
  README.md → src/openfinguard/invariants.py

## Import Cycles
- None detected.

## Communities (48 total, 9 thin omitted)

### Community 0 - "Dataset"
Cohesion: 0.05
Nodes (35): Adding a rule, _now(), RuleRun, _canonical(), Finding, FunctionInvariant, _has_collection(), invariant() (+27 more)

### Community 1 - ".build"
Cohesion: 0.07
Nodes (75): BalancedEntryRule, DoubleEntryRule, ledger_rules(), _LedgerRule, MonetaryPrecisionRule, OrphanPostingRule, PostingSideRule, ReversalConsistencyRule (+67 more)

### Community 2 - "cli.py"
Cohesion: 0.18
Nodes (14): _build_rules(), cmd_audit(), cmd_demo(), cmd_rules(), cmd_validate(), _limits(), _load(), _parse_as_of() (+6 more)

### Community 3 - "run"
Cohesion: 0.08
Nodes (55): Transaction, DuplicateTransactionRule, IdempotencyRule, IdentifierConsistencyRule, IncompleteTransactionRule, _normalise_id(), RefundLimitRule, StateConsistencyRule (+47 more)

### Community 4 - "test_cli.py"
Cohesion: 0.06
Nodes (40): demo_findings(), main(), clean_document(), defective_document(), _entry(), clean_file(), cli(), defective_file() (+32 more)

### Community 5 - "openfinguard/__init__.py"
Cohesion: 0.05
Nodes (29): Architecture, Data flow of `openfinguard audit`, Modules (`src/openfinguard/`), one_currency_per_customer(), suspense_is_empty(), Limits, RuleError, _account() (+21 more)

### Community 6 - "pytest"
Cohesion: 0.09
Nodes (26): _freeze_tables(), Crash, Endless, LowThenCritical, Many, Quiet, test_cap_equal_to_count_is_not_truncation(), test_crashing_rule_marks_audit_incomplete_and_redacts() (+18 more)

### Community 7 - "test_packaging.py"
Cohesion: 0.06
Nodes (23): main(), synthetic(), concurrency, cancel-in-progress, group, env, DEV_DEPS, PIP_DISABLE_PIP_VERSION_CHECK (+15 more)

### Community 8 - "with"
Cohesion: 0.07
Nodes (41): OPENFINGUARD_REQUIRE_POSTGRES, OPENFINGUARD_TEST_DSN, POSTGRES_DB, POSTGRES_PASSWORD, POSTGRES_USER, jobs, lint, mutation (+33 more)

### Community 9 - "Decisions"
Cohesion: 0.11
Nodes (17): D-001 Zero runtime dependencies for the core, D-002 Money is `Decimal` with an inexact-trapping context, D-003 Precision check by value, not by scale, D-004 Keep both debit and credit on postings, D-005 Unreadable records become findings (`DQ001`), D-006 Crashing rules make the audit incomplete (exit 3), D-007 Read-only PostgreSQL by configuration, verification and construction, D-008 Exceeding a row limit is an error, not truncation (+9 more)

### Community 10 - "test_postgres.py"
Cohesion: 0.19
Nodes (13): load_from_postgres(), parse_mapping(), postgres_dsn(), require_postgres(), dsn(), mapping_doc(), schema(), test_audit_does_not_modify_data() (+5 more)

### Community 11 - "safe_error_message"
Cohesion: 0.13
Nodes (10): CLAUDE.md - working notes for AI coding agents, Commands, Layout, Project, Rules that must not be broken, is_safe_identifier(), redact(), safe_error_message() (+2 more)

### Community 12 - "attributes"
Cohesion: 0.12
Nodes (15): description, label, options, placeholder, render, value, body, attributes (+7 more)

### Community 13 - "postgres.py"
Cohesion: 0.27
Nodes (6): _check_identifier(), load_mapping_file(), MappingConfig, MappingError, _positive_int(), _source()

### Community 14 - "test_security.py"
Cohesion: 0.25
Nodes (10): base_mapping(), test_engine_and_guards_do_not_touch_databases(), test_mapping_cannot_hold_credentials(), test_mapping_validation(), test_no_write_sql_anywhere_in_the_package(), test_redact_removes_secrets(), test_safe_identifiers(), test_sql_injection_in_column_name_is_rejected() (+2 more)

### Community 15 - "AdapterError"
Cohesion: 0.17
Nodes (7): AdapterError, _describe(), _import_psycopg(), ReadOnlyPostgres, test_bad_credentials_are_not_echoed(), test_session_is_read_only(), test_statement_timeout_is_enforced()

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

### Community 21 - "test_money.py"
Cohesion: 0.06
Nodes (46): Changed (OFG-002), Fixed (OFG-002), [Unreleased], D-017 `decimal_places()` reads the representation, not arithmetic (OFG-002), Gotchas, Handoff, Last session: OFG-002 (2026-12-21), Next steps (in order) (+38 more)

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

### Community 32 - "Rule"
Cohesion: 0.18
Nodes (6): Rule, library_rules(), DataQualityRule, default_rules(), select_rules(), test_select_rules()

### Community 33 - "Changelog"
Cohesion: 0.67
Nodes (3): [0.1.0] - not yet released (candidate prepared 2026-12-21, pending review), Added, Changelog

### Community 34 - "Auditing PostgreSQL"
Cohesion: 0.50
Nodes (4): Auditing PostgreSQL, Current limitations, Mapping file, Security model

### Community 35 - "Report OFG-001 - OpenFinGuard v0.1.0 foundation"
Cohesion: 0.09
Nodes (19): Benchmarks, Recorded results, Pending (tracked as GitHub issues where noted), Pending work and risks, Risks, 10. Community, 11. Pending risks, 12. Roadmap (+11 more)

### Community 36 - "PULL_REQUEST_TEMPLATE.md"
Cohesion: 0.50
Nodes (3): Checklist, How it was tested, What and why

### Community 41 - "Report format and exit codes"
Cohesion: 0.50
Nodes (3): Exit codes, JSON report (`openfinguard.report/v2`), Report format and exit codes

### Community 43 - "Severity"
Cohesion: 0.17
Nodes (8): Extension points, render_terminal(), report_to_dict(), _sanitize_terminal(), status_of(), _exit_code(), AuditReport, Severity

### Community 44 - "json"
Cohesion: 0.18
Nodes (12): _md_escape(), render_json(), render_markdown(), Crash, Evil, report(), test_json_report_structure(), test_markdown_escapes_data() (+4 more)

### Community 47 - "load_invariant_file"
Cohesion: 0.40
Nodes (3): load_invariant_file(), test_load_invariant_file(), test_load_invariant_file_errors()

## Knowledge Gaps
- **1 isolated node(s):** `openfinguard`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 326 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **9 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Dataset` connect `Dataset` to `.build`, `cli.py`, `run`, `openfinguard/__init__.py`, `pytest`, `test_postgres.py`, `postgres.py`, `Rule`, `Report OFG-001 - OpenFinGuard v0.1.0 foundation`?**
  _High betweenness centrality (0.121) - this node is a cross-community bridge._
- **Are the 36 inferred relationships involving `Dataset` (e.g. with `Benchmarks` and `Data flow of `openfinguard audit``) actually correct?**
  _`Dataset` has 36 INFERRED edges - model-reasoned connections that need verification._
- **What connects `openfinguard` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Dataset` be split into smaller, more focused modules?**
  _Cohesion score 0.053407855922993325 - nodes in this community are weakly interconnected._
- **Why does `jobs` connect `with` to `test_packaging.py`?**
  _High betweenness centrality (0.074) - this node is a cross-community bridge._
- **Are the 21 inferred relationships involving `Severity` (e.g. with `Modules (`src/openfinguard/`)` and `FunctionInvariant`) actually correct?**
  _`Severity` has 21 INFERRED edges - model-reasoned connections that need verification._
- **Should `.build` be split into smaller, more focused modules?**
  _Cohesion score 0.07226762002042901 - nodes in this community are weakly interconnected._