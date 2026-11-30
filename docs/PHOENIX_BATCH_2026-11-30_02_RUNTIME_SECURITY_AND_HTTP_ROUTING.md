# PHOENIX Batch 02 — runtime security, transaction boundaries and HTTP routing

**Cut-off:** 2026-11-30  
**Repository:** `Neopram/whetzy-intelligence`  
**PR:** [#62](https://github.com/Neopram/whetzy-intelligence/pull/62) — OPEN / DRAFT / unmerged  
**Branch:** `release/wi-single-release-2026-11-30`  
**Code SHA inspected before this documentation commit:** `22e1e9b4431c49295dc0cd2d99d2fdf7e71a4449`  
**Base:** `main`  
**PR snapshot:** 286 commits; 126 changed paths.

> This checkpoint documents the bounded source/test reconciliation following PHOENIX Batch 01. It is not a test result. The report/index commits advance the branch; query the live PR head and Actions run before using this as the latest state.

## 1. Exact-SHA CI evidence

Current candidate run: [46488501001](https://github.com/Neopram/whetzy-intelligence/actions/runs/46488501001)  
Head SHA: `22e1e9b4431c49295dc0cd2d99d2fdf7e71a4449`  
State at inspection: QUEUED.

The earlier post-Batch-01 run on SHA `2699af3e3350075acaa780bc492cd5e2a6873402` was queued and subsequently superseded/cancelled as the branch advanced. It is not evidence for the current candidate.

Historical real failure remains important:
- Run [46474813659](https://github.com/Neopram/whetzy-intelligence/actions/runs/46474813659), SHA `138e8a643079661bca1fce8db369f59bb9e5c65b`.
- 1,669 tests reported; 59 failures, 37 errors and 2 skipped.
- Playwright browser E2E: `NOT_CONFIGURED`.
- Private control-plane image build: PASS.

The 96 failure/error outcomes were not all new product defects. The work below separates source-level security defects, stale fixtures, route-dispatch mismatches and evidence semantics. No changes are marked PASS until a current exact-SHA run completes.

## 2. Transaction-bound authority and revocation

### Venture and asset lifecycle

The following changes bind identity checks to the same SQLite transaction as the state read/write:

- `AssetRegistry.register()` can receive a caller-owned active transaction and verifies that it belongs to the canonical registry database.
- `VentureFoundry.get()` can read venture state and governance decisions through that caller-owned transaction.
- `VentureAssetIntake.register_approved_venture()` now opens `BEGIN IMMEDIATE`, verifies the live Owner session, reads the approved-pilot stage/evidence, and registers the asset through that same connection.
- Intake rejects Foundry, AssetRegistry and OwnerSessionAuthority objects configured against different databases.
- VentureFoundry Owner-scoped operations accept the Owner session and verify it inside the write transaction; VentureStudio passes the session for proposal, validation, prototype and transition operations.
- Asset lifecycle transitions can verify the Owner session inside their write transaction.
- Governance docket references accept namespaced IDs such as `ratified:venture-owner-decision`; the previous plain-identifier validator rejected this valid namespace.

This closes a time-of-check/time-of-use window between checking session/stage and committing the associated state. It is source-level remediation; exact-SHA tests and concurrent revocation tests must still pass.

### Marketplace deliverable assurance

- Owner identity is verified inside the active read/write transaction.
- Submission, dispute and dispute-resolution operations authorize before reading/writing the associated state under the same transaction.
- Constructor checks reject Owner/runtime authorities configured against a different canonical database.
- Review records and evidence remain immutable; the service still returns `acceptance=NOT_GRANTED_BY_REVIEW_ALONE` and `payments=DISABLED`.

This remains an assurance workflow, not a payment, payout or dispatch engine.

### Token disclosure review

- Owner verification now requires an active transaction on the canonical disclosure database for draft creation, review and inventory.
- A duplicate review is rejected by a domain-level `TokenDisclosureError` before an INSERT can violate the SQLite unique constraint.
- The solicitation detector recognizes the phrase `buy now` in addition to prior promotional patterns.
- The registry verifies that OwnerSessionAuthority shares its canonical database.

Publication and investor solicitation remain disabled; approval is limited to internal reference only.

### Agent mailbox

- Mailbox and runtime SessionAuthority must share one canonical database.
- Send, claim, defer, acknowledge, reply, inbox and outbox operations revalidate the live runtime session through the same DB transaction that reads or writes message state.
- A regression test revokes the sender session immediately after a valid preflight and asserts that no message is persisted.

This protects against session revocation racing a mailbox operation. It does not activate external communication channels.

## 3. Mission Control routing and Owner-only routes

A pre-dispatch `POST` allowlist was rejecting several guarded handlers with HTTP 405 before their own authentication/validation code could execute.

The allowlist was reconciled with explicit handler paths for:
- Finance period close, tax obligations, cash-flow forecasts, treasury compartments and accounting controls/documents/policies.
- Business Studio providers, capabilities, deliverable assurance, disputes and job records.
- Economy reward simulations and policy operations.
- Token-readiness disclosure review.
- Runtime key-rotation reconciliation.
- Academy artifact-review grant issuance/revocation.
- Resource-budget reconciliation and alert policy.

Only exact route strings were added; no wildcard route was introduced. A source scan compared explicit path handlers after the early allowlist and found no remaining unmatched exact handler paths in the inspected `do_POST` section.

The API tests were also corrected to use the Owner token for governance-body inventory and to supply explicit empty tokens for unauthenticated calls to helpers whose token argument is keyword-only.

**Required next proof:** real HTTP tests on the current SHA must verify both allowed Owner operations and rejection of unauthenticated, agent, revoked-session, wrong-origin and unknown-route requests.

## 4. Runtime lifecycle and scheduler safety

- `WorkerSupervisor.run_until_stopped()` now allows the intended stop-before-start branch to execute. The earlier guard rejected a set stop event before the branch could mark the supervisor finished without starting workers.
- The stop-before-start result test now checks the explicit `cancelled_runs=0` field.
- Scheduler Owner reconciliation still requires `HOLD_FOR_MANUAL_REVIEW` when the external side-effect outcome is uncertain; the affected test now provides that required disposition.
- Scheduler release responses explicitly state `automatic_replay=false` and `automatic_execution=false`. Reconciliation changes queue state only; it does not dispatch tools or models.

Unknown side effects must remain blocked for manual review. There is no automatic replay.

## 5. Test/fixture reconciliations

The following corrections align tests with the implemented contracts rather than relaxing enforcement:

| Area | Correction |
|---|---|
| Provider/tool budgets | Remove inherited shared-setup limits in tests that claim to cover missing limits; still expect zero adapter invocation |
| Acceptance registry | Expect 214 items and 214 unique IDs, matching the current registry |
| Signal chamber | Use the exact reviewer identity registered for the specialist desk, so the conflict-of-interest guard is actually exercised |
| Athens scheduler fixture | Use 07:30 UTC for 09:30 Europe/Athens on 2026-11-24 |
| Key rotation audit | Inspect JSON fields rather than rejecting the harmless `secret_material_logged: false` metadata field |
| GitHub App cache | Do not expect a vault read from a test whose JWT creation is stubbed |
| GitHub file reader | Compare decoded source with a real newline and calculate the canonical Git blob digest in the fake provider |
| Migration inventory | Assert every discovered migration begins a schema transaction; remove an arbitrary minimum module count |
| Research source quality | Distinguish single-publisher evidence (`MIXED_OR_INSUFFICIENT`) from no evidence (`UNVERIFIED`) |
| Owner channel / mailbox | A foreign agent's inbox is empty and non-disclosing; wrong-recipient acknowledgement remains denied |
| Mission Control | Use authenticated Owner tokens for governance inventory and explicit empty tokens for unauthenticated HTTP tests |
| WorkerSupervisor | Include the cancellation count in the stopped-before-start return fixture |
| Scheduler reconciliation | Provide the explicit manual-review disposition in the rollback test |
| Estimated budget settlement | Keep `actual_is_estimate=1` entries visible in the Owner reconciliation queue until actual usage is evidenced |

The resource-budget reconciliation rule is deliberate: settlement at a reserved estimate is not equivalent to a measured actual. The test now verifies that the estimated settlement remains visible rather than incorrectly expecting the unresolved evidence queue to be empty.

## 6. Remaining work and release blockers

1. **Current exact-SHA CI:** run 46488501001 was queued at the time of this checkpoint. It must complete on the exact candidate SHA; prior queued/cancelled runs do not count.
2. **Playwright:** the historical run reported browser E2E as NOT_CONFIGURED. Configure and execute real browser tests for Mission Control/JARVIS lifecycle before release.
3. **Historical failure triage:** retain per-test attribution for the 59 failures and 37 errors from run 46474813659. Some fixtures were corrected, but all remaining outcomes need a current rerun and disposition.
4. **Budget/revocation boundaries:** prove missing budgets, pre-provider reservation, mid-selection revocation, tool denial and concurrent session revocation all stop before adapter invocation.
5. **DB/recovery:** run fresh/upgrade/downgrade/re-upgrade migration coverage and backup/restore tests on an isolated DB.
6. **Mission Control:** prove exact route allowlisting, FGT authorization, revocation and no side effects on all denial paths.
7. **Supply chain/security:** retain secret scanning, dependency checks and signed/provenance-aware release evidence.

## 7. Guardrails retained

- PR #62 remains OPEN / DRAFT / unmerged.
- No merge to `main`.
- No production deployment or runtime activation.
- No external provider/model invocation, external communication or paid fallback.
- No live financial order, trading action, wallet signing, payout or money movement.
- Whetzy source access remains read-only and grant-bound.
- PR #64 remains a separate documentation/zero-cost-deployment proposal, not a release approval.
