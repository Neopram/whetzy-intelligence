# WI authorization audit — task acceptance boundary — 2026-11-27

## Scope

Read-only source inspection of:
- `src/wi/scheduler.py`
- `src/wi/runtime.py`
- `src/wi/policy.py`
- `src/wi/mission_control.py`
- `src/wi/runtime_host.py`

This is a focused security review of the task completion and exact-action execution boundary on PR #24. It does not modify runtime behavior and is not a full route/adaptor inventory.

## Confirmed controls

1. Task execution leases are fenced by agent identity and an unguessable lease token.
2. Task submission moves work to `AWAITING_REVIEW`, clears the execution lease and records artifact hash/evidence references transactionally.
3. `review_submission` rejects the original author as reviewer and records a separate review event.
4. `complete` rejects an evaluator ID equal to the executing agent and requires positive acceptance plus evidence references.
5. Exact-action runtime execution checks clearance before capability policy and adapter invocation.
6. R3/R4 policy authorization binds approval to mission, agent, resource, operation, payload digest, target, scope, amount/quantity limits, Owner session, expiry and one-time nonce.
7. Unknown tool risk, R5 and FGT-reserved action markers are denied by the policy engine.

## Acceptance-boundary finding — REMEDIATION IMPLEMENTED; VERIFICATION PENDING

The original defect was that scheduler methods accepted caller-supplied `reviewer_id` / `evaluator_id` labels. The implementation now resolves the reviewer/evaluator from a live `SessionAuthority.verify()` result whenever task acceptance is attempted. A missing runtime session authority is now a hard denial; there is no unauthenticated fallback in production or standalone scheduler mode.

Implemented on the PR branch:
1. `TaskScheduler` now requires a signed reviewer session for both `review_submission` and `complete`; supplied identity/version values, if present, must match the verified principal.
2. The principal must be different from the assigned task author, belong to the task department, and hold an `audit` or `independent-review` skill.
3. The selected skill must have a current recorded assessment with score >= 0.8, sample size >= 3, and an evaluator other than the reviewer.
4. The resolved principal/version, not caller labels, become the ledger actor. Qualification mode, skill, score, sample size and independent evaluator are included in the acceptance event payload.
5. `RuntimeHost` injects the configured `SessionAuthority` into the scheduler; `AgentRuntime` also binds the same authority and forwards the original reviewer session token rather than re-asserting an ID.
6. The test suite was extended for forged IDs, missing sessions, author self-review, unqualified reviewers, qualified acceptance, and rollback when the ledger append fails.

Reviewer qualification was further tightened in the current continuation:
- The latest `skill_assessments.runtime_version` must exactly match the authenticated principal's active `runtime_version`.
- RuntimeHost applies the same version-match condition when enabling a principal, preventing an old assessment from authorizing a newer runtime build.
- The acceptance event now includes the assessment runtime version.
- A regression test rejects a reviewer whose authenticated runtime version differs from the assessed version.

The inspected production call path is `AgentRuntime.review -> TaskScheduler.review_submission`, with the same `SessionAuthority` used for initial token verification and scheduler-level verification. The scheduler's completion method is now protected at the method boundary even though no production caller for `complete` was found in the focused inspection.

Remaining verification:
- The PR's changed Python files were scanned for scheduler construction/review/completion calls: the production path found is RuntimeHost -> TaskScheduler and AgentRuntime.review -> TaskScheduler.review_submission. Mission Control's other review route calls MarketplaceDeliverableAssurance, not TaskScheduler. A repository-wide scan of every unchanged file has not yet been exhaustively certified.
- Test code has been added/updated, but it has not been executed in this environment. No passing CI run is claimed.
- The current assessment schema has no explicit expiry/revocation timestamp; runtime principal disablement/revocation is enforced by session verification, but assessment freshness is currently represented by latest recorded assessment only.
- Reviewer and evaluator independence is proven at principal/task-author level; broader separation-of-duties rules for all artifact contributors remain a separate control.

## Exact-action approval / budget ordering — REMEDIATION IMPLEMENTED; VERIFICATION PENDING

`AgentRuntime.execute_tool` now reserves the auxiliary tool budget before calling `PolicyEngine.authorize`, which is the operation that may consume an R3/R4 one-time approval or capability quota. If reservation fails, the pending action row is removed and policy authorization is never called. If policy denies or raises before adapter invocation, the budget reservation is released. Once the adapter is invoked, an exception is treated as a potentially completed external side effect and the budget is settled conservatively rather than released or replayed. A focused regression test asserts that an R3 policy authorization is not invoked when the budget reservation cannot be made.

This is a source-level ordering fix. The test has not been executed, and the budget ledger and policy approval are not one shared transaction; an interruption between successful budget reservation and policy authorization can leave a RESERVED budget entry for reconciliation. No approval is automatically unconsumed or replayed.

## Disposition

- Task acceptance authorization: **authenticated reviewer gate implemented; pending test execution and full call-graph verification**.
- Exact-action authorization: **source-level controls observed; full end-to-end execution remains unverified**.
- Tests: **not executed in this audit**.
- Agent/provider activation: **not performed**.
- Main branch: **not modified**.
- PR #24: remains Draft; this audit adds no merge authorization.

## Next implementation gate

Execute the focused scheduler/runtime tests and the full verification script on the exact resulting commit; complete the repository-wide call-graph review; then address the separate approval-consumption/resource-budget ordering issue.
