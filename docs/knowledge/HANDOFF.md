# Handoff

Read this first. Update it at the end of every work session.

## Last session: OFG-002 (2026-12-21)

Branch `claude/project-thread-0oa4s1`, based on `ofg-001/foundation` (PR #1) with
PR #11 (`ofg-001b/chatgpt-stabilization`) merged in, so neither line loses fixes.
Its PR targets `ofg-001/foundation`. Nothing merged to `main`, nothing published.

* OFG-002-01: a rule that hits `max_findings_per_rule` makes the audit
  incomplete (exit 3, status `incomplete`, `incomplete_reasons`). Schema
  `openfinguard.report/v2`. Decision D-016.
* OFG-002-02: `money.decimal_places()` reads `as_tuple()`; no context, no
  `Inexact`. Decision D-017. The fix came from PR #11; OFG-002 added the tests
  and removed one redundant branch (equivalent mutants).
* Evidence: `docs/reports/OFG-002.md`.

Next: owner/Gerencia review of the OFG-002 PR; then PR #11 can be closed as
included (or merged first: the OFG-002 diff then shrinks to its own commits).

## Previous session: OFG-001 (2026-12-21)

Built v0.1.0 from an empty repository on branch `ofg-001/foundation` and opened a
pull request to `main` for the owner's review. Nothing merged, nothing published.

### Where things are

* Code: `src/openfinguard/` (see `ARCHITECTURE.md`). Rules: `docs/rules.md`.
* Tests: `tests/`; golden file `tests/golden/demo_findings.json`.
* Mutation: `pyproject.toml [tool.mutmut]`, `scripts/mutation_gate.py`.
* Graph: `graphify-out/graph.json` (code + docs, from `graphify update .`),
  `graphify-out/domain-graph.json` (rules, tests, mutations, decisions, risks),
  `graphify-out/merged-graph.json`. Rebuild both after code changes:
  `graphify update . && python scripts/build_knowledge_graph.py`.
* Release evidence for v0.1.0: `docs/reports/OFG-001.md`.

### Next steps (in order)

1. Owner review of the PR and of `docs/reports/OFG-001.md`.
2. If approved: merge, tag `v0.1.0`, publish to PyPI (P-01) with a trusted publisher workflow.
3. Pick up issues labelled `good first issue` / roadmap 0.2 (P-02..P-07).

### Gotchas

* `ruff format .` would reformat `mutants/` if present; it is excluded in
  `pyproject.toml`, keep it that way, and delete `mutants/` before packaging.
* PostgreSQL tests need `OPENFINGUARD_TEST_DSN`; CI sets
  `OPENFINGUARD_REQUIRE_POSTGRES=1` so they cannot silently skip.
* Changing any message or evidence requires `python scripts/update_golden.py`
  and reviewing the diff.
