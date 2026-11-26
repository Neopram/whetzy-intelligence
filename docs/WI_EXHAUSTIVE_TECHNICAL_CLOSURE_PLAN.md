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
