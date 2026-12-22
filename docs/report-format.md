# Report format and exit codes

## Exit codes

| Code | Meaning |
|---:|---|
| 0 | audit complete, no finding at or above `--fail-on` |
| 1 | audit complete, findings at or above `--fail-on` (`validate`: invalid records found) |
| 2 | usage error, unreadable input or invalid configuration |
| 3 | audit incomplete: a rule raised an exception, a rule hit `--max-findings-per-rule`, no rule had anything to check, records were unreadable and nothing else failed, or the database failed |

`--fail-on` accepts `info`, `low` (default), `medium`, `high`, `critical`.
`openfinguard demo` exits 0 when its self-check passes and 3 when it does not.

## JSON report (`openfinguard.report/v2`)

```json
{
  "schema": "openfinguard.report/v2",
  "tool": {"name": "openfinguard", "version": "0.1.0"},
  "generated_at": "2026-12-21T12:00:00+00:00",
  "language": "en",
  "status": "fail",
  "complete": true,
  "incomplete_reasons": [],
  "fail_on": "low",
  "dataset": {"source": "file:books.json", "sha256": "...", "records": 24,
              "unreadable_records": 0, "currency_exponents": {}, "ignored_fields": [], "filters": []},
  "policy": [],
  "summary": {
    "findings": 4,
    "suppressed": 0,
    "by_severity": {"critical": 4, "high": 0, "medium": 0, "low": 0, "info": 0},
    "rules_run": 22,
    "rules_not_applicable": ["LN001", "LN002"],
    "truncated_rules": []
  },
  "errors": [],
  "rules": [{"rule_id": "LG001", "status": "passed", "findings": 0, "truncated": false}],
  "findings": [{
    "fingerprint": "3fbeb5a66703a06e",
    "rule_id": "LG002",
    "module": "LedgerGuard",
    "severity": "critical",
    "subject": "entry:E10",
    "message": "Entry E10 is unbalanced in USD: debits 100.00 vs credits 90.00.",
    "evidence": {"entry_id": "E10", "currency": "USD", "total_debit": "100.00",
                 "total_credit": "90.00", "difference": "10.00", "posting_ids": ["E10-1", "E10-2"]},
    "recommendation": "Find the line with the wrong amount or side and correct it ..."
  }],
  "suppressed_findings": [],
  "inactive_suppressions": [],
  "disclaimer": "OpenFinGuard reports automated integrity checks ..."
}
```

* `status` is `pass`, `fail` or `incomplete`. It is `incomplete` (exit 3)
  whenever `complete` is `false`, whatever `fail_on` is: an incomplete audit is
  never a pass and never a plain fail.
* `complete` is `false` when `incomplete_reasons` is not empty. Reasons:
  * `rule_error`: a rule raised; see `errors`. Findings it reported before are kept.
  * `findings_truncated`: a rule hit `--max-findings-per-rule`; see `summary.truncated_rules`.
  * `nothing_checked`: no rule had data to inspect (empty data, a mistyped table
    name, every rule excluded).
  * `unreadable_records`: `dataset.unreadable_records` records were excluded and no
    finding reaches `fail_on`. They were never checked, so the audit cannot pass. If
    something does reach `fail_on`, the status is `fail`.
* `dataset.currency_exponents` lists the precision overrides that came with the
  data: they change what `LG005` and `TG007` accept.
* `dataset.ignored_fields` lists input fields that no check reads (`collection.field`, at
  most 100). They are usually harmless extras, but a mistyped `idempotency_key` or
  `status_history` shows up here instead of silently disabling a check.
* `dataset.filters` and `policy` list what narrowed the data or replaced a default rule
  setting. `suppressed_findings` holds findings accepted in the
  [configuration file](configuration.md), each with its `suppression`; they are not in
  `findings` nor in the counts. `inactive_suppressions` had no effect (`expired` or `unmatched`).
* `language` is the language of `message`, `recommendation` and `disclaimer` only. Rule
  ids, statuses, severities, evidence and fingerprints are identical in every language.
* Changes from `v1`: `complete` and `incomplete_reasons` were added, and a
  truncated audit now has status `incomplete` instead of `pass`/`fail`.
* `dataset.sha256` is computed over a canonical serialisation of the parsed
  data, so two reports with the same hash audited the same records.
* `fingerprint` is the first 16 hex characters of SHA-256 over rule id, subject
  and evidence: use it to track a finding across runs or to suppress known ones.
* Amounts in `evidence` are decimal strings, never floats.
* Set `SOURCE_DATE_EPOCH` to make `generated_at` (and therefore the whole
  report) reproducible byte for byte.

A rule's `status` is `passed`, `failed`, `not_applicable` (the dataset has no
data for it, e.g. no `loans` table) or `error`. A rule with `truncated: true`
reported only the first `findings` problems it found and makes the whole audit
incomplete.

## HTML report

`--format html` writes one self-contained page for reading, printing or attaching to a
review. It holds the verdict and its reasons, severity counts, errors, facts about the
input, every finding with its evidence, and the list of rules with what each one checked.

* It opens offline: no script, no external font, image, style sheet or request. A
  `Content-Security-Policy` allows only the page's own style sheet, by hash.
* Everything that comes from the data is escaped, and control or invisible characters are
  shown as `\uXXXX`.
* Filters by severity and the light/dark choice use only CSS. Printing always includes
  every finding, whatever filter is active.
* It is a rendering of the same report: use JSON for automation.

## SARIF report

`--format sarif` writes SARIF 2.1.0 for code-scanning tools. Critical and high findings are
errors, medium are warnings, the rest are notes; suppressed findings are marked, not removed.

* **Gate on the exit code, not on the SARIF file.** An incomplete audit is recorded as
  `executionSuccessful: false`, but many viewers do not show that.
* Records have no line numbers, so every result points at line 1 of the audited file and
  names the record as a logical location.
* The file holds the evidence, including amounts and ids. Do not upload it anywhere that
  should not see them.

## Languages

`--lang es` writes any format in Spanish. Messages are rebuilt from the evidence, so they
state the same facts. Text from your own invariants is shown as you wrote it.
