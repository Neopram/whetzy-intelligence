# JARVIS Founder Direct Line and Mission Workbench

**Status:** implementation candidate on an isolated review branch.  
**Baseline:** `main@d9b7c076606086d26bfb819629fb058b9ece387a`.  
**Scope:** WI internal Founder request provenance, structured MissionContract preparation, inert plan preview and explicit FGT dispatch.  
**Verification:** tests authored; NOT EXECUTED.

## 1. JARVIS is a virtual service endpoint, not an agent profile

The current repository does not define a runtime agent profile named `JARVIS`. The MissionContract service nevertheless requires a source message addressed to the exact recipient `JARVIS`.

The coordination fabric now treats `JARVIS` as a special virtual Founder Direct Line recipient:
- Only the constitutional FGT Owner principal can send to it; the code requires both `owner_id == FGT` and authenticated `actor_id == FGT` with role `OWNER`.
- Agents, deputies and other Owner identities cannot use this exception, even if they have cross-department messaging.
- The request is persisted in the existing coordination message table with the normal payload digest and append-only `coordination.message_sent` event.
- It does not create an agent profile, inbox worker, runtime principal, model session or background task.
- The request remains readable by its authenticated sender through the existing thread API.

This avoids inventing a fictional online agent or weakening general recipient allowlists.

## 2. Founder request provenance

The Headquarters chat selector exposes the virtual JARVIS endpoint separately from registered agents. When FGT sends a message to JARVIS, the UI captures the returned `message_id` as the MissionContract source reference. The source row is digest-bound and tampering is detected by recomputing its payload digest and verifying the matching EventLedger event and hash chain; this is tamper evidence, not immutable storage.

The existing `JarvisMissionContractService` verifies:
- authenticated FGT Owner identity;
- source row exists and was authored by FGT;
- exact recipient is JARVIS;
- message body and evidence metadata are valid;
- canonical payload digest matches the stored row;
- exactly one matching `coordination.message_sent` event exists;
- EventLedger hash chain is valid.

The JARVIS message is a provenance anchor. It is not proof that a model interpreted the message or that an agent replied.

## 3. Structured mission workbench

The new Headquarters panel accepts a human-authored structured MissionContract proposal and task DAG. It submits to `POST /api/owner/jarvis/mission-plan/propose`.

The backend validates:
- Founder source provenance;
- MissionContract schema and authority;
- scope-in/scope-out;
- deliverable and acceptance-criteria coverage;
- department/compartment alignment;
- task risk and data classification ceilings;
- exact maximum antichain width against the parallelism limit.

If clarification is required, the result is `HOLD_FOR_CLARIFICATION` and no mission or task is persisted. A valid plan is persisted as `AWAITING_APPROVAL`, with digests, but no tasks are queued and no execution is started.

**Important:** this is not yet a natural-language interpretation layer. No model is called by the workbench. A human must supply the structured contract and task plan.

## 4. Explicit FGT dispatch

The separate dispatch button:
- displays the plan returned by the backend;
- requires a browser confirmation;
- sends the exact mission ID and plan digest;
- uses the authenticated Owner session and canonical dispatcher transaction;
- records the approval reference and queues tasks only after digest, provenance, ledger, compartment and qualification checks.

A successful result means tasks are **QUEUED**. It does not mean workers have started or tasks have completed. RuntimeHost and worker lifecycle remain separate Owner-controlled operations.

FGT can recover after a browser reload through `GET /api/owner/missions/plans` and `GET /api/owner/missions/plans/{mission_id}`. The detail route verifies the stored plan digest, proposal EventLedger evidence and chain; for DISPATCHED plans it also verifies the approval row, dispatch event, mission approval reference and queued task count. The UI can restore AWAITING_APPROVAL plans or reconcile a DISPATCHED plan using its stored approval reference, which lets the dispatcher return its idempotent replay instead of creating duplicate tasks.

The UI disables dispatch for `HOLD_FOR_CLARIFICATION`, unexpected response states, expired Owner sessions and after a dispatch attempt. If the HTTP outcome is uncertain, it warns against blind retry and requires canonical state inspection.

## 5. Runtime prerequisite and disabled-by-default posture

The proposal endpoint returns 503 unless a prepared RuntimeHost exposes the required ExecutiveAuthority and MissionPlanDispatcher services. The workbench does not start RuntimeHost or workers.

No model provider, external research provider, Whetzy connector, wallet, payment, deployment or background polling is activated by these changes.

## 6. Tests added

- Coordination unit tests: configured FGT Owner can create a virtual JARVIS source message; non-FGT Owner and agent principals are denied, including an agent with cross-department messaging; non-`MESSAGE` types and cross-thread correlation are rejected.
- Mission Control HTTP test: authenticated Owner can create and read back a JARVIS source message through the existing coordination route.
- Mission Control HTTP integration: the standalone MissionContract route returns a source-verified but non-persisted proposal; the MissionPlan route verifies FGT identity and persists an inert plan with no queued tasks; non-FGT Owners are rejected; missing prepared services return 503. The test uses a test-double ExecutiveAuthority for route composition and the real MissionPlanDispatcher; it does not certify production RuntimeHost attachment or live ExecutiveAuthority behavior.
- Explicit dispatch HTTP coverage: non-FGT Owner is rejected and an unknown mission returns 404; a positive route integration uses synthetic KnowledgeRegistry skill evidence, queues two tasks, proves execution did not start, and verifies same-approval idempotent replay. Synthetic test evidence is not production qualification evidence.
- FGT-only saved-plan list/detail reads verify the pending plan digest and proposal ledger evidence; a deliberate stored-plan tamper is rejected with HTTP 409.
- Existing MissionContract and MissionPlan bridge tests continue to define the structured proposal and inert-plan behavior.

Tests are authored, NOT EXECUTED. No browser E2E or exact-SHA execution is claimed.

## 7. Acceptance still required

1. Execute coordination and Mission Control tests on the exact PR head.
2. Execute browser E2E for selecting JARVIS, sending a Founder request, proposal validation, clarification hold, plan preview, explicit dispatch and session expiry.
3. Prove a prepared RuntimeHost without active workers returns a truthful 503 or queues work without starting execution.
4. Verify dispatch qualification failure leaves no approval/queue side effects.
5. Browser-test saved-plan recovery after reload and lost dispatch response, including the DISPATCHED idempotent-reconciliation path; backend read routes now provide digest/ledger-verified recovery data.
6. Replace synthetic qualification evidence with independently assessed, current skill evidence in an authorized environment and verify browser E2E for dispatch/recovery; standalone MissionContract, MissionPlan proposal, positive synthetic dispatch/idempotent replay, denial/unknown-plan, and saved-plan recovery HTTP paths now have test source.
7. Do not label JARVIS as natural-language capable until a model/interpretation adapter, ambiguity workflow and independent held-out evaluation exist.

**Disposition:** the workbench is a structured, human-authored proposal and approval interface. It closes part of the Founder provenance and UI gap, but does not close natural-language executive intelligence or end-to-end worker execution.
