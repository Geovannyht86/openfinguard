# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/) (before 1.0, minor versions may break APIs).

## [Unreleased]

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
