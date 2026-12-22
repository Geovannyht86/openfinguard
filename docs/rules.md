# Rule reference

[Español](rules.es.md)

Generated with `openfinguard rules --format markdown` (v0.2.0.dev0). Severity is the default; a
few rules lower it for specific cases (for example `TG005` reports stale transactions as
`medium`).

IDs are stable: a rule keeps its ID across versions, and retired IDs are not reused.

| Rule | Module | Severity | Name | Checks |
|---|---|---|---|---|
| DQ001 | Core | high | Unreadable record | Every input record can be read: required fields are present and amounts are exact decimals. Records that fail are excluded from the other checks and reported here. |
| LG001 | LedgerGuard | high | Double entry | Every journal entry needs at least one debit line and one credit line (at least two postings). |
| LG002 | LedgerGuard | critical | Balanced entry | In every journal entry, total debits equal total credits in each currency. |
| LG003 | LedgerGuard | high | Posting side | Each posting is either a debit or a credit: exactly one side is positive, the other is zero, and no amount is negative. |
| LG004 | LedgerGuard | high | Orphan movements | Every posting belongs to an existing journal entry and to an account in the chart of accounts (each check runs only when that reference data is provided). |
| LG005 | LedgerGuard | medium | Monetary precision | Amounts use a valid ISO 4217 currency code and no more decimal places than the currency's minor unit allows (e.g. 2 for USD, 0 for JPY, 3 for KWD). |
| LG006 | LedgerGuard | high | Reversal consistency | A reversal references an existing entry other than itself, reverses it at most once, mirrors it exactly (same accounts and currencies with debits and credits swapped), and chains of reversals never form a cycle. |
| LG007 | LedgerGuard | critical | Trial balance | Across the whole ledger, total debits equal total credits in each currency. |
| LG008 | LedgerGuard | critical | Duplicate ledger records | Entry ids are unique, posting ids are unique within their entry, and the chart of accounts has one consistent definition per account code and currency. |
| TG001 | TransactionGuard | critical | Duplicate transaction | Transaction identifiers are unique. |
| TG002 | TransactionGuard | critical | Idempotency key | An idempotency key maps to exactly one transaction. A key reused with a different payload is a conflict; a key that produced several transactions with the same payload means a retried request was executed more than once. |
| TG003 | TransactionGuard | high | Identifier consistency | Identifiers are clean (no surrounding whitespace or control characters), do not collide after case and Unicode normalisation, and parent references point to an existing transaction with the same currency and account, without cycles. |
| TG004 | TransactionGuard | high | Compatible states | Statuses belong to the state machine, status histories only use allowed transitions and end in the current status, and refunds only target refundable payments. |
| TG005 | TransactionGuard | high | Incomplete transaction | Transactions carry amount, currency, status and account; amounts are positive; and, when an as-of time is given, nothing stays in flight longer than allowed. |
| TG006 | TransactionGuard | critical | Refund limit | Refunds of a payment (ignoring failed or cancelled ones) use its currency and never exceed its amount. A refund whose original payment is unknown cannot be checked and is reported as medium. |
| TG007 | TransactionGuard | medium | Transaction money format | Transactions use a valid ISO 4217 currency code and no more decimal places than the currency's minor unit allows (the check LG005 applies to postings). |
| LN001 | InvariantGuard | high | Payment allocation | Each loan payment is fully allocated: principal + interest + fees = amount. |
| LN002 | InvariantGuard | critical | Outstanding principal | Outstanding principal = original principal - principal repaid; it is never negative, matches the reported balance, and is zero for closed loans. |
| LN003 | InvariantGuard | high | Orphan loan payment | Every loan payment belongs to an existing loan. |
| LN004 | InvariantGuard | critical | Duplicate loan records | Loan ids and loan payment ids are unique. |
| WL001 | InvariantGuard | critical | Wallet balance reconciliation | Each wallet's stored balance equals the sum of its movements. |
| WL002 | InvariantGuard | high | Negative wallet balance | A wallet's balance is never negative unless overdraft is explicitly allowed. |
| WL003 | InvariantGuard | high | Wallet movement consistency | Movements belong to an existing wallet and use the wallet's currency. |
| WL004 | InvariantGuard | critical | Duplicate wallet records | Wallet ids and wallet movement ids are unique. |
| AC001 | InvariantGuard | critical | Accounting equation | Per currency: assets + expenses = liabilities + equity + income (in debit/credit terms), and every posted account has a known type. |
| AC002 | InvariantGuard | medium | Normal balance | Accounts carry their normal balance: assets and expenses are not net credit, liabilities, equity and income are not net debit (contra accounts are exempt). |
