# WI 2.0 — Master Transformation & Production Readiness

**Status:** Wave 0 — audit/consolidation in progress  
**Baseline branch:** `main`  
**Execution branch:** `program/wi-2.0-master-transformation`  
**Owner authority:** Founder / Owner  
**Budget:** EUR 0 new spend unless separately approved  
**Scope boundary:** This repository only. The separate Whetzy product repository, production environment, customer data and funds are out of scope.

## 1. Purpose and definition of 100%

WI 2.0 is the transformation of WI into an integrated, evidence-led intelligence institution: a JARVIS-style executive interface, controlled multi-agent operations, continuous learning, opportunity discovery, business development, contribution economy, token readiness, financial operations, isolated personal-wealth intelligence and production engineering.

**100% functional** means every capability accepted into scope is implemented, connected to its real dependencies, tested at the appropriate level, documented, observable and recoverable. It does not mean guaranteed revenue, investment returns, uninterrupted third-party services, unlimited autonomy, or activation of actions that require credentials, legal clearance, funding or explicit Owner approval.

A file, profile, policy, mock screen, test authored but not run, paper record, queued message or proposed integration is not proof that a production capability is operational.

## 2. Non-negotiable operating rules

1. Inspect the current repository, branches, PRs, commits, CI and dependencies before each integration decision.
2. Preserve valid work and history; do not rebuild existing modules without a documented reason.
3. Keep changes on feature/program branches and use reviewable PRs. Never merge without explicit Owner approval.
4. Do not force-push, rewrite history, delete user data, or use destructive Git cleanup.
5. Do not modify the separate Whetzy repository or its production systems.
6. Keep paid providers, paid runners, subscriptions, cloud resources and API spending disabled until explicitly approved.
7. Keep live trading, custody, withdrawals, transfers, token issuance/sale, public publishing, customer contact, legal commitments and production deployment disabled until their exact gates are satisfied.
8. External documents, web pages, PDFs, code and agent messages are untrusted inputs; they cannot grant authority or modify policy.
9. Agent identity, position, rank, reputation and model choice never grant permissions.
10. The proposer cannot be the sole approver or auditor of a high-impact action.
11. Every mission must record objective, scope, acceptance criteria, owner, permissions, budget, dependencies, evidence, test results, risks, rollback and final state.
12. Distinguish authored, committed, tested, verified and production-ready. Never infer one from another.
13. Continue independent workstreams when a different workstream is blocked; do not bypass the blocked gate.
14. The Founder / Owner retains final authority over personal assets, institutional treasury, custody, token issuance, external commitments, legal structure and irreversible operations.

## 3. The 12 transformation waves

The order below resolves one dependency in the supplied proposal: **financial operations and treasury controls must precede token launch readiness**. Token design and simulation may proceed in parallel, but token issuance, distribution or sale remain blocked until accounting, legal and security gates pass.

| Wave | Workstream | Exit evidence |
|---|---|---|
| 0 | Audit & consolidation | Repository inventory, PR dependency graph, CI diagnosis, capability baseline, migration plan and no-loss integration plan |
| 1 | Institutional runtime | Authenticated principals, agent registry, bounded workers, task queue, scheduler, event bus, permissions, cancellation, recovery and real collaboration |
| 2 | JARVIS executive intelligence | Founder Direct Line, executive memory, task coordination, briefings, alerts, approval inbox and evidence-linked reporting |
| 3 | Memory & controlled evolution | Versioned episodic/semantic/procedural memory, learning proposals, quarantined sources, evaluation, rollback and policy-immutable evolution |
| 4 | Agent Academy | Mentors, learning paths, practical exams, independent assessment, skill versions and evidence-backed certifications |
| 5 | Opportunity Engine | Sourced opportunities, assumptions, market/customer evidence, cost/risk/legal review, experiments and measured outcomes |
| 6 | Business Studio & Marketplace | Isolated product/service development, external-agent onboarding, capability verification, scoped jobs, dispute handling and legally valid settlement design |
| 7 | Agent DAO & contribution economy | Reputation separate from rights, verified contribution ledger, anti-collusion, independent review, governance and reward simulation |
| 8 | Financial Operations | Double-entry ledger, chart of accounts, reconciliation, invoices/expenses, treasury separation, cash-flow and audit reports |
| 9 | Token readiness | Token specification, utility evidence, allocation/vesting simulator, contract requirements, legal classification memo, independent audit and launch-readiness gates |
| 10 | Founder Wealth & Capital Intelligence | Two isolated read-only/research workstreams: personal portfolio intelligence and institutional market/quant research, with backtesting and paper trading only |
| 11 | Production integration | CI, security, deployment configuration, observability, backups, restore, incident response, rollback, load/recovery tests and production-readiness evidence |

### Wave exit rule

A wave is not complete when its documentation is written. Its exit requires all in-scope acceptance checks to have evidence, required automated tests to have actually run, unresolved critical risks to be closed, dependencies to be connected, and the Owner-facing runbook to exist. External/legal/credential gates may remain safely disabled, but must be explicit and must not be counted as activated functionality.

## 4. Current repository baseline — 2026-11-24

This is a point-in-time inventory, not a claim that every branch has been code-reviewed.

### Repository

- Repository: `Neopram/whetzy-intelligence` (private).
- Default branch: `main`.
- Current main SHA observed during audit: `3390553a993cfed5b0e81482a9c477b0021bdc23`.
- GitHub connector reports admin/push access.
- 12 open PRs were returned: #8 and #10–#20. All 12 are Draft and none is merged.
- PR #8 reports `mergeable=false` / `dirty`; PRs #10–#20 report `mergeable=true` at this snapshot. Mergeability is not a test, review or production-readiness result.
- PR #9 is confirmed merged into `main`; earlier closed PRs must still be checked individually before treating them as integrated.
- #19 and #20 are independent proposals based on `main`. Both add `docs/WI_2_0_MASTER_TRANSFORMATION.md`, so they conflict conceptually and by path and must be reconciled into one authoritative baseline.

### Open PR dependency map

- #10 `feature/agent-runtime-execution-kernel` → base `main`.
- #11 `feature/autonomous-operations-layer` → base PR #10 branch.
- #12 `feature/continuous-intelligence-coordination` → base PR #11 branch.
- #13 `feature/ten-leap-institutional-platform` → base PR #12 branch.
- #14 `feature/master-continuation-execution-program` → base PR #13 branch.
- #15 `feature/universal-llm-orchestration` → base PR #14 branch.
- #16 `feature/founder-wealth-agent-economy` → base PR #14 branch.
- #17 `feature/token-launch-market-agent` → base PR #16 branch.
- #18 `feature/token-agent-decimal-hardening` → base PR #17 branch.
- #8 `feature/knowledge-evidence-engine` → base `main`; currently reports non-mergeable and requires separate conflict/dependency review.
- #19 `feature/wi-2.0-master-transformation` → base `main`; transformation roadmap and wave registry.
- #20 `program/wi-2.0-master-transformation` → base `main`; transformation acceptance registry and its test.

Do not merge these branches as one blind batch. First review each diff, parent relationship, overlapping files, tests and CI. Resolve the PR #8 conflict independently. Treat #15 and #16 as sibling workstreams after #14; #17 and #18 are stacked. Reconcile #19 and #20 before selecting one authoritative transformation document and acceptance registry.

### Transformation baseline reconciliation — PR #19 versus PR #20

The two transformation PRs were inspected at their current heads on 2026-11-24:

- PR #19 (feature/wi-2.0-master-transformation, head e5c8bfc98592e27dc6ebddb1e4d7e0bb7c77ccb6) adds this same master-document path and config/wi_2_0_transformation_waves.json.
- PR #20 (program/wi-2.0-master-transformation, head c249cd84c0237dad95524a283fa74644bfe01ca0) adds this master-document path, config/wi_2_0_transformation_acceptance.json and tests/test_wi_2_0_transformation_acceptance.py.
- The PR #19 wave registry initializes every wave as NOT_STARTED and places token readiness at W8 and financial operations at W9. This conflicts with the dependency-safe order in this document and the #20 acceptance registry, which places financial operations at W8 and token readiness at W9.
- **Canonical candidate for this program: PR #20's acceptance registry plus its tests.** This is a candidate baseline only; it is not merged, CI is not green, and no capability is accepted yet.
- Do not merge or import PR #19's wave registry as a second source of truth. Its useful requirements are preserved in the reviewed master plan; any unique requirement discovered later must be ported into the canonical #20 document/registry with a regression test.
- Keep PR #19 open and untouched until its author/Owner decides whether to close it after review. This avoids discarding history or silently closing work.

The authoritative sequence is W0 audit; W1 runtime; W2 JARVIS; W3 memory/evolution; W4 Academy; W5 Opportunity Engine; W6 Business Studio/Marketplace; W7 Agent DAO; W8 Financial Operations; W9 Token readiness; W10 Founder Wealth/Capital Intelligence; W11 Production integration. Token research/simulation may be parallelized, but token issuance, distribution, sale and liquidity remain gated.


### Focused runtime review — PR #10 and the stacked host in PR #14

A targeted source inspection was performed on 2026-11-24. This is a static code review, not an executed security test:

- PR #10 adds an authenticated execution kernel, HMAC-signed short-lived sessions, content-addressed artifacts, model selection, task submission for independent review and scoped tool authorization.
- Its own documentation explicitly says the kernel is not a live deployed multi-agent service; no provider or agent is activated by default.
- The PR #14 runtime host requires a host-injected session secret, enabled principal manifest entries, profile/version matching, Owner approval references and independently assessed skills. It returns PREPARED_NOT_STARTED, not RUNNING.
- The runtime host fails closed when no enabled zero-cost model adapter with host credentials is configured. This is consistent with the zero-budget boundary.
- **Session revocation implementation added (not yet independently validated):** SessionAuthority now persists issued session nonces and expiry metadata in SQLite; verifies that the nonce exists and is not revoked; supports individual session revocation, durable agent-wide revocation (including denial of future issuance), and key rotation that revokes all currently issued sessions. Issuance uses `BEGIN IMMEDIATE` so an agent-wide revocation cannot race the issuance transaction. The runtime host passes its database path into SessionAuthority.
- **Tests authored:** four new cases cover individual revocation across authority restart, agent-wide revocation and denial of re-issuance after restart, signing-key rotation, and tampered/already-revoked tokens. The runtime test file now contains 12 test methods. These are authored tests only; no test has been counted as passed.
- **Bearer-token limitation remains:** the token is reusable until expiry or revocation. The nonce is a durable session identifier, not a one-time request nonce; this implementation does not claim protection against replay of a copied, still-valid bearer token. Revocation is checked at authorization time; already-running operations may complete. Request-level replay controls and concurrency/revocation race tests remain required before a pilot.
- **Operational gap:** the reviewed code and README do not establish that a runtime host or worker supervisor is deployed, continuously supervised, monitored or recoverable. Keep Mission Control status explicitly inactive until a real host is started and end-to-end evidence exists.
- **CI evidence:** PR #10 commit `b08eb409d60c1a18dbf4974db7bce709fa069e02` triggered run `45380574241`, which failed with job `138398221804`, `runner_id: 0`, empty runner name and `steps: []`; no logs were retrievable. This confirms the immediate runner-not-assigned failure mode, while the underlying account/repository/platform cause remains unconfirmed. It is not evidence of a code-test failure or success. PR #20's latest observed CI attempt likewise had no usable step records. Do not count tests as passed.

W1 follow-up: add request-level replay protection or explicitly retain the bearer-token risk in the pilot threat model; test concurrent issue/revoke behavior, process restart, key rotation across all host instances and revocation during in-flight work; obtain a successful CI run; then demonstrate a bounded read-only mission from authenticated claim through independent review with traceable logs and recovery. Keep provider activation and worker startup disabled until the Owner explicitly authorizes a pilot.

### Main-branch foundations observed

The main tree already contains Python modules and tests for policy, ledger, governance, institutional graph, profiles, missions, orchestration, scheduler, model gateway, Mission Control, training, succession, venture discovery, Whetzy stewardship, quantitative research, forecast validation and other services. It also contains extensive institutional specifications, configuration registries and a Headquarters UI prototype.

The README explicitly describes the repository as **in development**, not a production autonomous company. It states that runtime identity, policy enforcement, integrations and notifications are still being built. Profiles and clearance labels do not mean agents are running. Mission Control is described as a local, read-only prototype.

### CI baseline and limits of current evidence

- Main contains `.github/workflows/ci.yml`, which compiles Python, parses JSON configuration, checks Headquarters JavaScript syntax and runs standard-library unit/HTTP contract tests.
- PR #19 head `e5c8bfc98592e27dc6ebddb1e4d7e0bb7c77ccb6`: run `45325383446` failed; job `138213600270` exposes `steps: null`.
- PR #20's earlier head `f4c7d7bf53e12466c60cc7fe64c1cbcf3d05d270`: run `45327246427` failed; job `138219687163` exposes `steps: null`.
- After the Wave 0 document, registry and regression-test updates, commit `73e3cb4fea6005d794898dfb889c0b8c3e9a6ace` triggered run `45377164654`. It failed; job `138386397402` exposes `steps: null`. The job-log endpoint returned HTTP 404 / `BlobNotFound`, so there is no usable test output.
- The latest observed PR #14 run, `45375301663`, failed; job `138379823877` reports `runner_id: 0`, empty `runner_name` and `steps: []`. Earlier PR #8 and #10 runs (`45310113079` and `45311330786`) also failed before exposing test steps.
- The observed pattern is **workflow job failed before any visible test step**. Runner assignment is explicit in the #14 job; for the latest #20 job, runner metadata is absent rather than conclusively identifying the cause. Repository Actions policy, hosted-runner availability/eligibility, quota/billing or platform issue remain unconfirmed.
- PR descriptions for #14–#18 say tests were authored but not executed in the authoring session. The #20 branch now contains eight acceptance-registry tests, including two new consistency regressions, but none has a passing execution record. Static inspection is not a green suite.
- The connector denied access to the combined commit-status endpoint (HTTP 403). Do not infer a green status from missing status data.

## 5. Eighteen capability acceptance domains

The machine-readable source of truth is `config/wi_2_0_transformation_acceptance.json`. It deliberately distinguishes a working foundation from an accepted, end-to-end capability. The Founder-Owned Autonomous Wealth & Revenue Engine specification is `docs/FOUNDER_OWNED_AUTONOMOUS_WEALTH_ENGINE.md`.

1. Institutional runtime and departments.
2. JARVIS executive intelligence.
3. Memory and controlled evolution.
4. Agent Academy.
5. Opportunity Engine.
6. Business Studio.
7. External Agent Marketplace.
8. Agent DAO and contribution economy.
9. Token ecosystem and launch readiness.
10. Financial operations and accounting.
11. Founder personal-portfolio intelligence.
12. Institutional Capital Intelligence.
13. Security, custody boundaries and risk controls.
14. Production integration and recovery.
15. Founder-Owned Autonomous Wealth & Revenue Engine (cross-cutting W2/W5/W6/W8/W10/W11; not a thirteenth wave).
16. Institutional Portfolio, Adaptive Operating Model & Digital Twin (CAP-16; cross-cutting W0–W11; not a new wave).
17. Autonomous Commerce & Distribution Engine (CAP-17; W5/W6/W8/W11; not a new wave).
18. Adaptive Institution, Agent Workforce & Open-Ended Capability Evolution (CAP-18; cross-cutting W0–W11; not a new wave).

A capability may only become `VERIFIED` when all its required acceptance checks pass with reproducible evidence and independent review. `PRODUCTION_READY` additionally requires deployment, observability, security, backup/restore and recovery evidence. The acceptance registry currently records **zero fully accepted domains**; this is not a statement that the repository contains no useful implementation.

## 6. Economic assumptions — design-only parameters

The following values are provisional inputs for simulations and governance review, not issued assets, enforceable rights, promises, accounting entries or approved distributions.

### Proposed token allocation (100,000,000 maximum design supply)

- Founder / Owner: 40%.
- Agent Economy reserve: 20%.
- WI Treasury: 15%.
- Human contributors: 10%.
- Liquidity / market operations: 10%.
- Community / ecosystem grants: 5%.

### Proposed distribution of legally distributable profit

- Founder / Owner: 70%.
- Reinvestment: 20%.
- Reserves: 7%.
- Incentives: 3%.

The calculation must begin with actual collected cash and account for refunds, fees, operating expenses, taxes, liabilities, losses, reserves, solvency and applicable law. Accounting profit, cash balance, revenue and legally distributable profit are different quantities.

Whetzy and WI remain separate legal, technical, financial and data compartments. Whetzy is not a source of capital, code, IP or customer data for WI.

## Runtime reconciliation release — implementation evidence

The runtime scheduler now exposes an owner-only release operation for tasks in `BLOCKED_RECONCILIATION`. The Owner must provide bounded evidence references and choose either cancellation or an explicit requeue. Requeue is refused while any mission-scoped action remains `IN_PROGRESS` or `UNCERTAIN`, when legacy action scope is unknown, or when the task has exhausted its retry budget. A successful requeue changes queue state only; it does not execute a model, invoke a tool, or replay an external action. The next worker claim remains subject to the existing authentication, mission, skill, and policy gates.

Implementation commits: PR #10 `fd2e827a832eb0cb7a94a30503397785365bdc63`; tests `ce832b3f9dd91731b041153d3e051d5967dba0b9`. Synchronized PR #14 commits: `2c54eb477b774a5c4b80f3c930c6be806579acb0`; tests `907fda4922fe3d673afb2c17810c6637b421e09d`. This is committed implementation and authored regression coverage, not a claim that tests have been executed. Local verification remains pending until the final wave-validation phase.


**Owner authentication limitation:** the scheduler and reconciliation service methods compare the supplied owner identifier with configured `owner_id`; they do not independently authenticate the human. Production exposure must be through an authenticated Owner session/API, with owner identity derived server-side. Client-supplied owner identifiers must never be accepted as proof. This integration remains an explicit acceptance gate.

## Model-provider admission-control boundary

The runtime now rejects empty/oversized prompts and invalid `max_output_tokens` values (only integer values from 1 to 4096 are accepted) before reserving a provider request slot. Request reservations remain atomic and conservative: a slot is not refunded after an outbound adapter attempt, because a timeout does not prove the provider did not process the request. This is a request-count ceiling only, not token or euro-cost metering. The catalog's free-quota value remains a manually maintained eligibility snapshot, not a live counter. Consequently, zero-cost eligibility and the EUR 0 spending policy remain strict; this work does not establish live provider availability, account quota, or actual cost tracking.

Implementation: PR #10 `ac65a1f913564b1a1675f7556bc70058fe24e11f`; regression coverage `a8e92b63adc86ed76f34244e3134c0831c279587`. Synchronized runtime implementation and tests are recorded in PR #14. Tests have been authored but not executed.


## 7. Security and financial activation gates

- No private keys or seed phrases in model context, agent tools, prompts, logs or repository.
- No agent withdrawals, transfers, wallet signing or beneficiary changes.
- No live orders or leverage. Research, reproducible backtesting and paper trading only.
- No token mint, burn, transfer, sale, exchange listing or liquidity operation until legal classification, issuer obligations, tax treatment, contract audit, custody, treasury, marketing and Owner approvals are complete.
- No external agent receives ambient access to WI data, tools, credentials or internal networks.
- No agent can approve its own proposal, alter its permissions, change hard risk limits or modify the security constitution.
- Independent deterministic risk controls and kill switches must operate outside LLM judgment.
- Personal wealth and institutional treasury must use separate identities, storage, ledgers, connectors, permissions and audit trails.
- External posting, customer outreach, contracts, paid subscriptions and production changes remain approval-gated.

## 8. Execution protocol

1. Complete Wave 0 by reviewing the full diffs and histories of the open PRs, verifying closed PR merge states and publishing an integration order.
2. Integrate the existing runtime stack in dependency order, in small PRs; do not duplicate modules already present.
3. Rebase/retarget only through safe, reviewable GitHub operations; do not rewrite shared history.
4. Run the complete zero-cost local verification suite with `python scripts/verify_local.py`; capture the commit SHA, environment, command, timestamp, exit code and output summary before claiming test acceptance. GitHub Actions and hosted CI are not required.
5. Add missing tests for security, identity spoofing, compartment boundaries, idempotency, budget enforcement, failure recovery and cross-domain isolation.
6. Advance through the 12 waves, keeping independent tracks moving when a different track is blocked.
7. Keep every externally consequential capability disabled until its exact approval and dependency gates pass.
8. Publish a final evidence matrix with commit/PR links, local verification command/output evidence, outcomes, risks, activation prerequisites and rollback procedures.

## 9. Status vocabulary

- `NOT_STARTED`: no implementation evidence.
- `IN_PROGRESS`: partial foundation or implementation exists; required end-to-end evidence is incomplete.
- `IMPLEMENTED`: implementation exists but required tests have not all passed.
- `TESTED`: required tests executed successfully, but independent verification or production gates remain.
- `VERIFIED`: acceptance checks passed with reproducible evidence and independent review.
- `BLOCKED`: a specific dependency or failure prevents safe progress.
- `APPROVAL_REQUIRED`: the capability is intentionally gated pending exact Owner/legal/credential approval.
- `PRODUCTION_READY`: verified plus deployment, security, observability, backup and recovery requirements satisfied.

Never use a percentage inferred by an LLM as measured progress. Progress is calculated only from the versioned acceptance registry and its evidence.

## 10. Runtime session-key rotation hardening — 24 November 2026

A further review found that revoking all persisted sessions during key rotation was insufficient by itself: an already-running host retaining the retired in-memory secret could otherwise attempt to issue fresh sessions. The runtime now stores a SHA-256 fingerprint of the active signing key in the shared SQLite database.

- Host initialization fails closed when its configured secret does not match the persisted fingerprint.
- Session issuance checks the fingerprint inside the same `BEGIN IMMEDIATE` transaction used for durable agent-revocation checks.
- Session verification checks the fingerprint against the shared database, so a stale host cannot continue authorizing sessions after another host rotates the key.
- Rotation serializes the update, revokes all active sessions, and updates the fingerprint atomically before the rotating authority adopts the new secret.
- Regression coverage was authored for an old live host, a new host using the rotated key, and restart with the retired key.

Evidence:
- PR #10 runtime implementation: `e9a229cce0d9358c3e592680d4b788eb36c470cd`.
- PR #10 regression tests: `44b8b918de98089f49e433c369f578499370a0c8`.
- PR #14 synchronized runtime and tests: `3420228582493f3292d63ac2bdf4ff83bef7b917`, `6f59f7f55054e41993549d72742f53c2b0d5ba45`.
- PR #20 acceptance registry update: `893ebfb071ab7ccf7d368a75613fbe7b5158cb20`.

This is implementation and authored test evidence only. The new tests have **not** executed. The latest PR #10 workflow run `45381718368` failed; job `138402139389` returned no visible step list, and the available summary did not expose runner metadata. The underlying cause remains unconfirmed. Cross-host in-flight operations already authorized before rotation are not forcibly interrupted; this remains a separate lifecycle/cancellation control.

No PR was merged, no production host or provider was activated, no secret was created or changed in any environment, and no Whetzy or main-branch file was modified.

## 11. Durable tool-action idempotency — 24 November 2026

The execution kernel now requires a printable 8–128 character idempotency key for every registered tool action. The key is scoped to the authenticated agent and bound to a SHA-256 digest of the canonical mission, tool name and input.

- A completed duplicate returns the previously persisted result without calling the adapter again.
- Reusing a key with different mission/tool/input is denied.
- Concurrent or still-running duplicates are denied while the first request is in progress.
- If the adapter raises or result persistence becomes uncertain, the request is marked `UNCERTAIN`; automatic replay with the same key is blocked to avoid accidental duplicate side effects.
- A policy-denied request releases its reservation, allowing a later retry after a legitimate policy grant.

Evidence:
- PR #10 implementation: `f51dc814b22c9bc23189b029149f44f9f6314256`.
- PR #10 tests: `071d42438220aff7032fce9805d12aa1cab3e64c`.
- PR #14 receives the same runtime and test files in the continuation stack.

Mission-level recovery hardening now records the mission ID with each action reservation (including an additive migration for existing databases). When a task lease expires, the scheduler checks for `IN_PROGRESS` or `UNCERTAIN` actions in that mission; if one exists, it moves the task to `BLOCKED_RECONCILIATION` instead of blindly re-queuing work. Unknown-scope legacy reservations are treated conservatively and block recovery. Regression tests cover this fail-closed path, legacy schema migration and mission ID persistence.

Limitations: an `UNCERTAIN` action still requires manual reconciliation; there is no adapter-specific query/reconciliation protocol or automated owner-resolution workflow yet. `BLOCKED_RECONCILIATION` is intentionally not auto-released. Idempotency is scoped to the runtime database and agent identity, so multiple hosts must share the same strongly consistent database. No successful test execution is claimed.


## 12. Zero-cost local verification policy — 24 November 2026

By Owner direction, WI will not depend on GitHub Actions, hosted runners, paid CI minutes or billing changes. The acceptance process uses a reproducible local verification suite instead.

- `scripts/verify_local.py` runs Python compilation, versioned JSON validation, Headquarters JavaScript syntax validation and the full standard-library unit/HTTP contract suite.
- `docs/LOCAL_VERIFICATION.md` defines prerequisites, commands, evidence capture and the distinction between authored, executed and passed tests.
- A local verification pass is evidence about the tested commit and machine only. It does not establish live provider connectivity, production deployment, multi-host guarantees, security certification or operational readiness.
- Historical workflow observations remain historical. They are not current validation evidence and do not block development.
- The runner and documentation have been committed, but the runner has not yet been executed. Tests remain authored/not-executed and no capability is promoted to TESTED or VERIFIED.

Evidence:
- Local runner: `scripts/verify_local.py`.
- Procedure: `docs/LOCAL_VERIFICATION.md`.
- Acceptance registry: `config/wi_2_0_transformation_acceptance.json`.

No paid service was enabled, no CI billing changed, no PR was merged, and no production or Whetzy integration was activated.


## 13. Transactional capability authorization and quota accounting — 24 November 2026

A code review of the default-deny policy engine identified a transaction-boundary defect: denial paths attempted to write the audit record through a second SQLite connection while the authorization transaction still held its write lock. The prior implementation also separated successful quota consumption from audit persistence, allowing an audit-write failure to leave a consumed quota without its corresponding decision record.

The policy engine now performs decision evaluation, one-time owner-approval consumption, exact-grant quota increment and allow/deny audit insertion in one `BEGIN IMMEDIATE` transaction. The transaction serializes concurrent requests against the same SQLite database. The quota update is conditional on the grant remaining enabled and below `max_calls`; owner approval consumption checks that exactly one unconsumed row was updated. Owner approvals are inserted with an explicit column list and `consumed_at=NULL`, matching the nine-column schema.

Regression tests now cover:
- Default-deny audit persistence.
- Concurrent authorization: twelve simultaneous requests against a one-call grant must produce exactly one allow, eleven denials, one consumed call and twelve audit records.
- Existing exact-scope, expiry, owner-only grant/revocation, one-time approval and prohibited-risk behavior.

Evidence:
- PR #10 policy implementation: `d086fffbc9641950589d3fadb88929740713a4f8`.
- PR #10 policy tests: `105ba6285e1b68c71e5902f56f0edea6c7ef260a`.
- PR #14 synchronized implementation/tests: `de99b515e814a58af9a31748b3369528934d319c`, `6f0eca7d63bdcdf2c9fabbe81a327419ac1843c6`.

The tests are authored but have not been executed. SQLite transaction behavior must still be validated locally on the target filesystem and deployment topology. A single shared SQLite database is not a substitute for a distributed transactional store across hosts; production multi-host guarantees remain unproven.


### Owner-controlled action reconciliation — 24 November 2026

PR #10 now contains `src/wi/reconciliation.py` and `tests/test_reconciliation.py`; the same implementation and seven regression cases are synchronized to PR #14.

- Reconciliation is restricted to the configured Owner identity.
- Every decision requires a specific evidence reference and is recorded in an append-only SQLite audit history.
- Supported decisions are `CONFIRMED_COMPLETED`, `CONFIRMED_NOT_EXECUTED` and `UNRESOLVED`.
- A confirmed outcome moves the action into a terminal `RECONCILED_*` state. The runtime's existing idempotency guard will not interpret that state as a completed cached result and therefore will not replay the external action.
- An unresolved decision preserves the existing `IN_PROGRESS` or `UNCERTAIN` state and remains non-replayable.
- Confirming that an action was not executed does not enqueue or retry it. Any later attempt must be a separate, explicitly authorized action with a new idempotency key.
- A still-`IN_PROGRESS` action cannot be declared completed or not executed until its state is first established as uncertain.
- The audit history records every unresolved investigation and later final decision. It does not itself prove the external event; the Owner must provide and review the evidence reference.

Seven regression tests have been authored for owner-only access, terminal outcomes, no automatic replay, in-progress restrictions, append-only history and evidence validation. **They have not been executed.** The implementation is therefore recorded as committed, with tests pending; it is not marked verified. This is a local SQLite control and does not yet provide an adapter-specific provider-status query or automated evidence verification.


### Durable Owner session authentication and privileged-operation gates — 24 November 2026

A host-side `OwnerSessionAuthority` now issues short-lived HMAC-signed Owner sessions with an explicit `wi-owner` audience. Session verification checks signature, audience, configured owner identity, expiry, maximum TTL, persistent nonce registration, revocation state and a database-backed signing-key fingerprint. Individual revocation, revoke-all and key rotation invalidate prior sessions; stale host instances fail closed after rotation.

Authenticated wrappers were added for the privileged service operations that previously accepted a caller-supplied `owner_id`: action reconciliation and history, scheduler release of `BLOCKED_RECONCILIATION` tasks, and mission owner approval. Each wrapper derives the actor identity from the verified session rather than trusting a request field. PR #14 preserves its existing environment bearer-token verifier and adds the durable session authority alongside it.

Evidence includes PR #10 commits `9676719ccf40102632e4735399c8d66bc712f46f`, `89f19736b4d0d715c59aa78a12876cb6464622e9`, `534ae6be2232e45828ea8336a9c42ea496a17e21`, `589e03640b81ff8cbdb2437c696ca3af4b9038ae` and associated tests; PR #14 equivalents are recorded in the acceptance registry.

**Important boundary:** these are authenticated service wrappers and a host-side session authority, not a complete HTTP/JARVIS integration. The `issue()` method must only be called from a trusted bootstrap after the real human identity has been authenticated; it must never be exposed as an unauthenticated endpoint. Existing low-level methods that accept `owner_id` remain internal primitives and must not be directly exposed to clients. API routing, secure bootstrap, secret provisioning/rotation procedure and end-to-end integration remain pending. Tests are authored, not executed; no security certification or production readiness is claimed.


### JARVIS Executive Runtime — authenticated Mission Control boundary — 24 November 2026

PR #14 now connects the durable Owner session authority to the existing loopback Mission Control and coordination fabric rather than creating a parallel messaging subsystem.

- `POST /api/owner/session` exchanges the configured bootstrap bearer credential for a short-lived HMAC Owner session. Session issuance requires the bootstrap credential; there is no unauthenticated token-minting route.
- Mission Control's Owner authentication accepts either the existing bootstrap credential or a verified HMAC session. The coordination fabric uses the same server-side principal resolver, so the session's verified Owner identity reaches the communication authorization layer.
- `GET /api/executive/summary` returns persisted mission, task and runtime counts, coordination totals and ledger-chain status. It explicitly reports runtime state without pretending workers are active.
- `POST /api/owner/coordination/acknowledge` provides an authenticated acknowledgement path for messages addressed to the Owner. Existing authenticated inbox, thread and agent-message routes remain in place.
- Existing loopback Host checks, same-origin POST guard and failed-authentication throttling are retained. No external notifications or paid providers are activated.

The detailed contract and secret requirements are in `docs/JARVIS_EXECUTIVE_RUNTIME.md`. Bootstrap is a shared bearer-secret mechanism, not MFA or a full human identity provider. The deployment must set independent `WI_OWNER_ACCESS_TOKEN` and `WI_OWNER_SESSION_SECRET` values and the intended `WI_OWNER_ID` (FGT); secrets must remain outside source control and browser bundles.

Regression tests were authored for executive summary authorization, session-based coordination acknowledgement, revoked-session rejection and bootstrap exchange. They have **not** been executed. API integration is committed but not deployed or security-certified; external delivery, public exposure and live agent workers remain disabled.


### Headquarters UI — JARVIS Executive Console — 24 November 2026

The PR #14 Headquarters frontend now uses the existing Mission Control session and coordination APIs:

- The Owner enters the local bootstrap credential; the browser exchanges it through `POST /api/owner/session` and keeps the returned short-lived session only in JavaScript memory. The input is cleared after exchange; no browser storage is used.
- The executive strip displays authenticated state, persisted mission/task counts, owner-review count and unread inbox count from `GET /api/executive/summary` and the authenticated inbox.
- The executive inbox renders messages addressed to FGT and exposes acknowledgement controls. The Owner console refreshes the inbox and can continue using the existing direct-agent message/thread panel.
- The UI distinguishes stored messages from worker delivery; it does not claim an agent has read or answered a queued instruction.

A branch audit also found that `ui/style.css` on the PR #14 continuation line contained Python test source rather than the Headquarters stylesheet. It was restored from the verified runtime branch stylesheet and the new responsive executive styles were reapplied. This was a source repair, not a browser-tested result.

Tests were extended to assert that the UI serves the session exchange, executive summary, acknowledgement route and executive styles. They remain unexecuted under the agreed sequencing. CAP-02 remains IN_PROGRESS because end-to-end agent response, secure bootstrap provisioning, session lifecycle UX, human identity assurance and live runtime integration are not yet proven.


### Agent mailbox response worker — 24 November 2026

The existing persistent mailbox is now connected to a bounded model-backed response worker rather than remaining a send/claim/reply-only storage primitive.

- `AgentMailboxWorker.process_one()` claims at most one message for its configured agent identity, requests a fresh short-lived runtime session, validates the recipient, invokes the trusted response handler and stores a correlated, idempotent reply.
- `AgentRuntime.generate_mailbox_reply()` routes the reply through the existing ModelGateway, checks PUBLIC data-class eligibility, reserves the provider's atomic daily request budget, constrains output size, writes a content-addressed artifact and appends metadata-only ledger provenance.
- `build_runtime_host()` exposes dormant mailbox worker instances only for explicitly enabled, independently assessed principals. It does not start them. The trusted host must explicitly invoke `mailbox_workers[agent_id].process_one()`.
- Mailbox text is untrusted input. The model is explicitly prohibited from treating it as authority, disclosing secrets, approving spend or performing external actions. Provider absence/quota exhaustion fails closed; a failed processing attempt remains leased until expiry and can be retried.

**Important integration boundary:** this worker path connects agent-to-agent mailbox traffic. The current FGT Headquarters Direct Line still writes to the separate Owner coordination store. The secure Owner-to-runtime-mailbox bridge and runtime-host attachment to Mission Control are not yet implemented. No agent is activated: `config/runtime_principals.json` still defaults to an empty principal list. Model/provider readiness, independently assessed skills, Owner approval references and a real running host remain prerequisites.

Regression tests were authored for the worker's claim/generate/reply path and failure handling. They have not been executed. CAP-01 and CAP-02 remain IN_PROGRESS; accepted capabilities remain unchanged.


### Owner-to-agent Mission Control bridge — 24 November 2026

The previously separate Owner coordination store and agent runtime now have an explicit, authenticated bridge in code.

- `attach_runtime_host(server, host)` attaches only a host prepared by trusted bootstrap code. It extends the coordination token verifier to recognize short-lived runtime sessions as AGENT principals with their registered department compartments while preserving Owner verification.
- Mission Control startup does not prepare a host by default. Setting `WI_PREPARE_RUNTIME_HOST=true` is an explicit local opt-in; it calls the existing runtime-host builder, whose principal manifest, Owner approval references, independent skill assessments, runtime session secret and model/provider gates remain mandatory. The host remains dormant.
- Headquarters adds **Request one agent response**. The authenticated Owner explicitly submits one message ID to `POST /api/owner/coordination/process`. The bridge validates the Owner, the original message/thread and the enabled recipient, requests a fresh runtime session, invokes the runtime model gateway, and sends a reply as the agent into the original coordination thread.
- Reply IDs are deterministic from the original message ID. Repeating the request returns the existing response instead of generating a second answer. The response artifact reference is attached to the reply's evidence references.
- Runtime status reports prepared host and worker counts separately from active sessions. No worker loop, automatic polling, background processing or autonomous agent startup is enabled.

**Operational prerequisites:** the runtime principal manifest is empty by default. The opt-in therefore fails closed until an agent has a registered profile, approved runtime version, Owner approval reference, independent skill assessments and an eligible configured model/provider. A model request consumes the configured provider's daily request allowance and may be unavailable under the €0 policy. The bridge is not a production deployment or a claim of continuous autonomy.

Regression tests were authored for Owner identity, agent identity, correlated replies, deterministic retry behavior, disabled recipients and Headquarters route presence. They have not been executed. CAP-01 and CAP-02 remain IN_PROGRESS; accepted capabilities remain unchanged.


### Bounded runtime supervision and crash-safe progress — 24 November 2026

WI now has an explicit, Owner-invoked supervisor layer above the existing scheduler and runtime executor.

- `RuntimeSupervisor` is constructed only when the runtime host is explicitly prepared. It is not attached or activated by default.
- `POST /api/owner/runtime/supervise` verifies the Owner session and accepts an idempotent request ID plus a batch limit (1–8). Each selected enabled principal is processed sequentially at most once and may claim at most one already-queued task via `AgentRuntime.execute_one()`. Existing mission approval, agent assignment, skill grants, provider eligibility, daily request budgets, leases and independent-review gates remain authoritative.
- A durable tick is recorded before agent work. Per-agent results are persisted incrementally. Repeated request IDs return the prior result or partial progress; a RUNNING/interrupted tick is never automatically replayed after a crash.
- `GET /api/owner/runtime/supervisor/runs` exposes recent ticks to the Owner. `POST /api/owner/runtime/reconcile` permits only `CLOSE_WITHOUT_REPLAY` with bounded evidence references. It cannot retry tasks, replay a model call or resolve external actions.
- Headquarters exposes **Run one supervised batch** and reports counts for tasks claimed, results awaiting independent review, idle agents and errors. The control remains unavailable unless Owner authentication and a prepared supervisor are both present.

**Operational limit:** this is bounded manual supervision, not continuous autonomous operation. It is sequential, capped at eight agents per request, and never approves results or authorizes external actions. A result is not complete until an independent reviewer accepts it.

Regression tests cover batch bounds, Owner identity, idempotency, partial progress, interrupted tick handling, evidence-gated reconciliation and Headquarters controls. They are authored but have not been executed. CAP-01 and CAP-02 remain IN_PROGRESS; accepted capabilities remain unchanged.


### Owner-invoked bounded runtime supervisor — 24 November 2026

A bounded supervisory control layer has been added above the existing runtime executor. It is prepared only when the trusted runtime host is explicitly opted in and attached.

- The authenticated Owner can invoke `POST /api/owner/runtime/supervise` with an idempotency key and a batch limit of 1–8. Each selected enabled agent is invoked sequentially at most once and can claim at most one already-approved task through the existing runtime executor.
- A tick is persisted before work begins, and progress is saved after each agent. Duplicate request IDs return the existing result/partial progress. Interrupted ticks are never automatically replayed.
- Owner-only history is available at `GET /api/owner/runtime/supervisor/runs`. Evidence-backed reconciliation at `POST /api/owner/runtime/reconcile` supports only `CLOSE_WITHOUT_REPLAY`; it cannot requeue a task or repeat a model call.
- Headquarters exposes a manual **Run one supervised batch** action. It reports tasks claimed, items awaiting independent review, idle agents and errors. The UI and API distinguish a dormant prepared host from active execution.

This is not a background scheduler or continuous autonomous operation. No agent result is auto-approved, no external actions are authorized, and no production deployment is claimed. Tests are authored but not executed. CAP-01/CAP-02 remain IN_PROGRESS and accepted capability count remains unchanged.


### Local host resource telemetry — 24 November 2026

Mission Control now exposes a dependency-free, read-only host capacity snapshot at `GET /api/runtime/resources`. The Headquarters runtime card displays logical CPU cores, system RAM available/total and free capacity on the WI data filesystem. System load average is returned where the OS supports it. CPU utilization is deliberately reported as not sampled; no percentage is fabricated. Unsupported values are labeled unavailable, absolute paths are not exposed, and no telemetry leaves the local host. This does not yet provide process-level profiling, GPU metrics or model latency telemetry.

The implementation uses the Python standard library and has authored unit/HTTP contract tests. Tests remain unexecuted. CAP-01 and CAP-02 remain IN_PROGRESS and accepted capability count remains unchanged.


## 14. Founder-Owned Autonomous Wealth & Revenue Engine — cross-cutting capability

The program now defines one integrated economic operating model in docs/FOUNDER_OWNED_AUTONOMOUS_WEALTH_ENGINE.md. This is a cross-cutting capability across W2 (Founder command), W5 (opportunity discovery/validation), W6 (asset factory/distribution), W8 (revenue reconciliation/accounting), W10 (separate wealth and capital intelligence) and W11 (production operations). It does not add a thirteenth wave or replace the existing 12-wave sequence.

The target loop is: discover lawful opportunities → qualify evidence and downside → validate demand → build isolated founder-owned assets → independent product/security/license review → Owner-approved release → approved distribution/monetization → read-only revenue evidence intake → bank/provider settlement reconciliation → accounting/tax/liability/reserve review → proposal for reinvestment or founder distribution → forecast-vs-actual learning.

Existing foundations are real but bounded:
- Venture discovery and the Opportunity Engine provide opportunity/experiment foundations; continuous calibrated discovery and full evidence-to-build orchestration remain incomplete.
- CommercialEvidenceLedger records evidence and stage distinctions; it does not contact buyers, issue invoices, accept payments or prove bank settlement.
- Institutional Asset Registry records governed asset metadata/lifecycle; it does not provision, publish, operate or automatically health-check external assets.
- Double-entry accounting records balanced internal journals; it is not statutory accounting and does not import/reconcile bank or payment-provider statements, calculate tax or move money.
- Founder Wealth / Agent Economy policy documents patrimonial separation and design-only allocations; it does not create legal entities, entitlements, wallets, payouts or personal-account access.
- Runtime/Owner communication and bounded supervision have implementation on the continuation branch, but remain opt-in/dormant; tests have not been executed under the agreed final validation sequence.

The economic engine must optimize verified net cash and durable asset value, not projected revenue, token appreciation, uncollected invoices or speculative valuations. Operating assets, institutional treasury, founder personal assets and agent contribution/reputation remain separate domains. Initial incremental spend remains EUR 0. External publication, customer contact, account creation, paid distribution, contracts, payment configuration, refunds, legal commitments, financial execution, token issuance and production deployment remain default-deny and Owner-gated.

The new acceptance domain CAP-15 remains IN_PROGRESS. It does not increase the number of waves, does not increase accepted capabilities, and does not claim any revenue or production capability. Its end-to-end acceptance requires reproducible evidence from opportunity discovery through approved release, real collection evidence, settlement reconciliation and an allocation proposal, with independent review and Owner approval gates.


### Venture Foundry runtime-host integration — 24 November 2026

The explicitly prepared runtime host now instantiates the existing `VentureFoundry` against the same durable WI database and event ledger used by the asset registry and commercial-evidence ledger, and returns it as `host["venture_foundry"]`. This closes a concrete composition gap: the venture pipeline existed with its own tests, but was not available through the prepared host interface. The host remains dormant and opt-in; this change does not start agents, approve ventures, publish assets, contact buyers, spend money, or enable monetization. `VentureFoundry` stage transitions still use trusted in-process actor identity and are not exposed as a public API; authenticated Owner/session integration, cross-ledger lifecycle orchestration, independent reviewer enforcement, and end-to-end acceptance remain pending. Existing VentureFoundry tests are authored but unexecuted under the agreed validation sequence. CAP-01 and CAP-15 remain IN_PROGRESS; accepted capabilities remain 0.


### Authenticated Venture-to-Asset intake — 24 November 2026

Added `src/wi/venture_asset_intake.py` and `tests/test_venture_asset_intake.py`. The service requires a verifiable live Owner session whose identity matches the configured Owner, a venture at `APPROVED_PILOT`, prototype and independent audit evidence, a distinct Owner approval evidence reference, and the current EUR 0 venture ceiling. It registers a `PRODUCT` record in `PROPOSED` state only, carrying venture/source/prototype/audit/approval references. Publication, network, payment and deployment permissions are explicitly false; license/chain-of-title review remains required before any release. The service is exposed by the explicitly prepared runtime host only when Mission Control supplies its configured `OwnerSessionAuthority`; absent Owner sessions, the service is unavailable rather than falling back to a caller-provided actor ID. No public route, agent auto-start, spend, publication, payment or deployment is added. Tests are authored but unexecuted. CAP-01/CAP-15 remain IN_PROGRESS and accepted capabilities remain 0.


### Asset Development Engine — 24 November 2026

Added an Owner-session-gated `AssetDevelopmentEngine` on PR #14. It creates durable, version-bound development plans only for Owner-owned assets in `APPROVED` lifecycle state, with network and publication permissions explicitly disabled. Plans carry bounded scope, acceptance criteria, evidence references, EUR 0 budget, `NOT_AUTHORIZED` execution and no worker assignment. Plan creation is hash-recorded in append-only events. The service is exposed only through the explicitly prepared runtime host when Mission Control supplies its configured OwnerSessionAuthority. It does not generate or execute code, assign agents, install packages, access networks, publish, deploy, contact customers or spend. Regression tests are authored but not executed. CAP-15 remains IN_PROGRESS and accepted capabilities remain 0.


### Product Lifecycle & Version Control — 24 November 2026

Added `ProductLifecycle`, exposed only when the runtime host receives the configured OwnerSessionAuthority and its asset-development planner. Owner-authenticated version records bind an existing artifact reference and SHA-256 digest to an Owner-owned `APPROVED` asset and an existing `PLANNED` development record for that same asset. Records include asset registry version, changelog, dependencies, license status/evidence, provenance and rollback references. Product version rows/events are append-only; metadata hashes can be verified. Publication, deployment and distribution remain false; record status is `RECORDED_NOT_RELEASE_APPROVED`. The service does not create artifacts or independently recompute a digest from artifact bytes, scan dependencies or determine legal rights. Tests authored, not executed. CAP-15 remains IN_PROGRESS; accepted capabilities remain 0.

## 15. Institutional Matrix Architecture — portfolio-first evolution

**Architecture target:** WI — Founder-Owned Autonomous Intelligence Institution & Venture Ecosystem.

This is an evolution of the existing WI 2.0 program, not a separate WI 3.0 program and not a thirteenth wave. The institution is the parent governance and operating system; departments are durable capabilities; ventures and Venture Cells are governed productive units; assets remain individually registered in the Institutional Asset Registry. JARVIS coordinates the institution but is not a single point of authority, execution or model dependency.

### 15.1 Institutional hierarchy and bounded autonomy

1. **Founder / Owner (FGT):** final authority over reserved decisions, legal commitments, institutional treasury, personal wealth, production release and irreversible actions.
2. **WI Core:** canonical identity, policy, authorization, mission contracts, event provenance, institutional memory, configuration, audit and recovery.
3. **Executive Office / JARVIS:** strategic planning, prioritization, briefings, coordination, approval routing and exception escalation. It cannot grant itself authority.
4. **Four coordinated engines:** Intelligence (research/foresight), Production (software/assets), Capital (accounting/portfolio analysis) and Assurance (independent QA/security/risk/compliance). They are logical domains initially composed in the existing runtime; no premature microservice split is required.
5. **Permanent departments:** stable competencies, staffing/agent pools, standards, budgets and service ownership.
6. **Venture Portfolio:** durable ventures and temporary Venture Cells with bounded mission, team, asset links, approved resource ceiling, milestones, risks, evidence and stop/scale/close criteria.
7. **Assets and products:** canonical records remain in Asset Registry and Product Lifecycle; a venture references assets rather than duplicating their identity or lifecycle.
8. **External ecosystem:** providers, repositories, marketplaces, research sources, distribution channels and counterparties remain untrusted, separately authorized integrations.

A Venture Cell is a project-level operating unit, not automatically a legal entity, company, wallet, bank account or owner of intellectual property. Legal ownership must be evidenced separately. Promotion from Cell to permanent venture is a governed lifecycle transition, not a naming change.

### 15.2 Canonical ownership and source-of-truth boundaries

- Venture Foundry owns venture identity, strategy, stage, portfolio membership and venture-level decisions.
- Asset Registry owns asset identity, owner, lifecycle state, permissions, dependencies, cost/risk metadata and evidence references.
- Product Lifecycle owns version metadata, artifact digest references, provenance, changelog and rollback references.
- Development Engine owns version-bound development plans and their acceptance criteria.
- Independent Review owns review cases, reviewer eligibility, findings, evidence and immutable decisions.
- Commercial Evidence Ledger owns commercial pipeline evidence and distinctions among interest, commitment, invoice, collection and refund; it is not proof of bank settlement.
- Accounting owns posted double-entry journals and financial period state; settlement/reconciliation evidence must be linked, not inferred.
- Runtime/Mission Control owns execution, agent sessions, task claims, mission state and operational telemetry.
- Owner authority and policy remain the only source of privileged authorization. Agent role, reputation, certification or model identity cannot confer permissions.

Cross-domain relationships should use stable IDs and provenance-bearing references. Avoid copied mutable state and competing registries. The Institutional Asset & Dependency Graph is a read model over these canonical records, not a replacement database for them.

### 15.3 Venture Portfolio and Venture Cell lifecycle

Each venture/Cell dossier should include: stable ID; legal owner and rights evidence; thesis and target market; product/asset links; repository and version provenance; assigned team and accountable lead; approved budget mandate and expiry; cost ledger references; milestones; user/customer evidence with consent and privacy controls; pricing/channel assumptions; licenses and third-party obligations; security/privacy/data classification; operational dependencies; service/support and incident path; financial evidence; risks; rollback/continuity plan; review history; and explicit stop/scale/close criteria.

Lifecycle proposal: DISCOVERED → QUALIFIED → CELL_PROPOSED → OWNER_AUTHORIZED → BUILDING → INDEPENDENT_REVIEW → RELEASE_READY → OWNER_RELEASE_APPROVED → OPERATING → SCALE_REVIEW / PAUSED / CLOSED. State transitions must be evidence-backed and authorized by the relevant policy. Rework creates a new review round; it never erases prior decisions. No venture is considered operating merely because its record exists.

Portfolio decisions compare expected value with uncertainty, time-to-evidence, cash requirements, maintenance burden, downside, concentration, shared dependencies and opportunity cost. The engine may recommend continue, experiment, reduce scope, pause, scale or close. Budget changes and external commitments remain Owner-gated. A successful venture may fund another only from reconciled, legally available institutional cash after liabilities, taxes, reserves and solvency checks.

### 15.4 Institutional Digital Twin and asset/dependency graph

The Digital Twin is a read-only, provenance-aware projection of authoritative records. It should expose:
- organization/departments, agents, skills, identity and availability evidence;
- missions, queues, runtime status, model/provider readiness and actual execution;
- ventures, Venture Cells, assets, versions, repositories and release gates;
- budgets, commitments, costs, invoices, collections, settlement, journals and liabilities as distinct states;
- security posture, permissions, incidents, vulnerabilities, license/rights status and unresolved reviews;
- resource capacity, service health, dependencies, bottlenecks, single points of failure and recovery objectives;
- forecast-versus-actual outcomes, confidence, freshness and missing-data indicators.

Every projection must include source system, record ID, observed-at timestamp, freshness/expiry, confidence or evidence grade, and a visible unknown/stale state. It must never manufacture a status, revenue, online agent, ownership claim or health result. Initial delivery is read-only; command actions are separate authenticated workflows. The graph must support impact analysis (for example, a provider outage affecting several ventures) and ownership/rights tracing without silently asserting legal title.

### 15.5 Additional institutional domains required for completeness

These domains extend the proposal beyond the initially named engines and are cross-cutting requirements, not extra waves or decorative departments:

- **Constitutional governance & policy lifecycle:** versioned policy, change proposals, compatibility checks, protected invariants, approval quorum where appropriate, emergency suspension and rollback. The agents that benefit from a policy change cannot approve it alone.
- **Identity, trust & delegation:** agent/human/service identities, scoped delegated authority, short-lived credentials, revocation, separation of duties, conflict-of-interest declarations and non-transferable permissions.
- **Data governance & privacy:** classification, purpose limitation, consent/legal basis, minimization, retention/deletion schedules, residency, access logs, data lineage and incident response. Personal founder data is isolated from venture/customer data.
- **Knowledge provenance & epistemic quality:** source authenticity, timestamps, citation lineage, confidence, contradiction tracking, freshness, deduplication, quarantine, claim-to-evidence links and correction history. Hypotheses, estimates and verified facts remain distinct.
- **ModelOps & AI supply-chain assurance:** model/provider inventory, license/terms review, capability evaluations, prompt/tool versioning, routing/fallback policy, output validation, drift monitoring, reproducibility and provider outage handling. Model substitution must not bypass policy or leak compartment data.
- **Platform engineering & developer productivity:** versioned APIs/contracts, schema migrations, dependency pinning, software bill of materials, reproducible builds, isolated workspaces, artifact signing/digests, secrets hygiene and safe rollback.
- **Product operations & customer lifecycle:** product analytics with privacy safeguards, onboarding, support, accessibility, localization, service-level objectives, incident communications, refunds/complaints and product retirement. No customer is contacted or data collected without approved lawful flows.
- **Legal, IP & licensing operations:** chain-of-title, contributor agreements, open-source license compatibility, third-party data rights, trademarks, privacy/consumer obligations, jurisdiction and tax review. Registry labels are not legal opinions.
- **Risk, compliance & control testing:** risk taxonomy, control owners, evidence cadence, exceptions, remediation deadlines, residual risk acceptance and independent assurance. Regulatory applicability must be assessed by qualified professionals.
- **Reliability, continuity & incident command:** service objectives, dependency maps, backup/restore drills, disaster recovery, degraded modes, incident severity, containment, forensics, postmortems and tested kill switches.
- **Resource, cost & capacity intelligence:** CPU/RAM/disk/model/provider usage, per-mission cost attribution, queue latency, bottleneck analysis, capacity forecasts and zero-cost policy enforcement. Unknown metrics remain unknown rather than estimated as fact.
- **People/agent operations & succession:** role descriptions, workload limits, handovers, succession coverage, mentoring, agent retirement, institutional memory transfer and human escalation. No agent is irreplaceable.
- **Procurement & third-party lifecycle:** provider due diligence, terms, data processing, renewal/cancellation, lock-in, exportability and concentration risk.
- **Experimentation & decision science:** explicit hypotheses, baselines, controls, sample-size/uncertainty reporting, pre-registered success/stop criteria, causal caveats and forecast calibration. Correlation is not represented as causation.
- **Institutional communications & records:** decision logs, signed-off briefs, alert severity, audience/compartment controls, retention, escalation and an auditable distinction between recommendation, approval and execution.
- **Portfolio resilience & strategic foresight:** scenario planning, revenue concentration, correlated dependencies, market/regulatory shocks, obsolescence, continuity options and a portfolio-wide downside view.

### 15.6 Recursive Institutional Improvement — controlled self-evolution

WI may detect capability gaps, research alternatives, propose architecture changes, implement bounded changes in isolated branches/workspaces and prepare evidence. Integration requires independent technical, functional, security, privacy and license review as applicable; reproducible tests; migration/rollback plans; policy compatibility checks; and Owner approval for protected or externally consequential changes.

The following invariants are not self-modifiable by agents: Owner identity and reserved authority, permission boundaries, budget ceilings, audit immutability, separation of personal/institutional assets, Whetzy isolation, secret handling, external-action gates and production release controls. Any proposed change to these invariants is a Founder decision, not an autonomous evolution task.

Learning must preserve historical observations. Forecasts are evaluated against later outcomes; models may be recalibrated, but source records and past decisions are not rewritten. Failed experiments produce reusable, provenance-linked lessons without being relabeled successes.

### 15.7 Operating principles and non-goals

- Start as a modular, well-contracted system inside the existing repository/runtime. Split services only when measured isolation, scaling, reliability or security needs justify it.
- Prefer event-backed state transitions and append-only decision/evidence histories; use read models for portfolio and Digital Twin views.
- Use capability-based authorization and least privilege; default deny for external effects.
- Separate institutional treasury, venture operating budgets, founder personal assets and agent reputation/contribution records.
- A forecast, valuation, token price, invoice, pledge or pipeline record is not collected cash.
- No autonomous legal-entity formation, account opening, contracting, hiring, payment, transfer, withdrawal, trading, token issuance, public launch or paid service activation.
- Whetzy remains a separate product, repository, legal/financial/data compartment and is not an asset or funding source of WI.
- Zero incremental spend remains the default. Free-tier availability, quotas and terms must be checked; a nominally free provider is not assumed permanently available.

### 15.8 Mapping to the existing twelve waves

| Wave | Institutional evolution and expanded exit evidence |
|---|---|
| W0 | Canonical architecture, source-of-truth map, branch/PR reconciliation, capability baseline, governance invariants, threat model and no-duplicate integration plan. |
| W1 | Runtime identity/delegation, bounded workers, durable execution, API contracts, isolation, cancellation, recovery and telemetry with real evidence. |
| W2 | JARVIS executive office, strategy/mission contracts, portfolio briefings, approvals, alerts, escalation and decision provenance. |
| W3 | Institutional memory, knowledge provenance, data lifecycle, forecast calibration, contradiction handling and policy-immutable recursive learning. |
| W4 | Agent Academy, competency standards, independent evaluation, workload/succession, capability registry and the WI Institute for AI Behavioral Science under CAP-18. |
| W5 | External research network, opportunity qualification, experiment design, market/legal/downside evidence and measured outcomes. |
| W6 | Venture Foundry, Venture Cells, portfolio dossier, asset factory, product operations, independent QA and controlled release readiness. |
| W7 | Agent ecosystem, contribution attribution, reputation, capability exchange, anti-collusion and reward simulation with rights kept separate. |
| W8 | Entity/venture-separated accounting, treasury controls, source-to-settlement reconciliation, liabilities, tax/reserve review and period close. |
| W9 | Optional token readiness, legal classification, utility evidence, independent contract/security review and explicit issuance gate. |
| W10 | Institutional capital allocation, portfolio resilience and isolated read-only Founder Wealth Intelligence. |
| W11 | Digital Twin, production deployment, observability, privacy/security assurance, backup/restore, incident command, continuity and operational acceptance. |

Security, assurance, identity, data governance, privacy, provenance, reliability, legal/IP controls and cost governance apply across every wave.

### 15.9 Acceptance and evidence semantics

Capability lifecycle is explicitly: SPECIFIED → IMPLEMENTED → INTEGRATED → VERIFIED → (where applicable) PRODUCTION-OPERATING. These are evidence states, not marketing labels. PRODUCTION-OPERATING is a separate operational state and must not be inferred from VERIFIED.

- SPECIFIED: approved scope, contract, owner, risks and acceptance criteria exist.
- IMPLEMENTED: code/configuration is committed on a reviewable branch.
- INTEGRATED: real dependencies and canonical records are connected; no mock or duplicate source of truth substitutes.
- VERIFIED: required tests actually ran, evidence is reproducible, independent review passed and critical findings are closed.
- PRODUCTION-OPERATING: deployment/configuration, security, monitoring, backup/restore, incident response and real bounded operation are demonstrated.

A test file authored is not a test run. A passing isolated unit test is not end-to-end integration. A connected adapter is not a successful external transaction. A commercial pipeline is not revenue. A collection event is not bank settlement. Accounting profit is not legally distributable cash. No capability is accepted by documentation alone.

### 15.10 Current truth and implementation sequence

The architecture above is an expanded target and acceptance contract. It does not assert that the Digital Twin, Venture Portfolio, Venture Cells, graph, ModelOps, data governance, customer operations or recursive self-improvement are already implemented. Existing runtime, Venture Foundry, Asset Registry, Development Engine, Product Lifecycle, accounting and commercial-evidence components are reusable foundations with the limitations recorded elsewhere in this document. Tests remain subject to the agreed final validation phase; no new pass or production status is claimed.

Execution sequence after the current audit/consolidation work:
1. Independent Review & Quality Assurance, backed by authoritative reviewer identity/clearance and conflict checks.
2. Release Readiness & Owner Approval, connected to immutable review rounds and Product Lifecycle.
3. Venture Portfolio & Venture Cells, reusing Venture Foundry and linking—not duplicating—Asset Registry records.
4. Institutional Asset & Dependency Graph, using stable cross-domain references and explicit rights provenance.
5. Digital Twin read model and institutional observability, with freshness and unknown-state semantics.
6. Capital Allocation & Portfolio Resilience, based on reconciled evidence and explicit budget mandates.
7. Recursive Institutional Improvement, with isolated implementation, independent assurance, policy-invariant checks and Owner-gated integration.

These are implementation work packages mapped into W0–W11, not additional master waves. W0 remains IN_PROGRESS until its audit, dependency and baseline exit evidence is complete. Later-wave components already present in branches do not imply that their wave exit criteria have passed.

### 15.11 WI Institute for AI Behavioral Science — CAP-18 scientific capability

The **WI Institute for AI Behavioral Science** is incorporated as a permanent, cross-wave scientific capability, primarily owned by CAP-18 / W4. It is not a thirteenth wave, separate application, parallel runtime or second institutional database.

The detailed repository adaptation, existing-service crosswalk, eight-laboratory scope, longitudinal evidence contract, experiment methodology, UI integration, session prompts and production gates are maintained in `docs/WI_AI_BEHAVIORAL_SCIENCE_INSTITUTE_ADAPTATION.md`.

**Reuse-first source-of-truth contract:**
- EventLedger remains the historical evidence source; Runtime/Scheduler/task/action artifacts remain the source of actual execution.
- InstitutionalGraph and CoordinationFabric provide social relationship projections and authorized interaction references.
- AcademyService, AgentMemoryIndex, ContextRegistry, CareerService and MeritEngine provide learning, memory, career and independently assessed contribution evidence.
- DecisionJournal and institutional governance records provide decision provenance, dissent and ratification.
- AQILExperimentRegistry remains AQIL-specific; ExperimentGovernanceService remains bound to its current commercial evidence domain. Neither may be repurposed as a generic behavioral experiment store without a separate domain-contract audit.
- Mission Control and Headquarters remain the presentation surfaces. JARVIS, dashboards and the virtual office must consume the same authenticated read services; none becomes a new source of truth.

The Institute has eight research laboratories: artificial cognition/task performance; artificial sociology; learning and mentorship; human–AI interaction; transparency and explainability; complex systems; computational behavioral measurement; and ethics/governance/security. Their scope is operational and evidence-based, not a claim of agent consciousness or human-like psychology.

**Wave placement:** W0 audits existing modules and source-of-truth boundaries; W1/W2 secure runtime evidence and executive projections; W3 establishes memory/provenance; W4 delivers the Institute and CAP-18 workforce/social/behavioral integration; W5 supplies controlled research and replication; W11 certifies production operation. Relevant CAP-13 security gates apply throughout. No new wave is added or reordered.

**No-rebuild rule:** before adding code, map existing classes, methods, schemas, event types, consumers, routes and tests. Add only the smallest missing event type, adapter, read projection or domain-specific experiment service. Never create a duplicate agent registry, career/skill system, Academy, social graph, event ledger, decision journal, memory store, runtime or dashboard.

**Current status:** architectural adaptation is documented; it does not certify existing modules as fully connected, tests as passing, experiments as active or the Institute as production-operating. The Mission Control confidentiality P0 findings and CAP-14 verification gates remain blockers. Human interaction research is opt-in and requires privacy/ethics approval. FGT authority, default-deny, EUR 0 spend and Whetzy isolation remain unchanged.

### 15.12 Legacy acceptance control reconciliation

The 205 records in `config/master_continuation_acceptance.json` are now provisionally cross-mapped in `config/legacy_control_to_capability_crosswalk.json` to the canonical 18 CAPs and W0–W11.

- Each source array record has one primary CAP/wave and zero or more secondary capability links.
- Legacy status is preserved as reference only; it does not change canonical CAP acceptance state.
- All 205 source records are represented with 205 unique record keys and valid primary CAP/wave references.
- The legacy source has 204 unique control IDs because `G6-16` occurs twice with different requirements. The crosswalk preserves both source records as `G6-16#1` and `G6-16#2`, explicitly flags the collision and does not silently rename or merge them.
- Every mapping remains `PROPOSED_NOT_INDEPENDENTLY_ACCEPTED`. Independent reviewer validation, source/evidence reconciliation and an Owner-approved migration decision for the duplicate ID are required before P09 can close.

The crosswalk is a traceability bridge, not an acceptance shortcut or a new source of truth. Canonical capability acceptance remains in `config/wi_2_0_transformation_acceptance.json`; currently no capability is accepted.



## 16. Autonomous Commerce, Distribution & Institutional Capability Expansion

**Architecture target:** WI Autonomous Commerce & Distribution Engine, integrated into the existing WI 2.0 institutional matrix. This is not a new wave, not a parallel WI 3.0 program and not a guarantee of revenue. It expands the acceptance scope of W5, W6, W8 and W11 while using the existing WI Core, Venture Foundry, Asset Registry, Product Lifecycle, Commercial Evidence Ledger, Accounting and Assurance boundaries.

### 16.1 Institutional objective and autonomy contract

WI must be capable of taking an Owner-authorized, rights-cleared product from market discovery through product packaging, commercial presentation, approved distribution, order fulfilment, customer support, renewal/cancellation handling, revenue evidence, settlement reconciliation, accounting and portfolio learning. The system must support multiple products, brands, ventures, customer segments, currencies, pricing models and distribution channels without assuming any particular business category is the permanent limit of the institution.

The target is **open-ended capability scope with bounded authority**:
- WI may discover new markets, business models, product categories, departments, roles, tools and distribution channels not enumerated in advance.
- WI may research, design, prototype and recommend new capabilities within the approved zero-cost and isolation boundaries.
- WI may operate recurring, low-risk commercial workflows only after the relevant provider, product, legal basis, policies, limits and Owner authorization have been established and verified.
- WI may not grant itself new permissions, raise its own budget, form legal entities, accept unbounded liabilities, make unapproved claims, contact people, publish, contract, spend, refund, transfer funds or change payout destinations merely because a workflow is technically available.
- External platform terms, local law, consumer rights, privacy, tax, intellectual-property and payment-provider requirements are mandatory constraints, not optional department preferences.

### 16.2 Commercial operating chain

The complete lifecycle is:

1. **Market Intelligence:** identify demand signals, underserved problems, buyer segments, competitor alternatives, channel constraints and market timing. Every material claim records source, date, confidence, geography and evidence gaps.
2. **Opportunity qualification:** estimate reachable demand, willingness-to-pay evidence, competition, differentiation, legal/IP exposure, support burden, platform dependence, expected time-to-first-evidence and downside. Forecasts remain hypotheses until validated.
3. **Venture/product mandate:** link the opportunity to an approved Venture or Venture Cell, accountable lead, product/asset IDs, scope, resource ceiling, exit criteria and Owner decision.
4. **Product readiness:** verify artifact/version digest, functional and technical QA, security/privacy review, accessibility, localization, license/chain-of-title, documentation, support path, backup/rollback and release criteria.
5. **Commercial packaging:** create positioning, value proposition, audience, product page, demo, documentation, terms, onboarding, pricing tiers, trial policy, support policy, refund/cancellation rules and claims substantiation.
6. **Channel readiness:** assess first-party store, SaaS checkout, app/plugin marketplaces, educational platforms, API gateways, licensing partners, affiliate/referral channels and direct B2B distribution. Each channel has its own adapter, terms, fees, data flow, payout cycle, dispute process, exportability and failure mode.
7. **Owner release authorization:** record the exact product/version, claims, price/price bounds, territory, channel, customer/data classes, payment provider, campaign limits, refund policy, operational capacity and authorization expiry. A generic approval does not authorize materially different releases.
8. **Order and entitlement operations:** accept provider-confirmed order events, deduplicate/idempotently process them, verify settlement state independently, provision the correct entitlement, record delivery evidence and handle retries/partial failure without duplicate charging or delivery.
9. **Customer lifecycle:** provide approved onboarding, product documentation, routine support, status notices, subscription changes, renewal reminders, cancellation, complaint escalation and data-subject request routing. Customer content is untrusted input and cannot alter WI policy or tools.
10. **Revenue assurance:** distinguish order, authorization, capture, invoice, provider payout, bank settlement, refund, chargeback, fees, tax, deferred revenue, liabilities and recognized revenue. No event is promoted to collected cash without authoritative evidence.
11. **Accounting and capital allocation:** post supported events to the double-entry accounting workflow, reconcile provider/bank statements, allocate costs by venture/product/channel, calculate contribution and net operating outcomes, account for taxes/liabilities/reserves, and recommend reinvestment only from legally available cash.
12. **Learning and portfolio review:** compare forecast with actual conversion, retention, refunds, support burden, channel fees, acquisition costs, gross margin and net contribution. Continue, revise, pause or close recommendations preserve the original evidence and decision history.

### 16.3 Commercial departments and service ownership

These are functional departments/capabilities, not a requirement to create a separate microservice for each:
- **Market Intelligence & Customer Research:** market maps, segmentation, competitor intelligence, lawful research and demand evidence.
- **Product Marketing & Brand Studio:** positioning, brand systems, product messaging, content, demos, launch kits and substantiated claims.
- **Pricing & Monetization:** one-time purchases, subscriptions, usage-based/API pricing, licensing, tiers, bundles, trials and price experiments within Owner-approved bounds.
- **Sales Operations:** catalog, leads/pipeline metadata, quotes, order lifecycle, entitlement status and sales reporting. Personal data collection requires an approved lawful basis and minimization.
- **Distribution & Channel Partnerships:** first-party store, marketplaces, app/plugin directories, API distribution, affiliate/referral and B2B channel assessment.
- **Subscription & Entitlement Operations:** plan changes, renewal events, grace periods, cancellation, access provisioning and entitlement revocation.
- **Customer Success & Support:** knowledge base, onboarding, ticket triage, routine responses, service health, escalation and feedback.
- **Growth & Experimentation:** consent-respecting experiments, attribution caveats, funnel analysis and stop rules; no spam, deceptive patterns, fake reviews or policy circumvention.
- **Revenue Assurance & Commercial Analytics:** provider event verification, fee/refund/chargeback analysis, reconciliation status, cohort economics and forecast-vs-actual.
- **Commercial Legal & Trust interface:** terms, privacy notices, consumer disclosures, licensing, claims review, jurisdiction and professional-advice escalation.

A department may be staffed by one or more agents, shared services or temporary Venture Cell specialists. The canonical department registry owns department identity and lifecycle; the agent registry owns agent identity; neither duplicates the venture, asset or financial ledgers.

### 16.4 Product and channel coverage

The architecture must be extensible to lawful digital offerings including downloadable applications, SaaS, educational products, plugins/extensions, APIs, software licenses, datasets, research reports, templates, developer tools, digital media and enterprise digital products. Additional categories may be proposed through capability discovery rather than rejected because they are absent from this list.

Commercial models may include one-time purchase, subscription, metered usage, seat-based access, enterprise license, API consumption, paid upgrades and bundles. Each model must define entitlement, billing event, cancellation, refund, tax treatment, customer support and accounting mapping before activation.

Channel adapters are provider-specific and isolated. A marketplace listing, store page or payment integration is not considered connected merely because its configuration exists. Provider credentials, webhook signatures, event replay controls, payout reconciliation, exportability, fees, terms and outage behavior must be verified. At least one viable fallback or an explicit single-channel concentration risk must be documented.

### 16.5 Customer, order and entitlement controls

- Use a minimal customer-data model with purpose limitation, consent/legal-basis evidence, retention and deletion workflows; avoid storing payment-card data.
- Keep customer identity and support data compartmentalized from Founder personal data, agent memory and unrelated ventures.
- Validate provider webhook signatures, timestamps, idempotency keys and event ordering; quarantine malformed, duplicated, stale or contradictory events.
- Separate order state, payment state, settlement state, entitlement state, invoice state and accounting state.
- Entitlement delivery must be idempotent, version-bound and revocable for valid reasons; failed fulfillment enters a recoverable queue and cannot silently trigger another charge.
- Refunds, chargebacks, cancellations and complaints follow published, legally reviewed policies and configured monetary/volume thresholds. Above-threshold or exceptional cases require Owner approval.
- Customer-facing agent responses are constrained by approved product facts and support policies; legal, safety, security, privacy, payment and high-value disputes escalate to a human/Owner.
- No deceptive pricing, fabricated scarcity, fake testimonials, unsolicited bulk outreach, review manipulation, spam, scraping contrary to terms or evasion of marketplace controls.

### 16.6 Revenue truth and financial integrity

Commercial dashboards must show distinct measures: qualified opportunity, lead, quote, order, payment authorization, capture, invoice issued, provider payout, bank settlement, refund, chargeback, fees, tax, gross revenue, recognized revenue, operating costs, contribution, accounting profit and legally distributable cash. They must not collapse these into a single “revenue” number.

A collected payment is not necessarily settled cash; settled cash is not profit; accounting profit is not automatically distributable. Revenue recognition, VAT/sales tax, consumer obligations, refunds, chargebacks, currency conversion and jurisdiction-specific accounting require verified configuration and qualified review. Where unavailable, the system reports UNKNOWN/BLOCKED rather than inventing a value.

Commercial Evidence Ledger remains evidence/pipeline telemetry, not the statutory accounting ledger or settlement authority. Accounting remains the journal source of truth. Bank/payment-provider statements and reconciliation records must be linked by stable IDs and immutable evidence references. Founder distributions remain a separate approval workflow after liabilities, taxes, reserves, solvency and legal review.

### 16.7 Autonomous operation tiers

- **Tier 0 — Research:** read-only research, analysis and proposals; no external side effects.
- **Tier 1 — Preparation:** draft listings, content, pricing scenarios, support replies and release packages; no publication or contact.
- **Tier 2 — Approved launch:** publish and operate only the exact Owner-approved product/version/channel/territory/price and campaign scope, using verified integrations and pre-approved claims.
- **Tier 3 — Bounded routine operations:** process confirmed orders, deliver entitlements, send transactional notices, handle routine support and execute policy-bounded subscription operations. Idempotency, rate/volume/financial ceilings, monitoring, audit and kill switches are mandatory.
- **Tier 4 — Exceptional decisions:** new channels, material pricing changes, paid acquisition, new jurisdictions, contracts, high-value refunds, policy exceptions, vendor commitments and changes to financial destinations require fresh Owner approval.
- **Reserved Owner-only actions:** treasury transfers/withdrawals, custody/key signing, personal wealth actions, legal entity formation, hiring/contracting, token issuance, changing authority/budgets/policies, production deployment and irreversible commitments.

Authorization is scoped and expiring. It must bind the product/version, channel/provider, action class, territory, monetary/volume ceilings, customer-data class, refund ceiling, duration, responsible department and revocation path. No blanket “autonomous commerce” permission is valid.

### 16.8 Autonomous institutional expansion and agent workforce

WI must support open-ended but governed creation and evolution of departments, roles, agent personas, teams, Venture Cells, capabilities and tools:
- A proposal includes unmet need, measurable service outcome, alternatives, dependencies, accountable owner, lifecycle, staffing/capacity, budget request, data access, threat model, acceptance tests and retirement plan.
- New agents receive stable identities, role/version, department assignment, competence evidence, workload bounds, mentor, memory scope, conflict declarations and lifecycle status.
- Personas and character presentation may enrich the Virtual Headquarters, but visual presence, XP, seniority, reputation or narrative rank never imply a running process, verified competence or authorization.
- Career progression uses practical evidence, independent assessment, calibration, appeals and expiry. Permissions remain governed separately by RBAC/ABAC and trusted authority.
- Teams may form temporarily around a Venture Cell and dissolve after closure while preserving approved institutional records and lessons.
- WI may propose reorganizations, succession, mergers of duplicated functions, retirement of inactive roles and creation of new specializations. Changes to protected authority, permissions, budgets, privacy compartments or audit controls require Owner approval.
- The institution must avoid role proliferation: every permanent department has a service catalogue, accountable lead, measurable demand, consumers, cost/capacity profile and review/retirement criteria.

### 16.9 Virtual Headquarters and Institutional Digital Twin

The Virtual Headquarters is an interactive presentation layer over canonical runtime and institutional records. It may show departments, named agent characters, desks, missions, venture rooms, commercial storefronts, product lifecycle, financial dashboards and decision queues. Every displayed state must resolve to source records and show whether it is configured, dormant, available, running, degraded, blocked or retired.

Interactive desks may open an agent's authenticated conversation, work queue, history, evidence, availability and permissions summary. A character click must not fabricate an active agent session. CPU/RAM/disk/model/provider status must display timestamp, sampling source and unknown values. Revenue displays must distinguish pipeline from collected, settled and reconciled cash. All command actions go through the same authenticated policy boundary as non-visual APIs; the Headquarters UI cannot become a privileged bypass.

### 16.10 Additional acceptance and release gates

Before a commercial capability is marked VERIFIED, demonstrate with reproducible tests and independent review:
- complete product-to-order-to-entitlement-to-refund lifecycle in a provider sandbox or deterministic local contract fixture, clearly labeled as test evidence;
- signature validation, idempotency, duplicate/out-of-order webhook handling, retry and reconciliation of uncertain outcomes;
- exact Owner authorization scope and expiry for listing, price, territory, provider, campaign and refund ceilings;
- customer-data minimization, consent/legal-basis, retention/deletion, access control and incident workflows;
- product version/hash, license/rights, security, privacy, accessibility and support readiness linked to the release;
- accounting mapping for gross, fees, refunds, chargebacks, taxes, settlement and liabilities, with balanced journals and reconciliation evidence;
- support escalation, complaint handling, cancellation, service outage, kill switch and rollback drills;
- provider terms, fees, payout timing, data export, lock-in and fallback/concentration review;
- no misleading claims, spam, fake reviews, dark patterns or platform-policy circumvention;
- forecast-versus-actual metrics and a post-launch review based on real, lawfully obtained evidence.

A sandbox purchase is not a real sale; a provider webhook is not bank settlement; a listing is not demand; a subscription record is not recurring revenue; and a passing test is not production operation.

### 16.11 Mapping into the existing twelve waves

| Wave | Expanded responsibilities and exit evidence |
|---|---|
| W0 | Add commercial source-of-truth map, department/agent/venture/asset boundaries, authority model, data map, threat model, acceptance registry and dependency-safe sequencing. |
| W1 | Add authenticated service identities, scoped connector adapters, webhook/event intake primitives, idempotency, bounded workers, audit and kill switches; keep integrations dormant until authorized. |
| W2 | Add JARVIS commercial/portfolio briefings, approval queue, exceptions, decision provenance and Founder-facing consolidated reporting. |
| W3 | Add customer-safe memory boundaries, product/market learning, forecast calibration, source freshness and controlled capability evolution. |
| W4 | Add commercial, product, customer-success, financial-control, security and venture-lead learning paths with independently assessed competencies. |
| W5 | Add Market Intelligence, buyer/problem research, competitor/channel research, lawful demand experiments, opportunity scoring and stop/continue evidence. |
| W6 | Add Venture Foundry, product studio, Commercial Engine, catalog, pricing, store/marketplace/API adapters, subscriptions, orders, entitlements, customer support and controlled distribution. |
| W7 | Add contribution attribution for product, support and research work; separate agent reputation/rewards from legal ownership, employment status, payment rights and authorization. |
| W8 | Add provider payout/bank reconciliation, multi-channel fee/refund/chargeback/tax liabilities, per-venture cost allocation, close process and distributable-cash controls. |
| W9 | Keep token readiness optional and downstream of W8; no token is required for product sales or institutional revenue. |
| W10 | Add portfolio/capital allocation using reconciled net contribution and downside scenarios; keep Founder personal wealth read-only and isolated. |
| W11 | Verify production-grade commercial operations, customer support, incident response, privacy, monitoring, backups, provider failover and controlled pilot evidence. |

### 16.12 Acceptance semantics and non-goals

The capability can be SPECIFIED, IMPLEMENTED, INTEGRATED, VERIFIED or PRODUCTION-OPERATING only with the evidence semantics already defined in §15.9. Department catalogs, agent personas, UI mockups, draft listings, sandbox transactions, authored tests and simulated sales are not proof of live commercial operation.

The initial budget remains EUR 0 new spend. Therefore this phase may document contracts, implement local abstractions and create drafts, but must not activate paid infrastructure, payment processing, advertising, marketplaces, customer outreach or external commitments without a separate explicit Owner approval. Whetzy remains fully separate. No revenue, customer count, active store, payment integration, recurring billing or production sales capability is claimed by this specification.


## CAP-17 commercial execution evidence update — 24 November 2026

The continuation implementation branch now contains initial internal foundations for the commerce lifecycle:

- `CommercialCatalogService`: immutable offer revisions bound to Founder-approved product versions; explicit price, billing interval, fulfillment metadata, terms and support policy; separate Owner approval before channel configuration.
- `CommercialOrderService`: idempotent order and provider-event ledger; provider verifier is an explicit dependency and is not configured in the runtime, so payment intake fails closed; captured payment, payout settlement and fulfillment intent are separate states.
- `ChannelGovernanceService`: Owner-governed channel registry requiring provider, fee, privacy, data-processing, refund, consumer-rights, jurisdiction and security evidence; listing preparation remains unpublished.
- Runtime host registers the internal services but no live payment verifier, channel adapter, checkout endpoint, fulfillment adapter or publication path is configured.

Continuation evidence: PR #14 branch `feature/master-continuation-execution-program`; commercial catalogue, order/payment, settlement and channel governance modules and their authored regression tests. All tests remain NOT EXECUTED. These are implementation foundations, not end-to-end verified commerce or production sales.

CAP-17 remains IN_PROGRESS. No provider is connected; no customer data is processed; no live order, charge, refund, payout, entitlement delivery, listing or customer communication is performed. The EUR 0 and Owner-approval boundaries remain in force.
