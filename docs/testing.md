# Testing

```bash
pip install -e ".[postgres]" pytest pytest-cov hypothesis ruff mypy mutmut build
pytest                                   # everything that can run locally
pytest -m "not postgres and not packaging"   # fast inner loop
```

| Suite | Files | What it proves |
|---|---|---|
| Unit + negative | `test_ledger.py`, `test_transaction.py`, `test_invariants.py`, `test_engine.py`, `test_loader.py`, `test_audit.py` | each rule finds its defect, passes clean data, and reports exact evidence |
| Property-based (Hypothesis) | in the same files | random balanced entries never trigger balance rules; any perturbation does; exact mirrors are valid reversals; refund and state rules agree with plain arithmetic and the state machine; idempotency findings match key reuse |
| Monetary precision | `test_money.py` | floats, NaN, exponent notation and separators are rejected; sums never round (the default 28-digit context would); ISO 4217 exponents |
| Golden | `test_golden.py` + `tests/golden/demo_findings.json` | messages and evidence of all 46 demo findings are a reviewed contract |
| Fail-closed | `test_fail_closed.py` | every case that used to pass by mistake (OFG-003): nothing checked, unreadable records, lost data, rules that exit, outputs that cannot be written |
| Demo self-check | `test_demo.py` | every rule is exercised; clean books give zero findings; planted defects give exactly the expected findings |
| CLI | `test_cli.py` | every command, exit code and error path, without tracebacks or secrets |
| Security | `test_security.py`, `test_postgres.py` | redaction, identifier allow-list, SQL injection attempts, credentials refused in config, no write SQL in the package, read-only session, timeouts, row limits |
| PostgreSQL integration | `test_postgres.py` | load and audit a real database; the audit does not change a single row |
| Packaging | `test_packaging.py` | sdist and wheel build; the wheel installs in a clean venv with no dependencies and the CLI runs |
| Mutation gate | `test_mutation_gate.py` | the gate fails on empty or unfinished mutation runs |

## PostgreSQL tests are never silently skipped

`test_postgres.py` needs `OPENFINGUARD_TEST_DSN` (a database where the test can
create and drop a temporary schema). Without it the tests are reported as
**skipped with a reason** (`pytest -ra` prints it). CI sets
`OPENFINGUARD_REQUIRE_POSTGRES=1`, which turns a missing server into a failure.

```bash
export OPENFINGUARD_TEST_DSN="host=localhost dbname=ofg_test user=postgres password=postgres"
export OPENFINGUARD_REQUIRE_POSTGRES=1
pytest tests/test_postgres.py
```

## Mutation testing

The code that decides a verdict (`money.py`, `ledger.py`, `transaction.py`,
`cycles.py`, `quality.py`, `engine.py`, `config.py`) and the redaction code (`security.py`) are
mutation-tested with [mutmut](https://github.com/boxed/mutmut):

```bash
mutmut run --max-children 4
python scripts/mutation_gate.py --min-score 0.98 --summary mutation-summary.json
```

CI re-runs `suspicious` mutants (worker crashed outside the tests) once before the gate.
The gate fails if no mutant was checked, if any mutant is not in a final state
(timeout, suspicious, not checked), or if the kill rate is below the minimum.

Result recorded on 2026-12-22 (scope extended to `engine`, `quality`, `security`,
`cycles` and `config`): **1756 mutants, 1753 killed, 3 survived (99.83%), none
inconclusive** after the documented retry of 2 worker crashes.

| Survivor | Kind |
|---|---|
| `money.fmt`: `format(amount, "f")` -> `"F"` | equivalent: they differ only for `NaN`/`Infinity`, which `fmt` never receives |
| `Engine.run`: `failed = False` -> `None` | equivalent: the value is only used as a condition |
| `Engine.__init__`: separator between names in an error message | cosmetic, not covered |

The first run with the extended scope scored 95.43% (61 survivors, 4 inconclusive) and
failed the gate. The survivors led to `tests/test_verdict_details.py`; the inconclusive
ones were infinite loops in `find_cycles`, now written so that it cannot loop.

For v0.1.0 the scope was three modules: 873 mutants, 872 killed (99.89%).

The first mutation run (before strengthening the tests) killed 626 of 889
mutants; most survivors changed messages and evidence keys, which led to the
golden-file test, and one led to a real fix (`fmt` printed `-0` for negative zero).

## Coverage

Branch coverage for v0.1.0: 98% overall; `money.py`, `ledger.py`,
`transaction.py`, `engine.py` and `findings.py` at 100%. CI enforces at least 90%
overall and at least 95% on those critical modules.

## Regenerating the golden file

After an intended change to messages or evidence:

```bash
python scripts/update_golden.py
git diff tests/golden/
```
