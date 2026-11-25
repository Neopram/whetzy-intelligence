# W7 — Agent DAO & Contribution Economy
## Implementation plan — 2026-11-25

**Status:** W7.1–W7.2 implementation foundations recorded; W7 remains IN_PROGRESS and unaccepted  
**Sequence:** W0 → W1 → W2 → W3 → W4 → W5 → W6 → W7 → W8 Financial Operations → W9 Token Readiness → W10 Founder Wealth & Capital Intelligence → W11 Production Integration  
**Budget:** EUR 0 new spend  
**Authority:** FGT is the sole final authority  
**Source of truth:** WI 2.0 12-wave plan and acceptance registry; this is not a thirteenth wave.

## Objective

Build a fair, evidence-led contribution and governance system for internal WI agents. Reputation, merit, career, rank, governance participation and reward simulation must remain distinct from legal ownership, financial claims, clearance, permissions, tool access, treasury authority and token rights.

W7 must not issue tokens or create a financial asset. Financial Operations is W8; Token Readiness is W9. W7 may design and simulate non-financial contribution rewards only.

## Existing foundations found

- MeritEngine already scores independently assessed work using a versioned rubric, evidence references, sample size and integrity flags. It records non-financial points and explicitly reports permissions_changed=false.
- CareerService already projects append-only career events, verified skills, appointments, runtime generations, state changes and achievements. It explicitly states that career state does not grant permissions.
- SuccessionRegistry already stores critical roles, candidates, evidence and readiness; succession is a continuity property, not an automatic permission grant or appointment.
- AcademyService already contains enrollment, assessment, mentorship, promotion, merit and succession workflows. It should be reused rather than duplicated.
- EventLedger is the canonical append-only historical source. W7 should derive contribution views from it rather than create a competing history.
- DoubleEntryBook exists as a W8 accounting foundation. W7 must not post agent points or simulated rewards as cash, revenue, liabilities, equity or token balances.
- No dedicated Agent Economy module was found at src/wi/agent_economy.py on the continuation branch. No accepted token issuance, agent cash balance or transferable reward ledger is established.

## Package sequence

1. **W7.1 — Contribution evidence taxonomy**
   - Define contribution categories, provenance, quality, outcome, ownership and attribution.
   - Distinguish proposed, observed, independently verified, disputed, superseded and invalidated evidence.
   - Require task/mission, artifact digest, evaluator, rubric version and sample size where applicable.
2. **W7.2 — Reputation and merit projection**
   - Reuse MeritEngine and EventLedger.
   - Build a bounded read-only reputation projection with confidence, recency, sample size, integrity flags and uncertainty.
   - Do not use a single scalar score as a proxy for trust or authority.
3. **W7.3 — Anti-gaming and contribution integrity**
   - Detect self-assessment, reciprocal reviewer rings, duplicate evidence, repeated low-effort submissions, collusion, evaluator concentration and fabricated outcomes.
   - Preserve evidence and allow challenge/appeal; no automatic punishment or rank reduction from model-only inference.
4. **W7.4 — Governance participation and proposal lifecycle**
   - Reuse InstitutionalGovernanceEngine and existing council/docket/vote/recusal/ratification records.
   - Contributions may inform deliberation but never override FGT-reserved decisions or grant capabilities.
5. **W7.5 — Non-financial reward policy**
   - Model recognition, learning opportunities, mentorship, public internal acknowledgement and career evidence.
   - Any reward affecting cash, equity, token rights, compensation or enforceable entitlement is outside W7 and blocked pending W8/W9 legal/accounting review.
6. **W7.6 — Reward simulation and fairness**
   - Simulate budgets and allocation policies using non-transferable, explicitly non-financial points only.
   - Include concentration, department fairness, newcomer opportunity, appeal outcomes and manipulation scenarios.
   - Simulation output must never create balances or obligations.
7. **W7.7 — Agent Council & Economy Mission Control**
   - Display contribution evidence, merit confidence, review independence, disputes, proposal status and reward simulations.
   - Keep founder-only policy editing and approval; expose no agent wallet, transfer, claim or withdrawal controls.
8. **W7.8 — Governance, succession and rollback**
   - Connect role succession, appeal and governance decisions with evidence.
   - Require FGT ratification for reserved appointments and policy changes.
   - Support policy versioning, suspension, rollback and immutable audit.

## Mandatory invariants

- Merit and reputation are non-financial recognition only.
- No score, rank, title, certification, tenure, popularity or vote grants clearance, tool access, budget, custody or Owner authority.
- No agent can assess itself, approve its own proposal or control the rubric that scores it.
- Reviewer independence, conflict declarations, duplicate evidence and reciprocal review must be enforced or detected.
- Agents cannot change constitutional policy, hard risk limits, FGT reserved actions or their own permissions.
- Whetzy assets, customers, IP, data and revenue do not contribute to WI agent rewards.
- No token, wallet, transferable points, cash balance, payable or financial obligation is created in W7.
- Any monetary compensation or token rights remain blocked for W8/W9 legal, tax, accounting, custody and Founder approval.

## Acceptance

W7 remains IN_PROGRESS until each package is implemented, connected, tested, independently reviewed and documented. Authored tests are not passing tests. No production operation or financial reward is implied by this plan.

## W7.1–W7.2 implementation record — 2026-11-25

- Added AgentContributionProjection as a read-only projection over the canonical append-only EventLedger. It does not create a second contribution history or reward ledger.
- It includes independently assessed merit events with evaluator identity, rubric version, sample size, evidence references, dimensions, integrity flags and timestamp. Void/integrity-flagged assessments are separated from valid non-financial merit.
- It deliberately does not calculate a single scalar reputation score. Points are non-transferable, non-financial recognition and do not grant permissions, authority, clearance, cash, token rights or financial entitlement.
- Mission Control exposes an FGT-only bounded projection endpoint; the Headquarters UI adds a contribution evidence panel.
- Regression tests authored in tests/test_agent_contribution_projection.py and tests/test_mission_control.py; **NOT EXECUTED**.
- This is a W7.1–W7.2 foundation only. Reciprocal-review analysis, duplicate-evidence detection, reviewer concentration, appeals, fairness simulation and DAO governance integration remain unimplemented. W7 remains IN_PROGRESS.

## W7.3 implementation record — 2026-11-25

- Added ContributionIntegrityAnalyzer as a read-only analyzer over canonical merit.assessed EventLedger events.
- Signals include self-review, repeated evidence references across assessments, reciprocal reviewer pairs and reviewer concentration. Every signal is a triage prompt, not proof of collusion or misconduct.
- No automatic sanctions, score changes, rank changes, career changes, access changes or permission changes are performed. FGT must review evidence and decide any follow-up through existing governance/Owner controls.
- Added FGT-only Mission Control endpoint and Headquarters UI integrity review panel. Tests authored in tests/test_contribution_integrity.py and tests/test_mission_control.py; **NOT EXECUTED**.
- Remaining: duplicate artifact digest analysis beyond reference equality, identity-cluster analysis, temporal review-ring detection, independent appeals and red-team validation. W7.3 remains IN_PROGRESS.

## W7.4 implementation record — 2026-11-25

- Reused the existing InstitutionalGovernanceEngine rather than introducing a second DAO/voting system. Its configured bodies include the Contribution & Merit Committee (contribution-merit) and Nominations & Succession Committee.
- Added an FGT-only governance inventory endpoint and Headquarters panel exposing configured bodies and seats. The projection is read-only; it does not create seats, dockets, motions or votes.
- Existing governance rules remain authoritative: verified Owner/Agent sessions, quorum/recusal controls, immutable voting records and separate FGT ratification. Governance resolutions cannot grant runtime permissions or execute financial, deployment, publication or custody actions.
- Tests authored in tests/test_mission_control.py; **NOT EXECUTED**. W7.4 remains IN_PROGRESS pending governance policy review, actual council composition/seat evidence, conflict/recusal tests and integrated verification.

## W7.5–W7.6 implementation record — 2026-11-25

- Added AgentRewardSimulator, a deterministic, read-only simulator over the canonical EventLedger merit projection. It compares equal, evidence-weighted and capped evidence-weighted non-financial recognition-slot distributions.
- Inputs are bounded integer recognition slots and maximum per-agent share. Outputs include deterministic allocations, top-share concentration and Gini comparison. Only independently assessed non-void evidence contributes to weights.
- Results are SIMULATION_ONLY_NOT_AWARD. The service creates no balance, token, wallet, cash, payable, career event, actual recognition or permission change. FGT approval is still required for any real recognition; monetary or enforceable rewards remain outside W7.
- Added FGT-only Mission Control route and Headquarters simulation controls. Tests authored in tests/test_agent_reward_simulator.py and tests/test_mission_control.py; **NOT EXECUTED**.
- Remaining: department fairness, newcomer opportunity, mentor/learning-slot policies, appeal-adjusted scoring, budget governance, policy versioning and adversarial scenario validation. W7.5–W7.6 remain IN_PROGRESS.

## W7.7–W7.8 implementation record — 2026-11-25

- The Headquarters Agent Economy panel now combines the EventLedger contribution projection, integrity triage, existing institutional governance body/seat inventory and non-financial reward simulations.
- Added AgentEconomyPolicyRegistry with immutable versioned policy terms, FGT-only draft/approval/suspension, monotonic versions and supersession references. Approval is explicitly APPROVED_FOR_SIMULATION_ONLY; financial value, transferability, tokenization and permission grants are constrained to zero/false at the database layer.
- Reward simulations can now be bound to a specific FGT-approved policy version with minimum assessment/sample-size thresholds and maximum agent-share cap. Suspending a policy prevents its use; a previously approved version can be selected for simulation as a rollback path. No policy creates an award or balance.
- Existing InstitutionalGovernanceEngine, AcademyService, CareerService and SuccessionRegistry remain the canonical governance/career/succession systems; no duplicate DAO, career or succession ledger was created.
- Added FGT-only Mission Control policy APIs and Headquarters policy controls. Tests authored in tests/test_agent_economy_policies.py and tests/test_mission_control.py; **NOT EXECUTED**.
- W7.7–W7.8 foundations are implemented, but W7 remains **IN_PROGRESS** pending full department/newcomer fairness, appeal lifecycle, reviewer-ring analysis, independent governance/security review, integration verification and final acceptance.
