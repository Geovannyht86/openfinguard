# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/) (before 1.0, minor versions may break APIs).

## [Unreleased] - 0.2.0.dev0

### Changed (OFG-003, fail-closed audits)

- **An audit that checked nothing is `incomplete` (exit 3), not `pass`**: empty
  data, every rule excluded, or no rule applicable (for example a mistyped table
  name). New reason `nothing_checked`.
- **Unreadable records can no longer end in `pass`**, even with `--exclude DQ`,
  `--rules LG` or `--fail-on critical`. New reason `unreadable_records`. Audits
  that already failed keep exit 1.
- Report (still `openfinguard.report/v2`, fields only added): `dataset.unreadable_records`
  and `dataset.currency_exponents` (precision overrides in force).
- The dataset SHA-256 now covers unreadable records and precision overrides. It
  is unchanged for data that has neither.
- A rule that crashes keeps the findings it had already reported.
- Problems loading an invariant file are usage errors (exit 2) with the cause.
  A `Rule` class that is defined but never instantiated is an error, and rules
  inside module-level lists are collected.

### Changed (refunds without original payment, #19)

- **`TG006` reports, as medium, every active refund whose original payment is unknown**: no
  `parent_id` (`parent_not_stated`), or one that is not in the data (`parent_not_found`). `TG003` still reports the missing
  reference as high. An audit that passed with such refunds now exits 1 with the default
  `--fail-on low`; use `--fail-on high`, or a suppression with a reason and an expiry, to
  accept them. The demo now plants 47 defects.

### Documentation (OFG-003)

- New READMEs in English and Spanish, quick starts for developers and for control and audit
  owners in both languages, API reference, troubleshooting, logo and report screenshots.

### Added (OFG-003, integrations)

- `--config FILE.toml`: state machine, idempotency scope, time in flight, and
  **suppressions** that name a fingerprint, a reason, who accepted it and an expiry date.
  Suppressed findings stay visible in every report. They never turn an incomplete audit
  into a pass, and `DQ001` cannot be suppressed.
- PostgreSQL `filters` by range, list or value: structured, bound parameters, shown in the report.
- `--input` accepts a directory of CSV files.
- `--format sarif` (SARIF 2.1.0).
- `docs/performance.md` with measured time and peak memory, `benchmarks/bench_memory.py`.
- PostgreSQL sessions use UTC, so timestamps and the dataset hash do not depend on the
  time zone configured in the server.

### Added (OFG-003, reports and CLI)

- `--format html`: a self-contained offline report (no scripts, strict content security
  policy, light and dark, printable, filter by severity).
- `--lang es` for every report format and for `rules`. Evidence, fingerprints and exit
  codes do not change with the language.
- The terminal report groups findings by rule and ends with the verdict. **Its text layout
  changed; scripts should read the JSON format.**
- `dataset.ignored_fields` and notes in `validate`: fields and tables that nothing reads.
- `language` in the JSON report, examples in `--help`, progress on stderr when it is a
  terminal.
- Markdown: a finding that contains a code fence can no longer close the evidence block.

### Added (OFG-003)

- `LG008` duplicate ledger records, `TG007` transaction currency and precision,
  `LN004` / `WL004` duplicate loan and wallet records.
- `LG006` and `TG003` detect cycles (entries that reverse each other, parents in a loop).
- `TG006` reports refunds in another currency instead of adding them up.
- `requires_any` for invariants; the demo now plants 46 defects.

### Fixed (OFG-003)

- Duplicate JSON keys silently dropped the first value (a whole `postings` list, for
  example). They are now an input error.
- `LN001`, `LN002` and `WL002` skipped records with an invalid amount without a finding;
  `LN002` missed `CLOSED`; `LN003`/`WL003` accepted a null reference as valid.
- Postings with both `side` and `debit`/`credit` silently ignored one of them.
- A posting whose `amount` contradicted its `debit` or `credit` passed and the `amount` was
  lost (#17). It is now an unreadable record (`DQ001`), so the audit cannot pass.
- `kind: "REFUND"` skipped every refund check. Zero-width characters in ids were not reported.
- `TG001`/`TG002` treated 10.0 and 10.00 as different payloads.
- A custom rule or invariant file calling `sys.exit(0)` ended the audit with exit 0.
- Evidence that cannot be serialised lost the whole report; lone surrogates in the data
  left an empty report file.
- `--output` could overwrite the audited file.
- `1e999999999` in JSON could expand to a gigabyte of text.
- PostgreSQL: all tables are read in one `REPEATABLE READ` snapshot; rows with equal
  first column have a stable order (the dataset hash could change between runs); a lost
  connection is a clean adapter error.
- **Security:** a malformed connection string could show part of the password in the error.

### Changed (OFG-002)

- **Fail-closed truncation.** A rule that reaches `max_findings_per_rule` now
  makes the audit incomplete: `AuditReport.complete` is `False`, the status is
  `incomplete` and the CLI exits 3 at every `--fail-on` threshold. Before, a
  truncated audit could report `pass` (exit 0) while unseen findings existed.
- Report schema is now `openfinguard.report/v2`: adds `complete` and
  `incomplete_reasons` (`rule_error`, `findings_truncated`).

### Fixed (OFG-002)

- `money.decimal_places()` counts decimals from the decimal representation
  (sign, digits, exponent) without arithmetic or any context. It no longer raises
  `decimal.Inexact` for valid amounts with more than 80 significant digits (e.g.
  the widest `parse_amount` input, 60 + 30 digits), which used to crash `LG005`.

## [0.1.0] - not yet released (candidate prepared 2026-12-21, pending review)

### Added

- Validation engine with structured findings (rule, severity, subject, message,
  evidence, recommendation, fingerprint), resource limits, and *incomplete*
  status when a rule fails.
- Exact money handling on `Decimal`: rejection of floats, NaN, Infinity and
  ambiguous strings; sums that raise instead of rounding; ISO 4217 exponents.
- LedgerGuard: `LG001` double entry, `LG002` balanced entry per currency,
  `LG003` posting side, `LG004` orphan movements, `LG005` monetary precision,
  `LG006` reversal consistency, `LG007` trial balance.
- TransactionGuard: `TG001` duplicates, `TG002` idempotency keys, `TG003`
  identifier consistency, `TG004` state machine, `TG005` incomplete and stale
  transactions, `TG006` refund limit.
- InvariantGuard: `@invariant` and `RecordInvariant`, loading invariant files,
  and packs for loans (`LN001`-`LN003`), wallets (`WL001`-`WL003`) and generic
  accounting (`AC001`-`AC002`).
- `DQ001` data-quality findings for unreadable records.
- AuditGuard: terminal, JSON (`openfinguard.report/v1`) and Markdown reports.
- JSON dataset loader with input validation and size limits.
- Read-only PostgreSQL adapter (optional `postgres` extra) with identifier
  allow-list, parameterised queries, credential redaction, timeouts and row limits.
- CLI: `audit`, `validate`, `rules`, `demo`, `--version`, CI-friendly exit codes.
- Synthetic demo with 40 planted defects and a self-check.
- Test suites: unit, property-based, golden, CLI, security, PostgreSQL
  integration, packaging; mutation testing with a gate; benchmarks.
- Documentation in English and Spanish (overview), community files, GitHub
  Actions CI.
