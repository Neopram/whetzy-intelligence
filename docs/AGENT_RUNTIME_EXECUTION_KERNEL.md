# WI Agent Runtime Execution Kernel

This module is the first executable bridge between the durable task scheduler, authenticated specialist identities, evidence-gated model selection, exact-scope tool policy, immutable artifacts and independent review.

## Execution lifecycle
1. A trusted host issues a short-lived HMAC session to a pre-registered, enabled agent identity.
2. The agent can claim only tasks assigned to its identity.
3. Department and skill assignment are checked before model invocation.
4. ModelGateway selects only an enabled, available, zero-cost, terms-verified model with remaining quota, compatible data class, sufficient context and held-out benchmark evidence.
5. A configured provider adapter generates a result. Missing model or adapter fails closed; there is no paid fallback.
6. Output is stored in a content-addressed local artifact store and the task enters AWAITING_REVIEW.
7. A different authenticated principal with audit/independent-review skill accepts or rejects the output. Rejection is retried only within the task's existing attempt budget.
8. Events and artifact hashes are recorded in the append-only ledger.

## Boundaries
- No shell, arbitrary code execution, browser, network, repository-write, Whetzy-production, posting or trading tool is registered by default.
- Every tool adapter must be registered by the trusted host and separately authorized by an exact-scope Owner capability grant.
- No credentials or raw prompts are stored in the event ledger.
- Model catalog is disabled/empty by default. No eligible model means no execution.
- HMAC signing secret must be injected by the host secret manager/environment and never committed.
- RuntimeHost injects EncryptedArtifactVault for runtime outputs. Provider-backed encryption must be configured; missing protected storage fails closed. Backup/restore drills, key rotation and target-host recovery remain operational gates.
- This is an executable kernel with injectable adapters, not a live deployed multi-agent service. No model provider or agent has been activated.


## Owner-gated runtime identity administration — 24 November 2026

Added `src/wi/runtime_administration.py` and conditionally provisioned it from the explicit runtime host only when a trusted `OwnerSessionAuthority` is injected.

- Owner sessions, not raw owner IDs, authorize principal and session revocation.
- Agent revocation durably denies new sessions and invalidates existing sessions for that principal.
- Individual session revocation validates the target runtime session before revoking it.
- Each action records a non-secret evidence reference and outcome in the shared event ledger.
- No HTTP route, worker, auto-start, permission grant or financial action is exposed.
- Runtime key rotation is intentionally not exposed through this service until a trusted secret-management and host-rollover adapter exists.
- Regression coverage is authored in `tests/test_runtime_administration.py`; NOT EXECUTED.

This is a runtime identity control foundation, not proof of production key custody or host-level operational security.
