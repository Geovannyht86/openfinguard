# Roadmap

This roadmap lists intended work, not promises. Items move when someone needs
them and has time to build them; issues track the concrete pieces.

## 0.1.x - stabilise the foundation

- Collect feedback on rule semantics and the report schema.
- Publish to PyPI after the v0.1.0 review.

## 0.2 - scale and scope

Built and waiting for review: HTML and SARIF reports, Spanish, configuration file with
suppressions and state machines, PostgreSQL filters, CSV input.

- Streaming/chunked audits so datasets larger than memory can be checked. Needs rule scopes
  (see `docs/performance.md`).

## 0.3 - more sources and controls

- Adapters for MySQL/MariaDB and SQLite.
- Multi-currency reconciliation with explicit FX records.
- Period close checks (posting into closed periods, back-dated entries).
- Ledger-to-subledger reconciliation (e.g. wallets vs. customer liability account).

## Later

- Plugin discovery through entry points for third-party rule packs.
- Incremental audits (only new entries since the last run).
- A stable 1.0 API and report schema.

Not planned: anything that modifies audited data, or a hosted service that
would make the library depend on external systems.
