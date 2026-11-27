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

## Acceptance-boundary finding — OPEN

The scheduler methods currently accept `reviewer_id` / `evaluator_id` as string arguments. In the inspected scheduler implementation, they enforce that the identifier differs from the submitting agent, but do not themselves prove that the identifier came from a verified runtime session or an independently qualified reviewer principal.

The Mission Control route inventory inspected in this pass did not locate a dedicated HTTP route invoking `TaskScheduler.review_submission` or `TaskScheduler.complete`. This is not proof that no other internal caller exists; a complete call-graph search and all-caller review are still required.

Consequences:
- A different string is not, by itself, proof of independent human/agent review.
- A caller must not be allowed to self-assert reviewer identity at an API boundary.
- The scheduler methods must not be treated as an externally safe review API until the caller identity and reviewer qualification are bound to verified runtime authority.
- No task completion capability is certified by this audit.

## Required remediation design

Before enabling task acceptance:
1. Resolve reviewer identity from a verified Owner/Agent session, never from request JSON or an arbitrary method argument.
2. Validate the reviewer against a runtime principal registry and a specific independent-review qualification / skill grant.
3. Ensure the reviewer is not the task author and is not the only participant responsible for producing the submitted artifact.
4. Bind the reviewer principal, qualification evidence, artifact hash, acceptance decision and evidence references into one atomic task transition and ledger event.
5. Make the scheduler fail closed when no trusted reviewer-authorizer is configured.
6. Add tests for forged reviewer IDs, author self-review, unqualified reviewers, disabled/stale principals, replay, concurrent review and successful qualified independent review.
7. Trace every caller of `review_submission` and `complete`; remove or secure any bypass path.

## Additional execution observation

In `AgentRuntime.execute_tool`, the policy decision (including consumption of an R3/R4 approval and capability quota) occurs before auxiliary resource-budget reservation. If budget reservation then fails, the action is not sent to the adapter, but the one-time approval/capability quota may already be consumed. This is fail-closed from a safety perspective, but can strand an approval after a pre-execution budget failure. Treat this as a reliability/approval-lifecycle issue, not an authorization bypass. A future change should either reserve budget before consuming the approval in a coordinated transaction or provide an Owner-controlled, audited re-approval path; it must not automatically unconsume or replay an approval.

## Disposition

- Task acceptance authorization: **OPEN — not certified**.
- Exact-action authorization: **source-level controls observed; full end-to-end execution remains unverified**.
- Tests: **not executed in this audit**.
- Agent/provider activation: **not performed**.
- Main branch: **not modified**.
- PR #24: remains Draft; this audit adds no merge authorization.

## Next implementation gate

Implement a trusted reviewer-authority boundary only after mapping all scheduler call sites and the existing runtime principal/session model. Then add focused negative/positive tests and execute the full verification script on the exact resulting commit.
