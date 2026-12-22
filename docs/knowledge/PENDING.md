# Pending work and risks

Verified = checked by running code or tests during OFG-001. Inferred = judgement, not tested.

## Pending (tracked as GitHub issues where noted)

| Id | Item | Notes |
|---|---|---|
| P-16 | Posting with `amount` next to `debit`/`credit` is a false pass (#17) | Critical, open in `main`. Proposed fix in #18. |
| P-01 | Publish to PyPI | Blocked on owner review (instruction). Name was free on 2026-12-21. |
| P-02 | Streaming / chunked audits (#6) | Needs rule scopes in the engine; classification and reasons in `docs/performance.md`, D-025. |
| P-08 | More adapters (MySQL, SQLite) | CSV is done. |
| P-11 | Reconciliation between sources (ledger vs. bank or subledger) | Not started; needs a design for matching rules. |
| P-12 | Test the HTML report with a screen reader | Contrast, keyboard, print and phones were checked in Chromium only. |
| P-13 | Unused fields inside extra tables | `ignored_fields` covers the built-in collections only. |
| P-15 | Enable private vulnerability reporting and protect `main` (#23) | Owner settings on GitHub. SECURITY.md depends on the first. |

Done after the review of PR #13, waiting for merge: P-14 refunds without parent (D-026).

Done in OFG-003 and merged: P-03 filters (#7), P-04 suppressions (#8), P-05 SARIF (#9),
P-06 Spanish messages (#5), P-07 states and idempotency scope (#2), P-09 memory benchmark,
P-10 mutation gate (engine, quality, security, cycles, config; renderers and CLI are
covered by exact-output tests, not by the gate), ISO 4217 table checked (#3).

## Risks

| Id | Risk | Kind | Mitigation |
|---|---|---|---|
| R-01 | Users read a clean report as a certification | Inferred | Disclaimer in every report and README; no certification claims. |
| R-02 | Rule semantics differ from a user's domain (e.g. refunds above amount allowed with fees, contra accounts) | Inferred | Packs documented as conventions; rules selectable/excludable; custom invariants. |
| R-03 | `--invariants` executes arbitrary Python | Verified (by design) | Documented in CLI help, docs and SECURITY scope. |
| R-04 | Large tables exhaust memory | Inferred | `max_rows`, `max_records`, statement timeout; streaming on roadmap. |
| R-05 | Excluded unreadable records cause follow-on findings | Verified (documented in data-format.md) | Fix `DQ001` first. |
| R-06 | Read-only guarantee relies on PostgreSQL settings the server honours | Verified against PostgreSQL 16 in tests | Also recommend a SELECT-only role and a replica. |
| R-07 | One equivalent mutant survives (`fmt` "f" vs "F") | Verified | Documented; gate threshold 0.98. |
| R-08 | Mutation workers can crash on CI runners (2 "suspicious" mutants in one run) | Verified | One automatic re-run of suspicious mutants; the gate still fails if they stay unfinished. |
| R-09 | Consumers of `openfinguard.report/v1` that only read `status` | Inferred | v2 only adds fields; a truncated audit now says `incomplete` (exit 3) instead of `pass`/`fail`. Documented in report-format.md and CHANGELOG. |
| R-10 | A suppression hides a problem for too long | Verified by design | Required reason, person and expiry; shown in every report; new evidence counts again. |
| R-11 | A SARIF viewer shows an incomplete audit as clean | Inferred | Documented: gate on the exit code. |
| R-12 | Two different builds were called 0.1.0 before review | Verified | Development version is now `0.2.0.dev0`; choose the final number at release. |
