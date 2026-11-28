> Historical source preserved from PR #19. This document is retained for provenance and is not the active WI 2.0 authority. PR #20's reconciled master transformation document is canonical because it resolves the dependency order by placing Financial Operations at W8 and Token Readiness at W9. See `docs/WI_2_0_MASTER_TRANSFORMATION.md` and the PR consolidation plan.

# WI 2.0 — Master Transformation & Production Program

**Program status:** planned / execution baseline; this document does not certify implementation.  
**Repository:** `Neopram/whetzy-intelligence`  
**Baseline inspected:** 2026-11-24  
**Owner:** Founder / Owner  
**Initial incremental spend:** EUR 0 without separate approval  
**Target:** an integrated, controlled-autonomy intelligence institution with a reliable executive interface, operational agent runtime, business engine, contribution economy, financial controls and separately governed founder portfolio intelligence.

## 1. Definition of completion

WI reaches **100% of the approved scope** only when every in-scope capability is implemented, integrated with its real dependencies, tested, documented, observable and recoverable in the target deployment environment. A file, profile, mock, route, configuration, test definition, paper ledger or dashboard card is not proof that a service is operational.

Completion does not guarantee revenue, investment returns, permanent third-party availability, legal clearance, unlimited autonomy or access to services that have not been connected and authorized.

Use these capability states:

- `NOT_STARTED`
- `IN_PROGRESS`
- `IMPLEMENTED`
- `INTEGRATED`
- `TESTED`
- `VERIFIED`
- `PILOTED`
- `PRODUCTION_READY`
- `BLOCKED`
- `APPROVAL_REQUIRED`
- `NOT_APPLICABLE` (with owner-visible rationale)

A `VERIFIED` claim requires executed acceptance tests and retained evidence tied to an immutable commit. `PRODUCTION_READY` additionally requires security, deployment configuration, observability, backup/restore, recovery and operational ownership. No overall percentage may count blocked, simulated, disconnected or unexecuted capabilities as complete.

## 2. Repository baseline and integration constraints

The repository is not greenfield. The inspected `main` branch contains a Python core, SQLite ledger and services, Mission Control UI, policies, agent and department registries, governance, scheduling, learning, knowledge/quantitative research and Whetzy stewardship foundations. The README still correctly describes the product as an in-development prototype, not a production autonomous company.

At the inspected snapshot:

- `main` was the default branch.
- PRs #2, #3, #5, #6, #7 and #9 were merged.
- PRs #8 and #10–#18 were open Drafts.
- #10 → #11 → #12 → #13 → #14 is a stacked runtime/institutional sequence.
- #15 (model orchestration) and #16 (founder wealth/agent economy) were both based on #14; #17 → #18 extends #16.
- #8 is a separate knowledge-engine PR based on `main`, and reported non-mergeable at inspection. It must be reviewed/rebased independently; do not fold it into the runtime chain blindly.
- The latest inspected Actions runs on the newer PR heads ended in failure. The `unit-tests` job returned no step records. This establishes that CI is not demonstrated green; it does **not** establish the root cause. Do not label this a runner outage or change application code until authoritative runner/job evidence exists.
- The workflow definition requests Python 3.12 and Node 20, then compileall, JSON parsing, Node syntax validation and unittest discovery.

All branch heads, PR states, checks and changed-file lists are mutable. Re-fetch them before each integration decision. Never assume this snapshot remains current.

### Integration rules

1. Preserve all valid work and history; no reset, force-push, destructive cleanup or blind rewrite.
2. Reconcile duplicate route, UI, schema, migration and README edits before merging stacked branches.
3. Keep PRs Draft until their ancestors, tests, security and integration review are complete.
4. Do not merge or deploy without explicit Owner authorization.
5. Use isolated feature branches and reviewable PRs.
6. Do not touch the Whetzy repository or its production environment under this program.
7. Do not create a second runtime, scheduler, memory store, policy engine, ledger or model gateway when an existing implementation can be safely extended.
8. Record every claim with commit, test command/result, environment and evidence location.

## 3. Twelve implementation waves

The waves are an execution sequence, not a promise that each will be completed in one session. Independent research and documentation can proceed in parallel; integration boundaries and safety gates cannot be skipped.

### W0 — Repository audit, consolidation and CI truth

**Purpose:** establish a reproducible, trustworthy baseline.

- Re-fetch every branch, PR, head/base SHA, mergeability, changed-file list, reviews and check result.
- Build the full PR dependency graph; inspect overlapping files and cumulative diffs.
- Reconcile PR #8 knowledge work with the runtime/UI chain without losing provenance or security boundaries.
- Diagnose the Actions failure using authoritative run, check-suite, job, runner and log evidence. If runner provisioning or repository settings require Owner action, identify the exact action; do not invent a root cause.
- Run the workflow-equivalent checks in a trusted environment: Python compile, all JSON parse, all shipped JS syntax checks, full unit/HTTP contract tests.
- Add deterministic local validation instructions and capture raw outputs tied to commit SHAs.
- Produce a merge order, migration order, rollback plan and risk register.

**Exit gate:** all active PRs inventoried; conflicts and dependencies understood; full suite executes and passes in a trusted environment; no unresolved critical/high finding; Owner approves the integration sequence.

### W1 — Institutional runtime and operations

**Purpose:** turn profiles and task definitions into a small, safely supervised worker system.

- Reuse and harden the existing runtime, runtime host, worker supervisor, scheduler, mission service, identity and policy code.
- Implement authenticated principal lifecycle, scoped short-lived sessions, revocation/rotation, replay protection and explicit host trust boundaries.
- Durable inbox/outbox, correlation IDs, acknowledgements, deduplication, expiry and dead-letter quarantine.
- Worker leases, heartbeats, cancellation, bounded concurrency, graceful shutdown, crash recovery and poison-task handling.
- Scheduler correctness: timezone, missed-run policy, jitter, backoff, lease fencing and duplicate suppression.
- Per-task, agent, department and provider resource quotas; zero-budget defaults and deterministic defer when no eligible model exists.
- Pilot only 2–4 principals on read-only internal research/QA after identity and provider gates pass.

**Exit gate:** restart, duplicate delivery, crash, cancellation, revocation, quota and unauthorized-access tests pass; one complete task is traceable end-to-end.

### W2 — JARVIS Executive Intelligence

**Purpose:** one trusted executive control plane, not another unconnected chatbot.

- Executive Director identity with institutional context and explicit non-custodial authority.
- Founder Direct Line, executive task manager, department coordination, decision briefs, approval inbox and strategic planning.
- Daily executive briefing, exception/alert manager, institutional health, financial performance and opportunity pipeline reports.
- Unified state from runtime events and source-of-truth records; freshness and provenance shown on every material metric.
- Natural-language and voice-ready interface; voice/device features remain unavailable until authorized integrations are connected.
- Owner can pause, cancel, inspect, approve, reject or revoke exact actions.
- Director cannot approve its own reserved actions or access personal financial accounts by virtue of its executive role.

**Exit gate:** a Founder mission is decomposed, routed, executed by authorized workers, independently reviewed and reported with evidence; reserved actions are blocked absent approval.

### W3 — Institutional memory and controlled evolution

**Purpose:** learn from work without allowing self-modification of constitutional controls.

- Integrate episodic, semantic, procedural, project, decision and agent memory with source, timestamp, data class, ACL, retention and deletion.
- Detect skill/coverage gaps; research candidate methods and tools; create versioned experiments in isolated sandboxes.
- Hypothesis, benchmark, regression test, independent review, staged rollout and rollback for each change.
- Treat web, PDFs, repository text and model output as untrusted data, never policy instructions.
- Preserve event provenance and distinguish hash integrity from truth or completeness.
- Auto-evolution may propose code, agents and skills; it cannot change its own permissions, security policy, capital limits or Owner authority.

**Exit gate:** memory retrieval is permission-filtered and provenance-linked; poisoned input, deletion, rollback and regression tests pass.

### W4 — Agent Academy and capability certification

**Purpose:** demonstrable skills, not rank inflation.

- Skill taxonomy, learning paths, mentors, practical exercises, versioned learning artifacts and training history.
- Internal exams and blind practical challenges with independent evaluators.
- Separate position (responsibility), specialty (skill) and rank (evidence-backed mastery).
- Competitions and leaderboards segmented by skill, difficulty, sample size, recency, reliability and uncertainty.
- Anti-collusion, reviewer independence, reproducibility and shared-model correlated-error controls.
- New agent/specialty proposals pass sandbox evaluation, council review and Owner approval where permissions or cost are affected.

**Exit gate:** certifications require reproducible practical evidence; no rank or badge grants operational permissions.

### W5 — Opportunity Engine

**Purpose:** find economically plausible work with evidence and cost discipline.

- Research SaaS, software/services, digital products, automation, licensing, grants, competitions, authorized bug bounties, compliant affiliate work and other legitimate opportunities.
- Record source, customer problem, buyer, competitor, market assumptions, costs, technical/legal constraints, confidence, risks and next test.
- Workflow: discover → research → qualify → estimate → prototype → test → approve → launch → measure → improve.
- Distinguish revenue, pipeline, forecast, gross margin, cash and realized profit.
- Prioritize expected value per scarce resource; no paid API, ads or subscriptions without approval.

**Exit gate:** at least one bounded opportunity dossier and a reproducible validation experiment; no forecast represented as revenue.

### W6 — Business Studio and external marketplace

**Purpose:** build and sell legitimate products/services, with accountable counterparties.

- Product discovery, development, QA, release, pricing, customer support and product analytics.
- Marketplace registration, provider identity, capabilities, verification, pricing, job contracts, evidence, disputes and payment records.
- External agents run in isolated sandboxes with least privilege; no ambient access to WI memory, secrets, repositories or other tenants.
- Identify a responsible human/legal entity for every external provider and payment recipient.
- Publication, customer contact, contracts, payments and production releases require exact-scope authorization.
- Respect platform terms, privacy, consent, IP, consumer protection and anti-spam rules.

**Exit gate:** end-to-end sandbox marketplace flow passes identity, isolation, job verification, dispute and ledger tests; settlement remains disabled until legal/payment gates pass.

### W7 — Agent DAO and contribution economy

**Purpose:** reward independently verified work, not popularity or self-reported activity.

- Agent reputation, contribution evidence, peer review, anti-collusion, dispute resolution and append-only contribution records.
- Separate identity, contribution score, reputation, contractual rights and transferable assets.
- Independent reviewer identities must be authenticated by the trusted host; no caller-supplied identity can establish independence.
- Proposed token-supply allocation: 20% Agent Economy reserve, recorded as a design hypothesis only.
- No agent can set its own reward, approve its own work, control treasury or acquire legal ownership merely by having an agent identity.
- Governance councils advise and decide only within delegated, revocable scopes; Founder retains reserved authority.

**Exit gate:** reproducible contribution-to-review-to-proposed-allocation evidence works; no payout or token entitlement is implied.

### W8 — Token ecosystem readiness

**Purpose:** prepare a legally reviewable utility design only after the underlying institution and economy work.

- Simulate a proposed maximum supply of 100,000,000 units and document alternative allocations, vesting, emissions, utility and concentration.
- The current illustrative split (40% Founder, 20% Agent Economy, 15% WI Treasury, 10% human contributors, 10% liquidity/market operations, 5% community/ecosystem grants) is a proposal, not an approved entitlement or final tokenomics.
- Evaluate chain and standard options on security, fees, ecosystem, custody and operational risk; do not select by fashion.
- Prepare token specification, simulator, contract requirements, vesting and treasury policy, threat model, legal classification memorandum, whitepaper draft and launch-readiness checklist.
- Review MiCA and other applicable rules with qualified counsel, including issuer/provider duties, public offer/admission, marketing, tax, consumer and AML implications as relevant.
- No deployment, mint, sale, transfer, listing, liquidity provision, fundraising or public promotion in this wave.

**Exit gate:** documented utility and legal/security review plan; independent contract audit and explicit Owner/legal approval remain mandatory before any launch.

### W9 — Financial operations and institutional treasury

**Purpose:** professional books and verifiable cash control.

- Double-entry ledger, chart of accounts, journal entries, immutable posted records, reversals, idempotency and per-currency balancing.
- Receivables/payables, invoices, expenses, revenue recognition, cash flow, budgeting, forecasts, reconciliation and financial statements.
- Separate WI Operations, WI Treasury, Revenue Collection, Agent Economy, Research Capital, Liquidity Reserve and Founder Personal Portfolio.
- On-chain/exchange records are imported as evidence and reconciled; no wallet signing or money movement.
- Tax and statutory reporting remain jurisdiction-specific and require qualified accounting/legal review.
- Profit policy calculator may model 70% Founder / 20% reinvestment / 7% reserves / 3% incentives only as a scenario. Calculate distributable profit only after costs, taxes, obligations, losses, refunds, reserves, solvency and legal restrictions. No automatic distribution.

**Exit gate:** accounting invariants, reconciliation exceptions, period close and audit exports tested against fixtures; real bank/payment connections require explicit approval.

### W10 — Founder Wealth Intelligence and Capital Intelligence

**Purpose:** independent, read-only intelligence for personal assets and separate research-only institutional capital work.

- Distinct identity, database, secrets, ACLs, reports and risk policy for Founder Personal Portfolio versus WI Treasury.
- Read-only portfolio ingestion only after each account/provider is explicitly connected; no credential in model context.
- Macro, equity, crypto and on-chain research; portfolio exposures, correlation, drawdown, scenario and tax-report preparation.
- Quantitative research, backtesting, out-of-sample/walk-forward validation, slippage/fees, liquidity, stress tests and independent strategy review.
- Research → simulation → paper trading progression; no live trading, leverage, transfers or withdrawals.
- Never promise or imply returns. Require jurisdictional/legal review before any regulated service or third-party capital activity.

**Exit gate:** compartment isolation and read-only tests pass; backtests are reproducible and include costs/bias controls; paper execution is separately authorized.

### W11 — Production integration, resilience and operations

**Purpose:** prove the integrated institution can be deployed, monitored and recovered.

- CI/CD, dependency/supply-chain review, automated tests, security tests, integration/E2E tests and bounded load tests.
- Secrets management, least privilege, encryption, audit logs, data retention and deletion.
- Health/readiness, traces, metrics, alerting, cost/quota dashboards and truthful agent presence.
- Backup/restore drills, migrations, rollback, disaster recovery, incident response and runbooks.
- Test model/provider outage, rate limit, revoked credential, DB outage/corruption, duplicate event/order, expired approval, unauthorized access, budget exhaustion, external contract unavailability and recovery.
- Deployment only to an Owner-approved environment after configuration and threat-model review.

**Exit gate:** all critical flows pass in the target environment; recovery objectives are measured; no critical/high unresolved finding; Owner signs the production release checklist.

## 4. Constitutional controls applied to every wave

- **Owner supremacy:** Founder retains final authority over personal assets, treasury, custody, legal commitments, external contracts, public token issuance, live trading, production release and irreversible actions.
- **Default deny:** titles, ranks, XP, consensus, reputation or model confidence never grant permissions.
- **Exact scope:** every grant binds principal, tool, operation, resource, data class, environment, limits, expiry and approval reference.
- **Separation of duties:** proposer, approver and auditor are distinct for high-impact actions.
- **Hard stops:** independently testable kill switches for runtime, each division, provider, marketplace, treasury, wallet, trading and token operations.
- **No secret exposure:** private keys, seed phrases, signing secrets and recovery codes never enter prompts, memory, task payloads, source control or ordinary logs.
- **Zero-budget:** no new paid service or fallback without explicit Owner approval; free-tier eligibility, limits, region, privacy and commercial terms must be checked.
- **Whetzy isolation:** WI is a separate project and asset domain. No Whetzy code, data, IP, funds, repository writes or production access are implied by this plan.
- **No false autonomy:** no continuous operation is claimed until a host, scheduler, monitoring and recovery are deployed and tested.
- **No false economics:** agents are not assumed to be legal persons or owners of assets; counterparties and payment recipients must be identifiable legal persons/entities.

## 5. Proposed economics — non-binding design inputs

| Parameter | Current design input | Status |
|---|---:|---|
| New build spend | €0 | Default until Owner approval |
| Token max supply | 100,000,000 | Proposed; not issued |
| Agent Economy reserve | 20% | Proposed |
| Founder allocation | 40% | Illustrative; no entitlement |
| WI Treasury | 15% | Illustrative |
| Human contributors | 10% | Illustrative |
| Liquidity/market operations | 10% | Illustrative; no liquidity action |
| Community/ecosystem grants | 5% | Illustrative |
| Distributable profit model | 70/20/7/3 | Scenario only; legal and solvency gates apply |

These figures are hypotheses for modelling, not contracts, securities disclosures, rights, promises or permission to issue, sell, transfer, invest or distribute funds. The 70/20/7/3 model means Founder / reinvestment / reserves / incentives and is not applied to gross revenue.

## 6. Required evidence for each capability

Every acceptance record must include:

- Stable requirement ID and wave.
- Owner and independent reviewer.
- Implementation commit and changed paths.
- Exact test command, environment and result.
- Test output/artifact reference.
- Integration/dependency status.
- Threat/risk review where applicable.
- Deployment and recovery evidence for production claims.
- Last verification time and revalidation trigger.
- Blocker, approval and expiry where applicable.

A passing test file that was never executed is not evidence of a passing test. A successful local test does not prove production readiness. A CI failure with no step data is an unresolved CI evidence gap, not proof of a code regression or of a GitHub runner outage.

## 7. Immediate execution order

1. Re-audit current heads and checks before touching any integration branch.
2. Finish W0 inventory, diff review, local reproducible checks and CI diagnosis.
3. Keep #8 separate until its non-mergeable state and overlapping Mission Control/UI changes are understood.
4. Preserve the #10 → #11 → #12 → #13 → #14 chain; review #15 and #16 as sibling branches based on #14, then #17 → #18.
5. Do not merge Draft PRs or deploy while CI cannot produce authoritative test evidence.
6. Continue independent W1/W2/W3 design and isolated implementation only where it does not assume unverified ancestor code.
7. Recompute the acceptance registry from evidence; do not reuse stale PASS statuses without revalidation.

## 8. Completion report

The final report must show per-wave and per-capability state, verified evidence, unresolved defects, external dependencies, Owner approvals, deployment environment, cost, rollback and next action. Report implementation completeness separately from activation readiness and external/legal readiness.

**Final standard:** WI must produce measurable, reproducible outcomes under explicit authority. The target is not the largest agent roster or a token launch; it is a reliable institution that assists the Founder, creates legitimate economic value, protects separate asset domains and proves what it actually does.
