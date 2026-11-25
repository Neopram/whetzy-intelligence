# W5.8 — Commercial Settlement Evidence & Accounting Bridge

**Status:** implementation foundation recorded; G3-08 and G3-09 remain IN_PROGRESS.  
**Authority:** FGT-only order creation, payout-evidence recording, match approval and journal posting.  
**Budget:** EUR 0.  
**External systems:** no payment provider, bank, webhook, checkout or payout API is configured or called.

## Evidence chain

1. `CommercialOrderService.create_order` requires a verified FGT Owner session and an already Owner-approved immutable offer. Buyer identity remains a SHA-256 pseudonym.
2. Provider payment events are accepted only through an injected `PaymentEventVerifier`; the RuntimeHost currently configures no verifier, so payment-event intake fails closed.
3. A payout record is not created by an agent or inferred from a provider event. `reconcile_settlement` requires FGT, exact provider/order/currency/gross/fee/net arithmetic and a payout evidence reference. Its result is explicitly `PAYOUT_EVIDENCE_RECORDED_NOT_BANK_VERIFIED`.
4. Bank statement line metadata is recorded separately by FGT: statement reference, source SHA-256, pseudonymous account reference, mapped active Bank ASSET account code, line reference, external payout reference, currency, credit amount and timezone-aware booking timestamp. The accounting bank account is taken from the statement record, not caller-selected at journal preparation.
5. A separate qualified runtime agent records an immutable review. The evidence author cannot review their own record. Review states are APPROVED, NEEDS_MORE_EVIDENCE and REJECTED.
6. FGT can match a settlement to a reviewed statement line only when payout reference, currency and net amount match exactly. The immutable state is `OWNER_MATCHED_TO_REVIEWED_REFERENCE_NOT_BANK_VERIFIED`.
7. Only after that match can FGT prepare a journal draft and explicitly post it. The transfer debits a configured Bank ASSET account and credits a configured Provider Clearing ASSET account for the exact net payout amount.

## Accounting boundary

The journal is a payout-transfer entry only. It does not recognize sales revenue, provider fees, VAT, tax, refunds, FX gains/losses, deferred revenue or distributable profit. Account codes must be selected from the actual chart of accounts by FGT; the module does not invent or auto-create accounts.

Draft preparation and posting are separate FGT-authenticated calls. Posting is immutable under the existing DoubleEntryBook rules; correction requires a new reversal journal.

## Integrity and privacy

- Statement line, review, match and accounting-link events are append-only with update/delete-denying triggers.
- Raw bank account details are not accepted; the account reference must be SHA-256 pseudonymized.
- Amounts use positive bounded integer minor units; currencies are three-letter uppercase codes.
- Statement timestamps must include a timezone.
- One settlement and one statement line can each be matched only once.
- Accounting linkage is idempotent per settlement and journal event type.

## Explicit limitations

A SHA-256 digest and reviewer decision do not prove that the source file came from a bank. The service does not ingest statement bytes, authenticate a bank, establish account ownership, verify provider payout truth, connect to a bank, move money or certify statutory accounting. The reviewer reviews a recorded source reference and evidence metadata; external bank authenticity remains unverified.

No quote/contract/invoice workflow, provider webhook endpoint, provider credentials, bank connection, automated collection/refund, fulfillment, tax calculation, cash distribution or production activation is added by W5.8.

## Regression coverage

- `tests/test_commercial_orders.py`: FGT-only order/payout evidence, provider verifier fail-closed, idempotent payment events, exact amount/currency, gross-fee-net arithmetic and fulfillment separation.
- `tests/test_commercial_reconciliation.py`: Owner authorization, independent reviewer, exact payout/currency/net matching, immutable statement/review evidence, timezone/hash constraints, accounting draft/posting and explicit not-bank-verified state.
- `tests/test_revenue_assurance.py`: separate bank match, review, accounting transfer and bank-verification read-model fields.

All listed tests are authored and **NOT EXECUTED**. CI and independent review remain pending.

## Quote and pipeline linkage

- `CommercialOrderService.create_quote` records an immutable quote against an Owner-approved offer revision, pseudonymous buyer hash, exact currency/amount, timezone-aware expiry and evidence reference/hash.
- FGT can append `OWNER_APPROVED_NOT_SENT`; this is an internal approval only. It does not send a quote, contact a buyer or publish a price.
- Every commercial order must reference a quote that is Owner-approved, unexpired and exactly matches the offer revision, buyer hash, currency and amount.
- The existing CommercialEvidenceLedger retains the consent reference and evidence-gated PROPOSAL → SIGNED → INVOICED → COLLECTED/REFUNDED pipeline. Signed-contract and invoice-issued stages remain evidence references, not generated legal/accounting documents.
- Full contract/invoice authoring, delivery and statutory invoicing remain outside this package.
