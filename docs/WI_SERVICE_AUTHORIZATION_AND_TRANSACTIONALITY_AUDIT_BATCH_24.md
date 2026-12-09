# WI Service Authorization & Transactionality Audit — Batch 24

**Date:** 2026-11-26  
**Repository:** `Neopram/whetzy-intelligence`  
**Code baseline:** PR #14, branch `feature/master-continuation-execution-program`, commit `04554478208b1ef76ea1ebb338fae092082c4ae6`  
**Audit branch:** `audit/wi-code-reality-and-closure-plan`  
**Mode:** pinned-source static inspection. No application source changes, tests, CI, runtime reproduction or database migration performed.

## 1. Scope and result

This batch independently reopens selected service source on the pinned implementation branch to make the earlier Batch 19/20 findings actionable. It focuses on InstitutionalGraph, CoordinationFabric, Academy assessment persistence and the boundary between low-level primitives and trusted service façades.

The review confirms three concrete consistency/confidentiality defects and one architectural boundary that must be preserved:

1. InstitutionalGraph accepts caller-supplied actor identity, writes its projection separately from the ledger, and returns graph neighbors without compartment authorization.
2. CoordinationFabric.thread expands access to every agent reachable by compartment rather than limiting access to actual thread participants or explicit delegation.
3. AcademyService.record_assessment commits Academy rows and its ledger event, then writes KnowledgeRegistry in a separate operation. A failure in the latter leaves canonical representations inconsistent.
4. CareerService, MeritEngine and SuccessionRegistry are low-level primitives. Their raw actor/evaluator/owner identifiers are not proof of identity. They must remain behind authenticated, scope-checking façades; do not expose them directly to Mission Control or agents.

No claim is made that these paths were executed or exploited. Findings below are based on inspected source behavior.

## 2. Source evidence

### WI-GRAPH-01 — InstitutionalGraph has no trusted-principal boundary

**Source:** `src/wi/institutional.py`

- `InstitutionalGraph.add_node(..., actor_id="WI")` accepts an actor identifier from its caller and uses it in the ledger append. It does not verify an Owner or runtime session.
- `add_edge(..., actor_id="WI")` has the same pattern.
- `neighbors(node_id, relation=None)` accepts no principal, compartment or authorization scope. Its query returns all incoming and outgoing edges for the requested node.
- Node/edge projection writes occur in a SQLite transaction separate from the subsequent `EventLedger.append`. A process interruption or ledger failure can therefore leave a projection without its corresponding audit event, or vice versa depending on failure point.
- The constructor accepts a database and ledger but does not assert that they resolve to the same database file.

**Impact:** if this primitive is exposed directly, callers can assert actor identity and query relationships across compartments. The graph cannot currently serve as a safe Institute/Social Graph API merely because its records carry compartment labels.

**Required closure:**
1. Put graph operations behind a trusted façade that derives actor identity and roles from verified Owner/Agent sessions; never accept actor identity as authorization.
2. Define graph read policy by data class, compartment, subject scope and explicit delegation. Filter both the requested node and every returned edge/neighbor; deny cross-compartment traversal by default.
3. Use a single database transaction for projection + ledger append, or a durable outbox/reconciliation protocol with idempotent event identity and detectable pending state.
4. Assert database identity at construction, as AcademyService already does for its own ledger.
5. Keep graph correction append-only and preserve provenance/time validity.
6. Do not expose graph APIs or render cross-compartment edges in the Institute Observatory until these controls are proven.

**Priority:** P0 confidentiality and audit integrity.

### WI-COORD-01 — CoordinationFabric thread ACL is broader than participation

**Source:** `src/wi/coordination.py`

- `send` correctly authenticates the sender token and checks whether a recipient is reachable through shared compartments or explicit cross-department messaging.
- `inbox` returns messages addressed to the authenticated principal.
- `thread` authenticates the caller, but builds an `allowed` set containing the caller, Owner and every directory agent for which `_can_reach` returns true.
- It then returns any message in the correlation thread when both sender and recipient are members of that broad set.
- Consequently, shared compartment reachability is treated as permission to read the entire conversation, even when the caller was not a sender or recipient and has no explicit thread delegation.
- The constructor default `owner_id="owner"` is also inconsistent with the canonical FGT identity documented elsewhere; callers must pass the canonical configured identity and startup preflight must reject mismatch.

**Impact:** a nonparticipant can infer or read private thread content simply because both endpoints are in a compartment the caller can reach. Compartment membership is not equivalent to thread participation.

**Required closure:**
1. Default thread access to actual sender/recipient participation for the requested correlation ID.
2. Permit nonparticipant access only through a separate explicit, time-bounded, auditable delegation or a formally typed shared-channel policy.
3. Owner oversight should be explicit and auditable, not silently mixed into the generic agent ACL.
4. Bind delegation to thread ID, principal, purpose, expiry, allowed operations and revocation.
5. Normalize Owner identity to FGT through one startup authority; remove inconsistent defaults only with compatibility/migration analysis.
6. Test same-compartment nonparticipant denial, participant access, delegated observer access, revoked/expired delegation, Owner oversight audit, and attempts to enumerate thread IDs.

**Priority:** P0 confidentiality.

### WI-ACADEMY-01 — assessment write is split across canonical stores

**Source:** `src/wi/academy.py`, `AcademyService.record_assessment`

The method authenticates the assessor, validates assessor skills and department, rejects self-assessment, validates rubric dimensions and verifies evidence. It then:

1. Opens a database transaction.
2. Inserts `academy_assessment_attempts`.
3. Inserts `academy_enrollment_events`.
4. Appends `academy.assessment.recorded` through `append_in_transaction`.
5. Commits that transaction.
6. Calls `knowledge_registry.record_assessment(...)` after the transaction has committed.

The KnowledgeRegistry operation is therefore not atomic with the Academy assessment and its ledger event. A failure between steps 5 and 6 can leave a completed Academy assessment without its corresponding skill-assessment projection. A retry may collide with the assessment ID or duplicate secondary records unless an explicit idempotency/reconciliation contract exists.

**Impact:** the Academy, skill registry and event ledger may disagree about whether a skill was assessed. Downstream competency dashboards, career evidence and eligibility gates can then consume inconsistent state.

**Required closure:**
1. Inspect and document KnowledgeRegistry's exact write/idempotency behavior before selecting a correction.
2. Prefer one shared-database transaction that writes Academy rows, skill projection and ledger event together, if service ownership permits.
3. Otherwise use a transactional outbox with stable assessment ID, idempotent consumer, retry state and reconciliation report. Do not silently repeat a non-idempotent write.
4. Define the authoritative assessment record and make all derived projections rebuildable.
5. Add fault-injection tests at each boundary: before Academy commit, after Academy commit/before registry write, during registry write, after registry write/before response, and retry after each interruption.
6. Verify that duplicate assessment IDs cannot produce duplicate skill credit or certification.

**Priority:** P0 evidence integrity / P1 availability, depending on downstream use; treat as P0 for any eligibility or certification decision.

### WI-SERVICE-01 — primitive services must not become authorization surfaces

**Sources:** `src/wi/career.py`, `src/wi/merit.py`, `src/wi/succession.py`, and the Academy façade in `src/wi/academy.py`.

- `CareerService.record` accepts `actor_id` and `actor_version` as data and appends the event. `institutional_cv` accepts an agent ID and returns a full timeline.
- `MeritEngine.assess` accepts `evaluator_id` as data, rejects self-assessment and validates evidence/rubric inputs, but does not itself verify an evaluator session or assessor qualification.
- `SuccessionRegistry.create_role`, `add_candidate` and `assess_readiness` accept caller-supplied actor/assessor identifiers. `appoint_successor` compares a supplied `owner_id` string with configured `owner_id`; a string equality check is not a verified Owner session.
- AcademyService does perform Owner/Agent session verification and assessor-scope checks before invoking selected primitives. This trusted-façade pattern is the desired direction, but every call site and route must be inventoried before relying on it.

**Decision:** do not retrofit independent session verification into every primitive blindly, and do not weaken the existing façade. First classify each service as (a) internal primitive, (b) trusted façade, or (c) externally reachable route. Enforce that only trusted façades are injected into network/UI surfaces. Where a primitive must be called across a trust boundary, replace raw actor strings with a verified principal/capability object that cannot be constructed from request JSON.

**Required closure:**
- Repository-wide caller inventory for CareerService, MeritEngine and SuccessionRegistry.
- Explicit visibility/ACL policy for institutional CV, merit records and succession data.
- Tests proving unauthorized callers cannot reach primitives through Mission Control, agent tools, plugins or scheduled jobs.
- No actor ID, evaluator ID, owner ID, role, department or compartment supplied by a client is accepted as proof of identity.
- Preserve the rule that career, merit and succession records do not grant runtime permissions.

**Priority:** P0 if a primitive is externally reachable; otherwise P1 defense-in-depth and architecture boundary.

## 3. Consolidated remediation order

| Order | Work item | Dependency | Exit evidence |
|---|---|---|---|
| 1 | WI-GRAPH-01 trusted graph façade, compartment filtering and atomicity | W1 auth authority + database topology | negative/positive ACL tests; atomicity/fault tests; DB identity check |
| 2 | WI-COORD-01 participant/delegation thread ACL | W1 principal manifest + canonical FGT | nonparticipant denial; delegation lifecycle tests; audit evidence |
| 3 | WI-ACADEMY-01 assessment/KnowledgeRegistry consistency | KnowledgeRegistry implementation and database ownership audit | idempotent transaction/outbox; fault-injection and recovery tests |
| 4 | WI-SERVICE-01 caller inventory and façade enforcement | full route/tool/job caller inventory | no direct external primitive access; CV/merit/succession scope tests |
| 5 | Rebuild Institute route contracts only after P0 closure | P07 route inventory + CAP acceptance | Owner/Agent/public-local matrix and UI denial/offline tests |

## 4. Test plan (authored requirements, not executed)

- Graph: missing token, invalid token, wrong role, same-compartment read, cross-compartment read, cross-compartment edge traversal, node/edge compartment mismatch, untrusted actor injection, ledger failure, process interruption, duplicate idempotency key and database mismatch.
- Coordination: same-compartment nonparticipant cannot read; sender and recipient can read; Owner oversight produces audit; explicit delegation works only for the exact thread and expires/revokes; no enumeration leak.
- Academy: all split-commit fault points, retry/idempotency, ledger integrity, registry rebuild, duplicate assessment and downstream certification consistency.
- Career/Merit/Succession: forged actor/evaluator/owner strings rejected at every externally reachable boundary; principal scope checked; read projections redacted/scoped; no permission mutation.
- Mission Control/UI: 401/403/503 states do not fall back to unauthenticated routes; no public graph, private thread or evaluator/assessor detail leakage.

## 5. Status and non-claims

- This batch is static inspection of selected source methods at the pinned PR #14 SHA.
- No test, CI workflow, runtime reproduction, database fault injection or penetration test was run.
- No application source or runtime policy was changed.
- No capability is accepted by this document.
- Whetzy remains a separate business unit/repository and was not accessed or changed.
- No merge, rebase, force-push, deployment, provider activation, external publication or financial action occurred.

## 6. Next audit action

Before implementing any of these fixes, inspect the exact KnowledgeRegistry implementation and every caller/route for graph, coordination, career, merit and succession. Then create bounded implementation packages with regression tests on the implementation branch. Preserve the existing stacked PR dependency chain; do not merge or retarget PR #14/#20/#23 as part of this audit.


## Supersession notice — Batch 26 (2026-11-26)

This batch was authored against an earlier PR #14 source baseline. Its statements that CoordinationFabric thread ACL is compartment-wide and Academy assessment is split across commits are **superseded and incorrect for current PR #14 head**. Current source requires direct thread participation and uses one transaction for Academy + KnowledgeRegistry assessment writes; regression tests exist but have not been executed in this audit. See `WI_AUDIT_RECONCILIATION_AND_EVIDENCE_CORRECTION_BATCH_26.md` for current-head evidence. InstitutionalGraph's lack of principal/compartment filtering and split writes remain valid as a latent issue, but it is not constructed by the inspected RuntimeHost nor exposed by the inspected Mission Control routes. Do not treat the superseded findings as current exposed P0 defects.


## Supersession notice — AXIOM-113 (2026-12-09)

The WI-GRAPH-01 transaction and database-identity statements above are historical and stale against current source snapshot `532429dd678cfc03909de2957194901d275d7dcb`. Current `src/wi/institutional.py`:
- resolves the configured database and rejects an EventLedger on a different file;
- wraps `add_node` and `add_edge` in `BEGIN IMMEDIATE` and calls `append_in_transaction` using the same connection;
- verifies FGT Owner sessions on that transaction when the trusted façade supplies them;
- provides `InstitutionalGraphOwnerAccess`, whose reads require an explicit compartment and filter edge plus both endpoints.

Existing `tests/test_institutional.py` includes graph projection/ledger rollback, database mismatch, Owner-session transaction binding, revoked-session denial and compartment-confined read cases. They are authored but not executed.

RuntimeHost now constructs the graph and trusted façade when OwnerSessionAuthority is present; Mission Control validates canonical database/session binding and attaches the façade to the server. The current Mission Control module contains no graph HTTP route; the graph remains an internal attached service, not a proven external endpoint. Raw graph primitives still accept caller-supplied actor strings and unscoped internal reads when called without the façade, so keep the façade boundary and route/tool inventory mandatory before exposure. See AXIOM-113.
