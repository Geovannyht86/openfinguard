# Configuration file

`openfinguard audit --config openfinguard.toml` sets business policy and accepted findings.
The file is TOML and cannot contain code. Unknown keys are errors. **Everything it changes is
printed in the report**, because it changes what a pass means. Review changes to it like code.

```toml
[transactions]
idempotency_scope = ["account"]     # a key may repeat across accounts (also: currency, kind)
max_in_flight_hours = 48            # TG005, used with --as-of (default 24)

[transactions.states]               # replaces the built-in state machine
initial = ["new"]
in_flight = ["new"]                 # expected to change soon (TG005)
refundable = ["paid"]               # refunds are allowed on these (TG004)
void = ["rejected"]                 # moves no money; ignored in refund totals (TG006)

[transactions.states.transitions]   # every status needs a line; [] marks a final one
new = ["paid", "rejected"]
paid = []
rejected = []

[[suppressions]]
fingerprint = "0123456789abcdef"    # copy it from the report
rule = "LG002"
reason = "Rounding of the 2025 migration, adjusted in entry ADJ-77"
approved_by = "Controller"
expires = 2027-03-31                # last day it applies, UTC
```

## Suppressions

A suppression accepts one finding, with its exact evidence, until a date. All five fields
are required.

* The finding leaves the verdict and moves to its own section of every report, with the
  reason, who accepted it and until when. Nothing is deleted.
* If an amount or any other evidence changes, the fingerprint changes and the finding
  counts again.
* From the day after `expires` it counts again. The report lists expired suppressions and
  those that match nothing, so the file can be cleaned.
* It cannot rescue an audit that is incomplete. Rule errors, truncated findings and
  unreadable records still end in exit 3, and `DQ001` cannot be suppressed.
* To undo one, delete its block.
