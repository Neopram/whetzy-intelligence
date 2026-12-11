# Privileged service API migration — OwnerChannel and CouncilGovernance

**Status:** migration guidance for AXIOM-042 through AXIOM-045  
**Scope:** internal WI service callers only

## Contract change

Protected methods now require a live signed session token in addition to the actor identifier. The identifier is checked against the cryptographically verified principal; it is not proof of identity.

The RuntimeHost composition root creates these services and injects a private request-scoped authorizer:

- `host["owner_channel"]`
- `host["council_governance"]`

The authorizer itself is deliberately not exposed in the host service registry.

## OwnerChannel calls

Agent-side operations must use the current runtime session token for that exact agent:

- `send_to_owner(..., sender_id=agent_id, session_token=agent_session_token)`
- `list_for_agent(requester_id=agent_id, session_token=agent_session_token)`
- `acknowledge_for_agent(message_id=..., actor_id=agent_id, session_token=agent_session_token)`

Owner-side operations must use the current OwnerSessionAuthority token:

- `send_from_owner(..., session_token=owner_session_token)`
- `list_for_owner(requester_id="FGT", session_token=owner_session_token)`
- `acknowledge(message_id=..., actor_id="FGT", session_token=owner_session_token)`

Do not pass the bootstrap bearer credential to these methods. Exchange it at the trusted host boundary for a short-lived OwnerSessionAuthority session, then pass the session token only to the internal service call. Never log or persist the token.

## CouncilGovernance calls

Owner session required for:

- `provision_permanent_seats(actor_id="FGT", session_token=owner_session_token)`
- `add_member(..., actor_id="FGT", session_token=owner_session_token)`
- `remove_member(..., actor_id="FGT", session_token=owner_session_token)`
- `propose_director_challenge(..., actor_id="FGT", session_token=owner_session_token)`
- `ratify_director(..., owner_id="FGT", session_token=owner_session_token)`
- `council_result(..., requester_id="FGT", session_token=owner_session_token)`

Agent session required for:

- `vote(..., voter_id=agent_id, session_token=agent_session_token)`

Voting additionally requires active voting membership in the selected council, C4 clearance, and explicit `COUNCIL-SECRET` compartment membership.

## Non-negotiable invariants

1. OwnerSessionAuthority, Runtime SessionAuthority, both services and EventLedger resolve to the same canonical SQLite file.
2. Session verification runs on the exact active transaction connection used by the protected operation.
3. Domain mutation and EventLedger append commit or roll back together.
4. Unknown actions and missing authorities deny by default.
5. The event ledger stores actor attribution and bounded metadata, never session tokens or message bodies. Owner-channel subject text is represented by a SHA-256 digest.
6. Existing separate-database call sites and calls without `session_token` are intentionally incompatible. Migrate them; do not add a compatibility bypass.

## Verification

The new tests and static CI inventory are evidence scaffolding only until they execute successfully on the exact candidate SHA and receive independent review.

## RuntimeHost public projection boundary

`build_runtime_host()` returns a trusted in-process composition registry, not an API response.
It contains owner and runtime session authorities, a session issuer, live agent bearer
tokens, service instances and internal adapters. Do not return it from an HTTP handler,
serialize it, or pass it to generic response encoders.

`project_runtime_host_public_status(host)` is the allowlisted status projection for
adapters that need to expose coarse readiness. It returns only a schema version,
the host lifecycle status and four boolean readiness flags. Unknown lifecycle states
and missing or non-boolean readiness values fail closed. It intentionally excludes
owner identity, agent identifiers, authorities, issuers, bearer tokens, service
objects, filesystem paths and provider credentials.

This projection is not an authentication mechanism and does not make an otherwise
untrusted endpoint safe. Every HTTP adapter must still authenticate and authorize the
caller before invoking it, and must return only the projected DTO rather than the
original host mapping.
