# Commercial Operations — Subscriptions, Customer Success and Revenue Assurance

**Status:** IMPLEMENTED / NOT EXECUTED / NOT CONNECTED TO EXTERNAL PROVIDERS.

## Subscription operations
- A recurring subscription record can be prepared only from an order whose state is settled or later fulfillment-stage and whose offer interval is MONTHLY or ANNUAL.
- Activation, renewal, failed-payment, scheduled-cancellation, cancellation and suspension events are accepted only through an injected provider verifier.
- Provider event IDs are unique; replay with changed content is rejected. Amount and currency must match the subscription.
- The state projection is distinct from provider action. Subscription registration and cancellation requests require an authenticated Owner session; cancellation requests are recorded but not sent to a provider.
- No checkout, charge, retry, dunning, renewal scheduling, cancellation API or entitlement grant is performed.

## Customer success
- Support cases use a SHA-256 customer reference, not raw email/name/phone.
- Privacy and complaint cases, plus HIGH/CRITICAL severity, are flagged for escalation.
- Owner-authenticated case decisions are event-recorded. Terminal RESOLVED/CLOSED cases cannot be silently reopened.
- The current intake is an internal record primitive, not a customer-facing support channel, SLA, staffed operation or automated response system.

## Revenue assurance
- The summary reads order and settlement records and accepts separately evidenced cost items.
- It reports gross, provider fee, recorded net and provisional contribution before tax.
- A settlement evidence reference is not itself proof that a provider payout or bank statement was independently verified. The output labels this limitation explicitly.
- No VAT/tax determination, bank reconciliation, accounting journal posting, FX, refunds/chargeback accounting, reserves or distributable-cash calculation is implemented here.

## Runtime and safety
- Runtime host exposes subscription operations with no provider verifier by default; inbound events fail closed until a reviewed adapter is injected.
- Customer Success decisions require Owner sessions. Revenue Assurance is read-only.
- No public endpoints, external messages, charges, refunds, renewals, cancellation calls, delivery, publishing or money movement are activated.

## Validation
Tests are authored in `tests/test_subscription_operations.py`, `tests/test_customer_success.py` and `tests/test_revenue_assurance.py`. They have not been executed, per the current instruction to defer local test runs.
