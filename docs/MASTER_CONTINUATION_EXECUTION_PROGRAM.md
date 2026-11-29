> **Program baseline notice:** This document is the 2026-11-24 master execution plan and contains historical PR topology and verification snapshots. It is a requirements/roadmap artifact, not a live implementation-status source. For current code state and acceptance blockers, consult docs/WI_CONTINUATION_STATUS_2026-11-27.md and docs/WI_SCHEDULER_CALL_GRAPH_AND_BUDGET_RECOVERY_AUDIT_2026-11-27.md.

# WI Master Continuation — Execution Program and Acceptance Standard

**Status:** execution baseline established; implementation program is versioned on a dedicated branch.  
**Baseline date:** 2026-11-24.  
**Target:** convert WI from an architecture/core prototype into a continuously operating, evidence-producing, revenue-seeking institution under bounded Owner-controlled autonomy.  
**Budget:** EUR 0 initial; no paid fallback.  
**Integration rule:** this workstream is stacked on `feature/ten-leap-institutional-platform`; it does not merge or rewrite its ancestors.

## 1. Executive mandate

This program is not a department-creation exercise. WI is considered operational only when a complete, observable, recoverable and independently auditable loop exists:

`discover → research → qualify → decide → assign → execute → review → deliver → measure → account → learn`

Every capability must be classified as one of:

- **SPECIFIED** — documented only.
- **IMPLEMENTED** — code exists, but integration or runtime proof is missing.
- **INTEGRATED** — connected to its dependencies in a controlled environment.
- **VERIFIED** — acceptance tests passed and evidence is retained.
- **PILOTED** — used on bounded real work with human oversight.
- **OPERATIONAL** — monitored, recoverable, owned, measured and covered by runbooks.
- **BLOCKED** — a named external dependency, permission, credential, infrastructure or legal decision prevents safe progress.
- **NOT_APPLICABLE** — explicitly justified, never silently omitted.

A department, profile, API route, dashboard card, mock, test file, adapter class or configuration entry is not evidence of operational capability by itself. No percentage is increased merely because files were added.

## Institutional governance integration — 2026-11-24

A read-only repository/branch audit has been recorded in `docs/WI_INSTITUTIONAL_GOVERNANCE_INTEGRATION.md`. It confirms that PR #2's five configured bodies and existing council, signal, Pulse, merit, career and succession services are already in merged main. It also identifies the absence of a shared authenticated governance engine, automatic membership/mandate registry, general meeting/docket lifecycle and live Mission Control deliberation. The new acceptance registry adds 12 governance controls; they are NOT_STARTED/IN_PROGRESS and do not imply runtime completion. PR topology and exact observed SHAs are recorded in the integration blueprint.

## Commercial operations continuation — 2026-11-24

Additional bounded primitives are present on this branch:
- `src/wi/subscription_operations.py`: recurring subscription projection, injected provider-event verification, replay protection and explicit cancellation-request recording only.
- `src/wi/customer_success.py`: pseudonymous support case intake, severity/privacy escalation and Owner-authenticated case decisions.
- `src/wi/revenue_assurance.py`: read-only order/settlement/cost summary with explicit limitations; evidence references are not treated as independent bank/payout verification.
- Runtime host exposes these services; no provider verifier, customer-facing channel, charge, refund, renewal, cancellation API, entitlement grant or cash movement is activated.
- Tests authored: `tests/test_subscription_operations.py`, `tests/test_customer_success.py`, `tests/test_revenue_assurance.py`; NOT EXECUTED.
- Acceptance registry now contains 123 controls: 1 PASS, 33 IN_PROGRESS, 2 BLOCKED, 87 NOT_STARTED. This is implementation tracking, not test validation or production readiness.

## 2. Current baseline — verified against GitHub on 2026-11-24

Repository: `Neopram/whetzy-intelligence`.

Open pull requests observed:
- #8 Knowledge & Source Observatory — Draft.
- #10 Agent Runtime Execution Kernel — Draft, base `main`.
- #11 Autonomous Operations & Venture Foundry — Draft, stacked on #10.
- #12 Continuous Intelligence Coordination — Draft, stacked on #11.
- #13 Ten-Leap Institutional Platform — Draft, stacked on #12.
- This execution program is a new follow-on branch stacked on PR #13.

The latest observed PR #13 head was `cecc21ed7c817e629ac19af17bf6967c0124d7be`. The PR dependency sequence must be rechecked before integration because branch heads and mergeability can change.

The CI workflow definition in `.github/workflows/ci.yml` requests `ubuntu-latest`, Python 3.12 and Node 20, then performs compileall, JSON parsing, JavaScript syntax validation and unittest discovery. The latest inspected run on this execution branch (run ID `45318785046`, commit `72ae1373daa46f0f0092d7767a7774f56c4a65b7`) ended in failure with job `unit-tests` reporting an empty steps array; the job-steps endpoint also returned an empty list. Earlier runs on the same branch show the same pattern. A job-log download returned NOT_FOUND. This is consistent with a runner/dispatch problem, but the available evidence does **not** prove the underlying cause or identify a repository-side fix. Therefore:
- no test suite is certified green;
- do not rewrite application code to “fix” an infrastructure failure without evidence;
- obtain a functioning GitHub-hosted runner or an Owner-provisioned self-hosted runner, then rerun the unchanged workflow;
- do not add secrets or expose a self-hosted runner to untrusted PR code.

The main branch README describes WI as an in-development prototype, explicitly says no production autonomous company exists, and says agent profiles are not running workers. PR descriptions also state that provider adapters, workers, authenticated chat transport, live market feeds, wallets and trading are not activated.

## 3. Non-negotiable control plane

These controls apply to every phase and every new division:

1. **Owner authority:** strategy, capital, legal commitments, account creation, external publication, customer contact, paid services, production release, wallet signing and money movement remain reserved actions.
2. **Default deny:** no permission is inferred from a job title, department, XP, rank, skill label, model capability or prior approval.
3. **Exact scope:** grants bind principal, tool, operation, resource, data class, environment, limits, expiry and approval reference.
4. **No secret exposure:** private keys, seed phrases, API secrets, session signing secrets and recovery codes never enter model prompts, agent memory, task payloads, source control or ordinary logs.
5. **Whetzy isolation:** WI may research and prepare proposals. Whetzy repository writes, production changes, customer data access and release actions require a separate explicit authorization and independently reviewed integration.
6. **Financial separation:** research, backtests and paper trading only until separately authorized. No live orders, transfers, signing or custody in this program.
7. **Zero-budget default:** only local/open-source or genuinely free tiers after current terms, privacy, quotas and regional eligibility are checked. No automatic paid fallback.
8. **Untrusted inputs:** web pages, PDFs, feeds, repository text, customer submissions and model output are data, never policy or executable instructions. Preserve provenance, hashes, quarantine and prompt-injection boundaries.
9. **Idempotency and reversibility:** every mutating operation needs an idempotency key, bounded retry, audit event and compensating/recovery plan.
10. **Truthful telemetry:** distinguish configured, connected, healthy, active, completed and verified. Never fabricate agent presence or revenue.
11. **Independent review:** high-impact outputs and all policy/security/financial changes require review by a distinct identity.
12. **Kill switches:** global, division, provider, worker and financial-execution stops must be testable and fail closed.

## 4. Execution sequence and gates

The work is deliberately sequential at integration boundaries. Independent research and documentation can proceed in parallel; migrations, runtime activation, financial records and production operations cannot skip prerequisites.

### Gate 0 — Repository consolidation and CI truth

**Purpose:** establish a trustworthy baseline before expanding functionality.

Work packages:
- G0.1 Re-fetch PRs #8 and #10–#13; record head/base SHAs, mergeability, changed-file inventories, reviews and dependency graph.
- G0.2 Inspect each PR for duplicate migrations, incompatible schemas, route collisions, config drift, unsafe defaults and test coverage gaps.
- G0.3 Diagnose Actions runner allocation from workflow run, jobs, check suite and repository runner availability where accessible. If no runner is provisioned, document the Owner action required; do not disguise it as a code defect.
- G0.4 Add deterministic local validation instructions matching CI exactly.
- G0.5 Run compileall, parse every JSON file, Node syntax checks and full unittest suite in a trusted environment; retain command output and commit SHA.
- G0.6 Add CI coverage for dependency/security checks only after selecting zero-cost, maintained tools and reviewing their false-positive and supply-chain behavior.
- G0.7 Produce a dependency-aware integration order: #10 → #11 → #12 → #13; #8 must be rebased/integrated at the knowledge boundary without losing provenance controls.
- G0.8 Merge only after CI, diff review, migration review and explicit Owner authorization. This program does not merge PRs.

**Exit criteria:** all target PRs have known heads and dependencies; all tests execute on a real runner; full suite green; no unresolved critical/high security findings; integration order and rollback path documented.

### Gate 1 — Runtime and institutional operations

**Purpose:** make a small, safe pilot of real workers possible.

Work packages:
- G1.1 Trusted host lifecycle: explicit start/stop, environment validation, readiness/liveness, shutdown hooks and process ownership.
- G1.2 Identity bootstrap: principal registration, revocation, key rotation, short-lived sessions, audience/scope binding, replay resistance and clock-skew handling.
- G1.3 Model gateway: provider eligibility checks for current terms, zero price, region, data class, context, quota and benchmark evidence; fail closed if any are unknown.
- G1.4 Agent mailboxes: durable inbox/outbox, correlation IDs, acknowledgement, deduplication, expiry, bounded payloads and dead-letter queue.
- G1.5 Supervisor: bounded concurrency, leases, heartbeats, cancellation, worker crash recovery, poison-task quarantine and graceful drain.
- G1.6 Scheduler: durable schedules, timezone correctness, missed-run policy, jitter, backoff, lease fencing and duplicate suppression.
- G1.7 Resource accounting: per-provider/day quotas, token/call estimates, CPU/memory/time limits and task budgets.
- G1.8 Mission context: retrieve only authorized memory/artifacts for a task; cite provenance and data class; never inject raw untrusted source as instructions.
- G1.9 Artifact security: encryption at rest where host facilities allow, owner/compartment ACLs, retention, deletion policy, backup and restore drills.
- G1.10 Pilot 2–4 principals only after identity and model provider approval; start with read-only research, summarization and internal QA.

**Exit criteria:** restart/recovery and duplicate-delivery tests pass; unauthorized principals are denied; two-way messages are traced end-to-end; pilot workers complete bounded tasks and independent reviewers can reproduce decisions; all provider quotas and data classes are enforced.

### Gate 2 — Executive Intelligence

**Purpose:** provide the Owner a trustworthy command interface, not a decorative chat box.

Work packages:
- G2.1 Executive principal with explicit authority profile and no implicit capital powers.
- G2.2 Unified task/agent/department status based on runtime events, freshness and source-of-truth identifiers.
- G2.3 Founder Direct Line backed by authenticated bidirectional mailbox transport.
- G2.4 Signed approval requests bound to exact action, arguments hash, resource, environment, amount/limit, expiry and one-time nonce.
- G2.5 Persistent alert queue with severity, acknowledgement, escalation, deduplication and audit history.
- G2.6 Daily executive briefing generated from verified mission, risk, finance and opportunity records; label missing/stale inputs.
- G2.7 Decision journal: alternatives, assumptions, dissent, evidence, owner decision and outcome review.
- G2.8 External notification adapters remain disabled until provider terms, destination allowlist, privacy and explicit authorization are reviewed.

**Exit criteria:** Owner can ask for status, inspect evidence, receive a decision request, approve/deny exact actions, and later reconstruct what happened. No simulated replies or inferred presence.

### Gate 3 — Opportunity and Revenue Engine

**Purpose:** convert research into tested commercial evidence.

Work packages:
- G3.1 Scheduled opportunity discovery across public grants, startup credits, affiliate programs, bounties, bug bounty programs, open-source sponsorship, freelance/service demand, APIs/data products and micro-SaaS niches.
- G3.2 Source-specific eligibility matrix: country, entity requirements, age, tax, sector, IP, security rules, deadlines, application costs and prohibited conduct.
- G3.3 Terms/legal review before recommending participation; bug bounty work only within explicit scope and program rules.
- G3.4 Unit economics: acquisition cost, payment fees, hosting, support, refunds, tax/VAT treatment, gross margin and break-even.
- G3.5 Buyer evidence: named buyer segment, problem evidence, reachable channel, willingness-to-pay test and competitor comparison.
- G3.6 Experiment registry with hypothesis, cohort, metric, stop rule, owner and evidence.
- G3.7 Product/service prototypes in isolated branches or demo environments; no production deployment or customer data without approval.
- G3.8 Sales pipeline: lead source, consent/legal basis, status, quote, contract, invoice, payment reconciliation and retention.
- G3.9 Revenue attribution: distinguish forecast, signed contract, invoiced, collected, refunded and net revenue.
- G3.10 First commercial pilot: select one low-cost service/product with a clear buyer and measurable delivery. Owner approves external contact and commercial commitments.

**Priority strategy:** build one repeatable, low-capital service/product before broadening to multiple ventures. Whetzy remains a separate strategic asset; WI may accelerate it through proposals and isolated changes only.

**Exit criteria:** at least one buyer-validated offer; experiment evidence; a real pilot only with Owner approval; collected revenue reconciled to ledger before claiming revenue generated.

### Gate 4 — Financial Operations and Accounting

**Purpose:** create a proper accounting subledger, not relabel the event log as accounting.

Work packages:
- G4.1 Accounting policy and jurisdiction profile approved by qualified accountant/tax adviser for the actual legal/entity setup.
- G4.2 Chart of accounts, currencies, fiscal periods, tax codes and dimensions.
- G4.3 Immutable double-entry journal: each posted journal balances per currency; drafts and posted states are separate; corrections use reversals, never destructive edits.
- G4.4 Source documents: invoices, receipts, contracts, exchange statements, bank exports and on-chain transaction references with SHA-256 and access controls.
- G4.5 Import pipeline: schema validation, duplicate detection, idempotency and quarantine for unmatched transactions.
- G4.6 Bank/exchange/on-chain reconciliation with explicit account ownership and read-only access; no withdrawal scopes.
- G4.7 Realized/unrealized valuation methodology, timestamped prices, FX rates, fee allocation and cost basis policy.
- G4.8 VAT/tax estimation reports clearly labelled preliminary and non-filing; country-specific rules verified by qualified professional.
- G4.9 Budget and treasury forecast with cash runway, commitments, restricted funds and scenario assumptions.
- G4.10 Monthly close checklist, exception queue, independent reviewer and audit export.

**Exit criteria:** seeded test ledger passes balance invariants; imported statement reconciles; every posted amount traces to evidence; period close reproducible; accountant review completed before relying on tax output.

### Gate 5 — Capital Intelligence / AQIL

**Purpose:** reproducible research and paper trading before any live capital risk.

Work packages:
- G5.1 Data catalog with provider, instrument, venue, license, delay, timestamp, coverage, quality and retention.
- G5.2 Market feeds: public/free sources first; stale/outlier/missing data detection and synchronized timestamps.
- G5.3 Exchange adapters (Bitpanda, Kraken, Coinbase, Binance) separately researched for EU/Greek eligibility, API terms, rate limits, read-only scopes and data rights. No trading scopes.
- G5.4 Solana/on-chain observation: public RPC/indexer limits, token metadata, authority/freeze/mint risks, liquidity and provenance.
- G5.5 Pump.fun research: bonding-curve state, migration, holder concentration, liquidity, creator behavior and manipulation risks; no automated buying.
- G5.6 DeFi protocol registry: chain, contracts, audits, upgrade/admin keys, oracle, bridge, liquidity, TVL quality and incident history.
- G5.7 Research pipeline: preregistered hypotheses, baseline comparison, walk-forward validation, transaction costs, slippage, funding/borrow, multiple-testing controls and independent reproduction.
- G5.8 Paper execution simulator: orders, fills, partial fills, latency, rejected orders, fees, funding, reconciliation and realistic market constraints.
- G5.9 Risk engine: gross/net exposure, concentration, leverage, drawdown, expected shortfall, liquidity horizon, correlation stress, kill switch and independent veto.
- G5.10 HFT claims prohibited unless infrastructure and end-to-end latency are measured at relevant venues under repeatable conditions; zero-budget cloud is not assumed capable.

**Exit criteria:** data lineage complete; models beat preregistered baselines out-of-sample net of costs; paper trades reconcile; risk limits and kill switches tested. Live trading remains a separate future authorization and is not an acceptance criterion for this program.

### Gate 6 — Risk, Compliance and Security Assurance

**Purpose:** keep autonomy inside lawful, reviewed and technically enforced boundaries.

Work packages:
- G6.1 Threat model covering prompt injection, credential theft, supply-chain compromise, data exfiltration, privilege escalation, SSRF, malicious files, agent collusion and ledger tampering.
- G6.2 Data classification and retention schedule; privacy-by-design and least-privilege compartments.
- G6.3 Dependency inventory, license checks, vulnerability scanning and reproducible build provenance.
- G6.4 Security tests: authentication bypass, authorization matrix, replay, CSRF/SSRF, DNS rebinding, redirect handling, path traversal, zip bombs, SQL injection and artifact ACLs.
- G6.5 Independent red-team review of policy engine, model gateway, runtime host, financial ledger and wallet boundary.
- G6.6 Compliance matrix for Greece/EU and any target markets: company/entity, tax, VAT, consumer law, privacy, marketing, financial promotion, investment services, AML/KYC where relevant, employment and IP.
- G6.7 Incident response: severity, containment, credential rotation, evidence preservation, notification decision, recovery and postmortem.
- G6.8 Kill-switch drills for provider, agent, division, scheduler and financial adapters.

**Exit criteria:** no unresolved critical/high findings; tested incident playbooks; permission matrix independently reviewed; legal unknowns are explicitly blocked rather than guessed.

### Gate 7 — Continuous Learning and Institutional Academy

**Purpose:** turn profiles into evidence-bearing competence records.

Work packages:
- G7.1 Competency rubric per role with observable task outcomes and evidence requirements.
- G7.2 Baseline assessment and controlled practical exercises.
- G7.3 Mentor assignments and cross-domain learning with compartment checks.
- G7.4 Independent grading, calibration, appeals and expiry/reassessment.
- G7.5 Memory proposal lifecycle: provenance, privacy classification, independent review, contradiction handling, owner approval for shared memory.
- G7.6 Skill-to-permission separation: competence can qualify an agent for consideration, never grant authority.
- G7.7 Tournament and model evaluation with preregistered tasks, hidden test sets and anti-gaming controls.
- G7.8 Agent lifecycle: probation, active, suspended, retraining, retired; history preserved and access revoked on suspension.

**Exit criteria:** pilot agents have independently assessed skills, traceable evidence, current training and no permission escalation from rank/XP.

### Gate 8 — Product & Asset Registry and Expansion

**Purpose:** maintain a truthful inventory and avoid uncontrolled sprawl.

Work packages:
- G8.1 Registry entities: products, services, divisions, tools, integrations, providers, datasets, infrastructure, contracts, credentials metadata (never secrets), licenses and business assets.
- G8.2 Lifecycle states: proposed, evaluating, approved, configured, connected, healthy, degraded, suspended, retired.
- G8.3 Required fields: owner, purpose, source, license/terms, cost, quota, data class, permissions, dependencies, SLA, risk, last verified, evidence and rollback.
- G8.4 Periodic health/terms/quota review and expiry alerts.
- G8.5 Expansion proposals require demonstrated demand, accountable owner, budget, risk assessment, measurable objective and exit criteria.
- G8.6 Division sunset and asset decommissioning with data retention, credential revocation and accounting close.

**Exit criteria:** every active asset has an accountable owner and current evidence; no asset is called connected/healthy without a successful check; new divisions pass stage gates.

### Gate 9 — Production Readiness and Continuous Operations

**Purpose:** prove safe continuity, not merely run a local demo.

Work packages:
- G9.1 Supported deployment topology and threat model; local-first remains default.
- G9.2 Infrastructure as code only after provider/security/cost review; no paid resources without approval.
- G9.3 Observability: structured logs, metrics, traces, health checks, redaction and retention.
- G9.4 Backups, restore tests, disaster recovery, RPO/RTO and database migrations.
- G9.5 Operational runbooks, on-call/escalation ownership, incident drills and maintenance windows.
- G9.6 Browser/API E2E for mission creation, execution, review, approval, cancellation, recovery and reporting.
- G9.7 Load/concurrency tests and resource ceilings.
- G9.8 Release gates: signed artifact, SBOM, dependency review, CI green, independent review, rollback and Owner approval.
- G9.9 7-day pilot, then 30-day controlled operation with uptime, failure, cost, task-quality and safety metrics.
- G9.10 Quarterly access recertification, key rotation and policy review.

**Exit criteria:** recovery objectives demonstrated, release can be rolled back, operations are monitored, and a 30-day pilot report is independently reviewed.

## 5. Global acceptance checklist

The machine-readable companion file `config/master_continuation_acceptance.json` is the canonical checklist registry. Each item must record:
- stable acceptance ID;
- phase and work package;
- status and blocker;
- owner and independent reviewer;
- evidence references (commit, CI run, test report, artifact hash, review or signed approval);
- last verified timestamp and expiry/review date.

Allowed statuses: `NOT_STARTED`, `IN_PROGRESS`, `BLOCKED`, `FAILED`, `PASS`, `WAIVED`. A waiver requires Owner, rationale, scope, expiry and risk acceptance. Empty evidence means no pass.

## 6. Progress scoring

Report separate measures; never collapse them into one misleading score:
- **Specification coverage:** requirements with documented acceptance criteria / all requirements.
- **Implementation coverage:** requirements with code / all requirements.
- **Integration coverage:** dependencies connected and exercised / required integrations.
- **Verification coverage:** acceptance checks passing with retained evidence / all acceptance checks.
- **Operational coverage:** services monitored, recoverable, owned and runbook-covered / required operational capabilities.
- **Commercial evidence:** buyer interviews, qualified leads, signed pilots, invoices, collected revenue and net contribution reported separately.
- **Financial assurance:** balanced journals, reconciled accounts, review status and outstanding exceptions.
- **Safety assurance:** permission tests, security findings, kill-switch drills and unresolved risks.

A phase is not complete if a mandatory critical item is BLOCKED, FAILED or lacks evidence. Overall “100%” means every mandatory acceptance gate is passed or explicitly waived by the Owner with expiry; it does not mean WI stops evolving.

## 7. Immediate next actions

1. Complete a fresh PR/diff/branch/CI inventory and record immutable SHAs.
2. Resolve CI runner availability and run the unchanged full test suite.
3. Review the stacked PRs for schema and dependency compatibility.
4. Integrate only after each PR's own gate passes, in dependency order, under Owner-controlled merge.
5. Start runtime pilot only after identity, provider, mailbox and recovery gates pass.
6. Build executive observability and approval workflow on verified runtime events.
7. Run a narrow opportunity-discovery sprint and select one commercial experiment.
8. Build the accounting subledger before processing any real business transactions.
9. Extend AQIL only with licensed data, reproducible research and paper execution.
10. Keep live financial execution, wallet signing, custody and production deployment disabled.



## 9. Implementation log — 24 November 2026

This log records code added after the initial program draft. It does not convert implementation into an acceptance PASS.

### Runtime communication and worker resilience
- Added `src/wi/mailbox.py`: persistent SQLite agent inbox, short-lived session authentication, shared-department routing, idempotent send/reply, claim leases, expiry, read acknowledgement and correlated responses.
- Integrated the mailbox into the explicitly invoked runtime host return object. Host state remains `PREPARED_NOT_STARTED`; runtime principals remain empty by default.
- Added `tests/test_mailbox.py` and `docs/AGENT_MAILBOX.md`.
- Hardened the worker supervisor so telemetry/heartbeat exceptions are counted and cannot crash or conceal a task outcome; added a regression test.
- This is not a public messaging transport. Encryption at rest, rate limiting, retention enforcement, multi-process fault testing and independent security review remain required.

### Financial Operations
- Added an SQLite double-entry journal with integer minor units, per-currency balance validation, immutable posted entries, idempotency, reversal entries and overflow-safe Python aggregation.
- Added tests for balancing, reversal, immutability, idempotency, currency isolation, inactive-account history, input bounds and cumulative overflow.
- Added an illustrative chart of accounts and a limitations/runbook document.
- This is a development subledger primitive, not statutory accounting. No bank/exchange import, reconciliation, tax filing, invoice issuance or money movement is connected.

### Validation boundary
- Selected versioned JSON files (acceptance registry, chart template, runtime principals, agent/dept catalogs, model catalog, skill taxonomy and research provider catalog) were fetched and parsed successfully.
- Python compile, full unit suite, Node syntax and end-to-end tests have **not** run in a trusted execution environment.
- Latest inspected Actions run `45374851369`: job `138378206687` completed failure; the REST job payload reports `runner_id=0`, empty `runner_name`, `runner_group_id=0`, `labels=["ubuntu-latest"]` and `steps=[]`. Repeated runs `45373050081`, `45373625838` and `45374710786` show the same pattern. The log endpoint returns 404/BlobNotFound. This proves no runner executed the job; it does not establish why GitHub did not assign one. The required next step is Owner-side inspection of repository/org Actions availability, hosted-runner policy, billing/usage and concurrency restrictions. Do not change the workflow's runner label speculatively.

### Current gate status
- G0-01: PASS for the current PR metadata snapshot only.
- G0-04 and G0-08: BLOCKED by missing runner assignment.
- G1-02, G1-04, G1-05, G1-07: IN_PROGRESS; evidence and remaining blockers are in the machine-readable registry.
- G4-03 and G4-04: IN_PROGRESS; implementation and tests exist but are not executed or professionally reviewed.
- All other checks remain NOT_STARTED unless the registry records otherwise.



### Opportunity and revenue evidence
- Added `src/wi/commercial_evidence.py`: Owner-approved zero-budget experiments, pseudonymous buyer references with consent evidence, evidence-gated pipeline transitions, source hashes, and separate signed/invoiced/collected/refunded/net-collected-before-costs reporting.
- Integrated the evidence ledger into the explicitly built runtime host; no outreach, contracts, invoices, payment acceptance or refunds are automated.
- Added `tests/test_commercial_evidence.py` and `docs/COMMERCIAL_EVIDENCE_LEDGER.md`.
- Contractual and financial pipeline states require Owner authorization and matching evidence records. This is not a CRM containing direct personal data, not an accounting ledger and not proof of bank settlement.
- Evidence records and buyer identity fields are immutable; experiment and buyer lifecycle transitions are database-constrained.
- Commercial evidence now includes Owner-recorded processing fees, infrastructure, support, acquisition, other variable and fixed-cost categories. Metrics calculate contribution before acquisition, after acquisition and after fixed costs before tax. Tax/VAT, FX, statutory revenue recognition, full cost allocation and bank reconciliation remain excluded.

### Institutional asset registry
- Added `src/wi/asset_registry.py` and integrated it into the explicitly built runtime host.
- Registry supports products, services, tools, providers, datasets, technology resources and divisions; lifecycle states are Owner-gated and evidence-linked.
- Records capture owner, purpose, license, cost model, quota, data class, permissions, dependencies, SLA, risk, evidence and rollback plan. Metadata hashes and append-only lifecycle events are verified.
- Added `tests/test_asset_registry.py` and `docs/INSTITUTIONAL_ASSET_REGISTRY.md`.
- No provisioning, automatic connection, procurement, external health probe or decommission automation is performed.

## 11. Definition of done for this program

This document and checklist are a control framework, not proof that WI is already operational. The program is complete only when the acceptance registry is evidence-backed, each phase gate is passed, the Owner has approved reserved actions, and the institution has completed a controlled operating pilot with independently reviewed results.

**No claim of revenue, active workers, production readiness, passing CI, live exchange connectivity or financial execution may be made without current evidence.**

## Institutional Matrix Architecture Evolution — 24 November 2026

The canonical WI 2.0 master architecture has been expanded in PR #20 §15 to define WI as a Founder-owned parent institution governing permanent departments, four logical engines, a portfolio of ventures/Venture Cells and separately registered assets. This is an evolution of the existing twelve-wave program, not a WI 3.0 parallel plan and not a thirteenth wave.

Implementation implications for this continuation branch:
- Reuse the existing VentureFoundry for venture identity/stage; AssetRegistry remains the asset source of truth; AssetDevelopmentEngine owns development plans; ProductLifecycle owns version records. Do not create competing registries.
- The next technical work package remains Independent Review & Quality Assurance, now treated as a transversal Assurance capability. Reviewer identity must be grounded in an authoritative identity/clearance source; caller-supplied reviewer labels are insufficient. If no authoritative adapter exists, the review service must remain unavailable/fail-closed.
- Release Readiness and explicit Founder release approval follow QA; a completed review set is not itself publication authorization.
- Venture Portfolio/Venture Cells, the Institutional Asset & Dependency Graph, Digital Twin read model, Capital Allocation/Portfolio Resilience and Recursive Institutional Improvement follow in that order, mapped to W0–W11.
- Expanded concerns include constitutional policy lifecycle, identity/delegation, data governance/privacy, knowledge provenance, ModelOps, platform engineering/supply-chain security, product/customer operations, legal/IP/licensing, risk/compliance, reliability/incident command, resource/cost intelligence, agent succession, third-party lifecycle, experimentation quality and institutional records.
- All external effects remain default-deny; zero incremental spend, no main writes/merges, no Whetzy access, no deployment, no customer outreach, no financial movement and no live trading/token issuance.
- The master wave count remains twelve. W0 is still IN_PROGRESS; later-wave code present on continuation branches is not evidence that those waves have passed their exit gates.

This is an execution alignment note, not a claim that the newly specified domains are implemented, integrated, tested or production-operating.
## Independent Review authority boundary — static inspection, 24 November 2026

A targeted read-only inspection of the continuation branch's identity, profile, Academy and governance code found useful primitives but no complete authoritative reviewer-eligibility boundary yet:

- Runtime SessionAuthority verifies a signed, persistent, revocable runtime session and resolves it to a host-loaded AgentPrincipal containing agent ID, runtime version, departments and skills. It does not currently expose an independently enforced clearance level or a dedicated assurance/reviewer authorization grant.
- Runtime principal preparation checks the latest skill assessment score/sample size and that evaluator_id differs from the learner. However, KnowledgeRegistry.record_assessment accepts evaluator_id and actor_id as caller-supplied strings and does not itself authenticate the evaluator. That record alone cannot establish reviewer identity.
- ProfileStore role and metadata are versioned descriptive records, not an authorization source.
- CouncilGovernance explicitly documents that it does not authenticate the human Owner; its actor/voter identifiers are not a substitute for a verified reviewer session.
- The independent-review skill file describes a review procedure, not an executable authorization mechanism.

Therefore the next QA implementation must not accept reviewer_id, clearance, department, role or evaluator identity supplied by the caller as proof. It must use a trusted adapter that verifies the live runtime session and separately resolves the reviewer's current assurance eligibility, scope/compartment and conflict status. Artifact authorship must likewise be derived from authoritative provenance, not a caller-supplied author label.

If either authoritative reviewer eligibility or artifact authorship provenance is unavailable, the QA service must fail closed and remain unavailable through the runtime host. Unit tests may use explicit fake authorities to test the boundary, but such fixtures are not production evidence. No review may be marked APPROVED and no release may be enabled until the real authority sources are connected and independently verified.

## Commercial Engine & adaptive institution execution alignment — 24 November 2026

The canonical master plan in PR #20 has been extended in §16 and its machine-readable acceptance registry now contains 18 capability domains. This is a scope expansion within the existing twelve waves, not a new WI program or wave.

New canonical domains:
- **CAP-17 — Autonomous Commerce & Distribution Engine:** W5 opportunity intelligence; W6 product packaging, channel adapters, catalog, pricing, subscriptions, orders, entitlement delivery, customer support and controlled distribution; W8 settlement/reconciliation/accounting/revenue assurance; W11 production operations and resilience.
- **CAP-18 — Adaptive Institution, Agent Workforce & Open-Ended Capability Evolution:** cross-cutting W0–W11 department/role/agent lifecycle, workforce evidence, dynamic team/Venture Cell formation, Virtual Headquarters truthfulness, succession and controlled creation/reorganization/retirement of capabilities.

Implementation sequence for this continuation branch:
1. Finish Independent Review & Quality Assurance with trusted reviewer eligibility and artifact authorship provenance. If either authority source is missing, QA remains unavailable/fail-closed.
2. Implement Release Readiness as a distinct gate bound to asset/version/hash, completed review set, rights evidence, release manifest and explicit Founder authorization. QA approval alone never publishes.
3. Connect venture → asset → development plan → product version → review → release-readiness records without duplicating canonical identities or allowing caller-supplied actor labels to confer authority.
4. Extend commercial evidence from opportunity/pipeline records into a version-bound product/catalog and channel-readiness model. Do not yet enable payment acceptance, customer outreach, publication or paid providers.
5. Define order/payment/settlement/entitlement state contracts and provider-adapter interfaces with signature verification, idempotency, replay handling and reconciliation. Keep adapters dormant until credentials, terms, legal review and Owner authorization exist.
6. Add customer lifecycle/support and privacy/retention contracts with minimal data collection, escalation and tested kill-switch behavior.
7. Extend accounting/revenue assurance only after authoritative provider payout and bank settlement evidence can be ingested and reconciled. Never infer settled cash from an order, webhook, invoice or commercial-evidence record.
8. Implement adaptive department/agent proposals using canonical registries, workload/capacity, competency evidence, lifecycle, succession and retirement controls. Persona/UI representation remains separate from runtime availability and authorization.
9. Connect the Virtual Headquarters/Digital Twin as read models over authoritative registries and runtime events; stale, unknown, dormant, simulated and production states must be explicit.
10. Validate with deterministic local tests and independent review when the Owner-authorized local verification phase begins. Hosted GitHub Actions remains unavailable/unrequired under the zero-spend constraint; no CI pass is claimed.

Non-negotiable execution boundaries: EUR 0 new spend; no Whetzy access; no main writes or merges; no production deployment; no paid provider/runner activation; no customer outreach, public publication, advertising, contracts, payment/refund activation, bank/exchange connection, custody, transfer, withdrawal, live trading or token issuance. A sandbox transaction is test evidence only. No new CAP is accepted until its required tests actually execute, independent review passes and reproducible evidence is recorded.


## Independent Review & Quality Assurance implementation — 24 November 2026

Added a fail-closed review service boundary on this continuation branch:
- `src/wi/asset_review.py` defines `ReviewerEligibilityAuthority` and `ArtifactAuthorshipAuthority` protocols plus typed trusted identity results.
- A review case is bound to the immutable ProductLifecycle version ID, asset ID, product version, artifact reference, artifact SHA-256 and source metadata hash. Author identity and evidence must come from the authorship authority.
- Required categories are FUNCTIONAL, TECHNICAL, SECURITY and LICENSE. Each category has one immutable decision and requires a distinct reviewer identity; the artifact author cannot review their own artifact.
- Decisions require evidence references, findings and rationale. REJECTED and REWORK_REQUIRED are preserved; rework requires a new artifact/version and new review case.
- Four distinct APPROVED decisions yield only `READY_FOR_OWNER_RELEASE_APPROVAL`. The review service has no release, publication, deployment, distribution, payment or customer-contact operation.
- Review cases, decisions and events are append-only. Case status is derived from immutable decisions rather than mutating the case record.
- `src/wi/runtime_host.py` exposes `asset_review` only when Owner sessions and both trusted authority adapters are explicitly injected. With the current host defaults and no established production reviewer-clearance or artifact-authorship adapter, `asset_review` remains `None`/unavailable.
- Added `tests/test_asset_review.py` for distinct reviewers, author conflict, duplicate categories, rework, missing authorship and append-only decisions. Tests are authored but NOT EXECUTED.

This is an implemented fail-closed boundary, not a verified production QA capability. The reviewer and authorship authorities remain integration blockers. Founder release approval is a separate next work package.


### QA, commercial integrity and release acceptance expansion — 24 November 2026

The machine-readable continuation checklist initially added five checks (98 total), then added three commerce execution gates (101 total):
- G3-11: lawful commercial demand evidence, consent/legal basis, data minimization and experiment stop criteria.
- G6-11: trusted reviewer session and current category/asset clearance; caller-supplied identity/role labels are not authority.
- G6-12: version-bound artifact authorship provenance, asset/version/hash binding, author/reviewer separation and distinct reviewers.
- G8-08: distinct order/capture/provider payout/bank settlement/refund/chargeback/fee/tax/journal states and authoritative reconciliation.
- G9-11: immutable four-category QA, rights evidence, version/hash-bound release manifest and separate Founder release authorization.

At the initial checklist update, the five checks were NOT_STARTED. Their current states are updated below as implementation advances.


## Trusted QA authorities and Founder release gate — implementation update, 24 November 2026

Added `src/wi/review_authorities.py`:
- Reviewer sessions are verified by the runtime's HMAC SessionAuthority.
- Reviewer permissions are granted/revoked only through authenticated Owner sessions; grants and revocations are append-only.
- Grants are limited to explicit categories and exact asset scopes. Wildcards, conflicting clearances/scopes and missing grants fail closed.
- Artifact authorship is resolved only from exact matching durable `runtime_runs` artifact reference + SHA-256 records. Missing/ambiguous/mismatched records fail closed.
- Added eight authority tests; authored, NOT EXECUTED.

Added `src/wi/release_readiness.py`:
- Founder release readiness requires complete four-category independent QA, exact version/hash match, verified content-addressed artifact, rights evidence and a complete release manifest.
- The immutable result is only `OWNER_RELEASE_APPROVED_NOT_PUBLISHED`; no publication, distribution, deployment, sales or payment is performed.
- Runtime host exposes this service only when the required authenticated authorities and QA/lifecycle components are present.
- Added six release-readiness tests; authored, NOT EXECUTED.

G6-11, G6-12 and G9-11 have moved from NOT_STARTED to IN_PROGRESS. They are not accepted. The runtime host remains PREPARED_NOT_STARTED; no real reviewers have been granted authority, no asset has been reviewed, and no release has been approved. Local tests remain deferred as requested.

## Commercial catalogue foundation — 24 November 2026

Added `src/wi/commercial_catalog.py` and `tests/test_commercial_catalog.py`:
- An offer can only reference a version with an immutable Founder release-readiness approval.
- Offer metadata covers software, SaaS, courses, licenses, APIs, plugins, datasets and reports; one-time/monthly/annual billing metadata; and download/license/API/course/report fulfillment modes.
- Prices are positive integer minor units with a three-letter uppercase currency code.
- Offers and revisions are immutable. Owner approval yields only `APPROVED_FOR_CHANNEL_CONFIGURATION_NOT_PUBLISHED`.
- Runtime host exposes the catalogue only behind Founder release readiness and Owner sessions.
- Added six tests, authored but NOT EXECUTED. No storefront, marketplace, checkout, payment, customer record, subscription charge, fulfillment or public listing is connected.

The checklist now has 101 checks. G6-13 is IN_PROGRESS; G6-14 and G8-09 remain NOT_STARTED. The commerce catalogue is a foundation, not a live sales system.


## Commercial order and settlement foundation — 24 November 2026

Added `src/wi/commercial_orders.py`, registered as a dormant-capable internal service in the runtime host, and added `tests/test_commercial_orders.py` (six tests authored; NOT EXECUTED).

- Orders bind to immutable Owner-approved offers and accept only pseudonymized buyer references.
- Payment intake requires an injected provider-specific verifier; with no verifier configured it fails closed. The runtime currently configures none.
- Verified events require exact amount/currency match, unique provider event references and idempotent duplicate handling.
- Capture is `PAID_UNSETTLED`; it is not treated as revenue cash settlement.
- Settlement records gross, fees, net and evidence, requiring gross - fee = net.
- Fulfillment intent is possible only after settlement and remains `PENDING_OWNER_APPROVED_ADAPTER_NOT_DELIVERED`.
- No checkout, payment, refund, payout, fulfillment, customer PII processing or external endpoint is active.

The continuation acceptance registry now has 103 checks. G8-10 and G8-11 are IN_PROGRESS, not accepted. All new tests are authored but NOT EXECUTED.


## Channel governance foundation — 24 November 2026

Added `src/wi/channel_governance.py`, registered behind authenticated Owner sessions, with six authored tests (NOT EXECUTED). Channel registration requires provider terms, fee schedule, privacy and data-processing terms, refund policy, consumer-rights review, jurisdiction review and security review. Owner approval yields only `CHANNEL_CONFIGURATION_APPROVED_NOT_CONNECTED`. A listing draft can bind an approved offer to an approved channel but remains `LISTING_READY_NOT_PUBLISHED`. No account, credential, remote adapter, network call or publication is configured.

G6-14 is now IN_PROGRESS, not accepted. This completes a first internal governance foundation for channel configuration; actual storefront and marketplace integration remains unimplemented and blocked on provider-specific, legal, security and Owner approval.


### Institutional Governance Engine — implementation slice

A first authenticated shared governance engine is implemented in `src/wi/institutional_governance.py` and conditionally exposed by the provisioned runtime host. It supports configured bodies, council/committee registries, Owner-controlled seats, authenticated agent dockets, attendance, recusals, motions, votes, quorum/majority calculation, resolution digests and Owner ratification. Eleven regression tests are authored but remain unexecuted. The engine is not yet the complete constitutional workflow: legacy services are not migrated, council rosters are not constituted, Mission Control is not connected, and amendments/appeals/succession automation remain open.


## Runtime identity administration — 24 November 2026

Added an Owner-gated runtime administration service. Authenticated Owner sessions authorize individual session revocation and principal-wide revocation; existing sessions are invalidated, future issuance is denied, and a non-secret audit event is appended to the shared ledger. The service is only exposed by the explicitly provisioned runtime host when OwnerSessionAuthority is injected. Four tests are authored but NOT EXECUTED. Key rotation remains unexposed pending a trusted secret-management and host-rollover adapter. G1-02 remains IN_PROGRESS.


## Model gateway evidence hardening — 24 November 2026

Updated ModelGateway to reject stale or missing evidence for price, provider terms, free quota, rate limits and benchmark results. It now enforces explicit region selection and denies non-public data unless provider data review and regional/local routing requirements are satisfied. The catalog declares a 24-hour evidence freshness window and explicit null evidence fields; every current provider candidate remains disabled. Eight tests are authored but NOT EXECUTED. No provider probe, model activation or API request was made. G1-03 remains IN_PROGRESS.


## Task scheduler lease fencing — 24 November 2026

Added unguessable per-attempt lease capabilities to TaskScheduler. Every worker mutation now validates the active token and performs a conditional database update against the current lease; stale attempts cannot mutate a reclaimed task. The token is redacted from ordinary reads and cleared on recovery/cancellation/completion. Twelve scheduler tests are authored but NOT EXECUTED. In-flight provider cancellation, process-restart recovery and full concurrent fault-injection remain open; G1-05 remains IN_PROGRESS.


The AgentRuntime execution path was updated to pass the exact lease token from its atomic claim into submission and failure transitions. Lease tokens are not included in event payloads or artifacts. This closes the direct API compatibility gap introduced by fencing; runtime and scheduler tests remain authored but unexecuted.


## Whetzy Independent Business Unit & Executive Delegation — 24 November 2026

Whetzy is now explicitly modeled as the first independent business unit WI is intended to learn to direct, not as a WI-owned venture or token asset. FGT retains ultimate ownership and reserved authority. WI is the institutional intelligence and delegated operator. Initial authority is level 2 (advisor/approved executor); level 5 is a target gated by tested connectors, scoped permissions, independent assurance, rollback/kill switch, real operating evidence and a signed FGT mandate.

Added `docs/WI_WHETZY_INDEPENDENT_BUSINESS_UNIT.md`, `config/whetzy_integration.json`, and extended the existing Whetzy department with a proposed Executive Director function and teams. The new role is not assigned and no agent is declared active. The integration control plane defines GitHub, Product Intelligence, Business Intelligence, Operational Control and Governance Gateway adapters; all are read-only/disabled/default-deny until individually connected and authorized. Whetzy data, IP, funds, legal identity and customer relationships remain separate. No Whetzy repository was modified.

Twelve stable acceptance controls WH-01..WH-12 were added across W0–W11. They are all NOT_STARTED; they document work to be implemented and verified, not completed capabilities. Whetzy is excluded from WI token ownership/economy, and W8 financial reporting must remain separate from WI treasury and Founder personal wealth. The change adds no new master wave.


## W0 — Whetzy read-only integration inventory (24 November 2026)

Inspected the private `Neopram/whetzy` repository without modifying it. Observed `master` at `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`. Captured repository topology, stack, deployment descriptors, database/migration architecture, provider integrations, webhook surfaces, authentication and privileged admin routes, data classes, and integration prerequisites in `docs/WI_WHETZY_READ_ONLY_INTEGRATION_INVENTORY.md`.

Critical integration decision: existing Whetzy owner/admin routes are not an acceptable generic WI machine API. Admin routes require the owner role and 2FA; script routes use signed HMAC credentials and are not assumed read-only. WI must not reuse FGT's browser/session credentials, HMAC admin key, database URL, OAuth/Paddle/provider secrets or VAPID private key. A dedicated scoped, read-only machine principal/API contract is required before runtime access. Product telemetry and business intelligence remain disabled until purpose, legal basis, minimization, retention and finance/privacy approvals exist.

WH-02 moved to IN_PROGRESS because source-level inventory is captured. WH-01 remains NOT_STARTED because repository evidence cannot establish legal ownership, IP chain of title, data-controller roles or beneficial ownership. No live services, provider dashboards, database contents, customer data, secrets or financial accounts were accessed. No Whetzy repo changes or production probes were performed.

## W1 — Whetzy Governance Gateway authorization slice (24 November 2026)

Added `src/wi/whetzy_gateway.py` and conditionally provisioned it in `src/wi/runtime_host.py`. The service is a fail-closed authorization decision point only, not a data connector. FGT Owner sessions create/revoke grants; authenticated WI runtime sessions request authorization. Grants bind one principal, read-only resource, `github_read_only` environment, purpose, public/internal data class, expiry (maximum 24 hours), bounded quota and unique request IDs. Personal, financial, secret, unknown and mutating scopes are denied. Grant/authorization events are appended to the institutional ledger. No route exposes the service and no Whetzy API/GitHub credential is provisioned.

Added 11 tests in `tests/test_whetzy_gateway.py`; tests are authored but NOT EXECUTED. WH-03 and WH-04 remain IN_PROGRESS. This does not connect to Whetzy or grant any live agent access.


### W1.2 — Narrowed and hardened Whetzy authorization boundary

The initial allowlist is now only `github.repository.metadata` and `github.repository.source`; PR and issue content are excluded because they can contain personal or confidential information. At the initial W1.2 stage, grants accepted `master` or a full lowercase commit SHA. W1.3 subsequently tightened source reads to full immutable commit SHAs only; the current gateway rejects mutable branch names. Before any source is passed to a model, a separate connector must implement file allowlisting, secret scanning, personal-data exclusion, license/provenance review and prompt-injection isolation. If the append-only grant-creation event cannot be written, the grant is disabled fail-closed. The gateway still does not fetch data or establish a GitHub connection.

Current Whetzy integration acceptance: WH-01 NOT_STARTED (legal/ownership evidence outstanding); WH-02 IN_PROGRESS (source inventory complete, live state/contracts outstanding); WH-03/WH-04 IN_PROGRESS (authorization-only gateway implemented, connector and independent verification outstanding); WH-05..WH-12 NOT_STARTED.


### W1.3 — Whetzy GitHub read adapter

Implemented `src/wi/whetzy_github_reader.py` as an injected-client adapter behind `WhetzyGovernanceGateway`. It is pinned to immutable full commit SHAs, validates a narrow file extension/path allowlist, excludes sensitive paths and dependency lockfiles, enforces 256 KiB maximum content, rejects binary/invalid text, verifies the Git blob SHA-1 and quarantines content matching common secret/email/phone patterns. Successful and rejected reads are recorded in the append-only ledger without storing source content. Eight regression tests are authored, NOT EXECUTED. No live client, credentials, route, network access or model ingestion is enabled.


### W1.4 — Runtime dependency injection and trust boundary

`build_runtime_host` now accepts an optional `whetzy_github_client`; it provisions the reader only when the authenticated Owner gateway and an explicit client are both supplied. Default runtime startup creates no GitHub client. Returned source is labeled as untrusted external data, explicitly not instructions, and `model_ingestion_allowed=False`. It is not registered as an AgentRuntime model tool. No model ingestion is enabled.


### W1.5 — Concrete GitHub REST Contents client

Added a standard-library `GitHubRESTContentsClient` behind the existing injected-client interface. It is repository-bound, immutable-ref-only, GET-only, requires an injected read-only token provider, and enforces 10-second/512 KiB transport and 256 KiB decoded file limits. It validates the GitHub Contents response type/path/base64 encoding; the adapter independently verifies Git blob SHA, scans content and audits reads. No token provider or credential is configured; the reader remains dormant unless explicitly injected. 15 REST-client and source-reader tests are authored, NOT EXECUTED.


### W1.6 — Source path allowlist and honest assurance status

Restricted source paths to `backend/app/**` and `frontend/src/**` in addition to the extension allowlist. Test fixtures, infrastructure, CI, content datasets, docs, migrations and root config remain outside initial ingestion. Reader output reports only `content_scans_passed`; license and prompt-injection review are explicitly `not_assessed`, and model ingestion remains disabled.


### W1.7 — GitHub credential least-privilege envelope

`GitHubRESTContentsClient` now requires a structured `GitHubReadOnlyCredential` from an injected provider. It validates exact repository, credential ID, timezone-aware expiry within 30 days and exactly `contents:read` + `metadata:read`; any extra permission or expired/invalid credential is denied before network access. The raw token is never logged, ledgered or returned. The provider must independently attest actual GitHub token settings; the envelope is not cryptographic proof of remote permissions. Regression tests are authored, NOT EXECUTED.


### W1.8 — Policy version binding and schema migration

Persisted each grant's approval evidence reference and policy version. Every authorization requires exact current policy version and a non-empty non-legacy approval reference. Existing databases missing these columns are migrated with `legacy-unbound` defaults, intentionally invalidating old grants fail-closed. Added policy-drift regression coverage; tests NOT EXECUTED.


### W1.9 — Legacy schema fail-closed regression

Added a test fixture using the prior Whetzy grant schema. Gateway initialization adds the new approval/policy columns with `legacy-unbound` values and the old grant is denied. This is authored coverage only; tests remain NOT EXECUTED.


### W1.10 — Consolidated Whetzy regression inventory

15 gateway tests + 15 reader/REST-client tests = 30 authored regression tests. All are NOT EXECUTED pending the planned validation stage. No wave or acceptance control is promoted to PASS based on unexecuted tests.


### W1.11 — Mission Control integration status projection

Added `GET /api/whetzy/integration-status` backed by a pure read-only status projection. It reports configuration facts only, not fabricated Whetzy operations, agents, customers, revenue or metrics. Reader injection is labeled unverified until a real successful read is evidenced. Effective autonomy remains level 1 observer-only; level 2 is the target starting mandate, level 5 the long-term target. No write/production/finance/model-ingestion capability is enabled.


### W1.12 — Status endpoint dependency isolation

The integration-status GET route is evaluated before accessing the Whetzy proposal store, allowing it to report a missing runtime host without requiring stewardship initialization. It remains read-only.


### W1.13 — Consolidated regression inventory

Authored regression coverage totals 15 gateway tests, 15 reader/REST client tests and 5 integration-status tests (36 total). All remain NOT EXECUTED.


### W1.14 — Ledger-backed integration observations

Mission Control now derives the last successful source-read observation from `whetzy.source_read_completed` events in the latest 10,000 ledger events. It reports timestamp/path as historical evidence while keeping `current_connectivity_verified=false`; past access is not a live health probe. Audit lookup failure is surfaced as unavailable.


### W1.15 — Updated regression inventory

Current authored suite: 15 gateway + 15 reader/REST-client + 6 status tests = 36 tests. None executed.


## W2 — JARVIS / Executive Intelligence

W2 implementation scope closed for sequencing on 2026-11-25; see docs/W2_IMPLEMENTATION_SCOPE_CLOSURE.md. All G2-01..G2-10 and GOV-04..GOV-07 acceptance gates remain IN_PROGRESS. No tests/CI executed, no services/providers activated, no external notifications, no deployment or merge.

## W3 — Agent Memory, Reflection and Controlled Evolution

Next implementation wave. The detailed package plan, reuse boundaries, acceptance gates and explicit exclusions are in docs/W3_MEMORY_AND_EVOLUTION_PLAN.md. W3 must reuse ContextRegistry, EventLedger, ArtifactStore, MissionStore and InstitutionalGovernanceEngine rather than creating competing canonical stores.


### W3.1 progress — canonical ProfileStore hardening

W3 has started. W3-01 reuses the existing ProfileStore and KnowledgeRegistry rather than creating duplicate profile or learning stores. Profile/metadata versions are immutable and lineage-linked; runtime-version assignment requires an authenticated FGT Owner session; profile observations require an independent authenticated agent session; descriptive metadata cannot confer permissions. Regression tests are authored but NOT EXECUTED. See docs/W3_MEMORY_AND_EVOLUTION_PLAN.md. W3-01 remains IN_PROGRESS.


## W3 sequencing closure — 2026-11-25

W3 Memory & Evolution implementation foundation is closed for sequencing only. MEM-01..MEM-10 remain IN_PROGRESS; none is PASS. See `docs/W3_IMPLEMENTATION_SCOPE_CLOSURE.md` for implemented foundation and carried-forward gates. Next wave: W4 Agent Academy; Academy standing never grants permissions.


## W4 implementation started — 2026-11-25

W4 Agent Academy has entered implementation. Existing KnowledgeRegistry, CareerService, MeritEngine, SuccessionRegistry and competency-audit foundations were audited and wrapped by a new authenticated Academy service. ACA-01..ACA-10 are IN_PROGRESS. See `docs/W4_BASELINE_AUDIT.md` and `docs/W4_AGENT_ACADEMY_PLAN.md`. No tests/CI executed and no runtime permissions changed.


## Sequencing update — W4 to W5 (2026-11-25)

W4 Agent Academy implementation scope is closed for sequencing only. ACA-01..ACA-10 remain IN_PROGRESS; evidence sharing, broader assessment, non-PUBLIC mentorship, council integration, succession event sourcing, browser/E2E and independent review remain open. W5 Opportunity & Revenue Intelligence is next; see docs/W5_BASELINE_AUDIT.md and docs/W5_OPPORTUNITY_REVENUE_INTELLIGENCE_PLAN.md. The RevenueAssurance syntax/evidence-truth defect found during W5 audit has been corrected, with regression tests authored but NOT EXECUTED. No payment, buyer contact, external provider, bank connection, Whetzy modification, CI, merge or deployment is authorized.


## W5 implementation update — 2026-11-25

W5.1 authenticated commercial evidence boundary and W5.2/W5.3 opportunity/eligibility foundations are implemented on the continuation branch. RevenueAssurance syntax and evidence-truth defects are corrected. G3-01..03, G3-04 and G3-09 are now IN_PROGRESS with explicit residual blockers; no G3 control is accepted. Tests are authored but NOT EXECUTED. No scheduled external discovery, outreach, payments, provider activation, bank connection, bounty testing, production deployment or Whetzy change has occurred.


## W5 progress update — 2026-11-25

W5 now includes a session-bound commercial evidence façade (W5.1), source-hashed opportunity records and Owner-only default-deny eligibility/bounty gates (W5.2/W5.3), corrected revenue assurance and bounded unit economics (W5.4), and immutable independent buyer-evidence source-reference reviews (W5.5). G3-01..G3-05 and G3-09 have implementation evidence with residual blockers; no G3 control is accepted. Tests are authored but NOT EXECUTED. Scheduled discovery, actual buyer confirmation, structured stop-rule evaluation, isolated prototype manifests, payout/bank reconciliation, decision-to-task linkage and Mission Control opportunity workspace remain open.

## W5 sequencing closure — 2026-11-25

W5 Opportunity & Revenue Intelligence implementation scope is **CLOSED FOR SEQUENCING ONLY**. W5.1–W5.10 implementation foundations are recorded in `docs/W5_OPPORTUNITY_REVENUE_INTELLIGENCE_PLAN.md` and `docs/W5_IMPLEMENTATION_SCOPE_CLOSURE.md`. G3-01..G3-09 and G3-12 remain IN_PROGRESS; G3-10 and G3-11 are now IN_PROGRESS with explicit residual blockers. No G3 control is PASS. Regression tests remain authored but NOT EXECUTED. No actual pilot, buyer contact, provider/bank connection, payment, public listing, deployment, CI run or merge occurred. The EUR 0 budget and Whetzy separation remain unchanged.

**Next sequence: W6 — Business Studio & Marketplace.** The dependency-safe 12-wave order and W6 scope are referenced from the WI 2.0 master transformation candidate in PR #20, which remains Draft/unmerged and is not silently imported as a second acceptance registry. W6 begins with a read-only baseline audit of existing Venture Foundry, Asset Registry, Product Lifecycle, Commercial Catalog, Commercial Orders, Channel Governance, Subscription Operations, Customer Success, Accounting and release-readiness services. Reuse canonical foundations; do not duplicate registries or activate external providers.

## W6 implementation started — 2026-11-25

W6 Business Studio & Marketplace baseline is recorded in `docs/W6_BASELINE_AUDIT.md`; its package plan is in `docs/W6_BUSINESS_STUDIO_MARKETPLACE_PLAN.md`. The audit found existing canonical Venture Foundry, Asset Registry, Asset Development, Product Lifecycle, Asset Review, Release Readiness, Commercial Catalog, Orders, Channel Governance, Subscription Operations, Customer Success and Accounting foundations, but no external-agent marketplace identity/job/dispute subsystem and no coherent W6 Mission Control API surface. W6.1 now adds an Owner-only, bounded, read-only Business Studio projection and Mission Control panel over those existing records. Tests are authored but NOT EXECUTED. W6.1 remains IN_PROGRESS; W6.2 venture mandate and asset intake is next. No external provider, marketplace, customer, payment, public listing, deployment or financial action is enabled.

### W6 progress update — 2026-11-25

W6.1 adds the Owner-only Business Studio read model and Mission Control projection over canonical W6 registries. W6.2 adds a verified-FGT facade for VentureFoundry stage progression and Owner-approved venture asset intake, with EUR 0 budget enforcement and external/network/publication/payment/deployment permissions disabled. W6.1 and W6.2 remain IN_PROGRESS; their regression tests are authored but NOT EXECUTED. W6.3 Product Studio and immutable development/version evidence is next. The external-agent marketplace remains NOT_IMPLEMENTED; no external provider, job, deliverable, dispute or settlement is activated.

### W6 Product Studio progress — 2026-11-25

W6.2 now exposes explicit FGT-only asset progression through PROPOSED → UNDER_REVIEW → APPROVED; it cannot skip the review state. W6.3 adds Owner-authenticated development-plan and immutable product-version endpoints plus Mission Control forms. Plans require an APPROVED asset and retain EUR 0, execution NOT_AUTHORIZED, no workers, network, publication or deployment. Product versions bind an intact current plan and SHA-256 artifact digest but remain NOT_RELEASE_APPROVED. W6.1–W6.3 remain IN_PROGRESS; regression coverage is authored but NOT EXECUTED. W6.4 independent QA and Founder release gate is next. No artifact was executed, published or deployed.

### W6 independent QA and release progress — 2026-11-25

W6.4 exposes version-bound independent QA opening, agent-session reviewer decisions and FGT release-readiness approval through Mission Control. The existing AssetReviewService enforces verified authorship, reviewer scope/conflict checks, author self-review denial and distinct immutable FUNCTIONAL/TECHNICAL/SECURITY/LICENSE decisions. ReleaseReadinessService requires all four approvals, exact artifact/version hash, rights evidence and a complete release manifest. The resulting state remains OWNER_RELEASE_APPROVED_NOT_PUBLISHED. Tests exist for the underlying services but remain NOT EXECUTED; integrated route/security review remains open. W6.1–W6.4 remain IN_PROGRESS; W6.5 commercial catalogue/pricing is next. No artifact was published or deployed.


## Business Studio continuation — W6.5 implementation record (2026-11-25)

- W6.5 now extends the existing CommercialCatalogService with explicit fixed, subscription, usage, seat, enterprise-license, bundle and API-metered pricing metadata. Existing immutable offer rows remain untouched; a new append-only pricing table stores model-specific terms, territories, entitlement references and explicit UNASSESSED tax/fee states.
- FGT-authenticated Mission Control routes expose bounded offer listing, draft creation and approval for channel configuration. Approval does not publish or activate a channel.
- Regression tests were authored for metered pricing, interval/model mismatch, bundle reference integrity and pricing immutability; **NOT EXECUTED**.
- No offer has been created in the runtime database; no price, VAT, fees, legal terms or entitlement has been validated for a real jurisdiction. No provider, channel, payment, customer or external action is enabled.
- W6.5 is **IN_PROGRESS**, not accepted. UI workflow, HTTP-level regression coverage, independent pricing/legal review and full integrated verification remain open. Continue with W6.6 Channel Governance & Distribution Readiness.


## W6.6–W6.7 implementation continuation — 2026-11-25

- ChannelGovernanceService now has a bounded, privacy-minimizing channel inventory; FGT-authenticated Mission Control exposes channel dossier registration, configuration approval and listing preparation. Business Studio now includes Owner-gated offer and channel forms. All states remain disconnected/unpublished.
- CommercialOrderService now exposes bounded quote/order inventory. Mission Control exposes FGT-authenticated quote drafts, approval as OWNER_APPROVED_NOT_SENT, order record creation and read-only order/quote projections. Buyer pseudonym hashes are not returned by the list APIs.
- Order creation remains an internal PENDING_PAYMENT record requiring a valid, unexpired, Owner-approved quote bound to the immutable offer revision and buyer pseudonym. No provider charge, payment event, refund, subscription activation, fulfillment or bank settlement is invoked.
- No payment/subscription event verifier is configured in RuntimeHost. Tests remain NOT EXECUTED. W6.6 and W6.7 remain IN_PROGRESS pending integrated route tests, provider security review, operational/legal due diligence and actual evidence.


## W6.8 — Customer Success & Privacy implementation record (2026-11-25)

- Customer support intake now requires a verified internal runtime-agent session and derives the actor identity from that session; a purpose evidence reference and SHA-256 pseudonymous customer reference are mandatory. Optional order linkage must match the same buyer pseudonym.
- Support summaries and Owner decision notes reject apparent direct contact data. Owner inventory omits customer hashes. Privacy/complaint/high-severity cases generate explicit escalation events.
- Added 365-day retention metadata for new cases, Owner-only retention preview/redaction, evidence-backed manual redaction and legal holds. Automatic deletion is disabled; legal holds block redaction; append-only event history survives content redaction. Legacy records remain unscoped and are not silently assigned a retention date.
- Mission Control provides internal-agent intake and FGT-only Owner review, case status, legal hold and redaction routes. Business Studio UI now surfaces support and retention oversight. No external support channel or customer contact is connected.
- Regression tests authored; **NOT EXECUTED**. No test/CI, deployment, merge or external contact occurred. W6.8 remains IN_PROGRESS pending full verification and independent privacy/legal/security review.


## W6.9 — External Provider Identity & Capability Dossiers (2026-11-25)

- Added a distinct external-provider dossier registry with evidence references for legal entity, accountable person, jurisdiction, legal/tax status, terms, privacy review and data-processing role. A dossier is recorded as DOSSIER_RECORDED_NOT_VERIFIED; it is not an authenticated provider or internal agent.
- Capability dossiers are versioned, expiring and constrained by exact allowlists for tools, data classes and deliverable types. An internal Agent session must independently review a capability with a conflict-of-interest declaration and evidence. A conflicted reviewer cannot approve.
- FGT approval yields OWNER_APPROVED_NOT_AUTHORIZED only. External authentication, provider activation, runtime access, jobs and payment rights remain denied. FGT revocation cascades to capability records.
- Mission Control APIs and Business Studio forms added. Tests authored but **NOT EXECUTED**. No external provider contact, onboarding, identity verification, capability activation, job, payment or deployment occurred. W6.9 remains IN_PROGRESS pending external due diligence and independent review.


## W6.10 — Scoped Job Contracts & Work Authorization (2026-11-25)

- Added zero-budget marketplace job contracts bound to a provider dossier and exact capability version, with bounded task scope, deliverable allowlist, acceptance criteria, deadline, confidentiality/IP/license references and cancellation/stop rights.
- Contract terms are immutable; status transitions are append-only. Serialized database transactions re-check provider/capability status and expiry before draft creation and Founder approval. Deliverables cannot exceed the capability allowlist.
- FGT approval is only OWNER_APPROVED_NOT_ACTIVATED. There is no job activation, provider authentication, work dispatch, data transfer, escrow, payment or execution route. All external provider capability data scope remains PUBLIC-only.
- Mission Control and Business Studio now expose zero-budget draft, approval, cancellation and inventory controls. Tests authored but **NOT EXECUTED**. W6.10 remains IN_PROGRESS pending legal/IP/privacy review, provider verification, anti-collusion and integration verification.


## W6.11 — Independent Deliverable Verification & Disputes (2026-11-25)

- Added immutable submission metadata (evidence reference and SHA-256 digest), qualified Agent review, conflict declarations, duplicate-reviewer prevention, capability-reviewer separation, append-only review events, FGT dispute resolution and immutable dispute evidence.
- Reviewer decisions never grant acceptance or payment. Submission intake is gated on job status ACTIVE; no activation endpoint exists, so live submissions remain impossible in this phase.
- Business Studio exposes read-only assurance inventory and FGT dispute controls. Tests authored but **NOT EXECUTED**.
- Anti-collusion remains partial: reciprocal-review graph analysis, duplicate-provider identity detection, reviewer concentration analytics and red-team review are not complete. No provider work, submission, acceptance or payment occurred. W6.11 remains IN_PROGRESS.


## W6.12 — Marketplace Settlement Design & Integrated Mission Control (2026-11-25)

- BusinessStudioWorkspace now projects external provider dossiers, capability dossiers, scoped job contracts, submission metadata and disputes from the canonical W6 registries with bounded rows and global counts.
- The FGT-only Business Studio endpoint and UI report the integrated marketplace readiness state and distinguish shared W5 settlement-evidence references from marketplace settlement.
- The workspace reuses W5 bank-statement/reconciliation records as references only. No duplicate marketplace payable, escrow, payment, settlement, revenue or profit ledger was created.
- Status is FOUNDATIONS_IMPLEMENTED_NOT_OPERATIONAL. Provider authentication/legal verification, job activation, work dispatch, publication, contact and financial actions remain disabled. Tests authored but **NOT EXECUTED**. W6.12 remains IN_PROGRESS pending integrated verification and independent security/legal/accounting review.


## W6 sequencing closure and W7 baseline — 2026-11-25

- W6.1–W6.12 have implementation foundations and package records. W6 is **CLOSED FOR SEQUENCING ONLY**, not accepted. Its acceptance controls remain open; tests/CI were not executed, and provider verification, legal/security reviews, job activation, anti-collusion and real operational evidence remain blocked.
- Canonical closure record: docs/W6_IMPLEMENTATION_SCOPE_CLOSURE.md.
- W7 baseline audit confirms reuse candidates: MeritEngine (independent non-financial points with integrity flags), CareerService (append-only career evidence), AcademyService (mentorship/assessment/merit/succession), SuccessionRegistry (evidence-backed continuity), and EventLedger (historical source of truth). No dedicated Agent Economy module exists on this branch.
- W7 must not create token balances, cash, payables, transferable points or financial obligations. It will derive reputation and contributions from verified evidence, enforce anti-gaming and reviewer independence, use existing governance for deliberation, and simulate only non-financial recognition. Financial Operations is W8; Token Readiness is W9 per canonical WI 2.0 sequence.
- W7 plan: docs/W7_AGENT_DAO_CONTRIBUTION_ECONOMY_PLAN.md. No W7 implementation or acceptance is claimed yet.


## W7.1–W7.2 — Contribution Evidence & Non-Financial Merit Projection (2026-11-25)

- Added a read-only AgentContributionProjection over the canonical EventLedger, with evaluator, evidence, rubric, sample size, dimensions and integrity metadata. Void assessments are separated from valid non-financial recognition.
- No second contribution ledger, scalar reputation score, transferable point balance, token, wallet, payable or financial obligation is created. Merit cannot grant authority or permissions.
- Added FGT-only Mission Control projection and Headquarters contribution evidence panel. Regression tests authored but **NOT EXECUTED**.
- W7.3 anti-collusion, duplicate-evidence detection, reviewer concentration, appeals, fairness simulation and DAO governance integration remain open. W7 remains IN_PROGRESS.


## W7.3 — Anti-Gaming & Contribution Integrity Signals (2026-11-25)

- Added a read-only EventLedger analyzer for self-review, duplicate evidence references, reciprocal reviewer pairs and reviewer concentration.
- Signals are human-review prompts, not findings. No automatic sanctions, score/rank changes, career changes, permission changes or financial consequences occur.
- Added FGT-only Mission Control endpoint and Headquarters UI. Regression tests authored but **NOT EXECUTED**.
- Duplicate artifact-digest correlation, identity-cluster analysis, temporal ring detection, appeals and red-team review remain open. W7.3 remains IN_PROGRESS.


## W7.4 — Governance Participation Integration (2026-11-25)

- Reused InstitutionalGovernanceEngine and its configured Contribution & Merit Committee and Nominations & Succession Committee; no parallel DAO or vote ledger was created.
- Added FGT-only Mission Control and Headquarters read-only body/seat inventory. Existing authenticated docket, quorum, recusal, vote and FGT ratification controls remain the source of governance authority.
- Governance votes and merit never grant permissions or execute financial/external actions. Tests authored but **NOT EXECUTED**. W7.4 remains IN_PROGRESS pending policy review and actual governance/seat evidence.


## W7.5–W7.6 — Non-Financial Reward Policy & Fairness Simulation (2026-11-25)

- Added deterministic equal, evidence-weighted and capped evidence-weighted recognition-slot simulations based on valid non-void EventLedger merit assessments.
- The output is SIMULATION_ONLY_NOT_AWARD. No balance, token, wallet, cash, payable, career event, actual recognition or permission change is created. FGT approval remains necessary for any real non-financial recognition; financial rewards are excluded.
- Added FGT-only Mission Control route and Headquarters controls. Tests authored but **NOT EXECUTED**. Department fairness, newcomer opportunity, appeal-adjusted scoring, policy versioning and adversarial validation remain open. W7.5–W7.6 remain IN_PROGRESS.


## W7.7–W7.8 — Agent Economy Mission Control, Policy Governance & Rollback (2026-11-25)

- Headquarters now combines contribution evidence, integrity triage, institutional governance bodies/seats and non-financial recognition simulation.
- Added an immutable, versioned FGT-controlled recognition policy registry. Database constraints prohibit transferable points, tokenization, financial value and permission grants. Policy approval means APPROVED_FOR_SIMULATION_ONLY, never an award.
- Reward simulations bind to an approved policy version, apply minimum evidence/sample thresholds and share caps, and can use a previous approved version after a newer policy is suspended. No actual reward is issued.
- Existing InstitutionalGovernanceEngine, AcademyService, CareerService and SuccessionRegistry remain canonical. Tests authored but **NOT EXECUTED**. W7.7–W7.8 remain IN_PROGRESS pending fairness/appeal completeness, independent review and final verification.


## W7 sequencing closure and W8 baseline — 2026-11-25

- W7.1–W7.8 implementation foundations are recorded. W7 is **CLOSED FOR SEQUENCING ONLY**, not accepted. Anti-collusion graph analysis, appeals, fairness, governance-seat verification and independent reviews remain open; tests/CI were not executed.
- Canonical W7 closure: docs/W7_IMPLEMENTATION_SCOPE_CLOSURE.md.
- W8 baseline audit confirms existing foundations: src/wi/accounting.py DoubleEntryBook; src/wi/commercial_reconciliation.py Owner/reviewer payout-to-bank evidence workflow; src/wi/revenue_assurance.py read-only order revenue/cost summary. Existing W5 reconciliation must be reused, not duplicated.
- W8 gaps include entity-specific chart of accounts/opening balances, invoices/expenses, treasury separation, cash-flow forecasts, tax/VAT/obligation registers, period close, backup/restore and complete financial Mission Control. No bank, exchange, wallet, custody, payment or withdrawal integration is enabled.
- Canonical W8 plan: docs/W8_FINANCIAL_OPERATIONS_PLAN.md; audit: docs/W8_BASELINE_AUDIT.md. W8 Financial Operations precedes W9 Token Readiness in the canonical 12-wave sequence. W8 is not accepted and no accounting/tax certification is claimed.


## W8.1 — Accounting Policy & Entity Boundary (2026-11-25)

- Added immutable versioned accounting policy evidence registry for WI_OPERATING only. Founder-personal and Whetzy compartments are excluded and cannot be registered through this W8 workflow.
- Policy binds legal-entity evidence, jurisdiction, fiscal-year start, accounting basis and functional/reporting currency. Independent qualified internal accounting/finance/audit review and FGT approval are separate gates; accountant and tax-adviser evidence references are required before internal bookkeeping approval.
- Approval is only APPROVED_FOR_INTERNAL_BOOKKEEPING_ONLY. It does not certify statutory accounts, determine tax treatment, enable posting, file taxes, connect banks or move money. Tests authored but **NOT EXECUTED**.
- W8.1 remains IN_PROGRESS pending actual entity/adviser evidence and independent review.


## W8.2 — Chart of Accounts Template Governance (2026-11-25)

- Added versioned immutable chart templates bound to a WI_OPERATING accounting policy. Account code, account type, normal balance and duplicate-code validation are enforced.
- Qualified accounting/audit Agent review and separate FGT approval are required. Approval status is APPROVED_TEMPLATE_NOT_APPLIED. No accounts are seeded, no opening balances posted and no journals created.
- RuntimeHost, Mission Control and Headquarters expose draft/review/approval/inventory. Tests authored but **NOT EXECUTED**. W8.2 remains IN_PROGRESS pending real entity policy, opening balance evidence, controlled account seeding/migration and independent review.


## W8.2 — Opening balances and accounting controls (2026-11-25)

- AccountingControlService applies approved WI_OPERATING chart templates to the canonical DoubleEntryBook without inventing balances. Application is FGT-gated, atomic and idempotent; conflicting existing account definitions block application.
- Opening-balance drafts bind policy, applied chart, effective date, currency, exact balanced lines, evidence reference and source SHA-256 metadata. A qualified independent accounting/finance/audit Agent review and separate FGT approval are required before the canonical journal is posted.
- Opening-balance idempotency binds the entire payload. Repeated posting is retry-safe. FGT period close/reopen records are audited; the opening-balance workflow blocks closed periods and pending drafts.
- Mission Control and Headquarters now expose chart application, opening-balance creation, Agent review, FGT posting and period-lock controls. Tests authored in tests/test_accounting_controls.py and tests/test_mission_control.py; **NOT EXECUTED**.
- W8-02 remains IN_PROGRESS. Independent review/FGT authorization for all general journals and reversals, migration rollback rehearsal, real entity/balance evidence and independent qualified review remain open. DoubleEntryBook schema v2 now enforces effective-date period locks on journal creation and posting. No real chart or opening balance was applied to a production database; no bank balance or document authenticity is claimed.


## W8.3 — Invoice and expense evidence continuation (2026-11-25)

- AccountingDocumentRegistry now records immutable payment/receipt evidence attached to FGT-approved WI_OPERATING source documents. Direction and currency must match the document; cumulative evidence cannot exceed source-stated gross; full-payload idempotency and append-only event records are enforced.
- Mission Control and Headquarters expose payment-evidence intake and inventory. State remains RECORDED_NOT_BANK_VERIFIED; no cash movement, bank authenticity, journal posting, revenue recognition, invoice issuance or tax treatment is inferred.
- Tests authored in tests/test_accounting_document_registry.py and tests/test_mission_control.py; **NOT EXECUTED**.
- W8.3 remains IN_PROGRESS pending complete net/gross/tax source fields, authentic attachment handling, qualified classification, W5 settlement linkage and independent review. W8.2 also remains IN_PROGRESS; the opening-balance period gate is not yet universal across every journal-writing path.


## W8.4 — Integrated commercial settlement evidence (2026-11-25)

- Added a read-only FinancialOperationsWorkspace over canonical W5 CommercialOrderService, CommercialSettlementReconciliation and RevenueAssurance plus the same WI accounting/document ledgers. No duplicate financial ledger was created.
- FGT-only Mission Control and Headquarters now show journal integrity/trial balances, invoice/expense and payment evidence, order/settlement totals, reviewed statement-match states and accounting-transfer states. All bank_verified/verified_settlement indicators remain false.
- The overview explicitly distinguishes ledger arithmetic from actual cash, bank authenticity, revenue recognition, tax/VAT, statutory accounting and distributable profit. It performs no mutations or external calls.
- Tests authored in tests/test_financial_operations_workspace.py and tests/test_mission_control.py; **NOT EXECUTED**. W8.4 remains IN_PROGRESS pending verified payment-event intake, authentic bank evidence, complete fee/refund/chargeback linkage, qualified accounting review and end-to-end verification.


## W8.5 — Treasury compartment governance (2026-11-25)

- Added six FGT-controlled WI_OPERATING treasury classifications bound to active ASSET accounts from an applied approved chart. Drafts require qualified independent review, conflict declaration and separate Founder approval; account overlap across active compartments is rejected and approved versions are superseded monotonically.
- Trading, DeFi exposure and Rewards risk limits are constrained to zero. Every approved compartment remains read-only; actual balances/exposure are not computed. Founder-personal and Whetzy compartments remain excluded.
- Mission Control and Headquarters expose bounded inventory, draft, review, approval and evidence-backed suspension. No custody, wallet, bank, transfer, withdrawal, trade or reward action is enabled.
- Tests authored in tests/test_treasury_compartments.py and tests/test_mission_control.py; **NOT EXECUTED**. W8.5 remains IN_PROGRESS pending risk calibration, stress/concentration review, dual-control design and independent verification.


## W8.6 — Deterministic cash-flow intelligence (2026-11-25)

- Added explicit-assumption best/base/worst forecasts from FGT-approved due-date invoice evidence and approved WI treasury account classifications. Forecasts include overdue documents, unverified payment evidence as a separate measure and counterparty concentration without exposing pseudonymous identifiers.
- The model labels its baseline as ledger-only, leaves actual cash NOT_VERIFIED, does not deduct unverified payment evidence, and does not compute profit, revenue recognition, tax or solvency. Runway remains NOT_COMPUTED unless an approved treasury ledger baseline exists.
- FGT-only Mission Control and Headquarters expose the forecast workflow. No financial action or external call is performed. Tests authored in tests/test_cash_flow_forecast.py and tests/test_mission_control.py; **NOT EXECUTED**.
- W8.6 remains IN_PROGRESS pending verified cash evidence, historical validation, recurring/accrual schedules, scenario backtesting and independent financial review.


## W8.7 — Tax/VAT and statutory obligations tracking (2026-11-25)

- Added an evidence-only WI_OPERATING obligations register for VAT, corporate tax, payroll, social security, contractor, withholding and other statutory deadlines. Records bind to an FGT-approved accounting policy and matching jurisdiction, source evidence/hash, due date and qualified adviser reference.
- Qualified Agent source review and FGT tracking approval are separate. Every state retains tax_treatment=UNASSESSED; filing, payment and tax determination remain disabled. Deadline inventory reports overdue/upcoming states without external notifications.
- Mission Control and Headquarters expose Owner/Agent-gated drafting, review, approval and inventory. Tests authored in tests/test_tax_obligations.py and tests/test_mission_control.py; **NOT EXECUTED**.
- W8.7 remains IN_PROGRESS pending actual adviser determinations, jurisdiction-specific completeness, recurring deadline logic, payroll/contractor validation and independent review.


## W8.8 — Period close and immutable audit packages (2026-11-25)

- Added AccountingPeriodCloseService with immutable, versioned snapshots and SHA-256 fingerprints covering effective-date journal totals, ledger integrity, invoice/expense evidence, payment evidence, commercial settlement and bank-review evidence, opening-balance drafts and tax-obligation states.
- Critical exceptions block positive review. Independent qualified Agent review and separate FGT approval are required. Approval locks the period first and revalidates the snapshot while journal writes are blocked; any changed source state rolls the lock back and requires a fresh package.
- DoubleEntryBook schema v2 adds effective_date and a safe historical backfill from created_at. Journal creation/posting is blocked in closed effective periods. Reversal effective date defaults to the current period; no general unreviewed reversal endpoint is exposed.
- Mission Control and Headquarters expose period-close preparation, review, package inventory and FGT close approval. Tests authored in tests/test_accounting_period_close.py, tests/test_accounting_controls.py and tests/test_mission_control.py; **NOT EXECUTED**.
- W8.8 remains IN_PROGRESS pending full subledger reconciliation, reversal governance, export/retention, migration rollback, backup/restore and qualified external audit review.


## W8.9 — Financial Operations Mission Control, backup and recovery (2026-11-25)

- Added FinancialRecoveryControlPlane for integrity/schema status, encrypted backup readiness, restore preview, retention dry-run and read-only Owner/Agent access inventory. The existing FinancialOperationsWorkspace remains the unified read-only financial dashboard over canonical ledgers.
- Backup serializes an online SQLite snapshot in memory, compresses it and delegates encryption/storage exclusively to EncryptedArtifactVault as a RESTRICTED Owner-only artifact. No plaintext fallback exists; no approved encryption provider means backup is disabled. Size ceilings fail closed.
- Restore preview validates decrypted artifact digest, SQLite integrity, foreign keys and schema version in isolated memory. Live restore is DISABLED. External backup destination and schedule are not configured; retention is preview-only.
- Added docs/W8_FINANCIAL_OPERATIONS_RUNBOOK.md for backup, restore, migration rollback, retention, access review and incident response. Tests authored in tests/test_financial_recovery.py and tests/test_mission_control.py; **NOT EXECUTED**.
- W8.9 remains IN_PROGRESS pending approved production encryption/key provider, backup/restore and migration rollback rehearsals, external destination/retention decisions, access revocation and incident exercises, and independent accounting/security sign-off. W8 remains unaccepted.


## W8 sequencing closure and W9 Token Readiness kickoff — 2026-11-25

- W8.1–W8.9 have implementation foundations recorded in `docs/W8_FINANCIAL_OPERATIONS_PLAN.md`; the scope inventory and residual blockers are recorded in `docs/W8_IMPLEMENTATION_SCOPE_CLOSURE.md`. W8 is **CLOSED FOR SEQUENCING ONLY**. All W8 acceptance controls remain IN_PROGRESS; tests/CI, migration rehearsal, backup/restore drill, independent accounting/tax/security reviews and evidence verification have not been completed.
- W9 baseline audit: `docs/W9_TOKEN_READINESS_BASELINE_AUDIT.md`. W9 implementation plan: `docs/W9_TOKEN_READINESS_PLAN.md`. Ten W9 controls have been added to `config/master_continuation_acceptance.json`; W9-01 is IN_PROGRESS for charter implementation, W9-02–W9-10 are NOT_STARTED.
- PR #16 (Founder Wealth/Agent Economy), PR #17 (Token Launch & Market Intelligence) and PR #18 (Decimal hardening) remain Draft/Open/Unmerged stacked candidates. They are reference material only; their code has not been merged, rebased, cherry-picked or copied into this branch.
- The W9 boundary is research, design, deterministic Decimal scenarios, independent evidence review, voluntary interest and paper-only simulation. No issuer status, legal classification, token right, wallet, signing, custody, contract deployment, mint/burn, sale, fundraising, listing, transfer, liquidity, live order, public marketing or external publication is enabled.
- Token/no-token alternatives must be compared. NO_GO, DEFER and DESIGN_ONLY are valid outcomes. The proposed token allocations and profit split in separate candidate documents remain illustrative and unadopted.


## W9.1 — Token charter and no-token alternatives (2026-11-25)

- Added a file-backed, FGT-authenticated TokenReadinessRegistry with immutable proposal revisions, decision records and append-only audit events. Every charter must include a falsifiable token-necessity hypothesis and an explicit NO_TOKEN alternative alongside non-token alternatives.
- Added FGT-only Mission Control APIs and Headquarters workspace. Proposal status starts RESEARCH_ONLY. The only Founder decisions are NO_GO, DEFER and DESIGN_ONLY; no launch-ready or financial-rights state exists.
- No proposal has been created in the runtime database. No issuer or legal classification is asserted. No wallet, signing, mint/burn, sale, transfer, deployment, fundraising, listing, payment, exchange, liquidity or public publication adapter exists.
- Regression tests authored; **NOT EXECUTED**. W9-01 remains IN_PROGRESS. W9.2 legal classification and W9.3 issuer/ownership boundary are next.


## W9.2 — Jurisdiction and legal evidence dossier (2026-11-25)

- Added immutable, proposal-revision-bound legal dossiers with jurisdiction, rights/functions, distribution assumptions, classification hypothesis, legal-topic checklist, review scope, source digest and evidence date.
- Counsel identity and memo digest must be paired. A supplied reference remains EVIDENCE_RECORDED_NOT_VERIFIED; no reference remains COUNSEL_EVIDENCE_NOT_PROVIDED. Legal conclusions are always UNASSESSED and launch eligibility remains BLOCKED.
- FGT-only Mission Control APIs and Headquarters capture workflow are connected. No legal classification, legal advice, counsel engagement or jurisdictional clearance is claimed. Tests authored but **NOT EXECUTED**. W9-02 remains IN_PROGRESS.


## W9.3 — Issuer accountability and ownership separation (2026-11-25)

- Added immutable proposal-revision-bound issuer dossiers with only legal-entity candidate types or NO_ISSUER. AI_AGENT is rejected. Dossiers capture accountable-party reference, jurisdiction, entity/beneficial ownership/governance evidence digests, governance hypothesis and liability scope.
- Founder-personal separation, Whetzy exclusion and disabled agent ownership are enforced as database invariants. All issuer records remain UNVERIFIED and launch BLOCKED; digests do not authenticate an entity, owner or legal instrument.
- FGT-only Mission Control APIs and Headquarters forms are connected. No entity was created/selected/verified and no ownership, allocation or liability was granted. Tests authored but **NOT EXECUTED**. W9-03 remains IN_PROGRESS.


## W9.4 — Decimal tokenomics and unlock scenarios (2026-11-25)

- Added a deterministic Decimal-only scenario engine with immutable assumption/output records and canonical SHA-256. It rejects float inputs, non-finite/extreme values, unsupported precision, invalid allocation totals and missing UNALLOCATED bucket.
- Models hypothetical allocations, bounded vesting, unlock snapshots, largest/top-two concentration and explicit no-demand/zero-price/no-liquidity/maximum-unlock stress cases. Market price, valuation, returns, cash, awards and financial entitlements remain NOT_COMPUTED/NONE.
- RuntimeHost, FGT-only Mission Control and Headquarters UI are integrated. Tests authored but **NOT EXECUTED**. No scenario or token proposal has been created in the runtime database; W9-04 remains IN_PROGRESS.


## W9.5 — Chain-neutral contract specification and threat model (2026-11-25)

- Added immutable monotonic contract-spec records with chain/standard hypotheses, privileged roles, supply cap, vesting, emergency/recovery controls, allowlisted threat categories and invariant requirements. A NO_GO proposal cannot receive a contract spec.
- FGT-only Mission Control and Headquarters UI are connected. The record is NOT_COMPILED/NOT_REVIEWED; signing and deployment are DISABLED. No compiler, RPC, wallet, key generation or chain adapter exists.
- Tests authored but **NOT EXECUTED**. No contract was compiled/deployed and no independent audit was performed. W9-05 remains IN_PROGRESS.


## W9.6 — Authenticated internal completeness review (2026-11-25)

- Added qualified internal Agent-session review for immutable legal, issuer, tokenomics and contract-spec artifacts. Reviewer identity is derived from verified runtime sessions; department scope, no-conflict declaration, artifact digest recomputation and duplicate-review prevention are enforced.
- Decisions are limited to COMPLETENESS_CONFIRMED or REMEDIATION_REQUIRED and remain INTERNAL_COMPLETENESS_ONLY_NOT_EXTERNAL_CLEARANCE. Legal opinion and external security audit remain NOT_PROVIDED; launch stays BLOCKED.
- FGT review inventory and Agent review submission are connected to Mission Control. Tests authored but **NOT EXECUTED**. No counsel or auditor was engaged. W9-06 remains IN_PROGRESS.


## W9.7 — Voluntary agent research participation (2026-11-25)

- Added versioned append-only opt-in/opt-out declarations using verified internal Agent sessions. Participation is limited to research, documentation and paper simulation; Whetzy-domain agents are denied.
- Declarations require conflict evidence and create no ownership, beneficial interest, allocation, compensation, wallet, voting right or financial entitlement. The FGT dashboard exposes only the latest declaration per agent/proposal.
- Tests authored but **NOT EXECUTED**. No agent has opted in or received rights. W9-07 remains IN_PROGRESS.


## W9.8 — Paper market simulation (2026-11-25)

- Reused the existing Decimal-only virtual market engine rather than duplicating it. Added regression coverage and fixed idempotent replay ordering so a replay resolves before capacity checks.
- Owner market creation/inventory and verified internal-Agent paper-order APIs are integrated. All quote/positions remain virtual; market data is explicitly NOT_VERIFIED. Tests authored but **NOT EXECUTED**. W9-08 remains IN_PROGRESS.

## W9.9 — Disclosure and marketing review queue (2026-11-25)

- Added immutable proposal-revision-bound disclosure drafts with source digests, claim declarations, conflict/compensation statement, heuristic risk flags and one-time FGT human review.
- Only REJECT or APPROVE_INTERNAL_REFERENCE_ONLY is permitted. Risk-flagged drafts cannot be approved. Publication, promotion, solicitation and fundraising remain DISABLED. Headquarters queue and FGT-only APIs are integrated. Tests authored but **NOT EXECUTED**. W9-09 remains IN_PROGRESS.

## W9.10 — Integrated Token Readiness Mission Control (2026-11-25)

- Added FGT Owner-only integrated inventory counts, explicit external/legal/security blockers and hard-disabled capability switches for issuance, compilation, signing, wallets, custody, RPC, minting, transfers, exchanges, live orders, publication, promotion, solicitation, fundraising, sale, listing, distribution and payments.
- RuntimeHost, Mission Control and Headquarters dashboard are connected. Launch eligibility is always BLOCKED; no activation or launch promotion endpoint exists. Tests authored but **NOT EXECUTED**. W9-10 remains IN_PROGRESS.

## W9 sequencing closure — 2026-11-25

- W9.1–W9.10 implementation foundations and residual gates are recorded in `docs/W9_TOKEN_READINESS_PLAN.md` and `docs/W9_IMPLEMENTATION_SCOPE_CLOSURE.md`.
- W9 is **CLOSED FOR SEQUENCING ONLY**. W9-01..W9-10 remain IN_PROGRESS; none is PASS or accepted. Tests/CI, HTTP authorization review, independent legal/security/tokenomics/communications review, provenance checks and operational drills remain pending.
- PR #14 remains Draft/Open/Unmerged. No merge, deployment, token launch, wallet, custody, public communication, fundraising or live market capability is authorized.


## W10 — Founder Wealth & Capital Intelligence (2026-11-25)

- W10 sequencing is based on the 12-wave master transformation candidate: Founder Wealth & Capital Intelligence follows W9 Token Readiness and precedes W11 Production Integration. PR #20 remains a Draft/unmerged planning reference only.
- Baseline audit: `docs/W10_FOUNDER_WEALTH_CAPITAL_BASELINE_AUDIT.md`; implementation plan and log: `docs/W10_FOUNDER_WEALTH_CAPITAL_PLAN.md`.
- W10 is split into `FOUNDER_PERSONAL` (FGT-only, restricted) and `WI_INSTITUTIONAL_RESEARCH` (AQIL, public/licensed research). No underlying records, accounts, holdings, ledgers or balances may be joined or cross-netted.
- W10.1 policy boundary is implemented in `src/wi/founder_wealth_boundary.py`, attached to RuntimeHost, and exposed read-only at `GET /api/owner/wealth/boundary`. Agent access is default-deny; no personal data, storage, connector or financial action is enabled.
- W10-01 is IN_PROGRESS; W10-02..W10-10 remain NOT_STARTED. Tests are authored but not executed; no CI, independent review or acceptance is claimed.
- Runtime audit also found W9.9/W9.10 services imported but not instantiated; FGT-only instantiation was added in RuntimeHost. This corrective wiring remains unverified by execution.
- W9 remains CLOSED FOR SEQUENCING ONLY and NOT ACCEPTED. No personal account, bank, broker, wallet, exchange, RPC, paid provider, customer data or Whetzy system was accessed. No connector, custody, signing, order, transfer, publication, deployment or merge was activated.


### W10.2 — Owner-only encrypted portfolio snapshot intake

- Implemented `src/wi/founder_portfolio_snapshots.py` with FGT-authenticated manual JSON intake, source SHA-256, timezone-aware timestamps, pseudonym hashing, immutable metadata/events, Owner-only source retrieval and bounded retention.
- Runtime provisions a dedicated `founder_personal/founder_personal.sqlite3` database, independent EventLedger and encrypted artifact root; the service rejects reuse of the WI_OPERATING database.
- Added FGT-only `POST /api/owner/wealth/snapshots` and read-only `GET /api/owner/wealth/snapshots`; strict field allowlist, bounded request body and fail-closed encryption-provider behavior.
- Tests authored in `tests/test_founder_portfolio_snapshots.py`; not executed. No personal data was uploaded or stored by this work.
- W10-02 is IN_PROGRESS. Retention expiry is recorded, but export, explicit deletion, backup/restore and independent privacy review remain outstanding. No external financial connector or action is enabled.


### W10.3 — Source-bound personal holdings and liability reconciliation

- Implemented `src/wi/founder_portfolio_reconciliation.py` with encrypted immutable reconciliation reports bound to a specific source snapshot and digest.
- Supported record types: positions, cash, liabilities, fees, cost basis, FX rates, tax lots and ownership. Provenance states preserve source-reported, manually entered, derived, stale, disputed and unknown distinctions.
- Source-reported/stale values require JSON Pointer + matching source-field digest; manual/derived/disputed values require evidence digests. Decimal strings are required; floats are rejected. UNKNOWN records cannot carry fabricated amounts or quantities.
- Added FGT-only Mission Control create/list endpoints and tests. W10-03 is IN_PROGRESS; no tests executed and no independent reconciliation claimed. Ownership, valuation, tax and FX remain unverified/unassessed.


### W10.4 — Decimal exposure and scenario diagnostics

- Implemented `src/wi/founder_portfolio_risk.py` over source-bound encrypted reconciliations: gross/net exposure by currency, instrument/issuer/asset-class concentration, data-quality counters and Owner-defined stress scenarios.
- Decimal strings only; floats and unbounded shocks rejected. No FX conversion or cross-currency totals. Unknown/disputed records are excluded and counted; stale records remain flagged.
- FGT-only endpoint `POST /api/owner/wealth/risk` and tests added. W10-04 is IN_PROGRESS; no test execution or independent model-risk review claimed. This is not valuation, investment advice or trading.


### W10.5 — AQIL market-data provenance catalog

- Implemented `src/wi/institutional_market_data.py` in a separate AQIL database: immutable instrument, provider-rights and dataset-manifest records with venue/currency identifiers, provider/license/territory, permitted-use declarations, evidence digests, source/ingestion timestamps, delay, calendar, corporate-action coverage, quality flags, revision lineage and retention metadata.
- Provider records remain disabled and `OWNER_RECORDED_UNVERIFIED`; dataset manifests remain `QUARANTINED_NOT_RESEARCH_READY`. No market data payload, external feed, paid provider or network access is enabled.
- FGT-only Mission Control endpoints and tests added. W10-05 is IN_PROGRESS; license/data rights and point-in-time integrity remain independently unverified; tests not executed.


### W10.6 — Preregistered AQIL experiment registry

- Implemented `src/wi/aqil_experiment_registry.py` with immutable FGT-authored manifests, monotonic versions, hypotheses/universe/benchmark/horizon/signal/features, data cutoff, targets, Decimal-string costs/capacity, failure and kill criteria, dataset/source hashes, code commit and holdout commitment.
- Dataset references must exist in the AQIL catalog. Because rights remain unverified and datasets quarantined, manifests stay `PREREGISTERED_NOT_EXECUTED`; holdout access `NOT_ACCESSED`; execution `DISABLED`.
- FGT-only Mission Control list/preregister endpoints and tests added. W10-06 is IN_PROGRESS; no backtests, holdout inspection, test execution or independent review claimed.


### W10.7 — Reproducible AQIL research run planning and gates

- Implemented `src/wi/aqil_research_pipeline.py`: immutable run plans bound to preregistered experiment hashes, dataset manifests, code/reproduction commits, random seed, baseline, chronological walk-forward folds, purge/embargo windows and locked holdout commitment.
- Validates chronology and data-cutoff leakage; declares BH, Holm-Bonferroni, moving-block bootstrap, PSR and net-of-cost controls for future authorized execution.
- Runs remain `BLOCKED_NOT_EXECUTED_DATA_RIGHTS_UNVERIFIED`; execution disabled, holdout `NOT_ACCESSED`. This is a run-plan foundation, not a functioning backtest engine yet.
- FGT-only Mission Control endpoints and tests added. W10-07 IN_PROGRESS; point-in-time data ingestion, backtest execution, clean-room reproduction and independent risk review remain outstanding; tests not executed.


### W10.8 — General-purpose Decimal AQIL paper portfolio

- Implemented `src/wi/aqil_paper_portfolio.py`: multi-asset paper portfolios, source-hashed but unverified market snapshots, Decimal-string cash/quantity/price arithmetic, idempotent simulated orders, spread/fee/slippage/latency assumptions, partial fills, rejection states and immutable fill/event records.
- Cash and positions replay from fills; one currency per portfolio, no FX. FGT-only Mission Control portfolio/snapshot/simulated-order endpoints. All outputs paper-only; live execution disabled.
- W10-08 is IN_PROGRESS. Tests authored but not executed; independent accounting/replay/concurrency review and freshness/recovery drills remain open. No external market or execution connector exists.


### W10.9 — AQIL internal risk governance and FGT decision journal

- Implemented `src/wi/aqil_risk_governance.py`: immutable reviews bound to subject hashes; reviewer department scopes for data lineage, model risk, portfolio risk, operations, privacy and paper execution; conflict recusal; APPROVE/REQUEST_CHANGES/VETO outcomes.
- VETO blocks FGT external-review recommendation. FGT decisions are limited to STOP, DEFER, REMEDIATE or RECOMMEND_FOR_EXTERNAL_REVIEW; none grants promotion or live authority.
- Internal Agents cannot clear legal/license rights; external counsel and security audit remain NOT_PROVIDED. FGT/Agent Mission Control endpoints and tests added.
- W10-09 IN_PROGRESS; reviewer independence, full coverage, external clearance and tests remain outstanding.


### W10.10 — Dual-workspace Founder/AQIL Mission Control

- Implemented distinct Founder Personal and Institutional AQIL workspaces in `ui/index.html`, with W10 interaction logic in `ui/wealth-capital.js`, Owner-session activation hook in `ui/app.js` and styling in `ui/style.css`.
- Founder UI supports encrypted manual snapshot intake, source-bound reconciliation and descriptive risk diagnostics. AQIL UI exposes provider/instrument/dataset catalog, experiment preregistration, blocked run plans, paper portfolios and FGT risk decisions.
- Personal source and normalized reconciliation textareas clear after successful submission; API results are rendered as text/escaped content. No automatic account discovery or cross-compartment data sharing.
- W10-10 IN_PROGRESS. Browser/API smoke tests, accessibility/privacy/security review and full route coverage remain outstanding; no tests executed and no merge.

- Added `tests/test_w10_mission_control_contracts.py` for dual-workspace separation, script load order, personal payload clearing and paper-only action boundaries. Authored, not executed.


### W10 Founder wealth HTTP verification follow-through (2026-11-25)

- Added `tests/test_w10_founder_wealth_http.py` for the actual Mission Control handler paths covering FGT boundary retrieval, denial for non-FGT Owner and Agent identities, snapshot intake/listing, source-bound UNKNOWN reconciliation, descriptive risk diagnostics and operational/personal database separation.
- The HTTP fixture uses an explicitly test-only reversible cipher. It does not establish production cryptographic readiness. Production intake remains disabled unless an approved encryption provider is injected into RuntimeHost; the default Mission Control launcher currently does not supply one.
- The suite is authored, not executed. W10.1–W10.4 remain IN_PROGRESS. No acceptance PASS, no merge, and no financial execution capability is enabled.

## Agent Institution and Business Ventures qualification chain — 2026-11-28

This is a cross-wave integration tranche under the existing Academy, runtime, governance and commercial workstreams. It does not create a new department hierarchy or supersede the canonical wave order.

### Integrated artifacts on the single-release branch
- config/institutional_divisions.json: WI Institutional Operations and WI Business Ventures & Revenue as non-authorizing division overlays; Whetzy remains separately compartmentalized.
- config/venture_studio_staffing.json: six commercial studios, capability departments, vacant lead roles and non-binding candidate pools.
- config/academy_curriculum.json: 46 total curricula, including 42 additions for department/role foundations and six commercial studios.
- config/agent_academy_learning_paths.json: 39 profile-specific home-department pathways. All remain NOT_ENROLLED / NOT_ASSESSED / PROFILE_ONLY.
- scripts/wi_institutional_roster_audit.py and tests/test_wi_institutional_roster_audit.py: static cross-registry consistency audit and regression tests.
- scripts/verify_wi.py now includes the roster audit stage.
- docs/WI_AGENT_INSTITUTION_AND_ACADEMY_IMPLEMENTATION_2026-11-28.md and docs/WI_AGENT_QUALIFICATION_AND_ACTIVATION_RUNBOOK.md document the design and activation procedure.

### Required work order
1. **AGENT-01 — Registry reconciliation:** keep 39 immutable identities, 22 department IDs, home compartments, role/mentor references and all 39 learning paths consistent. No duplicate identity registry.
2. **AGENT-02 — Exact-SHA static and unit verification:** execute the new audit and complete verifier on a clean checkout; confirm the entire existing Academy, runtime and HTTP test suite.
3. **AGENT-03 — Academy acceptance:** finish reviewer eligibility, artifact ACL sharing, curriculum immutability, prerequisite checks, no self-assessment, certificate expiry/revocation and mentorship conflict/compartment tests.
4. **AGENT-04 — Runtime eligibility:** independently verify protected storage/context, session authority, model terms/quota/benchmarks, budgets, lifecycle, drain and kill switch. No enabled model means no agent execution.
5. **AGENT-05 — Small qualification cohort:** propose a small non-production cohort only after evidence and FGT approval; do not bulk-activate all 39 identities.
6. **VENTURE-01 — Commercial staffing:** confirm studio charters and vacant Director/lead positions; appoint candidates only after Academy, independent review, workload and compartment checks.
7. **VENTURE-02 — Studio pilot:** choose one zero-budget internal experiment, with evidence, scope, cost/kill criteria and Owner-approved stage gates. No customer outreach or contractual commitments by default.
8. **HQ-01 — Evidence-backed presence:** assign a Headquarters room only for an approved runtime principal; presence comes from authenticated fresh runtime events, never static profile configuration.
9. **RELEASE-01 — Consolidation:** carry all configuration, scripts, tests and docs into the one canonical release PR. Run unit/HTTP, integration, recovery, concurrency, security and browser E2E checks at the exact final SHA before FGT merge/deployment approval.

### Non-negotiable sequencing controls
- Runtime principals, Headquarters assignments and provider catalog remain disabled/empty until the separate activation tranche is approved.
- Skill, certificate, rank, XP, mentor, studio candidate-pool membership or room assignment never grants permissions.
- Cross-division support requires exact scoped grants and compartment compatibility.
- Whetzy stays read-only and compartment-separated for WI; product writes require explicit approval.
- Financial Intelligence remains research/paper-only; no live orders, wallet signing or custody.
- Revenue reporting distinguishes leads, forecasts, booked, invoiced, settled, collected, refunded and recognized amounts.
- EUR 0 is the default budget; payments, paid services, customer contact, pricing commitments and contracts remain FGT-gated.

### Status
Configuration and documentation are integrated. The new Python audit and tests are authored but not executed. No exact-SHA test pass, live agent activation, commercial pilot, deployment or revenue is claimed.


## Single-release finalization control — 2026-11-28

The one canonical release vehicle is PR #25 to main. It remains OPEN / DRAFT / unmerged. At the latest recorded PR snapshot before the status refresh it contained 507 files and 2,603 commits ahead of main (0 behind). GitHub mergeable=true is only a conflict signal. No exact-head PR workflow run was returned and no full test suite is claimed as executed.

The current registry reconciliation is:
- 213 acceptance controls; 213 unique identifiers.
- 3 PASS, 135 IN_PROGRESS, 73 NOT_STARTED, 2 BLOCKED, 0 WAIVED.
- G6-16 is Venture and product decision governance.
- G6-20 is External Provider Identity and Capability Dossiers.
- A dedicated regression assertion preserves the distinction.

Remote JSON syntax validation was repeated against all 67 config/*.json files: 67 valid, 0 parse failures. This verifies JSON parsing only; it is not complete JSON Schema validation, runtime validation or test execution.

The canonical WI 2.1 roadmap still contains 12 waves W0–W11. W0–W10 are IN_PROGRESS and W11 is BLOCKED. No wave is fully accepted under the full definition of done. Therefore 12 wave gates remain open including W0; 11 subsequent wave gates remain after W0 closes.

WI Business Ventures & Revenue is represented by a non-authorizing division overlay, six commercial studios and 23 candidate profile references. The Director and studio leads remain vacant; active assignments are empty and EUR 0 remains the default. Whetzy is separately compartmentalized. The 39 agent learning paths remain NOT_ENROLLED / NOT_ASSESSED / PROFILE_ONLY; no runtime principal, presence assignment or provider is enabled.

Do not mark program waves complete, mark the PR ready, merge, close source PRs, activate agents/providers, or deploy until the exact-SHA test, security, recovery, browser E2E and FGT approval gates are satisfied.



## Institutional governance docket workspace integration — 2026-11-28

A read-only FGT docket register/detail projection has been added over the existing InstitutionalGovernanceEngine and RuntimeHost. Mission Control exposes FGT-only GET endpoints for the bounded docket inventory and a single canonical docket detail. The Headquarters executive UI renders actual persisted docket status, attendance, motions, amendments, recusals, votes, resolution and decision-journal count. It does not create meetings, attendance or decisions.

A static delivery bug was also corrected: Mission Control now serves office-3d.js and wealth-capital.js, both referenced from ui/index.html. verify_wi.py now syntax-checks all three shipped JavaScript entrypoints. HTTP regression coverage and unit tests have been authored.

Acceptance items advanced to IN_PROGRESS: G2-10, GOV-04, GOV-06 and G11-04. The acceptance test now checks the expanded canonical phase set instead of the obsolete exactly-ten-phase assertion. The actual tests have not been executed and remain reserved for final local verification.


## WI Business Ventures & Revenue Mission Control projection — 2026-11-28

Added GET /api/owner/business-ventures/division, an FGT-only read projection joining the institutional_divisions, venture_studio_staffing, agent roster and Academy learning-path registries. It returns the division mandate, six studios, candidate profiles with real enrollment/qualification states, vacant Director/studio-lead posts, zero active assignments, EUR 0 default budget and independent portfolio boundaries. It explicitly does not claim collected revenue and reports customer-contact/spend/Whetzy-write flags as disabled.

The existing W6 Business Studio workspace now renders this division projection after FGT authentication. This is an organization and staffing view only; it creates no appointments, principals, assignments or permissions. Regression coverage is authored but not executed.



## G6-16 — Institutional decision proof consumed by Ventures and product releases — 2026-11-28

The existing InstitutionalGovernanceEngine now exposes an FGT-authenticated ratification proof. VentureStudioService verifies that proof before OWNER_DECISION, APPROVED_PILOT, REJECTED or PARKED transitions; VentureFoundry stores the docket ID and digest in an append-only venture_governance_decisions table. RuntimeHost injects the same governance engine into VentureStudioService.

ReleaseReadinessService also requires a ratified FGT docket for new release approvals and persists its ID/digest beside artifact and manifest hashes. Existing approval databases are migrated additively without dropping historical records. Mission Control Venture Studio and product-release forms now collect the docket ID; the backend independently verifies the resolution.

G6-16 is IN_PROGRESS. Unit/HTTP tests are authored but not executed; migration recovery, concurrency, independent security review and browser E2E remain open. See docs/WI_GOVERNANCE_DECISION_GATES_VENTURES_RELEASES_2026-11-28.md.



## Commercial studio mission catalog — 2026-11-28

A separate config/venture_studio_mission_templates.json and JSON Schema define exactly one draft mission template for each of the six studios. Each template has a problem/customer hypothesis, scope, deliverables, evidence requirements, acceptance criteria and success metrics. All six are DRAFT_PROPOSAL with EUR 0 and no customer contact, external publication, paid spend, contracts, production deployment or Whetzy data/write access.

Mission Control's FGT-only Business Ventures projection now returns the templates and the Headquarters panel renders them as draft internal work. This does not activate workers, staff candidates or authorize delivery. Customer data remains public/synthetic only until the independent privacy/tenant-isolation gate is accepted.



## Commercial mission catalog, governance-bound execution and W0 audit update — 2026-11-28

### Business Ventures & Revenue operations blueprint
- FGT-only GET /api/owner/business-ventures/division now projects the two-division structure, six studios, 39 profile candidates and Academy status, zero staffing assignments and EUR 0 default budget.
- config/venture_studio_mission_templates.json and its JSON Schema define six DRAFT_PROPOSAL internal missions (AI automation audit, market-intelligence brief, digital-solution sandbox prototype, Creative & Growth draft kit, BI dashboard prototype and Micro-SaaS validation pack).
- Every template requires evidence and acceptance criteria; all remain EUR 0, public/synthetic/Owner-supplied non-sensitive data only, and external contact, publication, paid spend, contracts, production deployment and Whetzy data/write access stay disabled.
- Mission Control renders the studio portfolio and draft mission deliverables/metrics. It does not create assignments, customers, prices or revenue.

### G6-16 — decision proof bound to exact target
- InstitutionalGovernanceEngine.require_owner_ratified_resolution requires FGT session, RATIFIED/RATIFY decision, digest and target-specific evidence references.
- Venture Foundry requires venture:<id>, venture-stage:<target> and venture-decision-evidence:<exact_evidence_ref> for OWNER_DECISION, APPROVED_PILOT, REJECTED and PARKED. The FGT ratification must also be within the configured freshness window and not permanently invalidated. The docket/digest is preserved in append-only decision history, and stage update plus EventLedger event are written in one SQLite transaction.
- Release Readiness requires release-version:<version_id> and release-manifest-sha256:<manifest_sha256>, stores the proof beside artifact/QA/rights/manifest hashes, and enforces single-use docket IDs for release approvals. Existing approval rows are preserved by additive migration.
- Mission Control exposes the docket fields for venture transitions and release approval; backend revalidates the resolution and exact target bindings.

### Agent deliberation detail
GET /api/agent/governance/dockets/{docket_id} exposes full docket/motion/amendment/attendance/vote/recusal/resolution detail only to an authenticated Agent with an active seat in that body. Unseated access remains 403. The projection is read-only and FGT retains decision authority.

### W0 static release-contract audit
- scripts/wi_release_contract_audit.py and tests/test_wi_release_contract_audit.py check config JSON syntax, local schema $refs, acceptance contracts, local index links, duplicate literal API routes (warning-only) and ui/index.html local assets against the Mission Control allowlist.
- scripts/verify_wi.py includes this audit along with the roster/studio/missions integrity audit.
- config/mission template JSON and schema were added; prior 67-file JSON parse sweep is supplemented by parsing the two new files and refreshed acceptance/status registries. The current config catalog is 69 files. Full schema-instance validation and all tests remain part of the clean local final run.

### Acceptance and release boundary
- Master acceptance: 213 controls, 213 unique IDs; current totals 3 PASS, 137 IN_PROGRESS, 71 NOT_STARTED, 2 BLOCKED and 0 WAIVED.
- G6-16 remains IN_PROGRESS; the new venture/release governance tests are authored but not executed.
- Canonical roadmap remains 12 waves W0–W11: W0–W10 IN_PROGRESS and W11 BLOCKED. All 12 waves remain unclosed under the full definition of done; 11 waves remain after W0 closes.
- PR #25 remains the only canonical release PR to main and must stay OPEN / DRAFT until final local verification and FGT approval.
- No agents, providers, paid operations, customer outreach, Whetzy writes, wallet, live trading, merge or deployment were activated.
