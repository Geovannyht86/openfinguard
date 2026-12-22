# Decisions

Each decision has a stable id; the knowledge graph links to these ids.
Format: context -> decision -> consequence. Status `accepted` unless noted.

## D-001 Zero runtime dependencies for the core
The core (engine, guards, loader, reports, CLI) uses only the standard library;
`psycopg` is an optional extra (`openfinguard[postgres]`). Keeps installs small,
auditable and usable offline; verified by `tests/test_packaging.py` (wheel has no
unconditional `Requires-Dist`).

## D-002 Money is `Decimal` with an inexact-trapping context
Floats are rejected at the boundary; sums and differences use a 80-digit context
that traps `Inexact`, so they raise instead of rounding. Unary minus and `abs()`
are avoided in rules (they round in the default 28-digit context); use
`copy_negate()` / `copy_abs()`.

## D-003 Precision check by value, not by scale
`10.500 USD` is accepted (it equals `10.50`); `10.505 USD` is not. Databases often
store a wider scale than the currency needs, which is not itself a defect.

## D-004 Keep both debit and credit on postings
Instead of a signed amount, `Posting` keeps `debit` and `credit`, so a line with
both sides set is detected (`LG003`) instead of being netted.

## D-005 Unreadable records become findings (`DQ001`)
Record-level problems do not abort the audit; the record is excluded and
reported. Structural problems (bad JSON, unknown keys, limits) abort with exit 2.
Trade-off: an excluded record can cause follow-on findings (documented).

## D-006 Crashing rules make the audit incomplete (exit 3)
Never a silent pass. A rule that raises is recorded as an error; reports carry
`status: incomplete`.

## D-007 Read-only PostgreSQL by configuration, verification and construction
Session read-only settings + `SHOW transaction_read_only` check + only `SELECT`
built with `psycopg.sql.Identifier` and an identifier allow-list; no free-form SQL
in the mapping; DSN only from an environment variable.

## D-008 Exceeding a row limit is an error, not truncation
Reading `max_rows + 1` and failing when exceeded avoids auditing a silent subset.

## D-009 Invariant packs run only when their tables exist
Otherwise they are `not_applicable` in the report, so absence of data is never
presented as a pass.

## D-010 Demo with planted defects doubles as a self-test
`openfinguard demo` exits 0 only if all planted defects (47 since the PR #13 review) (and nothing else) are
found and the clean books produce zero findings.

## D-011 Golden file for messages and evidence
Evidence is part of the product. `tests/golden/demo_findings.json` pins every
demo finding; it was introduced after the first mutation run showed 262 survivors,
most of them in messages and evidence.

## D-012 Mutation testing scope and gate
mutmut 3 mutates `money.py`, `ledger.py`, `transaction.py` (the whole package is
copied; others are excluded via `do_not_mutate`). `scripts/mutation_gate.py`
fails on zero mutants, unfinished mutants or a kill rate below 0.98.

## D-013 Packaging with hatchling, version in `__init__.py`
`pyproject.toml` with PEP 639 licence metadata (`License-Expression: Apache-2.0`).
PyPI name `openfinguard` was free on 2026-12-21 (`/pypi/openfinguard/json` -> 404);
not published, by instruction, until the owner reviews.

## D-014 Graphify for structural knowledge
`graphify update .` builds the code/doc graph without an LLM;
`scripts/build_knowledge_graph.py` adds domain nodes (rules, tests, mutations,
decisions, risks, demo findings) and merges them.

## D-015 Idempotency key scope is global by default
`TG002` treats keys as globally unique; `IdempotencyRule(scope=("account",))`
scopes them. The CLI does not expose scope yet (see PENDING).

## D-016 Truncated audits are incomplete (fail-closed), exit 3 (OFG-002)
A rule that reaches `max_findings_per_rule` makes `AuditReport.complete` false,
status `incomplete` and exit code 3 at every `--fail-on`. Findings past the cap
were never seen and a rule may emit several severities, so neither pass nor
fail can be stated. Exit 3 was kept (no new code) because its contract is
already "never treat as a pass"; the cause is in `incomplete_reasons`
(`rule_error`, `findings_truncated`). Schema bumped to `openfinguard.report/v2`.

## D-017 `decimal_places()` reads the representation, not arithmetic (OFG-002)
Counts decimals from `Decimal.as_tuple()` (digits and exponent) minus trailing
zeros. No `normalize()`, no context, so no `Inexact` for >80-digit coefficients
and no dependence on the caller's global decimal context. Fix first proposed in
PR #11 and merged into the OFG-002 branch.

## D-018 No verdict without coverage (OFG-003)
`pass` means "something was checked and every record was seen". So an audit where
no rule ran on any data (`nothing_checked`), or with records that could not be read
and nothing else failing (`unreadable_records`), is `incomplete`. It applies even if
the user excluded `DQ001` or raised `--fail-on` above its severity: hiding the
messenger does not make the records readable. `fail` wins over `unreadable_records`
because a real finding is a fact whatever else is missing; it does not win over
truncation or crashes (D-016). Checking per rule which collections were affected was
rejected: more code, and easy to get wrong in the unsafe direction.
`AuditReport.status(fail_on)` is the single place that decides.

## D-019 Duplicate records are a separate rule (OFG-003)
A balanced entry loaded twice still balances, so no existing rule could see it.
`LG008` scopes posting ids to their entry because many systems number lines
1, 2, 3 within each entry. The severity of accounts is lower: a repeated chart row
does not move money.

## D-020 A refund in another currency is reported, not converted (OFG-003)
`TG006` used to add amounts of different currencies. It has no FX rate, so it
reports that the limit cannot be checked. `TG003` still reports the mismatch.

## D-021 The HTML report has no JavaScript

Findings contain untrusted data. With no script at all, and a content security policy
that allows only the hash of the page's own style sheet, an escaping mistake cannot run
code. Filters and themes use CSS `:has()`; printing ignores filters. Search and sorting
are not offered: the JSON report serves that need.

## D-022 Translations are rebuilt from evidence

Spanish messages are generated from the evidence of the finding, not stored next to it.
Fingerprints therefore do not depend on the language, and a message can never state a
fact that the evidence does not hold. If the evidence is not what the catalogue expects
(a custom rule that reuses an id) the original English text is shown.

## D-023 Suppressions are applied after the engine, to findings only

The engine does not know about them, so they cannot affect errors, truncation or
unreadable records. The key is rule + fingerprint: new evidence is a new finding. The
expiry uses the real clock and not `SOURCE_DATE_EPOCH`, which a build may set to the past.
Suppressing by subject or by rule was rejected: it would also hide future problems.

## D-024 Filters keep rows with a null date

A range filter in SQL drops nulls silently, and those rows would be missed by every
period. They are read and audited in each one. The filters are in the report.

## D-025 Streaming needs declared rule scopes

`docs/performance.md` classifies every rule by what it must see. A chunked engine may run
record and group rules on chunks, but related, uniqueness and total rules need an index
of the whole data. Until that exists a chunked audit could not be called complete, so
partial audits are explicit (filters, one export per period) instead.

## D-026 A refund without its original payment is a medium finding

Owner decision in the review of PR #13 and issue #19 (closes P-14). `TG006` cannot check the limit of a
refund whose payment is unknown, so it says so instead of skipping it. It covers a missing
`parent_id` (`parent_not_stated`) and one that is not in the data (`parent_not_found`). In the second case `TG003` (high) is also
reported: a broken reference and unverifiable money are different problems, with different
fingerprints. Failed and cancelled refunds are ignored, as in the rest of `TG006`.
