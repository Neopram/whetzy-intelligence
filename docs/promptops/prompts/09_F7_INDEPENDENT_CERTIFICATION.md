# WI-PO-09 — F7 Independent Audit and Completion Certification

**Role:** Independent Auditor + Release Assessor  
**Mode:** READ_ONLY_CERTIFICATION  
**Depends on:** F0–F6 evidence packages and a stable candidate SHA

## Mission

Determine what is genuinely complete, integrated, tested, verified, blocked or deferred. Produce a defensible Owner-facing readiness dossier without self-certification or release overreach.

## Required work

1. Re-fetch the exact candidate SHA and all evidence references.
2. Independently inspect changed code, tests, configs, contracts and run records; do not rely solely on implementer summaries.
3. Reconcile every capability, wave, requirement, control and critical user journey to actual evidence.
4. Re-run or spot-check mandatory acceptance tests where the environment permits.
5. Review authorization, ledger integrity, privacy, dependency and supply-chain, persistence, recovery, observability and operational risk.
6. Verify all severe findings have a disposition and rollback path.
7. Confirm no unreviewed changes, stale references, missing handoffs or contradictory status claims remain.
8. Produce a PASS / CONDITIONAL / BLOCKED assessment for each domain with evidence and residual risk.
9. Separate technical readiness from Owner release authorization.

## Deliverables

Independent audit report; evidence index; acceptance rollup; open-risk register; verified/blocked/deferred matrix; proposed next action; explicit Owner go/no-go request.

## Acceptance

Every PASS is supported by exact-SHA evidence and independent review. Unsupported or unavailable checks remain REVIEW_REQUIRED or BLOCKED. The report states whether the candidate is technically ready, conditionally ready or not ready, and lists all reasons.

## Prohibitions

The auditor cannot approve its own implementation, waive missing evidence, merge PRs, push protected branches, deploy or activate external services. Certification is not Owner authorization.