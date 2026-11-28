# WI Founder Identity Authority & Compatibility Audit — Batch 27

**Date:** 2026-11-26  
**Implementation baseline:** PR #14 current head `86fca893d36f2a84c0b6bba717131b3869720fbf`  
**Inspected files:** `src/wi/owner_auth.py`, `src/wi/mission_control.py`, `src/wi/runtime_host.py`, `src/wi/coordination.py`, `tests/test_mission_control.py`, `tests/test_owner_auth.py`  
**Mode:** static source and test inspection; no tests executed.

## 1. Finding

WI currently contains both a canonical Founder identity model (FGT) and a legacy/local Owner identity model (`owner`). This appears to be a compatibility transition rather than a single isolated typo. It is not safe to globally replace one string without first classifying every route, session, database row and test fixture.

## 2. Source-confirmed identity paths

### 2.1 Canonical Owner session authority

- `OwnerSessionAuthority.__init__` defaults `owner_id="FGT"`.
- RuntimeHost reads `WI_OWNER_ID` with default FGT and calls `validate_runtime_owner_identity`.
- That preflight rejects any configured owner other than FGT and requires the Owner session authority identity to match.
- RuntimeHost constructs SuccessionRegistry, MissionStore, scheduler and policy services with this canonical owner ID.
- Selected executive, financial, token and Whetzy governance services are instantiated only when the Owner authority is available and the identity is FGT.
- Tests for OwnerSessionAuthority explicitly exercise FGT issuance, verification, restart continuity and mismatched identity rejection.

### 2.2 Legacy token fallback

- `verify_owner_token` returns actor ID from `WI_OWNER_ID`, defaulting to `owner`.
- Mission Control's `verify_principal` first tries the attached OwnerSessionAuthority. If that verification raises, it falls back to `verify_owner_token`.
- Several Mission Control handlers explicitly require role OWNER and actor_id FGT, while older handlers and legacy tests still operate with `owner`.
- `tests/test_mission_control.py` has fixtures that instantiate OwnerSessionAuthority with owner_id=`owner` for legacy test cases and a separate FGT authority for newer constitutional paths. It also explicitly sets `WI_OWNER_ID=owner` in compatibility tests.
- This is evidence of two active identity regimes in the code/test surface, not evidence that all routes are already migrated to FGT.

### 2.3 Coordination identity defaults

- CoordinationFabric constructor defaults `owner_id="owner"`.
- Mission Control creates a separate CoordinationFabric with `WI_OWNER_ID` defaulting to `owner`.
- RuntimeHost's canonical preflight defaults `WI_OWNER_ID` to FGT, but the inspected RuntimeHost does not construct CoordinationFabric.
- The effective coordination owner therefore depends on which Mission Control startup environment and Owner session authority are supplied.

## 3. Risk and disposition

**Priority: P1 identity consistency / P0 if a privileged route accepts the legacy fallback as equivalent to constitutional FGT authority.**

Risks:
- a client or deployment may unintentionally run a legacy identity regime while expecting FGT constitutional controls;
- different subsystems may write ledger events under different Owner IDs;
- route guards that require FGT may reject a legacy-authenticated principal while older routes continue accepting owner;
- CoordinationFabric may consider `owner` the special Owner recipient while the authenticated Owner principal is FGT, creating delivery/routing inconsistencies;
- an unreviewed global string replacement could break existing audit trails, tests, sessions or persisted ownership records.

No evidence in this batch proves an exploitable privilege escalation. The issue is an authority-model consistency and migration concern requiring explicit compatibility policy.

## 4. Required closure

1. Publish one Owner identity migration matrix covering: OwnerSessionAuthority, legacy token fallback, all Mission Control routes, RuntimeHost, CoordinationFabric, LearningMemory and every service constructor receiving owner_id.
2. Classify each route as:
   - constitutional FGT-only;
   - explicitly legacy-compatible during a bounded migration window;
   - non-Owner agent/public-local.
3. Remove implicit fallback from FGT-only routes. If legacy tokens remain necessary, make legacy acceptance an explicit route policy, not a generic fallback after any OwnerSessionAuthority failure.
4. Ensure an invalid/expired FGT session does not silently downgrade into a legacy `owner` identity.
5. Establish one canonical runtime Owner identity and pass it to CoordinationFabric and all services; no independent defaults.
6. Add startup preflight that checks all instantiated Owner-scoped services expose the same owner ID.
7. Design a migration for historical actor IDs, ownership rows and persisted sessions. Do not rewrite ledger history; append migration events with provenance.
8. Keep tests for legitimate legacy routes while adding negative tests proving legacy tokens cannot enter FGT-only endpoints.

## 5. Acceptance tests (authored requirements, not executed)

- Valid FGT session reaches FGT-only route.
- Legacy `owner` token is denied at every FGT-only route, even when FGT session is expired or malformed.
- Legacy compatibility route accepts `owner` only when explicitly configured and records legacy authority mode.
- RuntimeHost refuses startup if OwnerSessionAuthority, WI_OWNER_ID, CoordinationFabric and any Owner-scoped registry disagree.
- Agent cannot impersonate FGT or legacy owner by supplying actor_id in request JSON.
- Owner coordination messages address the canonical FGT principal.
- Existing historical ledger events retain original actor IDs; migration is append-only.
- No silent session downgrade and no mixed-owner service graph.

## 6. Status and non-claims

- Static inspection only. No tests/CI or live server startup was run.
- No code, environment variable, session, database row or ledger history changed.
- No claim that the identity transition is complete or that a vulnerability has been exploited.
- No capability accepted; no merge/deployment/provider activation or Whetzy access.

## 7. Next action

Finish the route-by-route authority matrix for all Mission Control handlers, then align startup composition and migration policy in a dedicated W1 implementation package. Preserve the legacy tests until the compatibility contract and migration are explicit.
