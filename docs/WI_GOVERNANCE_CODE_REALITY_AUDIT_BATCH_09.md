# WI Institutional Governance Code Reality Audit — Batch 09

**Date:** 2026-11-26  
**Baseline:** PR #14 implementation branch at `04554478208b1ef76ea1ebb338fae092082c4ae6`  
**Scope:** governance engines, Mission Control integration and tests. Read-only inspection.

## 1. Two governance implementations coexist

### InstitutionalGovernanceEngine — current authenticated engine
`src/wi/institutional_governance.py` (980 lines) is the newer common governance service:
- requires trusted Owner and runtime session authorities;
- binds constitutional Owner to FGT and configured chamber policy;
- loads registered agents and chamber definitions;
- supports FGT-authenticated seat appointment/revocation;
- supports authenticated agent docket creation, convening, attendance, suspension, amendment, motion, recusal and voting;
- rejects docket-author and motion-author self-voting and recused seats;
- calculates quorum and majority from eligible voting seats;
- records immutable votes/motions/recusals and append-only decisions;
- requires authenticated FGT ratification/rejection/reassessment;
- records decision context/outcome;
- links ratified decisions to Owner-approved mission, immutable product version and four distinct independent artifact-review categories.

`runtime_host.py` constructs and returns this engine as `host["institutional_governance"]`. The current runtime host does not construct the older `CouncilGovernance` class.

### CouncilGovernance — legacy unauthenticated primitive
`src/wi/governance.py` contains `CouncilGovernance`, limited to two hard-coded councils (`whetzy`, `financial`). Its own docstring explicitly states that it does not authenticate the human Owner; it accepts caller-supplied `actor_id`, `voter_id` and `owner_id` strings. It is not wired into the inspected RuntimeHost, but remains in the source tree and has a test file.

**Closure:** label `CouncilGovernance` legacy/test-only and prohibit runtime/UI wiring. Either retire it after a no-loss test/consumer check or wrap it with authenticated authorities. Do not confuse it with the newer engine.

## 2. GOV-01 — Institutional governance is assembled, but Mission Control does not expose the full lifecycle

**Evidence**
- RuntimeHost constructs `InstitutionalGovernanceEngine`.
- Mission Control exposes:
  - `GET /api/owner/economy/governance`: FGT-authenticated list of bodies and seats.
  - `GET /api/owner/governance/decisions/{docket}/journal`: FGT-authenticated decision journal.
  - `POST /api/owner/governance/decisions/context`: append Owner-authenticated decision context.
  - `POST /api/owner/governance/decisions/outcome`: append Owner-authenticated decision outcome.
- The inspected handler does not expose routes for docket creation, convening, attendance, suspension, amendment, motion submission, recusal, agent voting, docket closure or Owner ratification.
- The engine test suite exercises those methods directly, but not through Mission Control HTTP/browser flows.

**Reality:** the governance domain service is substantially implemented and tested at unit level; the Founder-facing API/UI integration is partial. Mission Control can inspect body/seat and journal state and append context/outcome, but cannot conduct the complete meeting/vote/ratification lifecycle through the current HTTP surface.

**Closure:** design route contracts for each operation. Agent actions must derive identity from runtime bearer sessions; Owner actions must derive FGT from OwnerSessionAuthority. Bind every route to a specific docket/body/policy version and require anti-CSRF/origin checks, payload schemas, idempotency, rate limits and append-only audit. Add API contract tests and browser journey tests for the full lifecycle.

## 3. GOV-02 — Governance policy and department-control coverage are not yet unified

- `chamber_governance.json` defines five governance bodies.
- `departments.json` defines 22 departments.
- `department_controls.json` has 15 controls, eight missing department IDs and one orphan `aqil` (see Batch 04).
- The governance engine uses chamber/seat registries and runtime principal records; department control ownership is a separate configuration registry.

**Reality:** governance bodies, departments, control owners and runtime principals are separate registries without a demonstrated complete referential-integrity crosswalk.

**Closure:** create a governance/department/seat/principal mapping with explicit one-to-many rules, eligible roles, independent auditor/backup, body membership and scope. Validate every referenced ID and ensure a missing control owner blocks that department's privileged workflow.

## 4. GOV-03 — Legacy and current governance test evidence must be separated

`tests/test_governance.py` exercises the older `CouncilGovernance` primitive. `tests/test_institutional_governance.py` exercises the authenticated current engine, including:
- full docket/vote/Owner ratification;
- decision journal context/outcome;
- artifact/mission/review follow-through;
- raw Owner identifier rejection;
- unregistered agent rejection;
- self-vote and conflicted review rejection;
- concurrency/duplicate-vote behavior;
- immutable votes and one-time Owner decision.

The 18 declared test methods in `test_institutional_governance.py` are present but NOT EXECUTED in this audit. Legacy test success (if later observed) must not be used to claim current engine acceptance.

## 5. GOV-04 — Cross-service implementation linking is a strong foundation with unresolved integration proof

The newer engine's `link_implementation` method verifies:
- FGT-ratified docket;
- Owner-approved mission record;
- exact immutable product version and artifact digest;
- asset/version/metadata identity;
- independent review case bound to the exact artifact;
- four distinct approved review categories;
- reviewers are not the artifact author.

This is a valuable evidence chain. Remaining proof includes end-to-end HTTP integration, migration compatibility across all databases, actual artifact-byte availability, production database integrity/host access controls, independent reviewer authority provisioning and full failure/recovery tests.

## 6. Required backlog

| ID | Priority | Work |
|---|---|---|
| GOV-01 | HIGH | Complete authenticated Mission Control API/UI lifecycle for dockets, motions, votes, quorum, ratification and journal |
| GOV-02 | HIGH | Crosswalk chamber bodies, departments, department controls, principals, seats and independent reviewers |
| GOV-03 | MEDIUM | Deprecate or authenticate legacy `CouncilGovernance`; segregate its tests |
| GOV-04 | HIGH | End-to-end test decision → mission → artifact → independent QA → Owner release evidence |
| GOV-05 | HIGH | Test concurrency, transaction rollback, ledger append failure, replay and recovery on the pinned SHA |
| GOV-06 | MEDIUM | Reconcile governance docs' branch/SHA snapshots and current API surface |

## 7. Status

- Current governance domain engine: `IMPLEMENTED_FOUNDATION`
- RuntimeHost construction: `ASSEMBLED_NOT_STARTED` by default
- Mission Control governance lifecycle: `PARTIALLY_INTEGRATED`
- Legacy `CouncilGovernance`: `LEGACY_UNAUTHENTICATED_NOT_RUNTIME_WIRED`
- Unit test methods: `PRESENT_NOT_EXECUTED`
- Full governance E2E: `NOT_VERIFIED`
- No live agent council or autonomous authority is inferred from configuration.
