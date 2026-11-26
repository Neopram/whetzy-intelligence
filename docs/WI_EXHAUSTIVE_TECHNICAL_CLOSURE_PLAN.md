# WI 2.0 Exhaustive Technical Closure Plan

**Purpose:** convert the real repository inventory and archived gaps into an executable, requirement-by-requirement technical closure program.  
**Authority:** Founder / Owner.  
**Execution baseline:** must be selected only after the branch reconciliation in W0.  
**Budget:** zero new spend by default.  
**Scope:** WI repository only. Whetzy repository/production, external customer data and Founder personal accounts are not accessed by this plan.

## 1. Definition of technical 100%

A requirement is complete only when all applicable conditions are evidenced:
1. implementation exists in source;
2. contract/schema is explicit and validated;
3. persistence and migration are correct where applicable;
4. authorization and compartment boundary are enforced at every entry point;
5. dependencies are integrated and the end-to-end flow works;
6. error, timeout, retry, cancellation and recovery behavior are defined;
7. tests exist and have actually executed on the exact candidate SHA;
8. security/privacy and abuse cases are tested;
9. logs/metrics/traces make state observable without leaking secrets;
10. docs/runbooks match behavior;
11. independent acceptance is recorded for high-impact components.

A disabled external capability may be technically complete as a safe, tested gate. It must not be represented as activated or production-operational.

## 2. Work breakdown and wave exit criteria

### W0 — Audit, consolidation and no-loss baseline

**W0.1 Repository truth:** inventory all branches, tags, commits, open/closed PRs, head/base SHAs, changed paths, review threads, CI status and ancestry.

**W0.2 Documentation truth:** enumerate every roadmap, ADR, policy, acceptance file, baseline audit, runbook, agent profile, skill, UI description and external integration declaration. Record source SHA and supersession relationship.

**W0.3 Source truth:** inspect all source files, not only filenames. For each file record public classes/functions, imports, persistence, side effects, endpoints, permissions, external calls, error behavior, TODO/NotImplemented/stub/mock branches and tests.

**W0.4 Test truth:** inspect all test files, methods, fixtures, mocks, skips, coverage gaps and test commands. Map tests to requirements.

**W0.5 Contract/config truth:** enumerate schemas, JSON/YAML/TOML configs, environment variables, secrets references, routes, events, queues, migrations and runtime consumers.

**W0.6 PR integration map:** classify PR #8 and #10–#20 as independent, stacked, sibling, stale, conflicting or already integrated. Preserve unique work; never blind-merge.

**W0.7 Acceptance crosswalk:** map 205 legacy controls to 18 CAP domains, 12 waves, source files, tests and evidence. Keep historical status fields but derive new rollups.

**W0.8 Canonical source of truth:** define master document, capability registry, requirement IDs, status vocabulary, change authority and supersession rules.

**W0 exit:** no source/doc/config/test file in scope remains unclassified; all branch candidates have a no-loss disposition; every requirement has an owner, dependency, acceptance criteria and evidence pointer. This is inventory completion, not product acceptance.

### W1 — Institutional runtime and authority

- Runtime bootstrap and deterministic configuration.
- Principal registry and authenticated agent identity.
- Owner identity/session issuance, expiry, revocation and key rotation.
- Session nonce persistence and cross-process revocation.
- Mission/task schemas and validation.
- Durable scheduler, leases, heartbeats, checkpoints and stale-lease recovery.
- Worker supervisor, bounded concurrency and process lifecycle.
- Model/tool execution separation; scheduler must not be mistaken for executor.
- Tool registry, typed input/output schemas and capability scoping.
- Mission/task cancellation and deadline enforcement.
- Independent review and approval path.
- Policy engine with default-deny grants and authenticated approvals.
- C0–C5 risk/authority matrix, per-action limits and compartment scopes.
- Kill switches at global, department, agent, mission and connector level.
- Idempotency, deduplication and replay safety.
- Append-only event/audit ledger and tamper-evident verification.
- Resource budget and local/zero-cost provider selection.
- Runtime health, watchdog and safe shutdown.
- Negative tests for forged tokens, expired/revoked sessions, stale leases, privilege escalation, cross-agent access and policy bypass.

**W1 exit:** a real authorized agent task can be queued, leased, executed through a configured adapter, reviewed, completed or safely cancelled; every transition is auditable and unauthorized attempts fail closed.

### W2 — JARVIS executive intelligence

- Founder Direct Line and authenticated Owner workspace.
- Request classification, task decomposition and planning.
- Model routing and fallback policy with cost/latency/quality constraints.
- Mission creation, dependency DAG and progress state.
- Agent assignment based on skills, availability and mandate.
- Cross-department coordination and mailbox protocol.
- Decision ledger with alternatives, assumptions, evidence and dissent.
- Executive briefings and alerts linked to source events.
- Meeting lifecycle, agenda, quorum, voting integrity and minutes.
- Approval inbox with exact action summary, risk, budget and rollback.
- Escalation for ambiguous, high-impact or irreversible actions.
- Truthful Mission Control: no fabricated running status, agent presence or progress.
- End-to-end tests from Founder request to task results and decision evidence.

**W2 exit:** JARVIS coordinates actual runtime tasks and surfaces verifiable outcomes; it cannot grant itself new authority.

### W3 — Memory and controlled evolution

- Memory classes: session, episodic, semantic, procedural and institutional.
- Personal/institutional compartment labels and access filters.
- Provenance, source hash, timestamp, confidence and freshness.
- Versioned writes, append-only corrections and supersession.
- Retrieval evaluation and relevance tests.
- Contradiction detection and uncertainty preservation.
- Retention, export, deletion and backup/restore policy.
- Prompt/context injection defense and untrusted-source handling.
- Learning proposals separated from policy changes.
- Quarantined experiments, evaluation sets and rollback.
- Immutable constitutional/security policy.
- Model-change continuity and memory portability.
- Tests for cross-compartment leakage, poisoned memory, stale facts and destructive updates.

**W3 exit:** information is traceable, retrievable, correctable and compartment-safe; agents cannot autonomously rewrite their authority.

### W4 — Agent Academy and workforce

- Agent registry, stable IDs and versioned profiles.
- Department/role/mandate and skill taxonomy.
- Competency evidence and proficiency levels.
- Curriculum, lessons, practical tasks and exam harness.
- Mentor assignment and review conflict checks.
- Skill versioning and expiry/revalidation.
- Merit/reputation based on independently verified outcomes.
- Career progression and succession.
- Leadership contests with anti-gaming rules.
- Certification status distinct from permissions.
- Agent lifecycle: proposed, assessed, enabled, suspended, retired.
- HQ/avatar presence driven only by signed runtime events.
- Tests for fake credentials, collusion, skill drift and stale presence.

**W4 exit:** skills and career progression are evidence-backed; rank never grants authority by itself.

### W5 — Opportunity Engine

- Source registry, allowed-use status and provenance.
- Public/free source adapters and safe fetch policies.
- Source freshness, reliability and corroboration.
- Opportunity schema and lifecycle.
- Market/customer problem and demand evidence.
- Competitor/alternative analysis.
- Cost, capacity, margin and cash-flow assumptions.
- Legal, privacy, safety and reputational risk review.
- Hypothesis and experiment preregistration.
- Pilot design, measurement and stop criteria.
- Decision and outcome follow-through.
- Forecast-versus-actual learning.
- Evidence-linked ranking; uncertainty and missing data remain visible.

**W5 exit:** every recommended opportunity has traceable sources, assumptions, downside, validation plan and decision record.

### W6 — Business Studio, products and marketplace

- Business/project/asset registry and ownership boundaries.
- Product lifecycle, versioning and release controls.
- Offer/catalogue, pricing and entitlement contracts.
- Quote/order state machine and idempotent payment-event intake.
- Provider signature verification and replay protection.
- Settlement evidence and reconciliation.
- Fulfillment intent separated from actual delivery.
- Subscription lifecycle, cancellation and refund controls.
- Customer consent, privacy, support and dispute records.
- Channel governance and publication approval.
- External agent/provider identity, scoped job contract and deliverable assurance.
- Marketplace dispute resolution and independent acceptance.
- Revenue assurance linking order → payment event → settlement → ledger.
- E2E tests using test doubles; live provider activation remains gated.

**W6 exit:** full simulated commerce lifecycle is deterministic and auditable; real publication/customer contact/payments remain disabled until separately approved.

### W7 — Agent DAO and contribution economy

- Contribution event model and provenance.
- Attribution and duplicate/collusion detection.
- Reputation separate from ownership, voting power and permissions.
- Merit rubric and independent review.
- Reward rules, budget ceilings and simulation ledger.
- Conflict-of-interest declarations.
- Governance proposal/voting/quorum lifecycle.
- Appeal and dispute process.
- Economic attack simulations.
- Separation from Founder personal assets, WI treasury and Whetzy economics.

**W7 exit:** contributions and simulated rewards are reproducible, auditable and resistant to trivial manipulation; no real token/payment is implied.

### W8 — Financial Operations

- Double-entry ledger and chart-of-accounts schema.
- Decimal-only monetary arithmetic and currency precision rules.
- Journal draft/post/reversal with balanced-entry invariants.
- Idempotency and immutable transaction identity.
- Invoice/expense/document registry.
- Accounting periods and close controls.
- Revenue recognition state and evidence.
- Accounts receivable/payable.
- Cash-flow forecasting with uncertainty.
- Treasury compartment separation.
- Reconciliation against imported evidence.
- Recovery and correction workflows.
- Tax-obligation records explicitly marked non-certified.
- Financial reporting per legal/business entity.
- Cross-ledger isolation tests for Founder, WI, Whetzy and agent economy.
- Property-based tests for balanced journals, reversals, rounding and replay.

**W8 exit:** all internal financial events reconcile deterministically and can be audited; no claim of statutory certification or bank connectivity without evidence.

### W9 — Token readiness

- Token purpose/utility evidence and economic assumptions.
- Supply, allocation, vesting, emission and burn model.
- Scenario/stress simulation and incentive attack review.
- Legal classification and jurisdiction dossier.
- Issuer, governance and disclosure records.
- Contract requirements and threat model.
- Decimal arithmetic, bounds and invariant tests.
- Static analysis and testnet-only contract tests if source exists and is authorized.
- Independent smart-contract/security review.
- Launch gate checklist and approval workflow.
- Issuance, sale, custody, liquidity and public promotion hard-disabled absent explicit gates.

**W9 exit:** readiness evidence and test artifacts are complete; no actual issuance or sale is inferred.

### W10 — Founder Wealth & Capital Intelligence

**Founder Personal compartment**
- Owner-only manual snapshot intake.
- Encryption provider contract and fail-closed behavior.
- Immutable source hash and import manifest.
- Positions, cash, liabilities, fees, ownership, cost basis, FX and tax lots.
- Unknown/stale/disputed values preserved as unknown.
- Decimal exposure, concentration and scenario calculations.
- Retention, export, deletion, backup/restore and privacy review.
- No agents, shared prompts, institutional memory or operating ledger may receive personal source data.

**WI Institutional / AQIL compartment**
- Instrument/provider/license catalog.
- Rights, territory, permitted use, timestamp and revision lineage.
- Quarantined data until rights/freshness verified.
- Immutable experiment preregistration.
- Point-in-time dataset and source hashes.
- Backtest engine, chronological splits, leakage controls and costs.
- Walk-forward, holdout custody, multiple-testing correction and uncertainty.
- Independent clean-room reproduction.
- General Decimal paper portfolio with replay, partial/rejected fills, costs and reconciliation.
- Independent risk veto and model-risk governance.

**W10 exit:** personal data isolation is independently verified; research runs reproduce; paper portfolio reconciles; no real financial connector, signing, custody or live order is enabled.

### W11 — Production integration and release preparation

- Select the integrated candidate SHA and dependency lock.
- Reconcile branch histories and produce reviewable PR sequence.
- Reproducible local verification and optional CI parity.
- Full unit, integration, contract, E2E, security, privacy and migration tests.
- Static analysis, type checks, lint, dependency/license/SBOM review.
- Threat modeling and independent penetration/security review.
- Load, soak, concurrency and resource-limit tests.
- Backup, restore, disaster recovery and rollback drills.
- Observability: structured logs, metrics, traces and alert thresholds.
- Secrets, environment configuration and rotation.
- Deployment artifact reproducibility and staged release plan.
- Feature flags and safe defaults.
- Incident response and operator runbooks.
- Final Owner approval checklist.
- Production deploy remains a separate explicit decision.

**W11 exit:** candidate passes the defined release test matrix and recovery drills; deployment readiness is evidenced, not assumed.

## 3. Cross-cutting control matrix

Every wave must satisfy these controls:
- **GOV:** Owner authority, mandates, separation of proposer/approver/auditor, decision trail.
- **SEC:** authentication, authorization, least privilege, secret hygiene, encryption, input validation, isolation.
- **REL:** timeouts, retries, idempotency, cancellation, recovery, backups, rollback.
- **DATA:** provenance, freshness, schema/version, retention, privacy, deletion/export.
- **OBS:** logs, metrics, traces, health and truthful UI state.
- **INT:** API/event contracts, dependency compatibility, migration strategy and end-to-end integration.
- **COST:** zero-cost defaults, bounded compute/tokens, no paid activation without approval.
- **TEST:** test-to-requirement traceability, negative tests, executed evidence and independent acceptance.

## 4. Requirement-level implementation record

Every requirement must use this record:
- Stable ID: `Wn-Pm-Rxxx`.
- Requirement statement and observable outcome.
- Existing code/doc/test references.
- Reality status: IDEA / SPECIFIED / SKELETON / IMPLEMENTED / INTEGRATED / TESTED / VERIFIED / BLOCKED_EXTERNAL.
- Target files and symbols.
- Dependencies and upstream/downstream consumers.
- Data contracts and migrations.
- Permission/risk classification.
- Failure and recovery behavior.
- Unit/integration/E2E/security test IDs.
- Exact test command and execution evidence.
- Reviewer and acceptance timestamp.
- Rollback/feature-flag strategy.
- Residual limitations.

No percentage is calculated from documents or file counts. Report separate scope, implementation, integration and verification coverage.

## 5. Integration and PR policy

1. Do not merge all stacked PRs as a batch.
2. Establish ancestry and changed-file overlap first.
3. Review PR #8 independently.
4. Reconstruct the #10 → #11 → #12 → #13 → #14 lineage and compare to current main.
5. Review #15 and #16 as sibling branches after the shared base.
6. Review #17 and #18 as a stacked token workstream.
7. Reconcile #19 and #20 into one master plan and one acceptance source.
8. Preserve all unique requirements and evidence.
9. Use small reviewable integration PRs; no force push or destructive cleanup.
10. No merge or production deployment without explicit Owner approval.

## 6. Exit dashboard

The final report must show, for every wave and CAP:
- total requirements;
- implemented;
- integrated;
- tested (executed);
- verified;
- blocked external;
- blocked internal;
- deferred with reason;
- critical/high residual risks;
- exact candidate SHA and evidence links.

A wave is complete only when all in-scope technical requirements are VERIFIED or explicitly BLOCKED_EXTERNAL with a safe disabled gate and Owner-visible residual risk. Internal implementation gaps cannot be hidden as external blockers.

## 9. Evidence-based backlog discovered by the 2026-11-26 audit

This section supplements the wave plan with concrete discrepancies observed in the pinned PR #14 implementation tree. Each item must be resolved or explicitly accepted as a blocked/non-production boundary before the corresponding capability can become VERIFIED.

| ID | Priority | Evidence / files | Required closure |
|---|---|---|---|
| RT-01 | P0 | `OWNER_ACTIVATION_RUNBOOK.md`, `mission_control.py`, `runtime_host.py`, `JARVIS_EXECUTIVE_RUNTIME.md` | Align all startup examples to canonical `WI_OWNER_ID=FGT`; add safe preflight for mismatch |
| RT-02 | P1 | `runtime_host.py`, `tests/test_runtime_host.py`, `OWNER_ACTIVATION_RUNBOOK.md` | Decide dormant zero-principal host vs hard rejection; correct fixture so it tests the intended condition |
| RT-03 | P0 | `runtime_service_runner.py`, `runtime_host.py`, `mission_control.py` | Build and test explicit local service entrypoint, lifecycle, readiness, bounded shutdown and recovery; workers remain opt-in |
| RT-04 | P0 | `config/runtime_principals.json`, `config/model_catalog.json`, `providers.py` | No principals/models are enabled. Keep safe default; define Owner-approved activation and provider evidence path before runtime execution |
| RT-05 | P1 | `runtime_host.py`, `evolution_evaluator.py` | Inject isolated sandbox or keep candidate execution explicitly unavailable; never report evaluation as executed |
| SEC-01 | P0 | `mission_control.py` GET routes | Owner-gate or redact internal projections. Highest priority: `/api/events` returns arbitrary event payload; `/api/tasks` returns raw `last_error`; `/api/missions` returns `approval_ref`; Whetzy proposals, ventures, research, competency and presence also require sensitivity review |
| SEC-02 | P1 | `mission_control.py::do_POST` | Centralize 401/403/400/404/409/503 mapping; permission errors must not be reported as malformed input |
| SEC-03 | P1 | `mission_control.py::do_POST` | Define whether browser POST requires Origin; test absent/null/malformed/cross-origin cases while preserving bearer auth |
| CFG-01 | P0 | `departments.json`, `department_controls.json`, `test_department_controls.py` | Reconcile 22 departments vs 15 controls, eight missing and orphan `aqil`; existing equality test is predicted to fail |
| CFG-02 | P1 | 51 config JSON files and available schemas | Add schema and cross-registry validator: departments, controls, agents, avatars, skills, providers, integration scopes, acceptance IDs |
| GOV-01 | P1 | `institutional_governance.py`, `mission_control.py` | Expose complete authenticated docket/motion/recusal/vote/quorum/closure/FGT-ratification lifecycle or document programmatic-only scope |
| GOV-02 | P1 | `governance.py`, `institutional_governance.py` | Mark old `CouncilGovernance` legacy/test-only; never wire raw actor-ID interface into runtime |
| GOV-03 | P1 | `chamber_governance.json`, ADR-0004, governance engine | Obtain FGT decision on proposed WI Director constitutional role; define reserved-seat semantics and enforce them |
| WH-01 | P0 | `whetzy_gateway.py` | Bind grant to verifiable, single-use FGT approval artifact; opaque non-empty `reason_ref` is insufficient |
| WH-02 | P1 | `whetzy_gateway.py`, ledger | Make gateway state/quota and audit append atomic or recoverable via transactional outbox |
| WH-03 | P1 | `whetzy_github_reader.py`, `runtime_host.py`, `mission_control.py` | Concrete least-privilege credential provider, secret manager and Owner-invoked read route; currently no client injection/route |
| WH-04 | P1 | `whetzy_integration_manifest.json`, gateway allowlist | Reconcile unsupported `improvement_proposals:draft_write`; preserve read-only-first until a separate approval |
| AQ-01 | P0 | `aqil_research_pipeline.py`, `market_coverage.json`, `research_provider_catalog.json` | Keep execution blocked until licensed point-in-time data, reproducible backtest runner, locked holdout and independent risk review exist |
| FIN-01 | P0 | accounting, treasury, tax, recovery modules/docs | Keep statutory accounting/tax/cash/bank/settlement unverified until qualified professional review and source-evidence/restore tests |
| TOK-01 | P0 | token readiness, contract, wallet config/docs | Keep compile/sign/deploy/wallet/custody/market/publication/fundraising kill switches disabled pending legal and independent security assurance |
| CI-01 | P0 | `.github/workflows/ci.yml`, Actions runs | Provision an approved runner or execute documented local verification; last ten observed runs failed before steps, so no green evidence exists |
| CI-02 | P1 | `.github/workflows/ci.yml`, PR #23 | Align workflow triggers with approved target branches; current PR #23 base is not `main` and audit branch is not in push filters |
| CI-03 | P1 | CI workflow | Check every shipped JS asset, package build/install, JSON schemas, static/security/dependency checks, browser/API contracts and Windows-specific behavior |
| TEST-01 | P0 | 142 test files / 1,015 methods | Execute all tests on pinned final SHA and record logs; methods present are not PASS |
| TEST-02 | P1 | Mission Control route inventory | Crosswalk 198 route patterns to tests; 83 patterns have no matching literal in `test_mission_control.py` (may be tested indirectly; prove it) |
| SRC-01 | P1 | source-to-test crosswalk | Add CLI/entrypoint smoke tests for `cli.py` and `__main__.py`; `leadership.py` is covered by combined profile/leadership suite |
| DOC-01 | P1 | W1–W10 closures, 205-control registry, PR #20 18 CAPs/12 waves | Create bidirectional legacy-control ↔ CAP ↔ wave ↔ source/test/evidence crosswalk |
| DOC-02 | P1 | W10, runtime, HQ, coordination, roadmap docs | Correct stale W10 header, Owner ID examples, test counts, Headquarters API description and coordination attachment state |
| DOC-03 | P1 | `WI_WHETZY_PRODUCT_STEWARDSHIP.md`, mixed-case duplicate | Canonicalize case-variant duplicate with explicit supersedes metadata |
| DOC-04 | P1 | ADR-0004, chamber config, leadership docs | Do not treat proposed WI Director constitutional role as ratified |
| DOC-05 | P1 | PR #14 and PR #20 branches | PR #20 is still Draft/Open; it is a candidate master, not merged policy authority |

### 9.1 Predicted test failures (static only)

Three test contracts are predicted to fail at the inspected PR #14 SHA; none was executed:
1. `tests/test_department_controls.py::DepartmentControlTests.test_every_department_has_an_independent_audit_owner_and_backup`: the test asserts the control-department set equals the department set; current config sets differ.
2. `tests/test_runtime_host.py::test_runtime_does_not_start_without_explicit_principals`: its fixture creates only `runtime_principals.json`, while the builder next reads `departments.json` and `skill_taxonomy.json`; with a valid runtime secret it can raise `FileNotFoundError` before the expected `RuntimeHostUnavailable`. The test must isolate the empty-manifest contract, not rely on missing unrelated files.

3. `tests/test_bootstrap.py::BootstrapTests.test_bootstrap_is_idempotent_and_agents_are_not_claimed_running`: the fixture and actual `agents.json` use `runtime_version="unassigned"`, but `ProfileStore.create` rejects that value. Even if that is corrected, the second bootstrap call invokes the disabled legacy `ProfileStore.set_metadata`, which always raises `PermissionError`.

These are static predictions, not reported test results.

## 10. Definition of "100% ready at code/technical level"

A capability may be called **CODE_COMPLETE** only when:
1. requirement and risk boundary are explicit and Owner-approved;
2. implementation is present in source and reachable through its intended call path;
3. no placeholder, unreachable handler or contradictory config/document remains;
4. every public method and state transition maps to requirement IDs and tests;
5. positive, negative, adversarial, replay, concurrency and failure-injection tests exist;
6. tests pass on a pinned SHA in a reproducible environment, with raw logs retained;
7. API/UI contracts and all relevant configurations/schemas validate;
8. authorization is enforced server-side and independently reviewed;
9. data migration, backup/restore, rollback and observability are tested;
10. documentation, runbooks and acceptance records agree with actual code.

A capability may be called **PRELAUNCH_READY** only after code-complete plus target-OS installation, security/privacy review, dependency/license/data-rights review, operational monitoring, recovery drills and human approval. A code-complete repository is not automatically legally, financially or commercially authorized to launch.

## 11. Audit progress state (2026-11-26)

- Repository tree/path inventory: COMPLETE for pinned snapshots.
- All 135 source modules fetched and structurally inventoried; targeted deep semantic audit remains IN_PROGRESS.
- All 125 Markdown documents fetched and first-pass status/heading scan completed; not every paragraph has received semantic sign-off.
- All 51 config JSON files fetched and parsed; schema/referential validation remains IN_PROGRESS.
- All 142 test files fetched; 1,015 test methods inventoried; detailed method-to-requirement mapping and execution remain IN_PROGRESS.
- Mission Control route inventory: 198 patterns extracted; auth/payload/response/test mapping remains IN_PROGRESS.
- No source/config implementation changes or test executions performed in this audit.

### 9.2 Agent runtime and GPT tool-loop backlog (Batch 11)

| ID | Priority | Evidence / files | Required closure |
|---|---|---|---|
| AGT-01 | P0 if autonomous runtime is in launch scope | `runtime.py::execute_one`, provider adapter contract | Current runtime is one-shot generation, not plan/tool/observe/reason loop. Implement a bounded structured tool-calling loop only if approved; otherwise label one-shot mode accurately |
| AGT-02 | P0 | `runtime_host.py`, `mission_control.py` | Tool registry empty by default; only optional Tavily if enabled; no execute-tool HTTP route or call from `execute_one`. Add one narrow end-to-end read-only tool only after policy/credentials are ready |
| AGT-03 | P1 | `policy.py`, `runtime.py`, `mission_control.py` | Exact R3/R4 approval is unit-level only; no Owner route creates it and `execute_tool` cannot carry approval nonce/target/scope. Keep high-risk tool execution blocked until the chain is integrated |
| AGT-04 | P1 | `policy.py`, `CLEARANCE_AND_COMPARTMENTAL_SECURITY.md` | Capability grants have no hard maximum TTL/max_calls, no runtime/tool-version binding and no automatic revocation on mission/task/profile/runtime lifecycle. Add bounded grants and revocation hooks |
| AGT-05 | P1 | `runtime.py::execute_tool` | Tool adapter call lacks cancellation/timeout protocol. Add bounded timeout, cooperative cancellation and uncertain-side-effect reconciliation |
| AGT-06 | P1 | `runtime.py::execute_tool`, `scheduler.py` | Tool action accepts caller-supplied mission ID but not a fenced task lease; bind every tool call to an active scheduler task/lease and derive mission from it |
| AGT-07 | P1 | `runtime_host.py`, `ToolDefinition` | Define strict tool input/output schema, data class, required skill/department, adapter version and side-effect classification; reject unknown fields and unbounded payloads |

The 36-phase GPT prompt protocol is an engineering workflow, not an already implemented production AgentRuntime loop. See `WI_AGENT_RUNTIME_POLICY_LOOP_AUDIT_BATCH_11.md`.

### 9.3 Owner identity, key rotation and communication backlog (Batch 12)

| ID | Priority | Evidence / files | Required closure |
|---|---|---|---|
| AUTH-01 | P0 | `owner_auth.py`, Mission Control, RuntimeHost, runbooks | Standardize FGT identity defaults; preflight every service's owner_id and migrate legacy `owner` databases explicitly |
| AUTH-02 | P1 | `owner_auth.py`, `runtime_key_rotation.py` | Separate Owner signing-key/bootstrap rotation from Agent runtime-key rotation; add a safe Owner-key recovery path |
| AUTH-03 | P1 | DPAPI, Windows/Linux process-manager adapters | Inject only trusted adapters; pin OS binary path, verify service identity/binary path and test on target Windows service |
| AUTH-04 | P0 | `windows_dpapi.py`, tests | Execute actual DPAPI round-trip, key rotation and same-profile restore on target Windows; document non-portable recovery boundary |
| COMM-01 | P1 | `owner_channel.py` | Mark legacy/unwired or integrate through authenticated façade; encrypt body, cap sizes, make ledger append atomic |
| COMM-02 | P0 | `coordination.py`, `owner_coordination_bridge.py` | Encrypt message bodies/evidence at rest; enforce retention; add durable processing lease and retry-safe persisted generation |
| COMM-03 | P1 | Owner coordination routes | Keep Owner-invoked only until external notification provider, delivery receipts, quiet hours, quotas and retry policy are explicitly authorized |
| COMM-04 | P0 | `CoordinationFabric.thread`, `test_coordination.py` | FGT decides shared-compartment vs participant-only thread visibility; add three-agent same-compartment and revocation tests |
| COMM-05 | P1 | `coordination.py`, `mission_control.py` | Keep public coordination summary aggregate-only; ensure detailed threads/inboxes remain authenticated and data-minimized |

Owner HMAC sessions are implemented and short-lived, but are not MFA/SSO. Runtime key rotation is implemented behind optional secret/process adapters and remains disabled by default. OwnerChannel is a separate local primitive not wired to the app; the active coordination fabric is integrated but stores message bodies in plaintext and does not enforce its configured retention period.

### 9.4 W10 Founder Wealth / AQIL detail backlog (Batch 13)

| ID | Priority | Evidence / files | Required closure |
|---|---|---|---|
| W10-01 | P0 | `founder_portfolio_snapshots.py`, `artifact_vault.py`, W10 HTTP tests | Replace test-only reversible cipher with reviewed production encryption provider; validate DPAPI/key rotation/restore on target Windows |
| W10-02 | P1 | `founder_portfolio_snapshots.py`, `founder_portfolio_reconciliation.py` | Add orphan-artifact reconciliation because vault artifact write and metadata commit are separate transactions |
| W10-03 | P1 | `founder_portfolio_reconciliation.py` | Execute a bounded formula DSL for DERIVED records and reject cycles in the record dependency graph |
| W10-04 | P1 | `founder_portfolio_reconciliation.py`, `founder_portfolio_risk.py` | Keep OWNER_PREPARED_NOT_INDEPENDENTLY_RECONCILED until custodian/source statements and independent balance reconciliation are verified |
| W10-05 | P0 | `institutional_market_data.py`, `market_coverage.json` | Keep metadata catalog separate from feeds; add rights-cleared point-in-time data, raw immutable snapshots and revision lineage before research |
| W10-06 | P0 | `aqil_experiment_registry.py`, `aqil_research_pipeline.py` | Preserve preregistration/holdout controls; implement an isolated reproducible backtest runner before calling W10.7 complete |
| W10-07 | P1 | `aqil_paper_portfolio.py` | Preserve immutable SIMULATION_ONLY records; add market microstructure, slippage/fees/FX/corporate actions and deterministic replay before treating simulation as realistic |
| W10-08 | P1 | `aqil_risk_governance.py`, experiment manifest | Reviewer token/department is verified, but conflict attestation is self-declared and experiment author/team roster is absent; bind review independence to immutable research-team evidence |
| W10-09 | P1 | `ui/wealth-capital.js`, W10 HTTP/UI tests | Add browser E2E and real production-crypto tests; current UI tests are static contract assertions and HTTP tests use a test-only cipher |

**Integrity correction:** W10 snapshot, reconciliation, experiment, market-data, paper-portfolio and risk-review records have DB-enforced update/delete immutability triggers in the inspected code. Preserve those triggers in every migration. The remaining issues are provenance/verification, transaction boundaries, derivation correctness, provider activation and real execution—not absence of all immutability controls.

### 9.5 W3 memory, reflection and controlled evolution backlog (Batch 14)

| ID | Priority | Evidence / files | Required closure |
|---|---|---|---|
| MEM-01 | P0 | `context_registry.py`, RuntimeHost, `artifact_encryption_provider` | Provision reviewed encryption provider; current default fails closed and cannot publish/retrieve context |
| MEM-02 | P1 | `context_registry.py`, Mission Control | Add Owner retention preview/sweep route and scheduled bounded sweep; define whether expiry means disablement, ciphertext deletion or crypto-shredding |
| MEM-03 | P1 | `agent_memory.py`, `runtime.py` | Integrate approved AgentMemoryIndex retrieval into task prompt context under task/lease, ACL, freshness and token budgets; current task execution only uses explicit context_refs |
| MEM-04 | P2 | AgentMemoryIndex/ContextRegistry | Decide whether semantic/vector recall is required; current retrieval is exact-reference and metadata/recency based, no embedding/vector index |
| MEM-05 | P1 | `learning_memory.py`, Mission Control | Mark raw-ID LearningMemory as legacy/unwired or replace it; current app exposes only aggregate summary, not its propose/review/promote API |
| MEM-06 | P1 | `reflections.py`, `agent_memory.py` | Define Owner-approved bridge from independently reviewed reflections to memory index; add reviewer conflict/department policy |
| MEM-07 | P0 | `evolution_evaluator.py`, RuntimeHost | Keep candidate execution disabled until verified OS/WASM sandbox adapter, signed attestation and adversarial isolation tests exist |
| MEM-08 | P1 | `skill_candidates.py` | Keep proposals non-activating; add reviewer skill/department eligibility and a versioned Owner-approved promotion/rollback path only after sandbox verification |
| MEM-09 | P1 | `continuity.py`, ContextRegistry, ArtifactVault | Extend ledger integrity into encrypted backup/restore, key recovery and cross-model migration; a valid hash chain is not disaster recovery |

Memory and evolution foundations exist, but no production encryption provider, semantic retrieval, automatic memory injection, retention erasure, sandbox execution or skill activation is enabled by default.

### 9.6 W2 JARVIS and executive intelligence backlog (Batch 16)

| ID | Priority | Evidence / files | Required closure |
|---|---|---|---|
| JAR-01 | P1 | `executive_authority.py`, Mission Control | Decide whether ExecutiveAuthority is advisory or the shared enforcement façade; if shared, wire every sensitive action and test enforcement, not just snapshot |
| JAR-02 | P1 | `executive_alerts.py`, Mission Control | Add typed evidence-backed alert producers and bounded local lifecycle evaluation; current queue has no observed producer or background polling |
| JAR-03 | P2 | `executive_briefing.py` | Preserve deterministic briefing; any AI commentary must be separately labeled, sourced and non-executing |
| JAR-04 | P1 | `executive_telemetry.py` | Add correlated logs/metrics, live health probes, SLOs, redaction, alert thresholds, storage/key health and recovery observability |
| JAR-05 | P1 | `presence.py`, `pulse.py`, Mission Control | Add authenticated façades and session-bound event recording; current PresenceService and InstitutionalPulse are not wired |
| JAR-06 | P1 | `external_notifications.json`, notification policy | Keep channels disabled until consent, destination allowlists, redaction, rate limits, delivery receipts and revocation are tested |

W2 is an Owner-facing executive reporting/control foundation, not an autonomous JARVIS decision-maker. The briefing is deterministic and manually triggered; alerts have no observed automatic producer; Presence/Pulse are not live integrations; external notifications remain disabled.

### 9.7 W4 Academy, profile bootstrap and runtime eligibility backlog (Batch 15)

| ID | Priority | Evidence / files | Required closure |
|---|---|---|---|
| ACA-01 | P0 | `bootstrap.py`, `profiles.py`, `agents.json`, `test_bootstrap.py` | Fix bootstrap contract: 39 profiles are `unassigned`, but ProfileStore.create rejects unassigned; existing-profile path calls disabled set_metadata. Add restricted idempotent bootstrap metadata method and CLI command |
| ACA-02 | P0 | `runtime.py::put_runtime`, `artifact_vault.py`, `academy.py::_verify_evidence` | Runtime artifacts ACL only author; Academy requires learner+assessor ACL. Add Owner/ReviewAuthority-bound, append-only reviewer access grants and real runtime→assessment E2E |
| ACA-03 | P0 | `runtime_host.py`, `profiles.py` | Verify Owner approval refs resolve to actual ratified governance decisions; current code only checks non-empty strings |
| ACA-04 | P1 | `academy.py::record_assessment`, `training.py` | Make Academy assessment + skill_assessments atomic or outbox/reconciled; currently second write occurs after primary transaction |
| ACA-05 | P1 | `academy.py`, `career.py`, `succession.py` | Add outbox/reconciliation for certificate→career, mentorship→career and succession projections spanning multiple transactions |
| ACA-06 | P1 | `profiles.py`, RuntimeHost | Preserve separate certification/profile/runtime activation boundaries; no automatic skill/permission grants from certification |
| ACA-07 | P2 | Career/Merit/Succession/KnowledgeRegistry low-level services | Keep raw-ID primitives internal-only; all HTTP routes must derive actor IDs from verified Owner/Agent sessions |

W4's Academy domain service is substantial, but fresh roster bootstrap is broken, runtime artifact ACL prevents independent assessors from reading normal runtime outputs, and the end-to-end Academy→skill eligibility→RuntimeHost path is not yet demonstrated.


### 9.8 Mission Control confidentiality and route authorization backlog (Batch 17)

| ID | Priority | Evidence / files | Required closure |
|---|---|---|---|
| MC-SEC-01 | P0 | `mission_control.py::do_GET`, route inventory | Require correct Owner/Agent auth for all sensitive projections; loopback alone is not identity |
| MC-SEC-02 | P0 | `GET /api/events`, EventLedger | Full event payload endpoint currently unauthenticated; Owner-gate and expose only a strict allowlisted aggregate publicly |
| MC-SEC-03 | P0 | `/api/tasks`, `/api/missions`, `/api/agents`, `/api/presence`, `/api/runtime/runs`, business/research routes | Protect raw errors, approval refs, profile metadata, presence and business strategy; minimize public-local projections |
| MC-SEC-04 | P1 | `do_GET`, `do_POST` | Standardize 401/403/400/404/409/503/500, sanitize errors, require explicit browser Origin policy |
| MC-SEC-05 | P1 | 198 method/path patterns, 154 UI literals, 142 test files | Build complete route contract matrix and map each route to auth/schema/UI/test/audit/idempotency |
| MC-SEC-06 | P1 | loopback server and local workstation | Add multi-process local threat tests and port exposure/runbook guidance |

### 9.9 Runtime activation/runbook correction (Batch 11)

| ID | Priority | Evidence / files | Required closure |
|---|---|---|---|
| RUNTIME-01 | P1 | `runtime_host.py::build_runtime_host`, `OWNER_ACTIVATION_RUNBOOK.md` | Correct claim: empty principals/adapters return PREPARED_NOT_STARTED with all execution readiness false; add integration matrix tests |
| RUNTIME-02 | P0 | `runtime_host.py::validate_runtime_owner_identity`, runbook | Replace runbook `WI_OWNER_ID=owner` with `FGT`; scan all examples/configs for stale identity |
| RUNTIME-03 | P1 | `providers.py`, `model_catalog.json`, `runtime_principals.json` | Qualify one approved PUBLIC-only provider/model and one agent using real evidence before activation |
| RUNTIME-04 | P1 | `OWNER_ACTIVATION_RUNBOOK.md` | Document explicit state progression: bootstrap → evidence → principal → provider → prepared → start → attach worker → monitor/stop |
| PROMPT-01 | P1 | `runtime.py`, prompt protocol | Keep 36-phase engineering prompt workflow distinct from the one-shot production runtime; implement separate loop only if approved |

The default runtime is deliberately dormant: no active principals, no enabled model provider, no worker pool. Do not equate host factory construction with agent execution readiness.
