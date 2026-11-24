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
