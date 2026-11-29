> **Historical W2 snapshot notice:** The verification statements below record the state at the time of the W2 work. They do not instruct the Owner to defer testing now. The current acceptance gate is the exact-live-PR-SHA verification in `docs/WI_CONTINUATION_STATUS_2026-11-27.md` and `docs/LOCAL_VERIFICATION.md`.

# JARVIS Executive Runtime — Owner Channel

Status: implemented in code, authored tests pending execution; not production-enabled.

## Purpose

Mission Control exposes a local Owner-facing executive surface over the existing coordination fabric. It does not create a second message store or external notification provider. The surface is loopback-only and retains the existing same-origin POST check, Host guard, and per-client failed-authentication throttling.

## Authentication

- `WI_OWNER_ACCESS_TOKEN`: bootstrap bearer credential; minimum 32 characters.
- `WI_OWNER_SESSION_SECRET`: independent HMAC signing secret; minimum 32 characters.
- `WI_OWNER_ID`: configured Owner principal (set to `FGT` in the deployment environment).
- `POST /api/owner/session` exchanges the bootstrap credential for a short-lived session (default 15 minutes). The route does not accept an unauthenticated issuance request.
- Session verification checks HMAC, audience, expiry, persistent nonce registration, revocation and signing-key fingerprint.
- Sessions can be revoked individually or globally through the host-side authority. Key rotation invalidates old sessions.
- Do not put either secret in source control, browser bundles, logs, agent prompts or the event ledger. Use environment injection from a trusted local secret store. Do not reuse the bootstrap credential as the HMAC signing secret.

The bootstrap credential is a shared bearer secret, not multi-factor identity proof. Anyone possessing it can obtain an Owner session. Production use still requires a stronger human identity provider, secure secret storage, HTTPS beyond loopback, session lifecycle UX and security review.

## Executive API

| Method | Route | Authorization | Purpose |
|---|---|---|---|
| POST | `/api/owner/session` | Bootstrap bearer | Exchange for short-lived Owner session |
| GET | `/api/executive/summary` | Owner session or bootstrap bearer | Mission/task/runtime counts, coordination totals and ledger-chain status |
| GET | `/api/owner/coordination/inbox` | Owner session or bootstrap bearer | FGT inbox, ordered by priority |
| GET | `/api/owner/coordination/thread/{id}` | Owner session or bootstrap bearer | Read authorized communication thread |
| POST | `/api/owner/coordination/messages` | Owner session or bootstrap bearer | Send an internal message to an agent |
| POST | `/api/owner/coordination/acknowledge` | Owner session or bootstrap bearer | Acknowledge a message addressed to FGT |
| POST | `/api/owner/coordination/process` | Owner session | Explicitly process one Owner message using an attached runtime host and return the agent-authored reply |

All message bodies remain in the local coordination database. The append-only ledger receives metadata, not message bodies or credentials. No email, push, SMS or external notification is sent.

## Operational boundaries

- Mission Control remains bound to loopback; do not expose it to a LAN or public interface.
- Runtime status is telemetry, not proof that model workers are active.
- The executive summary reports persisted counts and ledger-chain inspection; it does not claim agents are online.
- Owner actions remain subject to the coordination fabric's identity and compartment checks.
- Token issuance is a local authenticated exchange; there is no unauthenticated token-minting endpoint.
- Historical W2 verification: tests were authored but deferred at that stage. Current policy requires the complete exact-SHA verification gate; see the current continuation status and local verification runbook.
- This is not a production security certification or a deployed JARVIS service.


## Explicit runtime-host attachment and Owner-to-agent bridge

- `WI_PREPARE_RUNTIME_HOST=true` is an explicit local opt-in. Startup then calls `build_runtime_host()` and attaches the prepared host to Mission Control. The default remains disabled.
- Host preparation requires the runtime session secret, enabled principal manifest entries, matching registered profiles/runtime versions, Owner approval references, independent skill assessments and a provider/model configuration accepted by the existing runtime gate. With the default empty principal manifest, preparation fails closed.
- Attaching the host adds runtime-session verification to the coordination token resolver. Agent sessions are mapped to the registered agent identity and department compartments; Owner sessions continue through the existing Owner verifier.
- `POST /api/owner/coordination/process` accepts a specific Owner-originated message ID. It verifies the Owner, checks the original thread and enabled recipient, requests one fresh agent session, generates a response through the runtime model gateway, and sends a deterministic-ID reply under the agent's own identity into the original coordination thread.
- Repeated processing returns the existing reply rather than making another model request. The response artifact reference is attached as evidence. Only one message is processed per request; there is no scheduler, polling loop, or auto-started worker.
- Runtime status distinguishes a prepared host from active workers. Prepared worker count is not an active session count; workers_started remains false.
- The Headquarters button is an explicit Owner action. If no runtime host is attached, the endpoint returns HTTP 503 and no message is falsely represented as answered.

This is a local, manually invoked bridge, not autonomous continuous operations or production deployment. External actions, payments, trading and Whetzy modifications remain outside its authority.


## JARVIS bounded authority (W2.1)

JARVIS is an executive intelligence principal, not a constitutional Owner and not an unrestricted operator. Its code-level mandate is limited to ten canonical actions mapped to OBSERVE, ANALYZE, COORDINATE, PREPARE and RECOMMEND. Unknown actions, scope mismatches and unknown scopes default-deny.

The following remain non-delegable to JARVIS and agents: spending, contracts, hiring, production deployment, legal/IP/ownership changes, out-of-scope sensitive-data access, payments, withdrawals, custody, live trading, token issuance/allocation and authority changes. XP, rank, Academy credentials, council votes and seniority do not grant permissions.

The read-only mandate projection is available at `GET /api/owner/jarvis/authority`, behind the authenticated FGT Owner session. No execution or delegation-administration endpoint is provided. Checks are recorded in the existing EventLedger and a local append-only audit table. This is code-level preparation, not production activation or independent security acceptance.

The W2.1 regression suite is authored but NOT EXECUTED. Exact-action approvals remain a separate W2.4 package and cannot override the reserved-action boundary.


## Founder Direct Line delivery and replay semantics (W2.3)

The existing coordination database is the single durable message store. A message ID is bound to a canonical SHA-256 payload digest; an identical retry is idempotent and a changed payload/destination under the same ID is rejected. Delivery states are QUEUED, DELIVERED (authenticated recipient inbox retrieval) and ACKNOWLEDGED (explicit recipient action). State transitions and metadata-only EventLedger events are committed together.

Mission Control's Owner inbox, thread, send, acknowledge and explicit process routes remain in-app only. No email, push, SMS, chat provider or external notification is enabled. Delivery is not approval to execute an action.


## Exact-action approvals (W2.4)

The existing PolicyEngine approval table is extended in place. An approval requires a verified FGT Owner session and binds canonical action identity, full argument digest, target, scope, optional decimal amount/quantity ceilings, expiry, one-time nonce, approver identity and approver session nonce. Authorization requires the exact approval reference and nonce, matching action digest/target/scope, a current non-revoked approver session, a valid active capability grant and unconsumed approval. Consumption and audit are transactionally serialized.

The legacy owner_id-string approval entry point is disabled. FGT-reserved financial, production, custody, token, legal, ownership, payment and authority actions cannot be approved. W2.4 does not enable financial or production operations. Tests are authored but NOT EXECUTED.


## Capability administration hardening (W2.4)

Capability grants and revocations now require a verified OwnerSessionAuthority session. The former caller-supplied `actor_id` / `owner_id` string APIs for grant, revoke and approval are disabled. Grant/revoke/approval records are linked to the existing EventLedger when configured. No agent rank, XP, Academy credential or council resolution can administer capabilities.

 
## WI 3.0 operating contract reconciliation — 2026-11-29

JARVIS remains the Founder-facing Chief of Staff / Executive Intelligence principal. FGT remains the constitutional Owner; WI remains Global Director and institution-wide strategic director. These identities are complementary and must not become competing authorities.

The existing code path includes ExecutiveAuthority, the read-only mandate projection, Owner-authenticated Founder Direct Line routes and an explicit one-message Owner-to-agent processing bridge. It does not provide a permanently connected daemon, voice service, continuous polling or complete autonomous MissionContract compiler. A prepared RuntimeHost is not an active worker or connected provider.

CoordinationFabric, AgentMailbox and the mission/task scheduler remain three separate planes:
- CoordinationFabric carries authenticated institutional messages, handoffs, objections and decision requests.
- AgentMailbox provides durable recipient inbox, claim/acknowledge, expiry, retry and correlated replies.
- MissionStore/TaskScheduler owns the durable mission/task state, dependency and execution lifecycle.

Do not create a duplicate internal chat store. All message and task activity should correlate back to a Founder request/mission ID, while EventLedger keeps audit metadata rather than sensitive message bodies.

The next JARVIS implementation should compile FGT intent into a typed MissionContract, AssignmentPlan, ContextManifest and DAG; show a digest-bound preview; dispatch through the existing Owner-authenticated MissionPlanDispatcher only under the existing approval contract; monitor persisted worker/task/artifact/review evidence; and report uncertainty and unresolved objections. It must not infer approval from chat, email or Telegram.

Telegram and email are future optional outbound alert/report adapters. They remain disabled by default, must use secrets configured on the trusted host, exact recipient allowlists, signed/replay-protected webhooks, redaction, rate limits and retention rules. Inbound messages are untrusted proposals, never Owner-session issuance or T4 authorization.

See WI_JARVIS_EXECUTIVE_OPERATING_CONTRACT_2026-11-29.md and WI_3_0_MASTER_ACTIVATION_AND_EVOLUTION_PLAN_2026-11-29.md. This section does not close W2 acceptance controls.
