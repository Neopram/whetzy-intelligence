# W8 — Financial Operations
## Implementation plan — 2026-11-25

**Status:** W8.1–W8.2 implementation foundations recorded; W8 remains IN_PROGRESS and unaccepted  
**Sequence:** W8 Financial Operations → W9 Token Readiness → W10 Founder Wealth & Capital Intelligence → W11 Production Integration  
**Budget:** EUR 0 new spend  
**Authority:** FGT retains all financial, custody and legal decisions.

## Objective

Turn WI's existing accounting primitive into a controlled, evidence-led internal financial operations system without pretending that a local journal is statutory accounting or a bank. Every amount is integer minor units; every journal is balanced per currency; every external transaction requires evidence and qualified review; no agent can move money.

## Package sequence

1. **W8.1 — Accounting policy and entity separation**
   - Record legal entity, jurisdiction, accounting basis, fiscal year, functional currencies, reporting currency and adviser evidence references.
   - Create versioned chart-of-accounts templates, but do not seed real balances until FGT and a qualified accountant approve the mapping.
   - Maintain separate ledgers/compartments for WI operations, Founder personal finances, Whetzy (excluded), agent non-financial recognition and any future token reserve.
2. **W8.2 — Opening balances and journal lifecycle**
   - Reuse DoubleEntryBook.
   - Add FGT-controlled opening-balance evidence, journal review, draft/post/reversal controls, period locks, idempotency, migration versioning and immutable audit.
   - Enforce no unbalanced, cross-currency or unsupported entries.
3. **W8.3 — Invoice and expense evidence**
   - Record supplier/customer invoice references, dates, currency, gross/net/tax as UNASSESSED unless qualified review evidence exists, due dates, payment evidence and supporting document hashes.
   - No invoice transmission, customer billing, payment or tax filing.
4. **W8.4 — Commercial settlement and revenue/fee evidence**
   - Reuse CommercialSettlementReconciliation, CommercialOrderService and RevenueAssurance.
   - Separate order gross, platform fee, refund, net payout, bank evidence, reconciliation decision and journal posting.
   - No bank authenticity claim or revenue recognition conclusion without professional review.
5. **W8.5 — Treasury compartments**
   - Define Owner Reserve, Operational, Research, Trading, DeFi Exposure and Rewards compartments as read-only classifications first.
   - Track account references and risk limits without wallet keys, custody, withdrawal or transfer capability.
   - Enforce separate approval thresholds and dual review for any future outflow design.
6. **W8.6 — Cash-flow and liquidity intelligence**
   - Build deterministic forecasts from posted journals and due-date evidence, with best/base/worst cases, runway, concentration and liquidity stress.
   - Keep forecasts separate from actual cash and accounting profit.
7. **W8.7 — Tax, VAT and obligations register**
   - Track deadlines, tax/VAT evidence, payroll/contractor obligations, refunds, liabilities and adviser sign-off.
   - Every classification begins UNASSESSED. No automated legal/tax advice or filing.
8. **W8.8 — Period close and audit**
   - Reconcile trial balance, subledgers, invoices, expenses, bank evidence and settlements.
   - Add exception queues, approval log, period-close checklist, exportable audit package and reversal workflow.
9. **W8.9 — Financial Operations Mission Control**
   - Integrate accounting, treasury, cash flow, obligations and reconciliation in a bounded FGT dashboard.
   - Add encrypted backup/restore, migration rollback, retention, access review, observability and incident runbooks.

## Acceptance invariants

- Every journal balances per currency and posted entries are immutable.
- Idempotency and reversals are tested; no silent edits or deletes.
- Every journal/expense/invoice/settlement binds to source evidence and an actor.
- Bank statements are evidence, not authenticated bank truth.
- Tax/VAT/legal status remains UNASSESSED until qualified review.
- Treasury categories never imply custody or withdrawal access.
- Forecasts never masquerade as actual cash, revenue or profit.
- Whetzy is excluded from WI's books and capital.
- No external money movement, trading, wallet, exchange, custody or token action is enabled.
- Tests must be executed only in the final verification phase, after implementation waves, as directed by FGT.

W8 is not accepted until all in-scope controls have reproducible test results, independent accounting/security review, migration/backup/restore evidence and an Owner-facing operational runbook.

## W8.1 implementation record — 2026-11-25

- Added AccountingPolicyRegistry with immutable, monotonic FGT-controlled policy versions for the WI_OPERATING compartment only. Whetzy and Founder-personal compartments are explicitly rejected from this W8 registry.
- Policy records bind legal-entity evidence reference, jurisdiction code, fiscal-year start, accounting basis, functional/reporting currencies and qualified accountant/tax-adviser review references.
- A qualified internal accounting/finance/audit Agent session must independently review the draft with a conflict declaration; FGT separately approves only APPROVED_FOR_INTERNAL_BOOKKEEPING_ONLY. UNASSESSED accounting basis or missing professional-review references blocks approval.
- Approval does not certify statutory accounting, determine tax treatment, enable journal posting, file taxes, connect banks, move funds or activate payments. No legal entity name, tax ID or opening balance was invented or entered.
- Added FGT-only Mission Control routes and Headquarters entity/accounting-policy panel. Tests authored in tests/test_accounting_policy_registry.py and tests/test_mission_control.py; **NOT EXECUTED**.
- W8.1 remains IN_PROGRESS pending actual legal-entity evidence, qualified adviser review, jurisdiction-specific accounting policy and independent verification.

## W8.2 implementation record — 2026-11-25

- Added AccountingChartTemplateRegistry with versioned, immutable chart templates bound to a WI_OPERATING accounting policy. Account definitions validate account type and normal balance, duplicate codes and bounded schema.
- Chart templates require qualified accounting/audit Agent review with conflict declaration and separate FGT approval. FGT approval is APPROVED_TEMPLATE_NOT_APPLIED only.
- No chart template is applied to DoubleEntryBook; no live account is created, no opening balance is posted and no journal entry is made. This prevents unreviewed account structures from becoming operational.
- RuntimeHost, Mission Control and Headquarters now expose chart template draft, review, approval and inventory workflows. Tests authored in tests/test_accounting_chart_templates.py and tests/test_mission_control.py; **NOT EXECUTED**.
- W8.2 remains IN_PROGRESS pending approved policy/entity evidence, opening-balance controls, account-seeding migration/rollback and independent accounting review.


## W8.2 implementation continuation — 2026-11-25

- Added AccountingControlService on the canonical DoubleEntryBook database. It applies only FGT-approved chart templates bound to an APPROVED_FOR_INTERNAL_BOOKKEEPING_ONLY WI_OPERATING policy; account creation is atomic and idempotent, conflicting existing account codes fail closed, and applying a chart creates no balances.
- Added evidence-bound opening-balance drafts with exact line schemas, positive integer minor-unit amounts, one-currency balance validation, approved-chart account allowlists, source-document SHA-256 metadata and full-payload idempotency keys.
- Opening balances require a qualified independent accounting/finance/audit Agent review with conflict declaration and a separate FGT approval before a canonical DoubleEntryBook journal is created and posted. Posting is retry-safe and the record binds to the resulting journal ID.
- Added FGT period close/reopen evidence records. The opening-balance workflow blocks drafts in closed periods and refuses to close a period while opening-balance drafts/reviews remain pending. DoubleEntryBook now stores journal effective dates with a schema-v2 migration and blocks journal creation/posting into closed periods; the period-close workflow revalidates the snapshot after locking. Independent review/FGT authorization for all general journals and reversals plus migration rollback rehearsal remain open.
- Added Mission Control GET/POST routes and Headquarters controls for chart application, opening-balance drafting, Agent review, FGT posting, and period-lock inventory/actions. The UI does not populate real balances; zero placeholders are rejected by the service.
- Added service and HTTP regression tests. They are authored but **NOT EXECUTED**. No test, CI, migration rehearsal or restore drill was run.
- No chart was applied in a production database, no actual opening balances were supplied, no journal was posted in a live WI environment, and no legal-entity or bank balance was invented. Source digests are recorded as supplied metadata; document authenticity is not independently verified.
- W8.2 remains **IN_PROGRESS** pending general journal review/post/reversal gates, universal period-lock enforcement across all posting paths, schema migration/rollback rehearsal, independent accounting review and final test execution.


## W8.3 — Invoice, expense and payment evidence continuation (2026-11-25)

- Existing AccountingDocumentRegistry provides FGT-only source-document intake for WI_OPERATING supplier invoices, customer invoice evidence and expense receipts. Source references/digests are immutable; counterparty identity is pseudonymous in read projections; tax and accounting treatment remain UNASSESSED; a qualified Agent review and separate FGT approval are required before bookkeeping evidence is approved.
- Extended the canonical document register with immutable payment/receipt evidence rows. Evidence must match an FGT-approved source document, direction, currency and cumulative source-stated gross ceiling; idempotency keys bind the complete payment-evidence payload.
- Payment evidence is explicitly RECORDED_NOT_BANK_VERIFIED. It does not execute or confirm a transfer, prove bank authenticity, create a journal, recognize revenue or change tax treatment. It reuses the existing document register and does not create a second accounting ledger.
- Mission Control and Headquarters expose payment-evidence capture and display alongside invoice/expense source documents. No invoice is issued or sent; no payment, refund, tax filing or external contact is enabled.
- Regression coverage added for immutable payment evidence, full-payload idempotency, cumulative amount ceiling, unapproved document rejection and HTTP route behavior. Tests are authored but **NOT EXECUTED**.
- W8.3 remains **IN_PROGRESS** pending net/gross/tax source-field completeness, invoice/expense document authenticity verification, attachments/storage lifecycle, professional classification, settlement linkage to W5, and integrated migration/retention/security review.


## W8.4 — Commercial settlement and revenue evidence integration (2026-11-25)

- Added FinancialOperationsWorkspace as a read-only projection over the existing DoubleEntryBook, CommercialOrderService, CommercialSettlementReconciliation, RevenueAssurance, accounting document register and W5 bank-statement evidence. It creates no duplicate order, settlement, reconciliation, accounting or event ledger.
- The projection reports journal integrity/trial balances, order and invoice evidence, payment evidence counts, settlement gross/fee/net totals, reviewed statement-match states and accounting-transfer states. Per-order settlement summaries explicitly preserve verified_settlement=false and bank_verified=false.
- FGT-only Mission Control GET /api/owner/finance/operations and Headquarters dashboard provide an integrated financial view. It explicitly reports actual cash NOT_VERIFIED, revenue recognition NOT_ASSESSED, tax/VAT UNASSESSED, statutory accounting NOT_CERTIFIED and distributable profit NOT_COMPUTED.
- Payment provider verifier state is exposed as CONFIGURED or NOT_CONFIGURED; no verifier is installed by this projection. No provider, bank, invoice, payment, refund, tax or journal operation is triggered by the dashboard.
- Added service and HTTP regression tests; **NOT EXECUTED**.
- W8.4 remains **IN_PROGRESS** pending end-to-end order→payment event→payout→bank evidence→review→FGT reconciliation→journal tests, verified provider event signatures, authenticated bank evidence, fee/refund/chargeback completeness, qualified revenue recognition and accounting review. No bank authenticity or statutory accounting is claimed.


## W8.5 — Treasury compartment classification (2026-11-25)

- Added TreasuryCompartmentRegistry for six WI_OPERATING-only classifications: OWNER_RESERVE, OPERATIONAL, RESEARCH, TRADING, DEFI_EXPOSURE and REWARDS. Each immutable version binds currency, account codes from an already applied approved chart, proposed exposure limit and evidence references.
- Creation requires FGT; approval requires a qualified independent accounting/finance/audit Agent review with conflict declaration and separate FGT approval. Active ASSET account codes cannot be assigned to multiple active compartments; new approved versions supersede prior versions in the same compartment.
- TRADING, DEFI_EXPOSURE and REWARDS are hard-capped at zero proposed exposure. All approved classifications remain APPROVED_READ_ONLY_CLASSIFICATION; actual balances/exposure are NOT_COMPUTED/NOT_VERIFIED.
- FGT can suspend a classification with evidence. Mission Control and Headquarters expose inventory, draft, review, approval and suspension workflows.
- No bank or wallet credentials, custody, withdrawal, transfer, trading, DeFi operation, investment instruction, reserve allocation or financial reward is enabled. Founder-personal and Whetzy finances remain excluded.
- Service and HTTP regression tests authored in tests/test_treasury_compartments.py and tests/test_mission_control.py; **NOT EXECUTED**.
- W8.5 remains **IN_PROGRESS** pending risk-limit calibration from actual reviewed WI operating evidence, concentration and stress analysis, dual-control design, independent security/accounting review and integrated verification. No actual cash balance or allocation is claimed.


## W8.6 — Cash-flow and liquidity scenarios (2026-11-25)

- Added CashFlowForecastService with deterministic best/base/worst scenarios using only FGT-approved WI_OPERATING customer/supplier invoice evidence with due dates and existing posted ledger balances for approved OWNER_RESERVE/OPERATIONAL/RESEARCH treasury account classifications.
- Forecast factors are explicit FGT-supplied basis-point assumptions; inflow and outflow ordering/ranges are validated. Overdue source-stated invoices are included and separately counted. Concentration is summarized as a top-counterparty share without exposing pseudonymous counterparty identifiers.
- Payment evidence remains unverified and is shown separately rather than deducted as paid. Opening ledger balance is labeled BOOK_LEDGER_CLASSIFICATION_ONLY; if no approved treasury account classification exists, ending ledger balance and runway are not computed.
- FGT-only Mission Control POST generates a read-only scenario; Headquarters includes a scenario control panel. No forecast is persisted as a financial fact, and no payment, transfer, trading or investment instruction is produced.
- Results explicitly distinguish ledger-basis scenarios from actual cash, bank authenticity, revenue recognition, tax/VAT, statutory accounting and profit. Scenario factors are user-supplied assumptions, not inferred probabilities.
- Service and HTTP tests authored in tests/test_cash_flow_forecast.py and tests/test_mission_control.py; **NOT EXECUTED**.
- W8.6 remains **IN_PROGRESS** pending actual cash/bank evidence, historical cash-flow validation, recurring/accrual schedules, scenario backtesting, runway methodology review and independent financial review. No solvency or investment-capacity claim is made.


## W8.7 — Tax, VAT and statutory obligations register (2026-11-25)

- Added TaxObligationRegistry for evidence-only WI_OPERATING obligations: VAT returns, corporate tax, payroll tax, social security, contractor obligations, withholding and other deadlines. Each draft binds to an FGT-approved WI accounting policy and matching jurisdiction, period, due date, currency, source amount (if supplied), pseudonymous counterparty, source evidence/hash and qualified adviser reference.
- Source acknowledgement requires a qualified internal accounting/legal-compliance/audit Agent session, conflict declaration and independent review; FGT separately approves only APPROVED_FOR_TRACKING_ONLY. Tax treatment remains UNASSESSED through every state.
- Added immutable source terms, review records, append-only events, full-payload idempotency and a bounded deadline inventory that marks OVERDUE/UPCOMING without sending notifications or filing anything.
- FGT-only Mission Control and Headquarters expose obligation drafting, independent review, tracking approval and inventory. Filing, payment, journal posting, tax calculation, statutory determination and external adviser/customer contact remain disabled.
- Regression tests authored in tests/test_tax_obligations.py and tests/test_mission_control.py; **NOT EXECUTED**.
- W8.7 remains **IN_PROGRESS** pending actual qualified tax/legal adviser determinations, jurisdiction-specific completeness, payroll/contractor data validation, recurring deadline logic, reminder controls and independent review. No tax advice or filing readiness is claimed.


## W8.8 — Period close and audit reporting (2026-11-25)

- Added AccountingPeriodCloseService with immutable, versioned period snapshots and SHA-256 fingerprints over journal integrity, effective-date journal counts/totals, document states, payment evidence, settlement totals, bank-statement/review counts, opening-balance drafts and tax-obligation states.
- Critical exceptions (ledger integrity failures, unposted journal drafts and pending opening balances) block positive independent review. Warnings remain visible in the package; qualified accounting/audit Agent review and separate FGT approval are mandatory.
- FGT approval closes the period through AccountingControlService. The service locks first, recomputes the snapshot while the period is locked, and rolls the lock back if any source data changed after preparation. This prevents stale-snapshot close approval.
- DoubleEntryBook schema v2 adds immutable journal effective dates and migrates historical rows from created_at. Journal creation and posting are blocked for closed effective periods. Reversals default to the current open period unless an explicit effective date is supplied; no unreviewed reversal endpoint is exposed.
- Mission Control exposes FGT package inventory/detail/preparation/approval and Agent independent review. Headquarters exposes period-close preparation and approval. Audit package snapshots are evidence projections, not statutory accounts or external audit opinions.
- Added service and HTTP regression tests in tests/test_accounting_period_close.py, tests/test_accounting_controls.py and tests/test_mission_control.py; **NOT EXECUTED**.
- W8.8 remains **IN_PROGRESS** pending complete subledger reconciliation, reversal review/approval controls, export and retention format, qualified external accountant review, migration/rollback rehearsal, backup/restore validation and final audit acceptance. Bank authenticity, tax and statutory accounting remain unverified/unassessed.


## W8.9 — Financial Operations Mission Control and recovery controls (2026-11-25)

- The existing FinancialOperationsWorkspace now sits alongside the FGT finance panels for policy/chart, opening balances, invoices/payment evidence, settlement, treasury, cash-flow, tax obligations and period close. All projections reuse canonical ledgers.
- Added FinancialRecoveryControlPlane for database integrity, foreign-key status, schema version, encrypted backup readiness/records, restore-preview capability, retention preview, Owner/Agent session inventory and configured principal access review.
- Encrypted backup uses SQLite's online backup API into memory, serialization, compression and the existing EncryptedArtifactVault with RESTRICTED data class. No plaintext fallback exists. Backup creation returns DISABLED_NO_APPROVED_ENCRYPTION_PROVIDER if the vault has no approved injected provider; size ceilings fail closed.
- Restore preview decrypts through the vault, validates the compressed payload digest and SQLite integrity/foreign keys in an isolated in-memory database. Live database replacement is explicitly DISABLED. No backup destination, recurring schedule or production encryption provider was configured by this change.
- Added a manual backup/restore, migration, retention, access-review and incident runbook at docs/W8_FINANCIAL_OPERATIONS_RUNBOOK.md. Retention remains dry-run only; access inventory is read-only and does not approve access.
- Added regression tests in tests/test_financial_recovery.py and tests/test_mission_control.py; **NOT EXECUTED**.
- W8.9 remains **IN_PROGRESS** pending production encryption-provider/key review, encrypted backup creation and restore rehearsal, migration rollback rehearsal, backup destination/retention decision, access revocation tests, observability/runbook exercises and independent accounting/security sign-off. W8 is not accepted.
