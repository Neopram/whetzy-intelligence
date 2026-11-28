> **Historical branch-topology notice:** This document contains detailed GitHub PR/branch snapshots from 2026-11-24/25. Its PR numbers, SHAs, base relationships and mergeability observations are historical and must not be used as current GitHub state. Re-fetch the live PRs before any integration decision. Current PR #24 execution/recovery status is maintained in docs/WI_CONTINUATION_STATUS_2026-11-27.md and docs/WI_SCHEDULER_CALL_GRAPH_AND_BUDGET_RECOVERY_AUDIT_2026-11-27.md.

# WI Institutional Governance — Unified Integration Blueprint

**Architecture:** WI 2.0 — Autonomous Institutional Intelligence & Venture Ecosystem  
**Scope:** transversal governance integrated into W0–W11; no new wave and no parallel institution.  
**Implementation status:** first authenticated unified engine implemented and exposed by the explicitly provisioned runtime host; end-to-end operation NOT VERIFIED; tests authored but NOT EXECUTED.  
**Baseline:** `main` at `3390553a993cfed5b0e81482a9c477b0021bdc23` (2026-11-24).

## 1. Repository audit findings

The merged PR #2 is the source of the current institutional society baseline. It is merged into `main`; it is not an open Draft PR. The historical `docs/WI_V2_IMPLEMENTATION_STATUS.md` incorrectly describes PR #2 as Draft and must not be used as current GitHub state without this correction.

The canonical `main` configuration contains:
- 39 agent profile seeds in `config/agents.json` (identities/configuration, not 39 running agents).
- 22 departments in `config/departments.json`.
- Five configured institutional bodies in `config/chamber_governance.json`: Global Congress, Whetzy Chamber, Financial Markets Chamber, Audit & Risk Committee, Capital & Treasury Committee.
- Quorum/majority policy, reserved seats, financial specialist roles, Owner identity FGT and an explicit statement that votes never grant permissions.

Existing services in `main`:
- `CouncilGovernance` in `src/wi/governance.py`: two hard-coded councils only (`whetzy`, `financial`), permanent WI adviser, director challenge, votes and owner ratification.
- `ResearchSignalService` in `src/wi/signals.py`: specialized financial research dossier/review workflow.
- `InstitutionalPulse` in `src/wi/pulse.py`: survey/feedback service, not an election or binding vote.
- `MeritEngine`, `CareerService`, `SuccessionRegistry`: evidence-oriented merit, career and succession primitives.
- `Mission Control` in `src/wi/mission_control.py`: loopback/read-only prototype; POST mutations return 405.

## 2. Material gaps established by code inspection

1. `CouncilGovernance` only accepts two council identifiers and does not consume `chamber_governance.json`; the configured five bodies are not instantiated through a common policy engine.
2. The governance constructor stores an `owner_id` string. Its member-management, vote and ratification methods do not themselves verify a signed runtime session. Actor/voter identifiers are caller-provided values.
3. Council membership is not bootstrapped from the 39-agent registry. The constructor ensures only WI's permanent adviser seat. The nine-person council rosters described in prior proposals are not proven by the canonical member table.
4. The governance model lacks a general session/docket/motion/amendment/meeting/minutes lifecycle.
5. The financial signal workflow is specialized and should remain so; it should be adapted to common docket/evidence/decision contracts, not rewritten as generic votes.
6. Career, merit and succession services are separate from seat eligibility and appointment. Their evidence must inform eligibility, never grant permissions.
7. Mission Control is not a functioning deliberative workspace. Existing event projections do not prove live authenticated participation.
8. The existing implementation-status document carries stale PR #2 Draft language.

## 3. PR and branch topology observed

At audit time:
- PR #2 is merged into `main`; `main` SHA is `3390553a993cfed5b0e81482a9c477b0021bdc23`.
- PR #10 is an open Draft based directly on `main`.
- PR #11 is stacked on PR #10; #12 on #11; #13 on #12; #14 on #13. These are a dependent implementation chain, not four independent merge candidates.
- PR #14 head is `434bc134c315e1d11dd638745ce7dc551bacb301` at the time of this continuation and is 410 commits ahead of main by GitHub compare. It contains runtime/operations work but no unified governance engine.
- PR #15 and #16 are separate open Draft children of the PR #14 implementation line. PR #17 is stacked on #16; PR #18 on #17.
- PR #20 is an independent open Draft based on `main`, containing the master transformation/acceptance baseline.
- PR #19 is another independent transformation-document branch; its PR file listing was empty at audit time, so its exact contribution requires reconciliation rather than assumption.
- PR #8 is an independent open Draft on knowledge/evidence.
- `architecture/evolution-memory-control-room` is the merged #2 source branch but is now substantially behind/diverged from `main`; do not use it as the integration base.
- `feature/wi-2.0-master-transformation` and `program/wi-2.0-master-transformation` are separate documentation branches; #20 is the canonical current master-plan candidate for this program.
- No PR was merged, branch rewritten, or main modified during this audit.

Always re-fetch PR heads and base SHAs before subsequent writes. Never cherry-pick an ancestor branch into its descendant without checking the merge base and changed-file overlap.

## 4. Canonical constitutional model

### Founder / Owner
FGT is the constitutional authority. Owner-reserved actions cannot be delegated by a council vote, merit score, agent role or JARVIS recommendation. Ratification requires a verified Owner session from the runtime authority, not a caller-supplied `owner_id`.

### Executive and constitutional office
WI Core/JARVIS coordinates policy, institutional memory, agendas, docket routing, decision queues and execution follow-through. It has no ability to override FGT or bypass independent controls.

### Councils
- Whetzy Council: the existing nine-member proposal is retained as a target roster only after reconciling the canonical agent IDs and explicit appointment evidence.
- Financial Council: same treatment; preserve existing proposed membership, but do not claim nine active voters until verified.
- Councils advise and decide only within delegated, non-reserved competences.

### Congress and chambers
- Global Congress: cross-division constitutional and strategy deliberation.
- Whetzy Chamber: Whetzy product, engineering, learning science, growth and commercial readiness.
- Financial Markets Chamber: research, quant, risk and signal dossier review.
- Agent Assembly is a representative function inside Global Congress, not a separate hierarchy or database of duplicate members.

### Committees
- Audit & Risk Committee: independent review and documented safety/control objection. A committee veto is a fail-closed safety gate within defined scope, not authority to rewrite Owner policy.
- Capital & Treasury Committee: budget/capital recommendations and oversight; no custody, payment, trading or transfer authority.
- Contribution & Merit Committee: integrates MeritEngine evidence and contribution appeals; no authority grants.
- Nominations & Succession Committee: integrates CareerService and SuccessionRegistry evidence, term limits and concentration checks; appointment follows the constitution and FGT reserved powers.

The last two are functional committees to be registered in the common registry; do not duplicate the existing merit/career/succession services.

## 5. One engine, policy profiles

Implement a shared `InstitutionalGovernanceEngine` with versioned policy profiles loaded from the canonical constitutional configuration. The engine owns:
- body/seat/mandate registry and appointment history;
- authenticated principal-to-seat binding;
- meeting, attendance and docket lifecycle;
- source packs, evidence references, motions, amendments and dissent;
- conflict declarations, recusals and reviewer independence;
- policy-driven quorum and majority calculation;
- immutable votes, resolutions, Owner ratification and decision events;
- task creation references and post-implementation reviews.

Specialist services remain bounded adapters:
- `CouncilGovernance` migrates to or delegates to common council/seat/decision contracts.
- `ResearchSignalService` keeps its seven specialist reviews and risk/verifier unanimity; the engine receives its verified dossier result.
- `InstitutionalPulse` remains survey/feedback, never a binding election.
- `MeritEngine`, `CareerService`, `SuccessionRegistry` provide eligibility evidence; they do not grant seats or RBAC/ABAC permissions.
- Venture Foundry, release readiness, channel governance and financial operations consume resolutions as additional evidence, while existing Owner gates remain mandatory.

## 6. Security and integrity invariants

- Every action binds to a verified runtime session and principal; no raw actor ID is trusted.
- A seat is valid only if active, within mandate dates, in scope, and held by that principal.
- One principal cannot vote for another; one seat cannot cast multiple votes per docket.
- Conflicted authors, reviewers or beneficiaries are recused from incompatible decisions.
- Quorum and thresholds are computed from eligible voting seats under the policy version frozen when the docket opens.
- Abstentions are explicit; no quorum by proxy or implicit attendance.
- Votes and minutes are append-only; corrections are compensating events.
- A resolution cannot grant permissions, override security denials, alter budget or authorize custody/money movement.
- Owner ratification is cryptographically/session authenticated and bound to the exact docket, policy version and decision digest.
- Independent reviewers cannot be selected by the author of the proposal under review.
- Runtime presence in Mission Control is projected only from authenticated, timestamped runtime events.

## 7. Implementation sequence within W0–W11

1. W0: reconcile constitution, agent/dept IDs, policy versions, PR ancestry and stale status docs.
2. W1: bind governance actions to runtime SessionAuthority and persistent principal identities.
3. W2: implement the common engine, policy resolver, dockets, meetings, votes and resolution workflow.
4. W3: persist append-only minutes, evidence, dissent, decision digests and post-implementation reviews in the institutional ledger.
5. W4: connect verified merit/career/succession evidence to nominations and term lifecycle.
6. W5: adapt research dossiers, signals and Pulse without conflating research review with general elections.
7. W6: gate Venture Cell and product lifecycle decisions through approved resolutions plus independent QA and Owner release approval.
8. W7: enable bounded agent representation and contribution governance without token or reputation privilege escalation.
9. W8: treasury and financial decisions remain recommendation/approval workflows; no custody, payments or transfers.
10. W9: any token governance remains optional, legally conditioned and subordinate to FGT and security.
11. W10: Founder Wealth decisions remain read-only/recommendation-first with explicit Owner authorization.
12. W11: Mission Control exposes actual meetings and event projections; adversarial, concurrency, restore and runtime tests precede operational status.

## 8. Required acceptance evidence

The acceptance registry adds explicit controls for repository reconciliation, constitutional source-of-truth, authenticated principal binding, common engine, seats/mandates, sessions, deliberation/voting, append-only decisions, career/succession, research adapters, venture gates and Mission Control. These are tracked as NOT_STARTED/IN_PROGRESS until implemented and evidenced. No governance operation is declared production-operational by this blueprint.


## 9. Implementation update — first unified engine slice

Added `src/wi/institutional_governance.py` and exposed it as `host["institutional_governance"]` from `build_runtime_host`, only when a trusted OwnerSessionAuthority is supplied. The engine loads the existing `chamber_governance.json` and `agents.json`, and uses the same runtime SessionAuthority and EventLedger as the host.

Implemented in this slice:
- Policy-driven registration of the five configured bodies plus Whetzy Council, Financial Council, Contribution & Merit Committee and Nominations & Succession Committee.
- Authenticated Owner-only appointment and revocation of seats, tied to canonical registered agent IDs and appointment evidence.
- Authenticated runtime-agent docket creation, chair convening, attendance, suspension/resumption, recusal, motion submission, evidence-backed amendment proposals and voting.
- Frozen docket policy snapshot, quorum and ordinary/high-impact majority calculation.
- Unique vote constraint per docket/motion/seat, rejection of docket-author and motion-author self-voting, recusal enforcement and presiding-officer close.
- Resolution digest, event-ledger records and one-time authenticated Owner ratification/rejection/reassessment.

Known limitations deliberately remain visible:
- Seat assignments are not auto-populated. The 39 profiles are candidate identities, not voting members.
- No nine-member council rosters are asserted or seeded.
- Merit/Career/Succession evidence is not yet connected to eligibility and appointment.
- Amendment proposals are recorded but are not yet independently voted into the base motion; appeal workflows and automated succession remain open.
- Existing CouncilGovernance, ResearchSignalService and InstitutionalPulse have not yet been migrated to adapters; the engine does not replace their legacy paths.
- Mission Control is not connected to live governance sessions.
- The hash-chained ledger is tamper-evident, not immutable against a database administrator.
- Runtime session validity proves authenticated runtime identity, not that an agent is currently executing a model turn.

Regression tests are authored in `tests/test_institutional_governance.py`; they have not been executed. No CI pass or production operation is claimed.


## 10. W0 repository topology refresh — 24 November 2026

A fresh GitHub metadata snapshot was taken for PR #8 and #10–#20. All twelve are open Draft PRs and unmerged. Current head/base topology:

| PR | Head branch | Base branch | Head SHA | GitHub mergeable |
|---:|---|---|---|---|
| #8 | feature/knowledge-evidence-engine | main | 3962bbfdf18cc7aac6a70ab9e15ea5bd7fe6400f | no |
| #10 | feature/agent-runtime-execution-kernel | main | 2003636562d60da35fde1ba9e54193050638c771 | yes |
| #11 | feature/autonomous-operations-layer | feature/agent-runtime-execution-kernel | 5b9d763256bc96415e7abe0217ef72d6564dc384 | no |
| #12 | feature/continuous-intelligence-coordination | feature/autonomous-operations-layer | 5296279df29c3e0516bbe4c2eb934b1c62e79de1 | yes |
| #13 | feature/ten-leap-institutional-platform | feature/continuous-intelligence-coordination | 36840f7c4444cb814cc1e42e609728094c32ce6c | yes |
| #14 | feature/master-continuation-execution-program | feature/ten-leap-institutional-platform | 675327d770e216a003338f37574a0100cc8f3cca | yes |
| #15 | feature/universal-llm-orchestration | feature/master-continuation-execution-program | 2a6145880e71d22a6e3ea2e5f9af5dd7330c0690 | no |
| #16 | feature/founder-wealth-agent-economy | feature/master-continuation-execution-program | b2fd694a14425bb6a5825137161377cd956b5397 | no |
| #17 | feature/token-launch-market-agent | feature/founder-wealth-agent-economy | 59bcfec53f61f48c4d803015666955e6a06c44dd | yes |
| #18 | feature/token-agent-decimal-hardening | feature/token-launch-market-agent | 4c37ae8137927c4e051acc1f5615d59e723d46b7 | yes |
| #19 | feature/wi-2.0-master-transformation | main | e5c8bfc98592e27dc6ebddb1e4d7e0bb7c77ccb6 | yes |
| #20 | program/wi-2.0-master-transformation | main | 7977412a1ddf4e96fea48ff9f205f5a9598a6889 | yes |

PR #10→#11→#12→#13→#14 is the first dependency chain. PR #15 and #16 branch from #14; #17→#18 continue from #16. PR #8, #19 and #20 are independent main-based lines. GitHub reports mergeable=false on #8, #11, #15 and #16. This is a platform mergeability signal, not yet a patch-level conflict diagnosis.

Changed-file inventories were retrieved for #10 (26 paths), #11 (15), #12 (13), #13 (36) and #14 (90). No inline review threads or submitted reviews were returned for those five PRs. Inventories/review threads for #8 and #15–#20 remain pending; therefore G0-02 and G0-03 remain IN_PROGRESS. No merge, rebase, force-push or main-branch write was performed.

The prior acceptance registry contained stale PR head SHAs. G0-01 and GOV-01 evidence was refreshed from current GitHub metadata rather than retaining those stale snapshots.


## 11. W0 — PR file inventory and review-thread census completed

Changed-file inventories were retrieved for all twelve open Draft PRs in scope:

| PR | Changed paths | Review submissions | Inline review threads |
|---:|---:|---:|---:|
| #8 | 19 | 0 | 0 |
| #10 | 26 | 0 | 0 |
| #11 | 15 | 0 | 0 |
| #12 | 13 | 0 | 0 |
| #13 | 36 | 0 | 0 |
| #14 | 90 | 0 | 0 |
| #15 | 7 | 0 | 0 |
| #16 | 5 | 0 | 0 |
| #17 | 4 | 0 | 0 |
| #18 | 2 | 0 | 0 |
| #19 | 2 | 0 | 0 |
| #20 | 7 | 0 | 0 |

This completes the inventory and review-thread census portion of G0-02. Zero review threads means no inline review feedback was returned by the API; it does not mean the code has been independently approved.

Exact head and base SHAs were also refreshed for PR #8 and #10–#14. Their current base/head relationships are recorded in the acceptance registry. G0-01 and G0-02 are PASS for these narrowly defined evidence-gathering requirements. G0-03 remains IN_PROGRESS because GitHub reports mergeable=false for PR #8, #11, #15 and #16, and patch-level reconciliation is still required. No PR was merged, rebased, force-pushed or retargeted.


## 12. W0 — patch ancestry and divergence findings

Patch-level Git comparisons now confirm that the remaining mergeability issues are not cosmetic:

- PR #11 is based on #10's older commit `554ad43`; against current PR #10 head `2003636`, #11 is diverged (16 commits ahead / 42 behind; merge base `554ad43`).
- PR #15 is diverged from current PR #14 head: 20 ahead / 267 behind, merge base `668f179`.
- PR #16 is diverged from current PR #14 head: 8 ahead / 267 behind, same merge base `668f179`.
- PR #8 diverges from current main: 31 ahead / 21 behind.
- PR #20 diverges from PR #19: 86 ahead / 2 behind; both touch `docs/WI_2_0_MASTER_TRANSFORMATION.md`.

The PR #10→#14 chain is not uniformly current: #11 needs dependency reconciliation before it can safely represent a child of current #10. PR #15/#16 are substantially stale and should be reconstructed against current #14 only after a reviewed patch/commit mapping. PR #19/#20 require a single canonical master-transformation document and preservation of PR #19's wave config. No merge, rebase, force-push, retarget or branch rewrite was performed. These operations remain outside the current authorization boundary.
