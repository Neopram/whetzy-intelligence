# WI JARVIS Contract-to-Plan Bridge
## Implementation contract and assurance record — 2026-11-29

**Status:** Implemented on WI-AOS evolution branch; tests authored / not executed.  
**Canonical task dispatcher:** `src/wi/mission_plan_dispatcher.py`  
**Bridge:** `src/wi/mission_plan_contract_bridge.py`  
**Owner:** FGT.  
**Mission boundary:** Proposal only; dispatch and execution remain separately authorized.

## 1. Purpose

Join the existing authenticated Founder Direct Line MissionContract preview to the existing evidence-bound MissionPlanDispatcher. This fills the gap between a well-formed executive request and a reviewable task DAG without creating a parallel mission store, scheduler, policy engine, or dispatch authority.

## 2. Request sequence

1. FGT sends a message to JARVIS through the existing authenticated CoordinationFabric path.
2. The caller submits the exact `founder_request_id`, a structured MissionContract proposal, and a task list to `POST /api/owner/jarvis/mission-plan/propose`.
3. Mission Control validates the live constitutional Owner session and requires the configured Owner identity to be FGT.
4. JarvisMissionContractService verifies the source row, FGT sender, JARVIS recipient, stored source digest, exactly one corresponding `coordination.message_sent` record, matching event metadata, and the complete EventLedger hash chain.
5. The deterministic contract builder validates scope, exclusions, deliverables, acceptance tests, data class, risk/autonomy, tool allowlist, prohibited actions, resource ceiling, dates, and unresolved questions.
6. If the contract is HOLD, no mission or plan is persisted.
7. For READY contracts, JarvisMissionPlanBridge validates the task DAG using the same `build_plan` compiler used by MissionPlanDispatcher.
8. The bridge checks exact department/compartment mapping, task risk and data ceilings, complete mapping of contract acceptance criteria, and the exact maximum antichain width of the task DAG (transitive closure plus deterministic bipartite matching), which is the concurrency bound.
9. MissionPlanDispatcher stores the normalized contract snapshot inside the canonical plan document and persists an inert `AWAITING_APPROVAL` mission plan.
10. FGT reviews the returned contract and plan digest. A separate Owner-session-bound call to the existing dispatch endpoint must approve that exact plan digest before task queue writes can occur.

## 3. Cryptographic binding

The authenticated contract snapshot has its own canonical SHA-256 digest. The canonical plan JSON contains both:
- the complete contract snapshot (no original Founder message body);
- the structured task DAG and execution order.

The plan SHA-256 digest therefore commits to the contract snapshot and the task graph. The `mission.plan.proposed` ledger event also records the contract digest, Founder request ID and Founder source SHA-256. The Owner approval is tied to the plan digest, not a separately supplied or replaceable contract digest.

## 4. Dispatch-time anti-tamper revalidation

Within the same SQLite write transaction that verifies the active Owner session, MissionPlanDispatcher now:
- recomputes SHA-256 over canonical stored plan JSON;
- requires it to equal the persisted plan digest;
- verifies the EventLedger chain;
- requires exactly one matching `mission.plan.proposed` event from the configured Owner and expected department/correlation;
- verifies the event's plan digest and task count;
- revalidates the embedded MissionContract snapshot and its source verification flags;
- checks the ledger event's contract digest and Founder request ID/hash against the snapshot.

Any mismatch fails closed before approval insertion, mission state transition, task insertion, or queue events.

## 5. Contract envelope enforced at proposal

The bridge rejects:
- department/compartment pairs that disagree with the canonical dispatcher map;
- tasks whose data class exceeds the contract ceiling;
- tasks whose risk exceeds the contract ceiling;
- plans omitting a global acceptance test or any deliverable acceptance criterion;
- task DAGs whose exact maximum antichain width exceeds `max_parallel_tasks`;
- cyclic, malformed, duplicate or unbounded tasks through the existing build_plan contract.

The bridge does not use names, personality, seniority or declared profile labels as competence evidence. At actual dispatch, the existing dispatcher remains responsible for live skill assessment, runtime generation, department, compartment, clearance and workload checks.

## 6. Important boundaries

- `READY_FOR_OWNER_REVIEW` is not an approval, dispatch, or evidence that qualified agents are available.
- Proposal persistence writes a mission plan in `AWAITING_APPROVAL`; it creates no task queue rows.
- No worker, runtime, model provider, external tool, or outbound notification is invoked by proposal.
- The task plan is not a natural-language parser. The structured proposal and tasks must be generated/reviewed as explicit structured fields.
- The original Founder message body remains in its authenticated source store; the plan stores only its ID and hash.
- Legacy direct plan proposals remain supported but are marked unbound; they do not claim a MissionContract.

## 7. Known limitations

The current bridge checks the task DAG parallel frontier but does not yet enforce mission-level `max_model_calls`, `max_wall_clock_seconds`, `max_context_tokens`, or `max_artifact_bytes` throughout worker/runtime execution. These values remain contract metadata until a shared runtime resource ledger reserves and reconciles them. Do not describe them as active limits.

The bridge requires structured task input. Natural-language interpretation, ambiguity extraction, evidence citation, and injection-resistant proposal generation remain a separate AOS-3 work package.

A multi-objective team optimizer, reviewer reservation, conflict-of-interest graph, cohort promotion, persistent mission observer, pause/cancel lifecycle, and browser preview UX remain open.

## 8. Verification

Regression tests authored:
- `tests/test_mission_plan_contract_bridge.py`;
- `tests/test_mission_plan_dispatcher.py`.

They cover successful inert proposal, HOLD/no-persistence, risk/data ceiling violations, acceptance coverage, parallel frontier and persisted plan tampering. They have not been executed on the exact candidate SHA. No CI pass, browser E2E, crash recovery, security review, or deployment is claimed.


## 9. Scope/deliverable provenance and runtime tool policy — 2026-11-29

Each contract-bound task now carries two required compiler assertions:
- `scope_ref`: exact reference to one of the contract's included `scope_in` items;
- `deliverable_refs`: one or more exact contract deliverable IDs.

The bridge removes these two metadata fields before passing the task body to the canonical DAG compiler, then persists the task-to-contract mapping alongside the DAG in the same digest-bound plan document. Every deliverable must be mapped to a task, and its acceptance criteria must be covered by tasks mapped to it. Global acceptance tests must also be covered. Scope-in and scope-out lists must be disjoint.

The runtime enforces mission-level tool permissions. `AgentRuntime.execute_tool` verifies the canonical persisted plan digest, contract snapshot digest, authenticated source marker and `DISPATCHED` plan state; then it requires the requested tool name to appear in the contract's exact `allowed_tools` list. The policy is rechecked just before the adapter call. An empty allowlist blocks all tool calls for that contract-bound mission.

Plan content is append-only at the SQLite layer: immutable identity/content columns cannot be updated and plan rows cannot be deleted. Dispatch-time hash and ledger checks remain active as defense in depth.

**Semantic boundary:** `scope_ref` and `deliverable_refs` are explicit assertions supplied with the structured proposal. The bridge does not use an LLM or text similarity to decide whether a task's prose truly belongs to the referenced scope. FGT must review that mapping before approval.


## 10. Exact DAG concurrency width and runtime contract binding — 2026-11-29

The latest PR #27 implementation replaces the earlier conservative Kahn-layer estimate with an exact maximum antichain width computation over the DAG's transitive reachability relation (Dilworth reduction to bipartite maximum matching). This prevents undercounting mutually incomparable tasks that can become ready at different topological depths.

Contract-bound tasks now require exact `scope_ref` references into `scope_in` and unique `deliverable_refs`. Every declared deliverable must be mapped and its acceptance criteria covered by tasks explicitly assigned to that deliverable; global acceptance tests must also be covered. Included/excluded scopes must be disjoint. The mapping is persisted inside the digest-bound plan document.

SQLite immutability triggers protect plan identity/content fields after proposal. The runtime validates the persisted plan/contract digests, requires DISPATCHED state and enforces the exact MissionContract `allowed_tools` list at the tool execution boundary and immediately before adapter invocation.

Regression tests for these conditions are authored, not executed. Exact-SHA acceptance and independent review remain open.

## 11. Identical proposal retry and collision behavior — 2026-11-30

The canonical dispatcher now treats an identical retry of an existing `AWAITING_APPROVAL` proposal as an idempotent read of that same proposal. Before returning it, the dispatcher checks that the mission and plan rows both exist, remain inert and unapproved, belong to the same Owner and department, preserve the original mission title/acceptance projection, contain byte-for-byte identical canonical plan JSON and digest, have no queued tasks, and have exactly one matching Owner `mission.plan.proposed` ledger event on a valid EventLedger chain. Contract digest and Founder request ID/hash must match the ledger payload.

A partial mission/plan pair, altered content, changed actor/department, advanced state, unexpected queued task, duplicate/mismatched proposal event or invalid ledger chain fails closed. The retry never inserts a second mission, plan, task or proposal event. Reuse of a mission ID with different content is rejected; no update/overwrite path is introduced.

Regression sources cover identical retries, changed-content collisions, altered mission projections and duplicate proposal-evidence rejection. Tests are authored; execution on the exact branch SHA is still pending. This change does not dispatch, start workers, invoke providers or activate any integration.
