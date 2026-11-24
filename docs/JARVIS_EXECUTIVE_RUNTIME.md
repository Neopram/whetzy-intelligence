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

All message bodies remain in the local coordination database. The append-only ledger receives metadata, not message bodies or credentials. No email, push, SMS or external notification is sent.

## Operational boundaries

- Mission Control remains bound to loopback; do not expose it to a LAN or public interface.
- Runtime status is telemetry, not proof that model workers are active.
- The executive summary reports persisted counts and ledger-chain inspection; it does not claim agents are online.
- Owner actions remain subject to the coordination fabric's identity and compartment checks.
- Token issuance is a local authenticated exchange; there is no unauthenticated token-minting endpoint.
- Tests are authored but not executed under the current owner instruction to defer local verification until the implementation waves are complete.
- This is not a production security certification or a deployed JARVIS service.
