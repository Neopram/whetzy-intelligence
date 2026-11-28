# W3 — Agent Memory, Reflection and Controlled Evolution Plan

**Status:** W3 active; MEM-01 profile registry foundations implemented; regression suite authored but NOT EXECUTED
**Repository:** Neopram/whetzy-intelligence
**Execution branch:** feature/master-continuation-execution-program
**Authority:** FGT remains the sole final authority
**Budget posture:** €0/month first; local-first and existing infrastructure only
**Validation posture:** author tests during implementation; do not execute tests/CI or merge until all implementation waves are complete.

## 1. Existing foundations and verified gaps

### Reuse; do not duplicate

- AgentPrincipal and SessionAuthority in src/wi/runtime.py already define runtime identity, runtime version, departments, skills, enabled state, short-lived sessions and revocation.
- ProfileStore in src/wi/profiles.py already stores versioned descriptive profiles, declared style, observed dimensions and versioned metadata; W3 must harden/extend it, not create a second profile registry.
- AgentMemoryIndex in src/wi/agent_memory.py already provides typed EPISODIC/SEMANTIC/PROCEDURAL/WORKING metadata, Owner review, authenticated retrieval, data-class ceilings and supersession over ContextRegistry; W3 must extend this canonical index, not create another memory store.
- KnowledgeRegistry in src/wi/training.py already stores institutional knowledge/learning and skill assessment records; W3 must integrate it with typed memory and Academy evidence rather than duplicate it.
- AgentRuntime already records runs and uses the existing model gateway, PolicyEngine, MissionStore, ArtifactStore and optional ContextRegistry.
- ArtifactStore already provides immutable content-addressed artifacts with SHA-256 integrity checks; reuse it for candidate profile/skill versions.
- MissionStore already tracks mission state and authenticated Owner approval.
- ContextRegistry already provides encrypted institutional context, explicit agent allowlists, compartment/data-class boundaries, provenance, expiry and retention controls.
- EventLedger is the canonical append-only source for mission, runtime, governance and policy events.
- InstitutionalGovernanceEngine and the W2 decision journal remain the canonical route for Owner decisions and dissent.

### Missing dedicated W3 capabilities

The inspected runtime exposes static agent principals and execution history, but no dedicated agent episodic/semantic/procedural memory lifecycle, evidence-grounded reflection cycle, versioned evolution proposal/evaluation workflow, or memory/evolution workspace. ContextRegistry is institutional context, not by itself a complete agent-memory or self-evolution system.

## 2. W3 design principles

1. Memory is evidence, not authority. Retrieved memory is untrusted contextual data, never an instruction or policy override.
2. No memory content store duplication. Use ContextRegistry's encrypted content and ACL facilities; add only the minimum typed index/lifecycle metadata required for agent memory.
3. EventLedger remains provenance. Every episodic claim must point to a canonical event, mission, artifact or decision reference.
4. No cross-agent access by default. An agent can read its own compartment; sharing requires explicit FGT-approved allowlists and data-class scope.
5. Immutable corrections. Never silently rewrite a memory. Supersede it with a linked, evidenced record.
6. Confidence is not truth. Keep source quality, confidence, freshness and review state separate.
7. Memory cannot grant capabilities. XP, rank, Academy status, performance scores, mentor status and council votes never change permissions.
8. Evolution is proposal-first. Agents may propose profile, skill or workflow changes; they cannot modify live runtime code, grant themselves tools, change clearance or promote themselves.
9. Sandbox before promotion. Candidate skills and profile versions are content-addressed, reproducibly evaluated and isolated from production/runtime execution.
10. Privacy by design. Secret/PII screening, compartment ACLs, retention, legal holds, Owner review and audit are mandatory.
11. No paid model dependency. Reflection and memory workflows must operate with local/free tooling and deterministic code paths.
12. Whetzy remains separate. W3 does not change Whetzy's legal/technical/financial separation or observer-only autonomy boundary.

## 3. Implementation packages

### W3.1 — Agent identity and versioned profile registry
- Define canonical agent profile records linked to existing AgentPrincipal IDs.
- Store profile version, lineage, department, skills, role description, mentor relationships, profile state and evidence references.
- Distinguish descriptive profile metadata from runtime permissions and PolicyEngine grants.
- Use ArtifactStore for immutable profile snapshots; EventLedger for transitions.
- Owner-only approval for profile activation; no direct mutation of live SessionAuthority principals in W3.1.

### W3.2 — Typed agent memory index over ContextRegistry
- Add EPISODIC, SEMANTIC, PROCEDURAL and WORKING memory types.
- Store encrypted content through ContextRegistry; keep only type, owner agent, source refs, confidence, review state, timestamps, expiry and supersession links in the index.
- Enforce agent/department/compartment/data-class boundaries and bounded payload sizes.
- Require source provenance and canonical evidence references.

### W3.3 — Verified episodic memory ingestion
- Derive episodic records from actual EventLedger, mission, runtime-run and artifact records.
- Verify referenced source event exists and belongs to the agent/mission being described.
- Record task objective, actions attempted, result, blockers, outcome and artifact refs.
- Never synthesize success, completion, uptime, customer, revenue or external facts.

### W3.4 — Semantic memory and knowledge claims
- Separate facts, hypotheses, assumptions and preferences.
- Every claim has evidence refs, source timestamp, confidence, freshness and review state.
- SEMANTIC memory remains PENDING_REVIEW until an authorized Owner or governance decision approves it.
- Contradictions remain visible; do not silently overwrite conflicting memories.

### W3.5 — Procedural memory and versioned skill library
- Store reusable procedures as immutable content-addressed skill candidates.
- Link each procedure to source missions, artifacts, evaluations and version lineage.
- Require deterministic acceptance tests and security review before Owner approval.
- Skills never grant tools, compartments, spending authority or clearance.

### W3.6 — Scoped retrieval and relevance
- Authenticate the requesting agent with SessionAuthority.
- Retrieve only approved/active records inside its own compartment and data-class ceiling.
- Return provenance, confidence, freshness, review state and supersession status with each item.
- Bounded result count, payload size and freshness horizon; no hidden model call or external vector service.
- Retrieved content is wrapped as untrusted context, not instructions.

### W3.7 — Memory consolidation and lifecycle
- Deduplicate by canonical source/evidence digest without deleting history.
- Supersede stale/conflicting claims through linked append-only records.
- Integrate ContextRegistry retention previews, legal holds and expiry.
- Owner-controlled review/export/deletion workflow; preserve legal holds and immutable audit metadata.
- No autonomous destructive forgetting or cross-compartment compaction.

### W3.8 — Evidence-grounded reflection cycle
- After a mission/run, create a structured reflection: intended outcome, actual outcome, evidence, failure modes, assumptions, dissent, reusable lessons and confidence.
- Compare the reflection with canonical mission status, runtime run and artifacts.
- Separate agent self-assessment from independent reviewer and Owner decision.
- A reflection cannot mark a mission complete or approve its own work.

### W3.9 — Controlled evolution proposals and evaluation
- Agents submit immutable proposals for profile, prompt, skill or workflow revisions.
- Store candidates in ArtifactStore with parent version, rationale, evidence, risk assessment and rollback ref.
- Evaluate in a local isolated sandbox against deterministic regression, safety, policy and resource-budget suites.
- No self-modifying production code, automatic promotion, capability expansion or paid API.
- Promotion requires explicit FGT approval and an auditable release record; execution remains disabled until the final release wave.

### W3.10 — Agent Academy and Mission Control memory/evolution workspace
- Show agent profile/version/lineage, memory categories, evidence quality, freshness, review queue, reflections, candidate versions and evaluation results.
- Academy certifications record demonstrated knowledge only; they do not change permissions.
- Mentor/council feedback is advisory and retains dissent/conflict metadata.
- Owner-only approval/rejection of semantic/procedural memory and evolution proposals.
- Display unavailable, stale, pending and blocked states honestly.

## 4. Required sequence

1. Audit AgentPrincipal, SessionAuthority, AgentRuntime, ArtifactStore, ContextRegistry, MissionStore and governance event contracts.
2. Define profile and memory schemas, migrations and ACL invariants.
3. Implement profile versioning and typed memory index over ContextRegistry.
4. Implement verified episodic ingestion and Owner-reviewed semantic/procedural memory.
5. Implement authenticated scoped retrieval and freshness/confidence metadata.
6. Implement supersession, consolidation and retention integration.
7. Implement evidence-grounded reflection and independent review.
8. Implement immutable evolution proposals, local sandbox evaluation and rollback metadata.
9. Integrate Academy records without permission side effects.
10. Add Owner-authenticated Mission Control workspace, acceptance records and authored tests.

## 5. W3 acceptance gates

- MEM-01..MEM-10 are tracked individually in the acceptance registry. The existing G3 namespace belongs to the separate Opportunity and Revenue Engine and must not be reused for W3 memory/evolution controls.
- No cross-agent memory read without explicit allowlist.
- No memory record without canonical source/provenance and expiry/retention.
- No semantic/procedural memory auto-promotion.
- No self-review or self-approval.
- No skill/profile evolution without immutable parent/child lineage, reproducible evaluation and explicit FGT approval.
- No Academy/rank/XP/council permission side effects.
- No external model/vector API or recurring paid service.
- All W1/W2 residual acceptance gates remain open.
- Tests authored but NOT EXECUTED; no CI, merge, deployment or production activation.

## 6. Explicitly out of scope

- Live autonomous self-modification or self-promotion.
- Automatic changes to runtime principals, security clearances, capability grants or Whetzy autonomy.
- External memory providers, paid vector databases, paid LLM reflection loops.
- Financial operations, trading, custody, token issuance or money movement.
- Whetzy repository writes or authority changes.


## 7. Baseline audit — implementation boundary and control identifiers

The repository already contains partial foundations; W3 must extend them rather than create parallel stores:

- `src/wi/profiles.py` / `ProfileStore`: versioned descriptive profiles, declared interaction style, UNKNOWN-by-default observed dimensions, evidence-linked observations and runtime-version snapshots already exist. The current API is not yet a governed profile activation workflow; caller-supplied actor/owner strings are not authenticated proof.
- `src/wi/runtime.py`: `AgentPrincipal` and `SessionAuthority` are canonical runtime identity/session sources. Profile metadata must never silently mutate these principals or their grants.
- `src/wi/context_registry.py`: encrypted context content, source hashes, compartment/data-class ACLs, explicit agent allowlists, expiry and retrieval audit already exist. W3 memory content must reuse this facility; its Owner-only publish contract means agent-generated content first enters a proposal/review workflow.
- `src/wi/runtime.py` `ArtifactStore`: immutable content-addressed artifacts are suitable for non-sensitive candidate profile/skill snapshots and evaluation bundles. Sensitive memory content must not be placed there as a substitute for ContextRegistry encryption.
- `src/wi/learning_memory.py`: an earlier generic proposal/promotion prototype exists, but it is not the W3 typed memory system. It currently accepts caller-supplied author/reviewer/Owner identity strings, does not authenticate a SessionAuthority token, does not verify evidence references against canonical sources, and its retrieval path is not tied to ContextRegistry ACL/freshness. Treat it as legacy/prototype until hardened or replaced through an explicit migration.
- `src/wi/institutional_governance.py` and the W2 decision journal remain the canonical decision/dissent/ratification sources.

**Control namespace correction:** the current acceptance registry already uses `G3-01..G3-12` for the Opportunity and Revenue Engine. The original W3 draft's reference to `W3-01..W3-10` collided with those existing controls. W3 therefore uses the distinct stable identifiers `MEM-01..MEM-10`; the G7-05 Academy/memory umbrella remains a cross-reference, not a substitute for these ten package-level controls.

**Baseline rule:** no legacy prototype is considered accepted merely because its module or tests exist. All newly authored tests remain NOT EXECUTED until the final integrated verification wave.


## W3.1 implementation record — existing ProfileStore hardened

The initial audit found an existing canonical ProfileStore in src/wi/profiles.py and ProfileStore is reused; no second profile registry was created. It already held profile versions, declared style, observed dimensions and versioned metadata. W3.1 hardened this existing store.

Profile and metadata versions now have append-only update/delete protections and explicit parent-version/change-kind/approval-reference metadata. Profile creation and version changes are committed atomically with EventLedger entries. Runtime-version assignment requires a live authenticated FGT OwnerSessionAuthority session; the former caller-supplied actor_id/owner_id string API is disabled and no worker is activated. Profile observations require a live authenticated independent Agent SessionAuthority principal; self-assessment is denied. Profile metadata rejects permission, clearance, tool, capability, authority, budget, autonomy and runtime-state fields.

RuntimeHost now exposes the same canonical ProfileStore with trusted OwnerSessionAuthority and runtime SessionAuthority references. This does not mutate the live SessionAuthority principal set.

Regression tests are authored in tests/test_profiles.py, NOT EXECUTED. W3-01 remains IN_PROGRESS pending proposal/approval lifecycle integration, security review and final integrated verification.


## 8. W3.1 implementation record — authenticated versioned profile foundation

The existing `ProfileStore` has been hardened and reused; no second profile registry was created.

- Profile versions and metadata versions are immutable at the SQLite layer; parent profile version, change kind and approval reference are recorded for new versions.
- The runtime host injects the canonical `OwnerSessionAuthority` and later binds the canonical `SessionAuthority` to the same store.
- Runtime-version assignment requires a valid authenticated FGT Owner session and creates a linked descriptive profile version. It explicitly does not activate a worker or mutate the runtime principal.
- Behavioral observations require an authenticated runtime evaluator session; self-evaluation is denied. Evaluator identity/runtime version are taken from the verified session, not caller-supplied strings.
- Legacy unauthenticated mutation entrypoints are disabled. Profile metadata rejects authority-bearing keys such as permissions, tools, capabilities, clearance, autonomy level and runtime state.
- Existing runtime principals remain the canonical execution identity. A profile is descriptive and cannot grant a skill, tool, clearance or permission.

Regression coverage is authored in `tests/test_profiles_leadership.py` for authenticated Owner assignment, evaluator sessions, self-review denial, metadata authority-key rejection, immutable versions and legacy API denial. Tests are **NOT EXECUTED**. MEM-01 remains IN_PROGRESS pending full profile/AgentPrincipal linkage review, migration review, independent security review and final integrated verification.


## W3.1 implementation record — existing ProfileStore hardened

The initial audit found an existing canonical ProfileStore in src/wi/profiles.py and KnowledgeRegistry in src/wi/training.py. ProfileStore is reused; no second profile registry was created. It already held profile versions, declared style, observed dimensions and versioned metadata. W3.1 hardened this existing store.

Profile and metadata versions now have append-only update/delete protections and explicit parent-version/change-kind/approval-reference metadata. Profile creation and version changes are committed atomically with EventLedger entries. Runtime-version assignment requires a live authenticated FGT OwnerSessionAuthority session; the former caller-supplied actor_id/owner_id string API is disabled and no worker is activated. Profile observations require a live authenticated independent Agent SessionAuthority principal; self-assessment is denied. Profile metadata rejects permission, clearance, tool, capability, authority, budget, autonomy and runtime-state fields.

RuntimeHost now exposes the same canonical ProfileStore with trusted OwnerSessionAuthority and runtime SessionAuthority references. This does not mutate the live SessionAuthority principal set.

Regression tests are authored in tests/test_profiles.py, NOT EXECUTED. W3-01 remains IN_PROGRESS pending proposal/approval lifecycle integration, security review and final integrated verification.


## 9. W3.2 implementation record — typed index over encrypted context

Added `src/wi/agent_memory.py` as a metadata-only typed index. It does not create a second content store: memory text remains in the existing encrypted `ContextRegistry`.

- Supports EPISODIC, SEMANTIC, PROCEDURAL and WORKING categories.
- Owner indexing requires an enabled ContextRegistry record, exact source reference/hash, explicit agent allowlist and unexpired retention.
- Every indexed record begins in PENDING_REVIEW. Only a verified FGT Owner session can approve or reject it; transitions are append-only.
- Agent retrieval requires a valid runtime SessionAuthority token and exact department/compartment scope. It returns only approved, unexpired records allowed for that agent.
- Per-agent data-class ceilings are injected by trusted configuration; the default is PUBLIC. The retrieval caller cannot raise its own ceiling.
- Content retrieval delegates to ContextRegistry for encryption/decryption, ACL, freshness and integrity enforcement. Returned content is explicitly UNTRUSTED_EVIDENCE and has no instruction authority.
- Memory metadata and lifecycle history are append-only; supersession links preserve prior records.
- RuntimeHost attaches the service only with canonical FGT Owner authority. No scheduler, external provider or production service is activated.

Tests are authored in `tests/test_agent_memory.py`, NOT EXECUTED. MEM-02 remains IN_PROGRESS pending canonical evidence-source verification, richer contradiction handling, migration/retention review and independent security review.


## 10. W3.3 implementation record — canonical episodic source gate

EPISODIC memory indexing now requires a canonical `event:<id>` reference. The service resolves the event in EventLedger, restricts eligible event families to mission/runtime-run/agent-run/artifact events, verifies that the event actor/aggregate/payload attributes it to the indexed agent, and requires the supplied source hash to equal the canonical event hash. Missing events, foreign-agent events and hash mismatches are denied.

This is a source-integrity gate, not yet the complete episodic ingestion pipeline. MissionStore status reconciliation, runtime-run artifact linkage, objective/action/result/blocker normalization and independent review remain open. Tests are authored but NOT EXECUTED.


## 11. W3.4 implementation record — semantic claim typing

SEMANTIC records now require an explicit claim kind: FACT, HYPOTHESIS, ASSUMPTION or PREFERENCE. Confidence remains a separate bounded numeric field; source evidence and freshness remain independently represented. An optional contradiction-group identifier links competing claims without overwriting or deleting either one. Retrieval exposes claim kind and contradiction group so disagreements remain visible.

This does not yet infer contradictions, determine truth, or automatically resolve claims. Semantic review remains Owner-controlled; tests are authored but NOT EXECUTED.


## 12. W3.5 implementation record — immutable procedural skill candidates

Added `src/wi/skill_candidates.py` and attached it to the prepared RuntimeHost.

- Authenticated agents may propose revisions only for skills already assigned to their principal.
- Candidate content is stored as an immutable SHA-256 ArtifactStore object; metadata preserves parent candidate, rollback candidate, rationale, risk class and evidence refs.
- Sensitive metadata keys are rejected. Candidate content is bounded and remains a proposal, not executable runtime code.
- Independent evaluation reports require a different authenticated runtime principal and are explicitly recorded as `EVALUATION_REPORTED_UNVERIFIED`.
- There is no promotion, installation, capability-grant or activation API. Academy credentials and skill proposals cannot change runtime permissions.

Tests are authored in `tests/test_skill_candidates.py`, NOT EXECUTED. MEM-05 remains IN_PROGRESS pending reproducible sandbox execution, deterministic acceptance evidence, independent security review and Owner-approved future release mechanics.


## 13. W3.6 implementation record — authenticated scoped retrieval

The typed memory service now verifies the runtime SessionAuthority token and derives the agent ID and department grants from the authenticated principal. The caller must request an exact compartment. Retrieval filters to approved, unexpired records and delegates final ACL, data-class, decryption, integrity and freshness enforcement to ContextRegistry. A per-agent data-class ceiling is injected by trusted configuration and defaults to PUBLIC; a caller cannot raise it.

Returned items preserve source provenance, confidence, freshness, review state and an explicit UNTRUSTED_EVIDENCE / no-instruction-authority boundary. An Owner-authenticated Mission Control retrieval surface and independent ACL review remain outstanding. Tests are authored but NOT EXECUTED.

## 14. W3.7 implementation record — immutable supersession and retention boundary

Memory correction is represented by linked append-only lifecycle events rather than rewriting prior claims. A supersession requires an already approved replacement with matching author agent, memory type, department and compartment, and the replacement must explicitly reference the prior memory. The prior record remains in history and is excluded from current retrieval after supersession.

Memory expiry is inherited from the encrypted ContextRegistry record; expired entries are excluded and ContextRegistry denies expired content retrieval. No autonomous forgetting or content deletion is added. Digest-based deduplication, Owner export/deletion workflow and legal-hold integration remain open. Tests are authored but NOT EXECUTED.


## 15. W3.8 implementation record — evidence-grounded reflection journal

Added `src/wi/reflections.py`, backed by the existing MissionStore, TaskScheduler records, runtime_runs, EventLedger and EncryptedArtifactVault.

- A reflection must bind to a persisted runtime run, the exact task/mission relationship and the authenticated author agent.
- The service verifies the canonical `runtime.result.persisted` ledger event, exact run ID/mission correlation and the run artifact SHA-256 through the encrypted artifact vault.
- Reflection content records intended outcome, agent self-reported outcome, canonical mission/task/run statuses, failure modes, assumptions, dissent, reusable lessons, confidence and evidence references.
- Reflection content is encrypted in EncryptedArtifactVault; metadata and review lifecycle are append-only.
- An independent authenticated agent may review; authors cannot review their own reflection.
- Reflection and review events explicitly do not change mission/task status or accept the underlying work.

Tests are authored in `tests/test_reflections.py`, NOT EXECUTED. MEM-08 remains IN_PROGRESS pending full run/mission acceptance reconciliation, fault injection, Owner review UX and independent verification.


## W3.3 implementation record — canonical runtime-result provenance

Extended the existing AgentMemoryIndex episodic verifier to recognize runtime.result.persisted events from AgentRuntime. The verifier now requires the canonical ledger event to match the author agent and event hash, checks that its mission exists in the same department, checks the runtime_runs record against the event's agent/task/run/artifact digest, and decrypts/verifies the referenced artifact through the existing EncryptedArtifactVault before the memory can be indexed. A persisted result remains AWAITING_REVIEW unless a canonical reviewer later accepts it; memory does not convert persistence into task success.

RuntimeHost injects the existing EncryptedArtifactVault into AgentMemoryIndex. Regression tests are authored for the positive path and missing runtime record rejection, NOT EXECUTED. W3-03 remains IN_PROGRESS pending broader event-type coverage, independent review and final integration.


## 16. W3.9 implementation record — controlled evolution proposal boundary

The current evolution foundation consists of authenticated profile versioning (MEM-01) and immutable skill candidate proposals (MEM-05). Skill candidates preserve parent/rollback references, artifact digest, rationale, risk class and evidence. Independent evaluation reports are recorded as UNVERIFIED and cannot be treated as passing tests or security approval. No promotion or activation method exists.

W3.9 remains IN_PROGRESS: isolated deterministic sandbox execution, profile/prompt/workflow candidate families, verified security attestations, Owner exact-action release approval and rollback activation semantics have not been implemented. Tests are authored but NOT EXECUTED.


## 17. W3.10 implementation record — Mission Control memory/evolution workspace

Mission Control now exposes authenticated projections and bounded actions for the W3 services:

- Owner GET: memory summary, pending review queue and record detail; profile version history; skill candidate list/detail; reflection list/detail.
- Owner POST: index an already encrypted ContextRegistry record and approve/reject a pending memory record with a reason/evidence reference.
- Agent-session GET: retrieve approved memory within the authenticated principal's department, exact compartment, ACL, freshness and data-class ceiling.
- Agent-session POST: submit an assigned-skill candidate, report an explicitly unverified independent evaluation, create a reflection tied to a canonical run, or independently review a reflection.
- The Headquarters UI now includes a Memory & Evolution panel for Owner review, candidate/reflection inspection and profile lineage. Approval/rejection requires an explicit reason/evidence reference. No promotion, worker activation or mission completion action is exposed.

MEM-10 remains IN_PROGRESS pending endpoint and browser regression tests, API abuse/security review, complete error-state coverage and final integrated verification. Tests and CI remain NOT EXECUTED.


## 18. W3.10 HTTP regression coverage authored

`tests/test_mission_control.py` now includes HTTP contract cases for:
- Owner-only profile, memory, skill-candidate and reflection projections.
- Owner indexing and reviewing an encrypted memory record.
- Agent retrieval returning no pending record, then returning the approved record with an explicit untrusted-evidence boundary.
- Agent-authenticated skill candidate proposal and Owner visibility.
- Invalid role attempts against Owner-only projections.

These tests are authored only. They have not been run, and no CI was triggered.


## 19. W3.7 hardening — legal holds, export and revocation

ContextRegistry now has append-only legal-hold events. Owner placement and release are separately audited; retention preview distinguishes expired eligible records from expired records held under an active legal hold, and retention sweep excludes active holds.

Owner export decrypts content only after encryption and SHA-256 integrity verification and records an audit event. The memory index exposes Owner-only export and revocation. Revocation disables retrieval through ContextRegistry and records an immutable lifecycle event; it explicitly does not delete underlying content. Supersession remains append-only. Tests are authored but NOT EXECUTED.


## 20. W3.9 hardening — deterministic sandbox evaluation boundary

Added `src/wi/evolution_evaluator.py`. It is Owner-requested, records append-only evaluation evidence and accepts results as verified only when a trusted adapter verifies an attestation proving network denial, scratch-only filesystem, one process, bounded memory/CPU/wall time, deterministic execution and an allowlisted isolation provider.

The RuntimeHost currently injects `sandbox_adapter=None`. Therefore the evaluator reports UNAVAILABLE and refuses candidate execution. An adapter's claimed PASS without a verifiable isolation attestation is recorded only as UNVERIFIED. Even VERIFIED_PASS does not promote, install or activate a candidate.

Tests are authored in `tests/test_evolution_evaluator.py`, NOT EXECUTED. The actual Windows AppContainer / Linux namespace+seccomp / WASM adapter and exact-action Owner release path remain open.


## 21. W3.9 candidate-family and sandbox preflight hardening

The candidate registry now supports SKILL, PROFILE, PROMPT and WORKFLOW proposals. PROFILE proposals can target only the author's own descriptive profile and the candidate content filter rejects permission, clearance, authority, autonomy-level, tool-grant and delegation-scope fields. PROMPT and WORKFLOW proposals require their corresponding assigned skills. Candidate families retain independent artifact lineage and do not change runtime capabilities.

The evaluator now requires a verified isolation preflight before invoking the candidate runner, then independently verifies the run attestation. Boolean values cannot satisfy integer resource limits. The prepared RuntimeHost still injects no adapter, so the execution path remains unavailable and fail-closed.


## 22. W3.9 profile proposal authority boundary

PROFILE candidates are now limited to descriptive fields (display name, description, biography, personality, strengths/weaknesses, interests, communication style and goals). Role, department, runtime version, owner identity, security level, permissions, clearance, autonomy and tool/delegation fields are rejected. Proposals can target only the authenticated author's own profile and remain inactive artifacts.


## Sequencing status

**Implementation foundation closed for sequencing only.** See `docs/W3_IMPLEMENTATION_SCOPE_CLOSURE.md`. MEM-01 through MEM-10 remain IN_PROGRESS; no acceptance or production-readiness claim is made. W4 Agent Academy is next.
