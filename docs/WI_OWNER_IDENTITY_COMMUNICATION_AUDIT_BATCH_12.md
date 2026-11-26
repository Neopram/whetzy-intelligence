# WI Owner Identity, Key Rotation and Communication Security Audit — Batch 12

**Date:** 2026-11-26  
**Code baseline:** PR #14 implementation branch at `src/wi/owner_auth.py` SHA `04554478208b1ef76ea1ebb338fae092082c4ae6`  
**Scope:** Owner/Agent sessions, runtime key rotation, process-manager adapters, DPAPI, OwnerChannel and CoordinationFabric.

## 1. Owner authentication foundation

`src/wi/owner_auth.py` implements:
- static bootstrap bearer `WI_OWNER_ACCESS_TOKEN` with minimum 32 characters and constant-time comparison;
- short-lived Owner HMAC sessions, default 900 seconds, bounded 60–3600 seconds;
- durable session nonce records, expiry checks, revocation and key-fingerprint checks;
- one-time bootstrap exchange through `issue_from_bootstrap`;
- Owner session revocation and a direct `OwnerSessionAuthority.rotate_secret` method that invalidates all active Owner sessions and updates the signing-key fingerprint.

This is appropriate for a local trusted-host prototype. It is not MFA/SSO, hardware-backed authentication or production identity management. The bootstrap bearer is a long-lived environment secret until the Owner rotates it outside the application.

## 2. AUTH-01 — Owner identity defaults are inconsistent across startup layers

- `verify_owner_token` defaults `WI_OWNER_ID` to `owner`.
- Mission Control's bootstrap/OwnerSessionAuthority uses `WI_OWNER_ID` default `owner`.
- RuntimeHost requires the canonical configured identity `FGT`.
- OwnerSessionAuthority's direct constructor defaults to `FGT`.
- JARVIS runbook describes FGT; older Owner Activation Runbook says `owner`.

**Reality:** a consistent explicit `WI_OWNER_ID=FGT` makes the runtime path align; default startup examples do not. This is already tracked as RT-01.

**Closure:** make FGT the single documented and preferably code-level default for all new runtime startup, bootstrap verification, OwnerChannel, coordination, OwnerSessionAuthority and RuntimeHost. Add a preflight that reports every constructed service's owner_id and refuses mixed identities before serving requests. Preserve explicit migration for existing databases created under `owner`; never silently relabel old records.

## 3. Key rotation: implemented coordinator, disabled by default

### Implemented
- `RuntimeKeyRotationCoordinator` is constructed in RuntimeHost and exposed through FGT-authenticated Mission Control routes `/api/owner/runtime/rotate-key` and `/api/owner/runtime/retry-key-restart`.
- It requires an Owner session, single-use operation ID, staged secret version, activation, runtime-session secret rotation/revocation, append-only status events and a bounded restart request.
- It records only opaque secret-version references, not key bytes.
- `WindowsDPAPISecretManager` supports explicit initial provisioning, staging, activation, rollback and status, storing ciphertext-only version material under the current Windows user profile.
- `WindowsServiceProcessManager` and `SystemdProcessManager` provide allowlisted service status/restart operations with bounded timeouts and sanitized reason codes.

### Not active by default
- RuntimeHost accepts optional `secret_manager_adapter` and `process_manager_adapter` injection.
- Mission Control does not inject either adapter at startup.
- Therefore the coordinator is present but `configured=false` in the default path; key rotation routes return unavailable until trusted adapters are supplied.
- No service installation/autostart or automatic process manager is enabled by RuntimeHost.

**Closure:** document a supported Owner provisioning path, configure DPAPI and Windows SCM explicitly on the target Windows host, verify the exact service identity/path, test stop/restart/recovery and prove that the new runtime key is active after restart. Keep rotation disabled if any prerequisite is missing.

## 4. AUTH-02 — Owner signing-key rotation is not integrated into the runtime-key coordinator

`OwnerSessionAuthority.rotate_secret(new_secret)` exists and revokes all active Owner sessions while updating its key fingerprint. The `RuntimeKeyRotationCoordinator` rotates `runtime_sessions` only; it does not rotate the OwnerSessionAuthority signing key or the bootstrap bearer `WI_OWNER_ACCESS_TOKEN`. No Mission Control route calls `owner_sessions.rotate_secret`.

**Reality:** runtime/Agent session key rotation and Owner signing-key/bootstrap rotation are separate lifecycles. The current `/api/owner/runtime/rotate-key` endpoint must not be described as rotating all WI identity secrets.

**Closure:** define separate Owner key/bootstrap rotation procedure, with two-person or out-of-band recovery if required, invalidate old Owner sessions, update fingerprint safely, rotate bootstrap bearer, verify rollback and prevent lockout. Keep it separate from Agent runtime key rotation.

## 5. AUTH-03 — Process-manager adapters are implemented but executable path and service identity need deployment hardening

- Windows adapter uses `sc.exe stop/query/start` for a service name matching a strict regex.
- Linux adapter uses `systemctl show/restart` for a service name matching a strict regex.
- Both accept an injected executable string; it is only checked for non-empty text, not pinned to the trusted OS binary path or signature.
- No service binary path/hash/signature verification is performed by these adapters.
- No service is installed by the code.

**Closure:** use a trusted absolute path to the OS service-control binary or an immutable allowlisted executable; validate service installation identity, executable path, service account, startup mode and binary signature as part of deployment preflight. Keep adapter injection Owner-only.

## 6. AUTH-04 — DPAPI is current-user-bound and has not been validated on the target Windows host

- DPAPI uses current-user scope and UI-forbidden protection.
- Secret store is ciphertext-only and atomic-write via temp file + replace.
- The store is not portable across Windows user profiles/machines.
- Test suite includes a real DPAPI round-trip guarded by Windows platform check; on non-Windows it skips the round-trip and exercises a test cipher for secret-manager logic.
- No actual target-Windows execution evidence was obtained.

**Closure:** run the DPAPI round-trip and key rotation tests on the target Windows account/profile; test ACLs, backup/restore under same identity, user-profile loss, corrupted store, rollback and recovery. Do not claim portable backup or disaster recovery from DPAPI alone.

## 7. COMM-01 — OwnerChannel is a local primitive, not wired to Mission Control

`src/wi/owner_channel.py` implements local two-way messages and acknowledgements, but:
- RuntimeHost does not construct it;
- Mission Control does not expose it;
- current local messaging is instead `CoordinationFabric` + `OwnerCoordinationBridge`;
- service methods accept raw `sender_id`/`actor_id` strings and rely on a future API wrapper for authentication;
- message bodies are stored as plaintext SQLite TEXT;
- body/subject/evidence sizes are not bounded in the service itself;
- message row changes and ledger appends are separate transactions, so a failed ledger append can leave a message/ack state without its expected event.

**Closure:** either mark OwnerChannel legacy/unwired or integrate it only through a session-authenticated façade. If retained, encrypt bodies at rest, impose size/retention limits, bind DB state and event append transactionally, and prevent raw actor IDs from becoming a network API.

## 8. COMM-02 — CoordinationFabric is integrated, authenticated and compartment-aware, but message bodies are plaintext and retention is not enforced

`src/wi/coordination.py` is integrated into Mission Control and has strong controls:
- injected token verifier and registered agent directory;
- Owner/Deputy global routing; Agent routing restricted by compartment intersection or explicit cross-department permission;
- bounded IDs, subject/body length, evidence refs, message types and priorities;
- replay protection using payload digest and message ID;
- atomic message + ledger append transaction;
- inbox delivery and acknowledgement are transactionally recorded;
- thread reads filter sender/recipient against the caller's reachable compartments;
- ledger stores metadata/digest only, not body.

Remaining gaps:
- `body`, `subject` and `evidence_json` are stored in plaintext SQLite.
- `retention_days` is validated and reported by summary but no purge/retention worker is implemented.
- `summary()` has no token parameter and is exposed as a public-local aggregate route.
- OwnerCoordinationBridge has an in-process lock but no durable cross-process processing lease; a crash between model generation and reply send can cause repeated generation on retry.
- The deterministic reply ID prevents duplicate successful sends, but different regenerated reply content for the same ID is rejected as a replay conflict; the bridge catches SQLite integrity errors, not every content-conflict exception.

**Closure:**
1. encrypt body and evidence references using the same proven artifact/message encryption provider;
2. implement retention/purge with legal hold and append-only deletion evidence;
3. keep only aggregate non-sensitive counts public; Owner-gate detailed summary/thread data;
4. add a durable PROCESSING lease and persisted generation artifact keyed by original message ID;
5. reconcile retries and content-digest conflicts without a second model call;
6. add multi-process concurrency, crash-after-generation, audit failure, retention and restore tests.

## 9. COMM-03 — Owner coordination is not 24/7 autonomous delivery

The OwnerCoordinationBridge is explicitly invoked by FGT for one message, generates a one-shot reply under the enabled agent's session and returns the reply/artifact reference. It does not poll, schedule itself, send email/push or guarantee delivery. This is aligned with `WI_TREASURY_AND_OWNER_COMMUNICATION.md` which calls 24/7 availability an architectural objective, not a guarantee.

**Closure:** retain the current explicit Owner invocation until a separately approved notification/worker design has durable leases, quotas, quiet hours, delivery receipts, retry policy and external-provider authorization.

## 10. Status

- Owner HMAC sessions: `IMPLEMENTED_FOUNDATION` (no MFA/SSO)
- Bootstrap bearer: `IMPLEMENTED_LOCAL_TRUST_BOUNDARY`
- Runtime key rotation: `IMPLEMENTED_BUT_ADAPTERS_DISABLED_BY_DEFAULT`
- Owner signing-key rotation: `METHOD_EXISTS_NOT_INTEGRATED`
- Windows DPAPI: `IMPLEMENTED_PLATFORM_ADAPTER_NOT_TESTED_ON_TARGET_HOST`
- Windows/Linux process-manager adapters: `IMPLEMENTED_NOT_INSTALLED_OR_INJECTED_BY_DEFAULT`
- OwnerChannel: `LOCAL_PRIMITIVE_NOT_WIRED`
- CoordinationFabric: `INTEGRATED_LOCAL_AUTHENTICATED_BUT_UNENCRYPTED`
- Coordination retention: `CONFIGURED_VALUE_NOT_ENFORCED`
- 24/7 external notifications: `NOT_CONNECTED`

No secret, service, key, credential or notification channel was activated in this audit.

## 8.1 COMM-04 — Same-compartment agents can read threads they did not participate in

`CoordinationFabric.thread` builds an `allowed` set containing the caller, Owner and every agent the caller can reach through compartment overlap. It returns a message when both sender and recipient are in that allowed set. Therefore an agent can read a thread between two other agents if both are in a compartment reachable by the caller, even when the caller is neither sender nor recipient.

The existing `test_thread_scoped_by_compartment` proves that a finance agent cannot read a core-only thread; it does not test a third core agent reading a thread between two other core agents.

**Reality:** the implementation treats compartment membership as shared thread visibility, not merely permission to address/send to another agent. That may be intended for transparent departmental collaboration, but it is broader than participant-only need-to-know.

**Closure:** FGT must choose and document one policy:
- shared-compartment visibility, with explicit classification that all messages in the compartment are readable by every active member; or
- participant-only visibility by default, with explicit Owner/Deputy or thread-level delegation for oversight.
Add a three-agent same-compartment test, a cross-compartment test, and a test for a temporary compartment grant expiring/revoking. Do not rely on the current two-agent test as proof of need-to-know.
