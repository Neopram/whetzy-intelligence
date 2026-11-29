# Mission Control Authorization Audit Errata — 2026-11-26

**Purpose:** reconcile Batch 17 findings against the exact implementation and test snapshot used by the route inventory.
**Implementation baseline:** feature/master-continuation-execution-program, SHA 04554478208b1ef76ea1ebb338fae092082c4ae6.
**Audit branch:** audit/wi-code-reality-and-closure-plan.
**Mode:** read-only source/test verification. No implementation, policy, configuration, or test files changed by this erratum.

## 1. Correction to Batch 17 P0 conclusions

The earlier statement that the sensitive GET routes below are reachable without Owner authentication is **not supported by the inspected source at the pinned baseline**:

- /api/whetzy/*; /api/institution/*; /api/operations/*; /api/research/*; /api/runtime/*
- /api/coordination/summary; /api/academy/competency-audit; /api/learning/summary; /api/wallet/readiness
- /api/office-layout; /api/presence; /api/events; /api/agents; /api/tasks; /api/missions
- /api/agents/{id}/events

Evidence in src/wi/mission_control.py:
1. do_GET constructs owner_only_paths and an owner_only predicate before dispatching these route handlers.
2. The predicate covers the listed exact paths, the sensitive /api/agents/{id}/events pattern, and the Whetzy/institution/operations/research/runtime prefixes.
3. The guard calls _owner_principal(); absent/invalid bearer credentials receive HTTP 401 and a non-OWNER principal receives HTTP 403.
4. The full /api/events response is therefore behind the Owner guard at this baseline. Its payload still requires data minimization review, but unauthenticated disclosure is not demonstrated by the current source.

Evidence in tests/test_mission_control.py:
- test_sensitive_read_apis_require_owner_and_deny_agent_principals enumerates 23 sensitive paths.
- For each path it asserts unauthenticated 401, authenticated Agent 403, and Owner 200.
- The list explicitly includes /api/events, /api/agents, /api/tasks, /api/missions, /api/coordination/summary, and protected runtime projections.

**Disposition:** withdraw the Batch 17 claim that these paths are currently unauthenticated at the pinned SHA. Reclassify the finding from confirmed P0 authorization bypass to **authorization implementation present; execution evidence pending**. The test is authored, not executed. Do not mark the control PASS until it runs on the exact candidate SHA.

## 2. Public-local health route

GET /api/health is intentionally outside the Owner-only set. Its response is a limited operational readiness projection: service/status, Owner mutation policy, event count/history-chain validity, runtime state and external connector state. Retain it only after an explicit field allowlist review and regression tests that reject identifiers, raw event payloads, secrets, task errors, approval references and business records.

## 3. Remaining route-audit work (not closed by this erratum)

The route inventory records 198 unique method + path-pattern pairs (113 GET, 85 POST). This erratum verifies the sensitive GET guard and its shared contract test; it does **not** prove the full route surface is correct.

Still required:
1. Build the 198-row contract matrix: method, exact/prefix match, auth role, capability, compartment/data class, request/response schema, UI consumer, test method, audit event, idempotency, rate/body limits and failure mapping.
2. Map all 83 patterns without a matching literal in tests/test_mission_control.py to indirect tests, or author explicit contract tests, or mark them intentionally unavailable/obsolete.
3. Inspect each POST branch for absent/null/malformed/cross-origin Origin behavior, role/capability enforcement, permission-vs-validation mapping, exception sanitization, correlation IDs, replay/idempotency and persistence.
4. Verify route-prefix ordering and unknown-path behavior, including encoded path segments and trailing-slash variants.
5. Execute the targeted contract test and full suite on a pinned SHA. No execution or pass is claimed here.

## 4. Audit record correction

Update downstream summaries so they do not repeat the false claim that /api/events, /api/agents, /api/tasks, /api/missions, /api/presence, /api/runtime/runs, or the listed business/research GET projections are currently unauthenticated. Preserve the broader principle: loopback is not authentication; application-level authorization is required and is implemented for these inspected routes.

**Status:** source/test reconciliation complete for the listed GET guard; runtime verification and complete route contract closure remain pending.