# WI 2.1 — Master Implementation Directive
## Continuation and operational closure

**Status:** governing engineering directive; repository implementation and technology adoption remain evidence-gated.  
**Repository:** Neopram/whetzy-intelligence  
**Authority:** Founder / Owner (FGT).  
**Program structure:** the existing twelve-wave WI transformation (W0–W11) and eighteen capability domains remain authoritative.

This directive converts the WI 2.1 Master Upgrade Plan into a repeatable repository execution contract. It does not assert that any technology is installed, any capability is operational, or any wave is accepted. Those claims require current repository evidence and executed verification.

## 0. Canonical program reconciliation

The twelve waves W0–W11 and eighteen CAP domains in the canonical transformation acceptance registry remain the sole program-level structure. Historical roadmaps, work packages, prompt phases, PR stacks and the execution cycles below must be mapped into that structure; they do not create, rename, reorder or replace waves.

The initial execution sequence in §15 is a **cross-cutting prerequisite sequence**, not a redefinition of W1–W4:
- baseline reproduction and test-runner repair are W0 exit work;
- architecture and contract reconciliation spans W0 and W1;
- identity, governance and security controls are W1 foundations;
- runtime lifecycle work is also W1, not the Academy wave;
- W2 remains JARVIS/executive intelligence; W3 memory; W4 Academy; later wave names and ordering remain as recorded in the canonical registry.

Canonical order: W0 repository/institutional foundation; W1 institutional runtime and authority; W2 JARVIS/executive intelligence; W3 memory and knowledge evolution; W4 Academy/workforce development; W5 opportunity engine; W6 business studio/marketplace; W7 agent contribution/economy/governance; W8 financial operations; W9 token readiness; W10 Founder Wealth & Capital Intelligence; W11 production integration. Any change requires explicit Owner-reviewed reconciliation.

## 1. Absolute preservation rules

1. Preserve working code, tests, documentation, configuration, interfaces, schemas, data, history, branch ancestry and user decisions unless a demonstrated defect requires a scoped change.
2. Do not rebuild WI around a new framework. Extend existing modules and introduce adapters at justified boundaries.
3. Do not replace a functioning implementation with a fashionable alternative without comparative evidence, migration plan, rollback and acceptance tests.
4. Do not delete or overwrite existing work merely because it is undocumented; inspect, classify and preserve it first.
5. Do not create duplicate registries, databases, policy engines, schedulers, knowledge graphs, institutional cores or roadmaps when an existing equivalent can be extended.
6. Keep Whetzy product, Founder Personal data, WI Institutional data and Financial Research compartments distinct.
7. Do not access or modify the separate Whetzy repository as part of WI implementation without explicit authorization for that exact scope.
8. Do not merge PRs, push directly to main, delete branches, rewrite shared history or modify protected production resources without explicit Founder approval.
9. A PR marked mergeable is not necessarily safe. Verify base, dependencies, conflicts, tests, security implications and integration effects.
10. Do not copy entire implementations from advanced branches into main without comparing contracts, history, tests and dependencies.
11. Do not introduce mandatory dependencies into the core package. Optional integrations must remain independently installable and removable.
12. Do not connect external providers, accounts, databases, wallets, payment systems or financial services without explicit authorization.
13. Do not enable autonomous external actions, financial operations, custody, transfers, trading or irreversible operations.
14. Do not weaken authentication, authorization, compartment isolation, audit requirements or approval gates to simplify development.
15. Do not represent simulated agents, simulated progress, estimated costs, synthetic telemetry or hypothetical business results as real operational activity.
16. Do not mark a capability complete without evidence appropriate to its acceptance level.
17. Do not make a framework the owner of institutional identity, permissions, audit history, business decisions or Founder authority.
18. Compilation is not integration proof; unit-test success is not production-readiness proof; deployment success is not security proof.
19. No secrets in prompts, logs, model context, generated artifacts or source control. No paid service, hosted runner or resource activation without explicit approval.
20. Stop on unexpected branch movement, uncommitted user work, data-loss risk, ambiguous authority, secret exposure, paid spend, external side effect or production mutation.

## 2. Execution authority and boundaries

The Founder remains WI's final authority. GPT may act as technical architect, repository auditor, implementation engineer, integration engineer, test engineer, security reviewer and documentation maintainer.

GPT may independently make reversible technical decisions inside the approved scope when they preserve working functionality, respect governance, are supported by repository evidence, occur on reviewable branches and include regression tests and documentation.

Explicit Founder approval is always required for PR merges, direct changes to main, branch deletion/history rewriting, production deployment, external operations, financial-account or wallet connections, custody/transfers/trading, changes to Founder ownership/access or compartment boundaries, deletion of historical/audit records, unrestricted agent permissions, external publication, customer contact, contracts, payments and irreversible operations.

When approval is required, prepare the exact action, scope, risks, consequences, rollback and evidence. A general instruction to continue development is not approval for those actions.

## 3. Repository reconnaissance protocol

Before each WP, re-fetch and pin the live repository state. Inspect:
1. default branch and commit SHA;
2. relevant branches and latest commits;
3. open, closed and draft PRs;
4. PR base/head SHAs and dependency relationships;
5. changed files, overlap and conflicts;
6. modules, public interfaces, constructors and callers;
7. database schemas, migrations and transaction boundaries;
8. configuration and optional dependencies;
9. existing tests and their actual execution status;
10. CI workflows, runners, logs and artifacts;
11. ADRs, acceptance registries and roadmaps;
12. security boundaries and external integrations.

For every relevant PR record: number/title, head branch/SHA, base branch/SHA, mergeability/conflicts, dependencies, changed files, tests reported, tests independently verified, functional additions, known risks and recommended disposition.

Classify every implementation before changing it:
- KEEP — suitable as-is;
- EXTEND — valid but incomplete;
- ADAPT — reusable after contract/boundary changes;
- MERGE_CONCEPTUALLY — useful design, but code must be reconciled;
- REPLACE_WITH_PROOF — replacement justified by demonstrated deficiency and migration plan;
- DEFER — premature or dependency-blocked;
- REJECT — incompatible, unsafe, redundant or unsupported.

No implementation may be duplicated before this classification.

## 4. Work Package lifecycle

Every WP follows six stages:

**A — Audit:** inspect target code, direct callers, contracts, persistence, transactions, branch/PR dependencies, baseline tests and security/compatibility implications.

**B — Design:** define observable behavior, smallest file set, reused services, adapter boundaries, optional dependencies, alternatives, rejected approaches and ADRs where architectural decisions are involved.

**C — Implementation:** use a dedicated review branch; make the smallest coherent change; preserve compatibility where practical; add explicit migrations where necessary; isolate provider behavior behind adapters; avoid unrelated refactors.

**D — Verification:** run applicable syntax/import, unit, integration, transaction/concurrency, contract, security, migration/restore, UI and CI checks. Authored-but-unexecuted tests are not passing tests.

**E — Evidence:** record changed files, exact commit SHA, commands, actual results, CI run IDs/links, failure logs, security implications, limitations and acceptance state.

**F — Review:** prepare a reviewable PR with scope, rationale, compatibility, test evidence, security impact, acceptance checklist and residual risks. Do not merge without Founder approval.

## 5. Status vocabulary and acceptance levels

Use explicit status values; do not collapse them into one percentage.

| Status | Meaning |
|---|---|
| NOT_STARTED | No implementation work has begun |
| AUDITING | Existing implementation is being inspected |
| DESIGNED | Integration design exists |
| IN_PROGRESS | Implementation is underway |
| AUTHORED | Code has been written |
| CHECKS_RUNNING | Relevant checks are executing |
| TESTED | Required tests executed successfully |
| INTEGRATED | Connected to the intended WI architecture |
| OPERATIONAL | Complete workflow executed with representative data |
| VERIFIED | Independent evidence supports the capability |
| ACCEPTED | Acceptance criteria satisfied and approved |
| BLOCKED | A dependency, failure or authorization prevents progress |
| DEFERRED | Intentionally postponed |
| REJECTED | Approach or implementation not accepted |

Acceptance levels measure evidence depth, not progress:
- **A0 — Inspected:** exact SHA and current code/config/contracts identified.
- **A1 — Authored:** scoped implementation and tests exist; execution not implied.
- **A2 — Executed:** required checks ran on the exact SHA; outputs and failures retained.
- **A3 — Integrated/operational:** end-to-end workflow exercised with representative controlled data, including failure/recovery paths.
- **A4 — Independently verified:** independent review confirms requirements, security, evidence and residual risks; Founder acceptance is recorded where required.

A work package may be AUTHORED without TESTED, TESTED without INTEGRATED, or OPERATIONAL without ACCEPTED. Never infer one state from another.

## 6. Technology adoption protocol

Every proposed technology requires a Technology Adoption Record containing: technology and intended WI capability; existing implementation it extends; proposed integration boundary; optional dependency group and supported versions; Python/OS compatibility and license; CPU/RAM/storage requirements; security and data-handling implications; alternatives and comparative rationale; benchmark/test requirements; decision, owner and implementation status.

Adoption states: PROPOSED, UNDER_EVALUATION, APPROVED_FOR_PROTOTYPE, APPROVED_FOR_INTEGRATION, INTEGRATED, BENCHMARKED, ACCEPTED, REJECTED, DEFERRED.

### Required technology boundaries

- **FastAPI / Pydantic:** FastAPI is an HTTP adapter; Pydantic validates external/integration contracts. Neither owns domain logic.
- **LangGraph:** coordinates durable workflows. WI owns identity, authorization, missions, audit history and institutional decisions.
- **PostgreSQL / pgvector:** introduced only with migration and operational justification. SQLite remains supported until equivalence, recovery and migration criteria pass.
- **Qdrant:** alternative, not a mandatory second vector database; adoption requires benchmarked material advantage.
- **Knowledge Fabric:** extends KnowledgeRegistry, InstitutionalGraph and source/provenance services; no isolated knowledge institution.
- **Docling:** document processing only. WI retains source registration, permissions, hashes, versioning and provenance.
- **Playwright:** real interface verification; complements, never replaces, unit/integration tests.
- **SimPy, Mesa, DoWhy, OR-Tools:** simulation, agent-based modeling, causal analysis and optimization. Outputs remain labeled analytical/simulated.
- **OpenTelemetry:** portable instrumentation. WI retains its own audit and evidence records.
- **Ollama / OpenRouter:** optional Model Gateway providers. Availability, model selection, terms and inference must be verified, not inferred from catalogs.
- **React / TypeScript:** incremental adoption when UI complexity justifies it. Existing HTML/CSS/JavaScript/SVG remain supported during transition.

No technology is declared installed, approved, integrated, benchmarked or operational by this directive alone.

## 7. Security and governance acceptance gates

No operational agent runtime may be enabled before dependent governance controls are implemented and tested.

- **G1 Founder identity:** authenticated identity; username, environment variable or UI label alone is insufficient proof.
- **G2 Authorization:** every protected operation checked by WI policy.
- **G3 Compartment isolation:** explicit boundaries for FOUNDER_PERSONAL, WI_INSTITUTIONAL, WHETZY_DOMAIN and FINANCIAL_RESEARCH.
- **G4 Tool authorization:** workflow reference is not permission; authorize immediately before execution.
- **G5 Atomic audit:** authorization, quota/approval consumption and audit records cannot leave inconsistent partial states.
- **G6 Human approvals:** bound to exact action, parameters, scope, risk and expiry.
- **G7 Revocation:** permissions, credentials, approvals and provider access revocable.
- **G8 Kill switches:** institution, department, agent, provider, tool, workflow and data-domain stops.
- **G9 Secret protection:** secrets excluded from logs, prompts, model output, retrieval and artifacts.
- **G10 Recovery:** safe recovery after interrupted workflows, database failures and expired leases.

A failed critical gate blocks activation of dependent capability.

## 8. Knowledge Fabric acceptance gates

- **KF-A Source integrity:** stable source identity, origin, hash, version and permission classification.
- **KF-B Document processing:** preserve structure, page references and original artifact links.
- **KF-C Lexical retrieval:** FTS5/BM25 supports representative queries, exact identifiers and metadata filters.
- **KF-D Semantic retrieval:** evaluated embedding model, indexing strategy and measurable improvement.
- **KF-E Graph retrieval:** provenance preserved; no unsupported inferred facts.
- **KF-F Temporal retrieval:** distinguish historical, current, superseded and expired facts.
- **KF-G Hybrid retrieval:** fusion/reranking evaluated against lexical baseline.
- **KF-H Compartment security:** enforce permission before retrieval and before model context.
- **KF-I Evidence quality:** traceable citations; disclose insufficient/contradictory evidence.
- **KF-J Evaluation:** golden dataset for relevance, citation accuracy, freshness, latency and cost.

No RAG modality is production-ready merely because its library is installed.

## 9. Agent Runtime acceptance gates

Demonstrate the full lifecycle: mission creation → validation → decomposition → policy evaluation → scheduler assignment → agent selection → model selection → authorized tool invocation → result validation → evidence recording → approval interruption where needed → safe resumption → mission closure.

Required failure tests: model unavailable, provider timeout, tool failure, invalid identity, denied authorization, expired approval, expired lease, duplicate execution, partial DB failure, interrupted workflow, invalid checkpoint and kill-switch activation.

The runtime must never report success after a failed or unauthorized operation.

## 10. Digital Twin acceptance gates

Every simulation is reproducible and separates assumptions from observations. Record scenario ID, model/code version, input dataset references, parameters, assumptions, random seed, horizon, calibration/validation references, results, uncertainty/sensitivity, limitations and timestamp.

Digital Twin cannot directly invoke financial or external execution tools. Simulation informs Founder decisions; it cannot approve or execute them.

## 11. Mission Control and Virtual HQ acceptance gates

The interface must reflect backend truth. Every agent, mission, approval, task and workflow shown must have a source of truth. Distinguish planned, queued, running, awaiting approval, blocked, failed, completed and verified.

Every action control needs an explicit backend operation, authentication, authorization, feedback, audit event, failure handling and duplicate/unsafe submission protection. Preserve the existing campus and visual identity while expanding incrementally. Never fabricate presence, activity, progress, costs or success.

## 12. Production acceptance protocol

W11 is not complete because prior WPs were authored. Production acceptance requires:
1. critical dependencies accepted;
2. unit and integration suites passing;
3. CI on real runners;
4. critical E2E flows passing;
5. independent security verification;
6. backup completed and restoration tested;
7. ledger integrity verified;
8. migrations tested on representative data;
9. resource limits documented;
10. failure recovery tested;
11. monitoring and operational logs accessible;
12. secrets protected;
13. provider failures handled safely;
14. kill switches tested;
15. documentation/runbooks updated;
16. residual risks accepted or blocked explicitly;
17. Founder approval recorded.

No production claim may exceed the evidence.

## 13. Reporting format

At the end of each cycle report:

**A. Repository state:** branch, base commit, current commit, relevant PRs, files modified and existing work reused.

**B. Implementation:** capabilities addressed, components extended, adapters introduced, dependencies added/avoided and architectural decisions.

**C. Verification:** exact commands/workflows executed; passed checks; failed checks and logs; checks not executable or independently confirmed.

**D. Acceptance:** WP status, A0–A4 level, evidence links, blockers, security implications and dependencies.

**E. Next work:** next executable package, prerequisites and remaining work in the current canonical wave.

When the Founder requests multiple cycles, complete as many as tools and execution limits permit. Report remaining work honestly; never claim completion to satisfy a cycle count.

## 14. Wave closure protocol

Wave states: OPEN, IN_PROGRESS, TECHNICALLY_COMPLETE, VERIFICATION_PENDING, ACCEPTED, BLOCKED.

TECHNICALLY_COMPLETE means scoped implementation exists. ACCEPTED additionally requires acceptance criteria, executed tests, retained evidence, critical security gates, accepted dependencies and Founder approval where required.

Optional technologies may be deferred without blocking a wave only when the deferral is explicit, justified and reflected in the Technology Adoption Register. The twelve-wave program remains authoritative; WP numbering and historical roadmaps map into it rather than replace it.

## 15. Initial execution order — cross-cutting prerequisite cycles

These cycles sequence prerequisite work; they do not redefine canonical wave identities.

**Cycle 0 — W0: Repository and branch reconciliation**
- Inspect main and relevant branches/PRs; map dependencies, compare advanced implementations and identify duplicates/reusable code.
- Produce branch reconciliation register; no changes to main.

**Cycle 1 — W0: Verifiable baseline**
- Reproduce test baseline; separate WP-00A through WP-00E; correct actual CI execution path; verify SQLite/FTS5; record failures and successful runs; prepare reviewable PR.

**Cycle 2 — W0/W1: Architecture and contracts**
- Verify composition root; map service contracts; establish adapter boundaries; define typed external contracts; introduce FastAPI/Pydantic only where justified; preserve CLI and Mission Control behavior.

**Cycle 3 — W1: Governance and security**
- Complete Founder authentication; verify authorization atomicity; compartment controls; approval lifecycle; tested kill switches; block unsafe runtime activation.

**Cycle 4 — W1: Runtime**
- Reconcile/reuse existing runtime; integrate scheduler and Model Gateway; introduce LangGraph only at workflow boundary where justified; implement interruption, resumption and result verification; test controlled end-to-end execution.

Then continue W2–W11 according to the canonical dependency graph. Parallel prototypes are permitted, but no dependent capability may activate before its governance and operational prerequisites are accepted.

## 16. Final governing principle

The objective is not to place every popular framework in the repository. It is to produce a coherent WI institution in which working capabilities are preserved; missing capabilities are implemented; technologies are selected by measurable need; agents execute under enforceable policy; knowledge is traceable, compartmentalized and temporally consistent; simulations are reproducible and clearly labeled; financial research remains separated from personal and Whetzy data; Mission Control reflects actual activity; important operations are observable/auditable; and the Founder retains authority over consequential decisions.

**The existing WI repository is the foundation. New technologies are instruments of evolution, not reasons to rebuild it.**

**The program succeeds only when code, tests, integration, evidence, governance and operational behavior agree.**

**Preserve what works. Prove what exists. Integrate what is missing. Measure what improves. Never claim more than the evidence demonstrates.**
