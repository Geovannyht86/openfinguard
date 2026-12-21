# Pending work and risks

Verified = checked by running code or tests during OFG-001. Inferred = judgement, not tested.

## Pending (tracked as GitHub issues where noted)

| Id | Item | Notes |
|---|---|---|
| P-01 | Publish to PyPI | Blocked on owner review (instruction). Name was free on 2026-12-21. |
| P-02 | Streaming / chunked audits | Engine holds the dataset in memory (verified: ~500k records audited in 5.6 s on 4 vCPU; memory not measured). |
| P-03 | PostgreSQL filters (date range, entity) | Today every mapped table is read in full up to `max_rows`. |
| P-04 | Suppression file by fingerprint | Needed for adoption in CI with known findings. |
| P-05 | SARIF output | For code-scanning dashboards. |
| P-06 | Spanish finding messages | READMEs are bilingual; messages are English only. |
| P-07 | Configurable state machine and idempotency scope from CLI/config | Only available from Python today. |
| P-08 | More adapters (MySQL, SQLite) and CSV input | |
| P-09 | Memory benchmark | Not measured yet. |
| P-10 | Extend the mutation gate to `engine.py`, `audit.py`, `cli.py` | OFG-002 extended run: all mutants in the fail-closed logic killed; 135 survivors in renderers, timing and metadata (pre-existing). |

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
