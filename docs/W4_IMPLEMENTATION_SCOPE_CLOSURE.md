# W4 — Agent Academy implementation-scope closure

**Decision:** W4 is closed for implementation sequencing on 2026-11-25. W5 — Opportunity & Revenue Intelligence may begin.

**Closure meaning:** this is a wave-boundary decision only. It is not acceptance, certification of operational competence, independent review, or production readiness. All ACA-01 through ACA-10 controls remain IN_PROGRESS.

## Delivered implementation foundation

1. Canonical skill taxonomy and versioned course/certification definitions, with one certified skill per curriculum version.
2. Immutable content-addressed curriculum versions, Owner-only next-version publication, and fail-closed detection of same-version manifest digest conflicts.
3. Authenticated agent enrollment, department/prerequisite checks and append-only progress events.
4. Independent assessor scope, self-assessment denial, canonical completed mission/task/runtime evidence and deterministic rubric scoring.
5. Evidence verification bound to EventLedger events, runtime runs, completed tasks, mission department, encrypted artifact hash, expiry and learner/assessor ACL.
6. Owner-only certificate issuance after evidence revalidation, expiry/revocation lifecycle and CareerService evidence; no AgentPrincipal permission mutation.
7. Evidence-gated mentorship with active skill certification, shared department, PUBLIC-only compartment and workload limits.
8. Evidence-backed merit and descriptive promotion proposals; only FGT reviews; no runtime permission changes.
9. Owner-controlled succession roles, candidate readiness assessment and Owner ratification; append-only Academy succession events.
10. Authenticated Owner/agent Mission Control APIs and Academy workspace for curricula, enrollment, assessment, certificates, mentorship, promotion and succession.

## W4 hardening delivered in this continuation

- Malformed assessment schema is rejected before field access.
- Existing curriculum version content is compared by canonical digest during seeding; same-version content drift now fails closed rather than being silently ignored.
- Regression cases for both conditions are authored and remain NOT EXECUTED.

## Residual acceptance gates carried forward — not waived

1. Independent review of curriculum taxonomy, assessment scoring, evidence provenance, session binding and all Owner/agent API authorization paths.
2. Owner-reviewed assessment-evidence sharing workflow; current artifact ACL must already include both learner and assessor.
3. Broader automated assessment/question bank and benchmark execution; current mode is independent review of canonical work evidence.
4. Mentorship remains PUBLIC-only until clearance and sanitization policy is independently reviewed.
5. Connect Academy promotion deliberation to the existing institutional governance engine; voting remains advisory and cannot override FGT.
6. Replace mutable SuccessionRegistry current-state transitions with a fully reconstructable event-sourced model or independently verified projection.
7. Browser/E2E, accessibility, mobile, replay, concurrency and API-abuse verification.
8. Tests are authored but NOT EXECUTED; no CI, local validation, services, agents, providers or deployments have been activated.
9. No merge, rebase, force-push, PR retarget or production activation is authorized.

## Acceptance status

ACA-01 through ACA-10 remain **IN_PROGRESS**. This closure does not mark any control PASS or WAIVED. W1/W2/W3 residual gates remain open independently.

## Sequencing

W5 — Opportunity & Revenue Intelligence is next. It must build on existing CommercialEvidenceLedger, VentureFoundry, CommercialOrderService, RevenueAssurance, DoubleEntryBook, asset lifecycle/review/release and customer-success foundations without treating recorded evidence as verified cash, legal rights, tax advice or permission to execute commerce.
