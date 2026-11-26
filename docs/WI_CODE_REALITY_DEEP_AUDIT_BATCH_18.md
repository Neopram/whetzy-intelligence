# WI Code Reality Deep Audit — Batch 18
## Source-confirmed P0/P1 findings and executable closure backlog

**Date:** 2026-11-26  
**Repository:** `Neopram/whetzy-intelligence`  
**Code baseline:** PR #14, branch `feature/master-continuation-execution-program`, SHA `04554478208b1ef76ea1ebb338fae092082c4ae6`  
**Audit branch:** `audit/wi-code-reality-and-closure-plan`  
**Mode:** read-only source/config/test inspection. No runtime, policy or application code changed.  
**Execution status:** no tests were executed in this batch.

## 1. Executive result

The prior batches' highest-impact findings are confirmed against the pinned source and configuration files. This batch establishes direct source-to-test evidence for three independent blockers:

1. Mission Control returns sensitive internal projections before authentication branches.
2. Department-control configuration is structurally inconsistent with the department registry, while its test asserts exact equality.
3. The documented clean-roster bootstrap path conflicts with ProfileStore's current contract in both create and update cases.

The Owner identity default mismatch is also confirmed directly in `owner_auth.py` and the activation runbook. It remains a startup-preflight and migration issue, not permission to change historical identities.

These are static findings. Their runtime impact is strongly implied by the code paths and test contracts, but execution evidence is still absent.

## 2. MC-SEC-01/02/03 — unauthenticated Mission Control GET projections

### Direct source evidence

At the pinned `src/wi/mission_control.py` snapshot:

- `do_GET` performs loopback Host validation, parses the path, and then dispatches numerous GET handlers before the Owner/Agent authorization branches.
- `/api/whetzy/summary` calls `stewardship.summary()` and `/api/whetzy/proposals` calls `stewardship.list(limit=100)` without invoking `_owner_token()`.
- `/api/institution/roadmap`, `/api/institution/departments`, `/api/operations/plans`, `/api/ventures`, `/api/research/summary`, provider readiness, Academy competency audit, wallet readiness and learning summary are similarly returned before principal authentication.
- `/api/runtime/resources`, `/api/runtime/status`, `/api/runtime/runs`, `/api/office-layout`, `/api/agents/{id}/events`, `/api/presence`, `/api/events`, `/api/agents`, `/api/tasks` and `/api/missions` are also handled before the authenticated Owner branches.

The handler checks Host against loopback names. This is a network exposure restriction, not process identity: another local process able to connect to the port can request these endpoints.

### Data exposure confirmed in source

- `GET /api/events` returns the latest 100 ledger events and serializes the complete `e.payload`.
- `GET /api/tasks` returns assignment, department, skill, lease expiry, retry counters and raw `last_error`.
- `GET /api/missions` returns acceptance criteria, approval-required flag and `approval_ref`.
- `GET /api/agents` returns role, department, runtime/profile versions and parsed profile metadata JSON.
- `GET /api/runtime/runs` returns agent/provider/model identifiers and artifact hashes.
- `GET /api/presence` returns agent location, status and mission identifiers derived from ledger events.

### Test contract conflict

`tests/test_mission_control.py::test_agents_endpoint_returns_registered_profile` calls `/api/agents` without a bearer token and expects profile metadata. This test codifies the current unauthenticated behavior rather than the desired confidentiality boundary. It must be replaced with explicit negative/positive authorization tests, not merely supplemented by a test that hides payloads.

### Required closure

1. Require authenticated FGT Owner for full internal projections; define explicit Agent access only where a route is genuinely self-scoped.
2. Keep any intentionally public-local projection separate and schema-allowlisted. No raw ledger payloads, errors, profile metadata, mission acceptance criteria, approval references, internal IDs or provider/model identifiers.
3. Add missing-token 401, wrong-role 403, valid Owner 200, scoped Agent behavior, redaction, malformed input, optional-service-unavailable and generic-error tests.
4. Add same-host multi-process tests to prove loopback does not act as authentication.
5. Update UI behavior for 401/403/503 without silently falling back to an unauthenticated projection.

**Priority:** P0 confidentiality and authorization.

## 3. MC-SEC-04 — Origin and HTTP error semantics

Source inspection confirms:

- POST rejects a supplied cross-origin Origin, but accepts a missing Origin.
- Some handler branches catch `PermissionError` with malformed-input exceptions and return 400, although the semantics should distinguish authenticated-but-forbidden (403) from invalid input (400/422).
- Some error paths return raw exception text. This requires a centralized sanitized error envelope with correlation ID; detailed diagnostic data should remain in protected logs.

Required closure: define browser and non-browser Origin policy explicitly; centralize 401/403/400/422/404/409/503/500 mapping; test absent, null, malformed, same-origin and cross-origin Origin; prevent internal exception leakage.

**Priority:** P1.

## 4. GOV-02 — department registry and audit-control registry mismatch

Direct JSON parsing at the pinned PR #14 SHA produced:

- `config/departments.json`: 22 department IDs.
- `config/department_controls.json`: 15 department-control IDs.

Department IDs absent from the control registry:

- `whetzy-audit`
- `global-audit`
- `knowledge-source`
- `data-science`
- `business-automation`
- `micro-saas`
- `technology-intelligence`
- `security-trust`
- `market-intelligence`
- `academy`

The control registry instead contains the orphan ID `aqil`, which is not a top-level department ID. AQIL is nested as a research lab in the financial department configuration, so its audit treatment needs an explicit rule rather than being treated as an ordinary department by accident.

`tests/test_department_controls.py::test_every_department_has_an_independent_audit_owner_and_backup` asserts exact equality between the department ID set and control registry IDs. Given the above static values, this assertion is expected to fail. It has not been executed in this audit.

### Required closure

1. Decide whether all 22 departments require separate audit controls or whether some inherit a parent control under an explicit, typed rule.
2. Model nested labs such as AQIL as a separate entity kind with a parent department and explicit audit scope, not as an orphan department.
3. Require valid auditor/backup principals, non-self-review, compartment compatibility, reviewer independence and active/eligible status.
4. Add JSON Schema and referential-integrity validation.
5. Keep missing or ambiguous control ownership fail-closed for privileged workflows.

**Priority:** P0 governance integrity.

## 5. RT-01 / W4-01 — Owner identity and profile bootstrap blockers

### Owner identity

At the pinned source:

- `src/wi/owner_auth.py::verify_owner_token` defaults `WI_OWNER_ID` to `owner`.
- `OwnerSessionAuthority` defaults its `owner_id` constructor argument to `FGT`.
- `docs/OWNER_ACTIVATION_RUNBOOK.md` sets `$env:WI_OWNER_ID = "owner"`.
- The runtime host / constitutional paths require the canonical Founder identity FGT, as recorded by the runtime-host and identity audit.

The default startup path therefore has inconsistent identities unless the operator manually overrides the runbook value. This needs one canonical preflight and explicit migration treatment for existing `owner` records. Do not silently rewrite old ledger actors or database rows.

**Priority:** P0 startup/authority consistency.

### Profile bootstrap

Direct source inspection confirms:

- `config/agents.json` contains 39 configured profiles; each carries `runtime_version: "unassigned"`.
- `ProfileStore.create` explicitly raises `ValueError` when `runtime_version == "unassigned"`.
- `bootstrap_agents` passes the registry runtime version unchanged to `ProfileStore.create`; a fresh roster therefore fails on the first profile.
- For an existing profile, `bootstrap_agents` calls `ProfileStore.set_metadata(..., actor_id="WI")`.
- `ProfileStore.set_metadata` unconditionally raises `PermissionError` and requires the authenticated alternative `set_metadata_authenticated`.
- The test `tests/test_bootstrap.py::test_bootstrap_is_idempotent_and_agents_are_not_claimed_running` expects unassigned bootstrap profiles to be created and metadata to be updated on subsequent runs.

Thus both the fresh-create and idempotent-update paths conflict with current contracts. This test is predicted to fail; no execution is claimed.

### Required closure

1. Preserve the security distinction: an unassigned descriptive profile must not become an active runtime principal.
2. Add a dedicated trusted bootstrap-only creation contract that permits `unassigned` without granting execution, or redesign the bootstrap sequence with an explicit pending-profile state.
3. Replace the unauthenticated metadata mutation call with a bounded trusted bootstrap transaction or an authenticated Owner operation; never re-enable arbitrary caller-supplied actor IDs.
4. Make bootstrap idempotent under repeated runs and interrupted partial runs; test ledger + metadata atomicity.
5. Add a startup preflight that checks Owner identity consistency across all constructed services before binding the HTTP server.
6. Keep runtime activation gated by explicit assigned runtime version, valid principal manifest, independently assessed skills and a resolvable Owner approval decision.

**Priority:** P0 bootstrap availability and constitutional identity.

## 6. Confirmed W10 interpretation boundary

The separate W10 code audit remains authoritative for its domain distinctions:

- Founder personal snapshots are provider-gated; the production encryption provider is not injected by default.
- Portfolio reconciliation is Owner-prepared and source-bound, not independently reconciled against custodian statements.
- AQIL's market-data catalog is metadata only; no feeds are connected.
- Experiment registration and research run planning exist; actual backtest execution is explicitly disabled.
- AQIL paper portfolio is local simulation only.
- External legal, security and finance assurance is not supplied by internal review.

These are not defects to “fix” by enabling external accounts or live execution. They are explicit gates and should remain disabled until separately authorized.

## 7. Executable correction backlog (no source edits in this batch)

| ID | Priority | Scope | Required artifacts/tests | Dependency |
|---|---|---|---|---|
| WI-SEC-01 | P0 | Mission Control GET confidentiality | Route auth matrix; 401/403/200 and redaction tests; local-process threat test | Route inventory |
| WI-GOV-01 | P0 | Department/control referential integrity | Typed department/lab schema; missing/orphan rules; fail-closed tests | Org registry decision |
| WI-AUTH-01 | P0 | Canonical FGT identity | Startup identity preflight; migration plan; mixed-identity negative tests | Owner/session architecture |
| WI-BOOT-01 | P0 | Clean roster bootstrap | Pending profile state; trusted metadata path; idempotency/restart tests | WI-AUTH-01 |
| WI-HTTP-01 | P1 | Origin/error semantics | Central HTTP error mapper; Origin matrix; sanitized correlation responses | WI-SEC-01 |
| WI-ROUTE-01 | P1 | 198 route contracts | Method/path/auth/data class/schema/UI/test/audit/idempotency matrix | WI-SEC-01 |
| WI-CI-01 | P0 | Reproducible test evidence | Valid runner, pinned SHA, dependency setup, full suite result | Trusted environment |
| WI-AQIL-01 | P1 | AQIL execution claims | Preserve disabled state; separate actual backtest-engine implementation plan | W10 scope |
| WI-W10-01 | P1 | Personal encryption and vault recovery | Production crypto adapter, target-Windows tests, orphan artifact reconciliation | Owner-approved crypto design |

## 8. Acceptance and audit status

- Static source confirmation: **COMPLETE for findings in this batch**.
- Test execution: **NOT EXECUTED**.
- Runtime reproduction: **NOT PERFORMED**.
- Source code changes: **NONE**.
- Policy/credential changes: **NONE**.
- Whetzy repository access or changes: **NONE**.
- PR merges or branch rewrites: **NONE**.

This batch advances P04/P06/P07/P08 evidence for selected high-risk paths. It does not complete the full 135-module, 1,015-method or 198-route audit, and does not close W0.
