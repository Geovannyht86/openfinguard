# Quick start for control and audit

[Español](quickstart-control.es.md)

For people who answer for the numbers. You need someone to install the tool once and to
export the data; you do not need to program.

## What you get

A single HTML file that opens in any browser, offline, and prints well. It answers four
questions:

1. **What is the result?** `PASS`, `FAIL` or `INCOMPLETE`. Incomplete means that part of the
   work could not be done. It is never an approval.
2. **What was reviewed?** How many records, which rules ran, which did not apply because the
   data was not there, and which records could not be read.
3. **What is wrong?** Each finding names the record, shows the amounts and says what to do.
4. **Can it be repeated?** The SHA-256 identifies the exact data. The same data gives the
   same findings, each with a fingerprint you can quote in a working paper.

## Get your first report

```bash
openfinguard demo --format html --output demo.html
```

It uses invented books with 47 planted defects, so you can learn to read the report before
using your data. For your own, ask for one CSV file per topic (chart of accounts, entries,
entry lines, transactions) with the [column names expected](data-format.md), then:

```bash
openfinguard validate march/
openfinguard audit --input march/ --format html --output march.html
```

## How to read a finding

| Part | Use |
|---|---|
| Severity | Critical: money or books do not add up. High: a control failed. Medium: quality problem that can become an error |
| Evidence | The values the rule compared. Check them against the source document |
| Recommendation | The usual correction. Posted entries are corrected with another entry, not edited |
| Fingerprint | The same problem keeps its fingerprint in the next audit. If an amount changes, it is a new finding |

Start with unreadable records (`DQ001`): what is missing there can cause other findings.
Then `LG002` before `LG007` and `AC001`: one unbalanced entry unbalances the whole ledger.

## Accept a finding for a time

Some findings are known and already have a plan. They can be accepted in a
[configuration file](configuration.md#suppressions) with the reason, the person who accepts
them and an expiry date. They stay in the report, in their own section, and count again when
the date passes or the evidence changes.

## What it does not prove

* It does not confirm that the data is complete or true. It compares the data with itself. A
  sale that nobody recorded does not appear.
* It does not replace an auditor, a statutory opinion or a certification.
* A report on part of the data (one month, one company) says so, and some rules prove less.
  [This table](performance.md#what-each-rule-needs-to-see) says which.

Reports contain the evidence, including amounts and identifiers. Store and share them with
the same care as the books.
