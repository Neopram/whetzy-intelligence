# PromptOps Trusted Host Adapter — Run 001

**Date:** 2026-12-18  
**Branch:** `promptops/trusted-host-adapter-2026-12-18`  
**Base:** `promptops/engine-foundation-2026-12-18` at `347175aa99011dc5e507a411d1c0e24c2a68e243`  
**Status:** IMPLEMENTED / TEST_AUTHORED / STATIC_GATE_PENDING / REVIEW_REQUIRED

## Objective

Implement the first trusted-host facade for the PromptOps registry while preserving Owner authentication, repository provenance, append-only audit and the existing disabled activation boundary.

## Changes

- Added `PromptOpsHostAdapter` and the trusted `RepositoryObservation` / locked-inspector contract.
- Reused `OwnerSessionAuthority`; no new identity provider, secret, credential or database was introduced.
- Added same-transaction Owner-session verification to all four PromptOps registry write methods.
- Required the Owner session authority and PromptOps registry to share the EventLedger database.
- Bound context capture to the configured WI repository root, trusted clean/locked checkout observation and immutable host source allowlist.
- Added regression tests and a static AST boundary validator; wired the validator into static CI.
- Documented the trusted-host contract, limits and next handoff.

## Explicit non-goals

No concrete Git inspector, HTTP route, API dependency injection, runtime/agent integration, prompt evaluator, independent reviewer identity, approval endpoint, activation, rollback controller, automatic polling, mid-run replacement, deployment, merge or change to `main`.

## Verification

- Behavioral tests: AUTHORED; NOT RUN.
- Static source validator: CI pending at the exact final branch SHA.
- Python compile/static CI: pending exact final branch SHA.
- Independent security review: REQUIRED.
- No tests were intentionally run as part of this authoring step.
