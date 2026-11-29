# WI W3 Memory, Reflection and Controlled Evolution Code Reality Audit — Batch 14

**Date:** 2026-11-26  
**Code baseline:** PR #14 implementation branch at `04554478208b1ef76ea1ebb338fae092082c4ae6`  
**Scope:** AgentMemoryIndex, ContextRegistry, legacy LearningMemory, reflections, skill candidates, EvolutionEvaluator and continuity.

## 1. Current authenticated memory foundation

### AgentMemoryIndex
`src/wi/agent_memory.py` is the current memory index:
- Owner session required to index, review, supersede, export and revoke;
- runtime Agent session required to retrieve;
- exact agent/department/compartment/data-class/allowed-agent checks;
- source provenance validation for episodic and runtime-result memories;
- semantic memory distinguishes FACT/HYPOTHESIS/ASSUMPTION/PREFERENCE;
- immutable metadata and lifecycle-event triggers;
- Owner review state before a memory is retrievable;
- supersession preserves author, type, department and compartment;
- retrieval returns content/provenance as UNTRUSTED_EVIDENCE with no instruction authority;
- memory expiry and revocation are checked before retrieval.

This is a meaningful, authenticated and compartment-aware foundation.

### ContextRegistry
`src/wi/context_registry.py`:
- refuses plaintext publication/retrieval if no encryption provider;
- encrypts context payloads and verifies SHA-256 after decryption;
- enforces department, compartment, allowed-agent and data-class policies;
- supports Owner-only publication, export, disable, legal hold and retention preview/sweep;
- denies retrieval of expired/disabled context;
- appends ledger events for publication, retrieval, export, disablement and retention.

RuntimeHost constructs ContextRegistry with the optional `artifact_encryption_provider`. The inspected Mission Control startup does not inject a production encryption provider, so the default prepared host is fail-closed for memory/context publication and retrieval.

## 2. MEM-01 — AgentRuntime does not automatically retrieve AgentMemoryIndex

**Evidence**
- `AgentMemoryIndex.retrieve` is exposed through authenticated `GET /api/agent/memory`.
- `AgentRuntime.execute_one` does not call `AgentMemoryIndex.retrieve`.
- Task execution only retrieves context if the task payload already contains explicit `context_refs`; it calls ContextRegistry directly with those references.
- The model prompt receives retrieved context as untrusted evidence, not instructions.

**Reality:** memory can be retrieved through the Agent API or explicitly attached to a task by reference, but there is no automatic memory selection/ranking/injection loop for every task. A memory index existing in RuntimeHost does not mean every agent task uses it.

**Closure:** define a deterministic memory retrieval contract: agent session → task/mission lease → department/compartment → data-class ceiling → memory types/freshness → relevance ranking → bounded context budget → prompt injection as untrusted evidence. Add tests proving no cross-compartment retrieval, no expired/disabled memory, no unauthorized memory types and no instruction authority.

## 3. MEM-02 — Context encryption is unavailable by default and retention sweep is not wired

- ContextRegistry is created with optional encryption provider; Mission Control does not inject one by default.
- `publish` and `retrieve` fail closed when protection is unavailable.
- Expiry is enforced at retrieval time.
- `retention_sweep` disables expired records and appends an event in the same DB transaction; it does not physically delete ciphertext.
- No Mission Control route invokes `retention_preview` or `retention_sweep`.
- No scheduled retention worker is attached to RuntimeServiceRunner.

**Reality:** expiry blocks access, but there is no default encryption provider, scheduled retention job or physical deletion/crypto-shredding. The retention period currently means access expiry/disablement, not guaranteed erasure from disk.

**Closure:** Owner provisions a production encryption provider; define retention as one of (a) access disablement with documented encrypted archival retention, or (b) physical ciphertext deletion/key destruction after legal-hold checks. Add explicit Owner routes and bounded scheduled sweep, deletion evidence, legal-hold tests, backup expiry and restore tests. Never call access disablement “data deletion.”

## 4. MEM-03 — Legacy LearningMemory remains instantiated but is not the current authenticated memory service

`src/wi/learning_memory.py` is an older 96-line proposal/promote primitive:
- uses caller-supplied raw `author_id`, `reviewer_id` and `owner_id` strings;
- has no OwnerSessionAuthority or RuntimeSessionAuthority;
- stores proposal summaries/evidence refs and memory-version metadata in SQLite without encrypted artifact storage or DB immutable triggers;
- accepts artifact refs and SHA-256 strings without resolving/verifying the artifact;
- promotion accepts a non-empty opaque `approval_ref`;
- reviews require two positive reviewer IDs but do not authenticate the reviewers or prove department independence;
- `list_memory` trusts caller-supplied reader ID and compartment set;
- Mission Control instantiates it and exposes only `GET /api/learning/summary`, which returns counts; no proposal/review/promote HTTP routes call this service.

**Reality:** this is a legacy/unwired primitive used for a public-local count summary, not the current memory index. The current service is AgentMemoryIndex + ContextRegistry. Its unauthenticated low-level methods must not be wired into runtime or UI.

**Closure:** mark it LEGACY_ONLY and remove it from new runtime paths after a consumer/reference audit; or replace it with an authenticated wrapper that uses Owner/Agent sessions, encrypted artifacts, verified evidence, immutable lifecycle events and independent reviewer authority. Keep the public summary aggregate-only or Owner-gate it.

## 5. MEM-04 — Reflections are evidence-bound, but not automatically promoted into memory

`ReflectionJournal`:
- requires an authenticated Agent session;
- binds reflection to an existing runtime run, task, mission and exact persisted runtime result event;
- verifies exact artifact hash and requires evidence refs for both artifact and event;
- stores reflection content through ArtifactVault;
- leaves mission/task status unchanged;
- requires a different reviewer with review/audit skill;
- records PENDING_REVIEW → REVIEWED/REJECTED as append-only lifecycle events.

**Limitations:** reviewer independence is based on author inequality and review/audit skill; there is no distinct-department or research-team conflict check. A reviewed reflection is not automatically indexed or promoted into AgentMemoryIndex; Owner must separately index/review context.

**Closure:** decide whether independent review requires a different department; add conflict-of-interest declaration and reviewer assignment evidence; define an explicit, Owner-approved bridge from reviewed reflection to context publication and AgentMemoryIndex, preserving original evidence and not treating self-report as acceptance.

## 6. MEM-05 — Skill candidates are proposal/evaluation records, not deployable skills

`SkillCandidateRegistry`:
- Agent session required to propose;
- skill proposals may only target a skill assigned to the author's principal;
- profile proposals are restricted to descriptive fields and the author's own profile;
- prompt/workflow proposals require corresponding assigned skills;
- content is scanned for sensitive data and bounded to 200 KiB;
- artifacts are content-addressed and digest-verified;
- reviewer must differ from author;
- evaluation reports remain `EVALUATION_REPORTED_UNVERIFIED`;
- Owner views candidates; current response always reports `promotion_allowed=false` and `activation_allowed=false`.

**Reality:** candidates can be proposed and evaluation evidence recorded, but there is no promotion/activation method. This is intentionally safe. Reviewer report records are not proof that an evaluation actually ran; the state remains unverified until the sandbox evaluator verifies an attestation.

**Closure:** preserve proposal-only state until EvolutionEvaluator is operational. Add reviewer skill/department eligibility and conflict checks; ensure candidate artifacts are immutable; define versioned skill package format, rollback candidate, Owner approval and safe staged activation only after independent evaluation.

## 7. MEM-06 — EvolutionEvaluator is blocked because no sandbox adapter is injected

`EvolutionEvaluator` requires an adapter implementing preflight, attestation verification and candidate execution under declared resource limits. RuntimeHost explicitly constructs it with `sandbox_adapter=None`. The status reports execution disabled and no promotion/runtime activation. The Mission Control evaluate route returns 503 when no verified OS/WASM sandbox is configured.

**Reality:** evaluator code and tests exist, but no candidate can actually execute in the default WI runtime. No sandbox, isolation attestation or test-run evidence is active.

**Closure:** keep disabled until a trusted OS/WASM sandbox adapter has verifiable isolation, CPU/memory/time/network/filesystem limits, reproducible environment, signed attestation, cleanup and kill behavior. Add adversarial tests for escape, timeout, network, filesystem, resource exhaustion and forged attestation.

## 8. MEM-07 — Continuity module checks ledger integrity, not full model continuity or disaster recovery

`src/wi/continuity.py` contains a small `inspect_history` function that reports event-chain validity, event count, runtime versions and event types. It does not:
- export/backup encrypted context and artifacts;
- verify restore on another host/profile;
- compare model behavior or migrate memory between model versions;
- rehydrate agent state after a model/provider change;
- reconcile missing artifacts or keys.

**Closure:** define separate capabilities for ledger integrity, encrypted memory backup, artifact/key backup, restore drills, model-version continuity and migration validation. Do not equate a valid hash chain with a recoverable institutional memory system.

## 9. MEM-08 — Legacy LearningMemory summary is unauthenticated local read

Mission Control exposes `GET /api/learning/summary` before Owner/Agent authentication. It returns counts only, not proposal contents. Keep it aggregate-only and avoid using this endpoint for private memory details. If summary begins including agent names, topics, compartments or proposal IDs, require FGT auth.

## 10. W3 status

| Capability | Code reality |
|---|---|
| Context encryption/ACL | IMPLEMENTED_FAIL_CLOSED; production provider absent by default |
| Agent memory index | IMPLEMENTED_AUTHENTICATED_FOUNDATION |
| Memory provenance and review | IMPLEMENTED_FOUNDATION |
| Agent memory retrieval API | IMPLEMENTED; not automatically injected into every task |
| Retention preview/sweep | METHODS_EXIST; no Mission Control route or scheduled worker; sweep disables, not erases |
| Reflections | IMPLEMENTED_EVIDENCE_BOUND; no automatic memory promotion |
| Skill candidate proposals | IMPLEMENTED_PROPOSAL_ONLY |
| Evolution evaluation | IMPLEMENTED_BUT_SANDBOX_DISABLED |
| Legacy LearningMemory | LEGACY_UNAUTHENTICATED_PRIMITIVE; summary-only in current Mission Control |
| Cross-model continuity/restore | NOT_IMPLEMENTED_AS_FULL_CAPABILITY |

No encryption provider, sandbox, model migration, backup/restore or autonomous memory promotion was activated in this audit.

## 2.1 MEM-09 — Retrieval is exact-reference/recency based, not semantic vector retrieval

The inspected AgentMemoryIndex/ContextRegistry path retrieves by exact context references, department, compartment, data class, allowlist, expiry and freshness. AgentMemoryIndex orders eligible records by creation time and ContextRegistry supports published/freshness ordering. No embedding model, vector index, semantic similarity search or automatic associative retrieval path is present in these modules.

**Closure:** if semantic recall is required, add it as an optional derived index over already-approved encrypted context, preserve exact source refs and hashes, filter ACL/data class before ranking, treat results as untrusted evidence, and provide deterministic fallback to exact-reference retrieval. Do not send private context to an embedding provider unless separately authorized.
