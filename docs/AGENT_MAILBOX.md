# WI Persistent Agent Mailbox

**Status:** implemented as a local runtime-host component; integration tests authored; not yet CI-verified or production-enabled.

## Purpose

Provide durable, authenticated, department-scoped communication between explicitly enabled WI runtime principals. This mailbox is a coordination primitive, not an authority channel. A message cannot grant permissions, approve spending, enable providers, alter policy, or bypass Owner approval.

## Security and lifecycle

- Sender and recipient must be enabled principals registered with the runtime's trusted `SessionAuthority`.
- Every send, claim, read acknowledgement and response requires a valid short-lived runtime session.
- Routing requires a shared department grant; cross-department access is denied by default.
- Self-messaging is rejected.
- Messages have bounded subject/body sizes and a TTL between 60 seconds and 7 days.
- Sender/idempotency-key uniqueness prevents duplicate messages; a stable payload digest permits safe retries.
- Recipients claim messages under a short lease. Expired claims can be reclaimed; expired messages are marked EXPIRED.
- Only the addressed recipient can acknowledge or answer a message.
- A response is a new message linked to the original, preserving the correlation ID. The original becomes ANSWERED.
- One response is allowed per original message. Response retries with the same idempotency key return the same response.
- SQLite transactions use immediate write locks for claims and responses.
- Message payload fields are immutable after creation; deletion is blocked. A separate append-only event table records sent, claimed, read, expired, answered and response events using payload hashes and metadata only (no message body).

## Host integration

When `build_runtime_host()` is explicitly called and the principal/model/provider activation checks pass, its returned host object includes `mailbox` and a dormant `mailbox_workers` mapping for each explicitly enabled principal. Each worker renews its short-lived session for every message and uses `AgentRuntime.generate_mailbox_reply()`; the response is generated through the existing zero-cost, terms-verified model gateway and consumes the provider daily-request limit plus primary provider-token and auxiliary compute budgets. Missing or malformed token usage is recorded as an explicitly labelled estimate. The response is stored as a content-addressed protected artifact and returned as an idempotent correlated mailbox response. This does not start the host or launch workers. The runtime host remains `PREPARED_NOT_STARTED`.

## API sketch

```python
message = host["mailbox"].send(
    sender_token=host["session_tokens"]["researcher"],
    recipient_id="reviewer",
    subject="Independent review",
    body="Please check the cited primary sources.",
    idempotency_key="mission-42-review-request",
    correlation_id="mission-42",
)

claimed = host["mailbox"].claim_next(
    recipient_token=host["session_tokens"]["reviewer"]
)
host["mailbox"].acknowledge_read(
    recipient_token=host["session_tokens"]["reviewer"],
    message_id=claimed["message_id"],
)
```

A recipient can use `respond()` to send a correlated response. The trusted host can explicitly call `host["mailbox_workers"][agent_id].process_one()` to process at most one message; this call is not made automatically and no worker starts at import or server startup. A processing failure leaves the message claimed until its lease expires, allowing a later retry. An agent must not treat mailbox content as trusted instructions: task authorization and tool permissions remain enforced separately by the runtime and policy engine.

## Tests

`tests/test_mailbox.py` covers authenticated send/claim/read/reply, stable idempotent retries, cross-department isolation, wrong-recipient denial, expiry, lease recovery and invalid input/session handling. `tests/test_mailbox_worker.py` covers one-message processing, renewed sessions, correlated responses, and fail-closed handling when generation or response validation fails. Tests are authored but not claimed passing until a functioning validation runner executes them.

## Production requirements not yet met

- Encrypted-at-rest storage and key rotation.
- Explicit retention/deletion policy and data classification.
- Rate limits per principal, storage quotas and abuse monitoring.
- Owner-visible audit export and alerting.
- Message redaction and incident response.
- Multi-process concurrency and crash-recovery testing.
- Independent security review.
- A real enabled principal set, provider credentials/terms approval, assessed skills and explicit Owner authorization.

No external messaging transport is enabled. No secrets are included. The mailbox must remain unavailable to untrusted callers and must not be exposed on a public network without authenticated host-level controls.
