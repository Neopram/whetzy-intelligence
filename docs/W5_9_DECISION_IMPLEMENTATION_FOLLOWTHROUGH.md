# W5.9 — Decision & Implementation Follow-through

**Status:** implementation foundation recorded; G3-12 and GOV-08 remain IN_PROGRESS.  
**Canonical subsystem:** `InstitutionalGovernanceEngine` and its existing append-only `governance_decision_journal`.  
**New registry:** none.  
**Authority:** FGT ratification and implementation linking; independent registered audit/research agent review; FGT-only final outcome record.

## Existing foundation reused

The existing governance engine already records:
- docket, motion, votes, quorum and resolution;
- Owner ratification/rejection/reassessment;
- decision context, alternatives, assumptions, risks, dissent and recommendation;
- append-only decision context and outcome journal entries.

W5.9 extends that same journal rather than introducing a parallel decision or task registry.

## Implementation link

FGT can append an `IMPLEMENTATION_LINKED` entry only after:
1. the decision is RATIFIED by FGT;
2. decision context has been journaled;
3. a canonical MissionStore task exists and has an explicit FGT approval record;
4. a ProductLifecycle version exists and its metadata digest verifies;
5. an AssetReviewService case references that exact version/artifact/hash and has all four categories FUNCTIONAL, TECHNICAL, SECURITY and LICENSE approved by distinct reviewers.

The immutable journal payload includes the mission/task snapshot and digest, FGT approval reference/action digest, exact product version, artifact reference and SHA-256, metadata digest, independent review case and reviewer/decision digests. A mission or version can be linked only once per docket.

## Independent post-implementation review

A registered runtime agent may append `IMPLEMENTATION_REVIEWED` only when:
- the agent has an approved audit/research department and quality-assurance, systematic-review or audit-trail-integrity competency;
- the mission is terminal (COMPLETED or FAILED);
- the reviewer is not the docket author, mission creator, artifact author, Owner or any prior artifact reviewer;
- bounded evidence references and a rationale reference are supplied.

Review states are ACCEPTED, REWORK_REQUIRED and REJECTED. ACCEPTED is prohibited for a FAILED mission. Each implementation link receives one immutable post-implementation review.

## Outcome gate

When a docket has implementation links, FGT cannot append its final `OUTCOME_RECORDED` entry until every linked mission has a post-implementation review and every mission ID is included in the outcome's implementation references. The final outcome payload preserves the link IDs and review states.

The legacy decision-journal path remains compatible for decisions that have no implementation links; W5.9 does not retroactively invent tasks or reviews for historical dockets.

## Boundaries

This is governance evidence and traceability only. Linking a task does not execute it, grant runtime permissions, deploy, publish, contact a buyer, authorize spending or move money. Product version metadata and artifact hashes are recorded; this journal does not read artifact bytes or independently execute the artifact. Mission completion and artifact review are separate evidence inputs.

## Regression coverage

`tests/test_institutional_governance.py` now covers ratification, task/version/review linkage, exact artifact hash, independent post-implementation review, conflict rejection, outcome gating and append-only journal ordering. Tests are **NOT EXECUTED**; CI and independent review remain pending.
