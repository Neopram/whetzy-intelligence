# WI Academy artifact review access — Owner grant contract

Date: 2026-11-28  
Status: implementation integrated; tests authored, not executed  
Owner: FGT  
Scope: encrypted runtime artifacts used as evidence in Academy assessment, merit and succession review

## Purpose

Runtime result artifacts are created with the learner as the only default agent reader. Academy requires a distinct qualified assessor to inspect the exact artifact. Broad department-wide ACL expansion would violate least privilege, so review access is granted per artifact, learner, assessor, department and review case.

## Grant lifecycle

1. An authenticated FGT Owner calls POST /api/owner/academy/artifact-review-grants.
2. The vault validates the exact SHA-256 artifact reference, enabled encrypted state, learner membership in the original ACL, department match and artifact expiry.
3. The assessor must be an enabled runtime principal, belong to the same department and hold one of academy-assessor, review or audit skills.
4. The grant is immutable and expires no later than seven days or the artifact's own expiry, whichever comes first.
5. The grant is bound to the review_case_id used by the assessment path. Academy cannot use the grant for another case, learner, assessor, artifact or department.
6. Artifact retrieval validates the grant and current assessor principal, applies the INTERNAL data-class ceiling and records the read with the grant/case reference.
7. FGT can revoke with POST /api/owner/academy/artifact-review-grants/revoke. Revocation is an append-only event; it does not rewrite the grant or the original artifact ACL.

## Review-case identifiers

- Standard Academy assessment: assessment_id.
- Succession readiness assessment: succession:<role_id>:<candidate_agent_id>.
- Merit assessment: caller supplies review_case_id with the assessment request; a grant is required if the assessor is not already in the artifact's original ACL.
- Promotion proposal is learner-authored evidence review; the learner remains the artifact reader and uses proposal_id as its review case.

## Security boundary

- No department-wide sharing.
- No ACL mutation on the original artifact.
- No direct artifact URL or plaintext exposure.
- No grant without FGT Owner session.
- No grant to disabled, wrong-department or unqualified runtime principals.
- No grant above INTERNAL data class.
- Expired/revoked/mismatched grants fail closed.
- Certification still does not grant skills, runtime principals, tools, clearance, budget or permissions.
- Whetzy data and production remain out of scope.

## Implementation and verification state

Integrated:
- EncryptedArtifactVault grant/revoke/read methods and append-only grant/event tables.
- RuntimeHost injection of trusted Owner and runtime session authorities.
- AcademyService Owner façade for grant/revoke and review-case-bound evidence retrieval.
- Mission Control Owner API routes for grant/revoke.
- Artifact vault test for exact case binding, expiry/revocation lifecycle.
- Mission Control HTTP test for Owner-only grant/revoke routes.

Not yet verified:
- The tests are authored but have not been executed.
- Full real-runtime flow from AgentRuntime.put_runtime through assessor grant, Academy assessment, certificate issuance and revocation still requires local end-to-end testing.
- Independent security review and failure-injection/recovery tests remain required.


## Additional hardening — 2026-11-28

- Active duplicate grants for the same artifact/learner/assessor/department/review case are rejected.
- The newest immutable grant event is authoritative; a revoked newest grant cannot fall back to an older grant record.
- Grant and revoke API payloads reject missing or unknown fields.
- Regression tests cover duplicate grant denial and unknown-field rejection.

All remain TEST_AUTHORED until the final local run.
