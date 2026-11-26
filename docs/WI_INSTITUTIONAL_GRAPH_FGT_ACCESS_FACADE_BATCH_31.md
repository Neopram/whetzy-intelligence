# WI InstitutionalGraph FGT Access Façade — Batch 31

**Date:** 2026-11-26  
**Implementation PR:** [#14](https://github.com/Neopram/whetzy-intelligence/pull/14)  
**Implementation head inspected:** pending final PR-head refresh after this package  
**Audit PR:** [#23](https://github.com/Neopram/whetzy-intelligence/pull/23)  
**Mode:** bounded trusted-access façade and regression-test authoring. Tests were not executed.

## 1. Change implemented

Following Batch 30, graph node/edge writes and ledger events are atomic, but the raw graph methods still accept caller-supplied actor IDs. This batch adds an explicit Owner-only façade without prematurely granting Agent graph access.

### GRAPH-AUTH-01 — FGT-only authenticated façade

Added `InstitutionalGraphOwnerAccess` to `src/wi/institutional.py`.

The façade:
- requires an injected OwnerSessionAuthority;
- verifies every supplied Owner token through that authority;
- rejects any identity other than canonical `FGT`;
- derives `actor_id` from the verified Owner identity rather than accepting it from the caller;
- exposes only Owner-scoped node creation, edge creation and graph-neighbor reads.

The raw `InstitutionalGraph` remains an internal persistence primitive. The new façade does not claim to implement Agent compartment access.

### GRAPH-AUTH-02 — default-deny for non-FGT principals

A valid Owner session configured for a legacy identity such as `owner` is rejected by this façade. Invalid, expired or revoked sessions are rejected by OwnerSessionAuthority and converted to a permission failure. No caller-supplied role or actor string is trusted.

## 2. Regression test authored

File: `tests/test_institutional.py`

- `test_owner_graph_facade_derives_actor_from_verified_fgt_session` creates a node through an FGT Owner session, checks that the ledger actor is FGT, rejects an invalid token and rejects a valid legacy-owner session.

The existing atomic persistence tests from Batch 30 remain present. None of these tests have been executed.

## 3. Deliberate boundary: no Agent graph reads yet

The current `AgentPrincipal` contract contains departments and skills, not a canonical data-compartment grant list. A department must not be silently treated as a data compartment. The existing profile metadata/clearance registry and coordination directory require a verified source-of-truth and revocation path before they can be used as graph ACL input.

Therefore:
- FGT has a verified global graph path through the new façade.
- Agent graph reads/writes remain unavailable.
- The raw `neighbors` method is not a Mission Control route or agent tool.
- No graph route or RuntimeHost graph service was added in this batch.
- Do not expose raw graph objects through the UI, tools, or an API.

This is a secure partial boundary, not complete graph authorization or Observatory integration.

## 4. Acceptance updates

PR #20 acceptance was extended, without changing any status:
- CAP-13 now requires a verified FGT Owner session and derives actor identity from it for Owner graph access.
- CAP-18 states that the initial graph path is FGT-only; Agent traversal remains blocked until a trusted compartment resolver and edge-plus-endpoint ACL tests exist.

The programme remains `IN_PROGRESS`, with zero accepted capabilities.

## 5. Verification and non-claims

- Static source inspection: performed.
- Owner façade regression test: authored, not executed.
- Graph atomic persistence tests: authored, not executed.
- No RuntimeHost/Mission Control route or Agent graph integration was added.
- No capability accepted, no wave closed, no merge/deployment/provider activation, no financial action and no Whetzy repository access occurred.

## 6. Next bounded work

1. Establish canonical Agent data-compartment grants from a trusted source that supports revocation; do not infer them from department membership.
2. Implement Agent read-only graph traversal that checks principal compartments against both edge compartment and both endpoint compartments.
3. Add negative tests for cross-compartment edges, mixed-compartment endpoints, revoked sessions, missing grants, and caller-supplied actor spoofing.
4. Only then attach the graph facade to the dormant RuntimeHost and add a read-only Mission Control projection.
5. Execute all graph tests on a pinned PR #14 checkout before changing acceptance statuses.
