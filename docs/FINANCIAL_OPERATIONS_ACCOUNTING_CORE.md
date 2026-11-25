# WI Financial Operations — Double-Entry Accounting Core

**Status:** initial internal bookkeeping primitive implemented; not production accounting.  
**Scope:** local SQLite journal, integer minor-unit amounts, per-currency balancing, immutable posted entries, idempotency and reversal entries.

## Purpose

The event ledger is an audit/event stream, not a general ledger. This module adds a separate accounting primitive in `src/wi/accounting.py`. It is intentionally isolated from payment providers, banks, exchanges, wallets and tax filing.

## Implemented behavior

- Accounts have a unique code, name, account type and normal balance.
- Account types: ASSET, LIABILITY, EQUITY, REVENUE and EXPENSE.
- Amounts are positive integer minor units. Floating-point values are rejected.
- Every journal entry uses one currency; cross-currency conversion must be represented by separately balanced entries and documented FX evidence.
- Journals begin as DRAFT and become POSTED only when at least two lines exist and total debits equal total credits.
- Each line references an active account.
- Idempotency keys are unique. Replaying the same key and identical payload returns the original entry; reusing it for different content is rejected.
- Optional source SHA-256 links a journal to an external evidence artifact. The module stores the reference/hash, not the source document bytes.
- Posted journals and their lines are protected by SQLite triggers against update/delete. Corrections are represented by a new reversal journal.
- Trial balance includes POSTED entries only and is isolated by currency.
- `verify()` checks SQLite integrity, foreign keys and posted-entry balance invariants.

## Minimal usage

```python
from wi.accounting import DoubleEntryBook

book = DoubleEntryBook("var/wi-accounting.sqlite3")
book.create_account("1000", "Cash", "ASSET")
book.create_account("3000", "Owner equity", "EQUITY")

entry_id = book.create_journal(
    currency="EUR",
    description="Owner capital contribution",
    source_reference="document:capital-contribution-001",
    idempotency_key="capital-contribution-001",
    lines=[
        {"account_code": "1000", "side": "DEBIT", "amount_minor": 10000},
        {"account_code": "3000", "side": "CREDIT", "amount_minor": 10000},
    ],
)
book.post_journal(entry_id)
assert book.verify()["ok"]
```

Amounts above are cents for EUR: 10000 means EUR 100.00. The caller is responsible for applying the currency's correct minor-unit exponent; the module does not infer decimal places from currency metadata.

## Mandatory controls before any real business use

1. Obtain a written accounting policy for the actual legal entity and jurisdiction from a qualified accountant/tax adviser.
2. Review the chart of accounts, VAT/tax treatment, revenue recognition, FX, cost basis, accruals, refunds, deferred revenue and fiscal-year rules.
3. Add authenticated user/role access, tenant/compartment isolation, encrypted backups, restore testing, retention and deletion procedures.
4. Add controlled migrations and migration rollback tests.
5. Add document ingestion with malware scanning, provenance, access control and retention.
6. Add bank/exchange statement imports as read-only data sources with deduplication and reconciliation; do not request withdrawal scopes.
7. Implement reconciliation workflows and reviewer sign-off; a balanced journal does not prove the underlying transaction is true or legally classified correctly.
8. Add audit exports and period-close controls.
9. Have an independent reviewer test the module and inspect the database/trigger boundary.
10. Do not use this module to file taxes, issue statutory financial statements, manage customer funds or initiate payments.

## Explicit exclusions

No bank connection, exchange connection, wallet, custody, private key, signing, payment execution, invoice issuance, VAT filing, tax calculation, statutory accounting certification or production deployment is implemented. The chart-of-accounts template is illustrative and must be adapted by a professional.

## Tests authored

`tests/test_accounting.py` covers balanced posting, draft exclusion, unbalanced rejection, posted immutability, idempotency, reversals, inactive accounts, currency isolation and invalid amount/hash rejection. These tests are authored but remain **unverified until executed by a functioning CI runner**.

## W5.8 commercial payout-transfer bridge

- RuntimeHost now provisions the canonical `DoubleEntryBook` and an Owner-authenticated `CommercialSettlementReconciliation` over the same SQLite database.
- Following an FGT-approved match between payout evidence and an independently reviewed statement reference, FGT may prepare a draft that debits a configured Bank ASSET and credits a configured Provider Clearing ASSET for the exact payout net.
- Posting is a separate FGT-authenticated action. The journal source digest binds to the recorded statement source hash; idempotency is keyed by settlement.
- This is a balance-sheet payout transfer only. It is not revenue recognition, fee recognition, VAT/tax classification, cash-distribution calculation or bank authenticity verification.
- No accounts are auto-created. The Owner must choose existing active asset accounts appropriate to the actual accounting policy.
- See `docs/W5_8_COMMERCIAL_SETTLEMENT_RECONCILIATION.md`. Regression tests are authored but NOT EXECUTED.
