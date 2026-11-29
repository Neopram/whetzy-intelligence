# WI Owner Session Downgrade Prevention — Batch 32

**Date:** 2026-11-26  
**Implementation PR:** [#14](https://github.com/Neopram/whetzy-intelligence/pull/14)  
**Implementation head inspected:** `c737013f01e3e5d09aad831290ba336fb23e35b7`  
**Audit PR:** [#23](https://github.com/Neopram/whetzy-intelligence/pull/23)  
**Mode:** bounded authentication hardening and regression-test authoring. Tests were not executed.

## 1. Finding

Mission Control had a general principal verifier that:
1. tried `OwnerSessionAuthority.verify(token)`;
2. if that failed, fell back to the long-lived `WI_OWNER_ACCESS_TOKEN` bearer verifier.

A revoked, expired, malformed or stale-key Owner session could therefore be followed by a second authentication regime instead of failing closed. The static bootstrap bearer already has a dedicated exchange endpoint, `POST /api/owner/session`, which calls `OwnerSessionAuthority.issue_from_bootstrap` and returns a short-lived revocable session.

The general verifier should not treat the bootstrap credential as a second way to authenticate every Owner API request when a session authority is configured.

## 2. Change implemented in PR #14

### AUTH-DOWNGRADE-01 — strict session verification

Added `verify_mission_control_principal(token, owner_sessions)` in `src/wi/owner_auth.py`:
- when an OwnerSessionAuthority exists, it verifies the token only through that authority;
- invalid, expired, revoked or stale-key sessions raise the existing OwnerAuthenticationError and do not fall back;
- the long-lived bootstrap bearer is accepted by this helper only when no session authority is configured (legacy/local compatibility mode).

Mission Control's `verify_principal` closure now delegates to this helper. The explicit `POST /api/owner/session` bootstrap exchange remains unchanged and is the normal path for exchanging the bootstrap credential for a revocable session.

When a prepared runtime host is attached, the existing Agent-session fallback remains in `attach_runtime_host`: a token rejected by the Owner authority is checked against the runtime Agent SessionAuthority. This does not reclassify an invalid Owner session as Owner.

### AUTH-DOWNGRADE-02 — regression tests authored

File: `tests/test_owner_auth.py`
- `test_mission_control_does_not_fallback_to_bootstrap_when_sessions_exist`: a valid static bootstrap bearer is rejected by the general verifier while a revocable FGT session is accepted.
- `test_bootstrap_bearer_is_only_a_fallback_without_session_authority`: documents the compatibility behavior when no Owner session authority is configured.

The existing Mission Control bootstrap endpoint test continues to exercise the explicit credential-exchange route. No test was executed.

## 3. Acceptance update

PR #20 CAP-13 now explicitly requires that an invalid/expired/revoked Owner session cannot silently downgrade to the long-lived bootstrap bearer when OwnerSessionAuthority is configured. The bootstrap credential remains confined to the explicit session-exchange endpoint in the normal configured mode.

No capability status changed. The programme remains `IN_PROGRESS`, with zero accepted capabilities.

## 4. Verification and non-claims

- Static source review: performed for OwnerSessionAuthority, Mission Control principal verification, bootstrap route and related tests.
- Regression tests: authored, not executed.
- GitHub Actions workflow-run lookup for exact PR #14 head `c737013f01e3e5d09aad831290ba336fb23e35b7`: empty workflow-run list.
- No local tests, live HTTP test, session replay test, full suite or CI result is claimed.
- No capability accepted, no wave closed, no merge/deployment/provider activation, no financial action and no Whetzy repository access occurred.

## 5. Next bounded work

1. Execute Owner auth and Mission Control tests on a pinned PR #14 checkout.
2. Add an end-to-end HTTP test that proves the static bootstrap bearer is rejected on a protected Owner route after session authority is configured, while the same credential succeeds only at `POST /api/owner/session`.
3. Review every Owner API route for explicit constitutional FGT requirements versus ordinary Owner role requirements.
4. Preserve explicit legacy mode only where no session authority is configured; do not make a failed FGT session silently enter that mode.
