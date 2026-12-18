# PromptOps Trusted Host Adapter — v1

**Status:** IMPLEMENTED / TEST_AUTHORED / STATIC_GATE_PENDING / INDEPENDENT_REVIEW_REQUIRED  
**Date:** 2026-12-18  
**Scope:** bounded Owner-authenticated persistence facade; no autonomous prompt lifecycle.

## Purpose

This layer connects the bounded PromptOps registry to a trusted application host without making the registry itself an HTTP or agent authorization boundary. It reuses the repository's existing `OwnerSessionAuthority`, `PromptOpsRegistry` and `EventLedger`; it creates no second identity store and no new database.

## Trusted inputs

The host constructs `PromptOpsHostAdapter` with:

- the canonical WI repository checkout root;
- the existing registry and Owner session authority, which must resolve to the same SQLite file;
- a host-owned source allowlist;
- a trusted repository inspector.

The inspector must implement `locked_observation()` as a context manager. It must yield an immutable `RepositoryObservation` for exactly the configured checkout, including repository slug, branch, full HEAD SHA, root and a clean-worktree assertion. The lock or immutable-checkout guarantee must remain in force until the context manager exits. The adapter keeps that lock while it reads and hashes the allowlisted files and commits the snapshot plus its EventLedger event.

The inspector is an explicit host integration point, not an implementation provided here. It must not accept repository, branch, SHA, root or cleanliness claims from a request, an agent or prompt content. A dirty checkout, different repository, different root or non-locked observation is rejected.

## Identity and transaction boundary

The adapter accepts an Owner session token, not an actor ID. It derives the audit actor from the verified session. The registry then verifies that same token again after `BEGIN IMMEDIATE`, using the exact SQLite connection that writes the PromptOps record and EventLedger event. The session authority and registry are required to use one database.

This second verification is deliberate: it fences a session revocation that occurs between the adapter's initial identity lookup and its persistence operation. If the session has expired, been revoked or was signed by a stale key, the domain record and ledger event are not written.

The lower-level `PromptOpsRegistry` retains its existing attribution-only mode for trusted internal callers and existing tests. Actor strings alone are not authentication. A host/API/agent must expose the adapter facade, never the registry's direct write methods.

## Exposed operations

| Operation | Behavior |
|---|---|
| `capture_context` | Read only requested files from the host allowlist, pin their content hashes and trusted repository observation, then persist an append-only context record and audit event. |
| `pin_effective_bundle` | Validate and persist a complete effective prompt bundle bound to a stored context snapshot and exact source hashes. This is a pin, not activation. |
| `submit_change_proposal` | Derive `created_by` from the Owner session, validate a persistent prompt proposal and store it as `PROPOSED`. |

There is no method to issue Owner sessions, evaluate a proposal, approve a proposal, activate a prompt, roll back a live prompt, replace a prompt mid-run, execute a tool or dispatch an agent. The adapter does not poll repositories or refresh context automatically.

## Data minimization and limitations

- The allowlist is configured by the host at construction; a request can select entries but cannot add paths.
- The existing snapshot builder rejects traversal, symlinks, non-UTF-8 files, blocked private/secret path segments and oversized content.
- Secret detection is heuristic, not complete DLP; the allowlist must remain narrow and must not include credentials, private data, runtime databases or unreviewed user uploads.
- The trusted inspector's clean/locked assertion is a host contract. This change does not ship a Git implementation, repository watcher, HTTP route, dependency-injection setup or runtime integration.
- Prompt proposals created under the Owner identity cannot be evaluated by that same identity; the registry already rejects self-evaluation. A separately authenticated reviewer/evaluation host boundary remains future work.
- The host adapter does not establish that a prompt change is safe merely because proposal booleans claim that authority and permissions do not change. Independent review must inspect the actual diff.

## Verification boundary

Eight focused host-adapter regression tests are authored. They cover Owner identity derivation, invalid sessions, allowlist enforcement, same-transaction revocation fencing, database co-location, repository identity, bundle pinning without activation and actor spoofing. They have **not** been executed.

The static CI gate parses Python source/test modules and checks the authorization wiring. A static pass is not behavioral verification or independent security review. Do not mark this component VERIFIED or expose it to network/agent callers until the trusted inspector and host integration are independently reviewed and the applicable behavioral suite is authorized and passes.
