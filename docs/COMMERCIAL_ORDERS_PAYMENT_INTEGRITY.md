# Commercial Orders, Payment Integrity & Settlement Ledger

**Status:** Internal order ledger implemented; provider adapter intentionally absent in runtime.  
**Wave mapping:** W6/W8/W11.  
**Live payments:** Disabled. No checkout session, charge, capture, refund or payout is initiated.

## Trust boundary

A payment event is accepted only through an injected provider verifier that validates the provider's signature against the exact raw request bytes and provider-specific canonical rules. The service itself does not claim that a test verifier is production-grade. If no verifier is configured, event intake fails closed.

## Order lifecycle

- Order creation requires an Owner-approved immutable offer.
- Buyer references must be SHA-256 pseudonyms; raw personal data is rejected.
- Provider event references are unique. Exact duplicate events are idempotent; replay with changed content is rejected.
- Provider amount and currency must exactly match the immutable order.
- Payment capture produces `PAID_UNSETTLED`, never `SETTLED`.
- Settlement requires payout evidence and exact gross - fee = net arithmetic; only then is the order marked `SETTLED`.
- Refunds, disputes and chargebacks are distinct states. No refund or dispute response is initiated.
- Fulfillment can only be prepared after reconciled settlement; the resulting intent remains `PENDING_OWNER_APPROVED_ADAPTER_NOT_DELIVERED`.

## Explicit non-capabilities

No provider webhook endpoint, provider credentials, checkout, charge, automatic refund, tax calculation, customer PII store, entitlement issuance, download delivery, subscription renewal or public channel exists. The test verifier is a test double only. A provider-specific adapter, legal/tax review, security review, data protection review and Owner activation are required before real commerce.

## W5.8 Owner and bank-evidence hardening

- Order creation, payout-evidence recording and fulfillment-intent preparation now require a verified FGT Owner session. The RuntimeHost injects the canonical OwnerSessionAuthority.
- A manually recorded payout is returned as `PAYOUT_EVIDENCE_RECORDED_NOT_BANK_VERIFIED`; it is not described as bank-settled.
- `src/wi/commercial_reconciliation.py` records statement-line metadata and source SHA-256 separately, requires a distinct qualified runtime reviewer, and allows FGT to match only exact payout reference, currency and net amount.
- The reviewed-reference match remains `OWNER_MATCHED_TO_REVIEWED_REFERENCE_NOT_BANK_VERIFIED`. Neither a reviewer decision nor a hash proves bank authenticity.
- The accounting bridge is FGT-only and creates/posts a balanced transfer between configured Bank and Provider Clearing asset accounts. It does not recognize revenue, fees, VAT, tax or profit.
- RuntimeHost currently injects no payment verifier, so provider event intake remains disabled. No bank/provider connection or external payment action is enabled.
- See `docs/W5_8_COMMERCIAL_SETTLEMENT_RECONCILIATION.md`. Regression tests are authored but NOT EXECUTED.

## Immutable quote records

- FGT can create an internal quote bound to an Owner-approved offer revision, pseudonymous buyer hash, currency/amount, expiry and source-evidence SHA-256.
- A separate FGT approval event records `OWNER_APPROVED_NOT_SENT`. No email, message, publication or buyer contact is performed.
- Orders optionally bind to a quote only if it is approved, unexpired and exactly matches offer revision, buyer hash, currency and amount.
- Quote records and quote events are immutable. Full contract/invoice document generation and statutory invoicing are not implemented.
