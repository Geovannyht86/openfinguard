# Security policy

OpenFinGuard inspects financial data, so security reports are taken seriously.

## Supported versions

| Version | Supported |
|---|---|
| 0.2.x (development) | yes |

Before 1.0, only the latest minor release receives security fixes.

## Reporting a vulnerability

**Do not open a public issue for security problems.**

Use GitHub's private vulnerability reporting:
[Report a vulnerability](https://github.com/Geovannyht86/openfinguard/security/advisories/new)
(Security tab -> "Report a vulnerability"). If that form is unavailable, contact
the maintainer privately through the contact options on
[@Geovannyht86](https://github.com/Geovannyht86)'s GitHub profile and ask for a
private channel; do not include exploit details in that first message.

Please include the affected version, a description, steps to reproduce and the
impact you expect. Never send real financial or personal data: reproduce with
synthetic data.

What to expect: this is a volunteer-maintained project without a response-time
guarantee. The maintainer aims to acknowledge reports within 7 days, agree on
a disclosure date with you, and credit you in the advisory unless you prefer
otherwise.

## Scope

In scope, for example:

* any way to make OpenFinGuard **write** to an audited database;
* SQL injection through the mapping file, data or CLI;
* credentials or secrets appearing in reports, logs or error messages;
* a defect that makes a rule silently miss a problem it documents, or report
  an incomplete audit as complete;
* resource exhaustion that bypasses the documented limits.

Out of scope: problems that require a malicious invariant file (loading one
executes code by design; see `docs/invariants.md`), and findings in example
data.

## Security design

See [docs/postgresql.md](docs/postgresql.md#security-model) for the database
security model. Summary: read-only sessions verified before reading,
identifier allow-list plus `psycopg.sql` composition, DSN only from the
environment, redacted errors, server-side timeouts and row limits. Dependencies
are checked in CI with `pip-audit`.
