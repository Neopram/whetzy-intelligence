# W8 — Financial Operations
## Baseline audit — 2026-11-25

**Status:** Initial accounting primitive and commercial payout reconciliation exist; W8 not accepted or production-ready.  
**Budget:** EUR 0 new spend.  
**Authority:** FGT only; agents may prepare evidence/reviews within assigned scopes but cannot move money, custody assets or authorize withdrawals.  
**Sequence:** W8 Financial Operations precedes W9 Token Readiness in the canonical WI 2.0 plan.

## Existing foundations

### 1. Double-entry accounting
- src/wi/accounting.py contains DoubleEntryBook with integer minor-unit amounts, single-currency journal entries, balanced debits/credits, active-account checks, idempotency keys, immutable posted entries, reversal journals, trial balance and verify().
- The accounting primitive is a local SQLite ledger. It is not a statutory accounting system, tax filing system, custodian, payment processor or bank integration.
- Chart-of-accounts entries are caller-supplied; no real legal-entity chart, opening balance or accounting policy has been professionally approved.
- Amount exponent/decimal handling is the caller's responsibility; the module does not infer currency minor units.

### 2. Commercial settlement reconciliation
- src/wi/commercial_reconciliation.py provides Owner-authenticated bank-statement evidence intake, qualified Agent review, FGT match approval, accounting draft preparation and separate FGT posting.
- It uses the same database as DoubleEntryBook. A posted payout transfer is evidence-bound and idempotent.
- It cannot authenticate a bank statement, connect to a bank, move funds, verify custody or certify statutory accounting.
- Existing W5 payout reconciliation is a canonical dependency and must be reused, not duplicated.

### 3. Revenue assurance
- src/wi/revenue_assurance.py creates read-only order-level revenue/cost summaries.
- It explicitly does not provide tax opinions, accounting postings, cash movement, revenue recognition policy or proof that a transaction is legally classified correctly.

### 4. Other relevant foundations
- CommercialOrderService and quote/order records provide source evidence for orders and settlements.
- EventLedger is an audit stream, not a general ledger.
- Mission Control and Business Studio expose some commercial evidence, but there is no complete financial operations dashboard or close process.

## Gaps observed

- No approved legal-entity-specific chart of accounts, opening balance procedure or accounting policy.
- No invoice issuance/receipt lifecycle or expense evidence workflow.
- No controlled recurring expense/accrual/deferred revenue schedule.
- No complete cash/bank position projection or multi-account treasury separation.
- No cash-flow forecast, runway, liquidity stress test or scenario model connected to posted journals.
- No tax/VAT determination, statutory filing, payroll or professional sign-off. These must remain explicitly unassessed until qualified advisers review the actual jurisdiction/entity.
- No bank API, payment execution, exchange, wallet, custody, private-key or withdrawal capability.
- No production backup/restore, encrypted storage, retention/deletion, period-close and independent audit evidence.
- No accepted accounting test run. Existing tests are authored only and have not been executed under the current instruction.

## W8 package plan

1. W8.1 Accounting policy, chart-of-accounts and legal-entity compartments.
2. W8.2 Opening balances and controlled journal lifecycle.
3. W8.3 Invoice, expense and evidence capture.
4. W8.4 Commercial settlement reconciliation and revenue/fee evidence.
5. W8.5 Treasury compartments, approval boundaries and cash position.
6. W8.6 Cash-flow, runway and liquidity scenarios.
7. W8.7 Tax/VAT/obligation registers with explicit professional-review status.
8. W8.8 Period close, trial balance, audit reports and exception management.
9. W8.9 Mission Control integration, backup/restore, migration and recovery evidence.

## Hard boundaries

- No Whetzy funds, revenue, bank accounts, IP or customer value enter WI accounting.
- No external bank/exchange credentials, signing keys, withdrawal scopes or payment APIs are configured.
- No transfers, withdrawals, token issuance, investment execution or cash distribution are enabled.
- A journal balance proves arithmetic consistency, not transaction authenticity, tax classification, legal ownership or distributable profit.
- Financial reports must distinguish revenue, accounting profit, cash, liabilities, tax, reserves and legally distributable profit.
- W8 cannot be accepted without qualified accounting/tax review for the actual entity and jurisdiction, plus independent technical verification.
