# WI — Canonical FGT Decision Reference Contract
Date: 2026-11-26  
Status: cross-wave design decision proposal; no source implementation  
Owner: Founder / Owner (FGT)  
Budget: EUR 0 new spend

## 1. Problem statement

Static audits of W1, W4 and other waves show a repeated pattern: services accept a non-empty `approval_ref` or `owner_approval_ref` and persist it as evidence, but do not necessarily resolve it to an immutable FGT-ratified decision bound to the exact action.

Examples confirmed in PR #14 at `92ebebbc5a0a4a8bf793e68b3c3eedd0f150b3c4`:
- `RuntimeHost` validates that `owner_approval_ref` is a non-empty string but does not resolve it to a persisted FGT decision bound to the principal/profile/grants manifest.
- `AcademyService.issue_certificate` checks a non-empty bounded `approval_ref`, then stores it; the test uses literal `fgt-approval:academy-1`.
- `SuccessionRegistry.appoint_successor_in_transaction` checks a non-empty `approval_ref`, then records it; the test uses literal `fgt-approval:succession-1`.
- Other low-level experiment, venture, marketplace and finance services contain approval/evidence reference fields whose semantics must be classified before they are treated as verified authorizations.

This is not proof that the Owner session checks are bypassed. It is an evidence-integrity gap: **authentication of the FGT actor is not the same thing as verification of the FGT decision for a specific action.**

## 2. Reuse existing canonical governance

Do not create a second governance system or replace `InstitutionalGovernanceEngine`.

Existing source:
- `src/wi/institutional_governance.py`
- `governance_resolutions` stores docket, motion, outcome, decision_digest, owner_decision, owner_rationale_ref and resolved_at.
- `ratify_resolution` requires a verified Owner session and one-time FGT decision; the resolution is transactionally updated and an EventLedger event appended.
- `get_resolution` retrieves the canonical resolution by docket ID.
- `governance_decision_journal` is append-only and stores canonical decision context/outcome with payload digests.

This is a sound canonical source for governance decisions, but its existing resolution digest is not by itself a complete exact-action authorization. It needs a small, explicit binding layer.

## 3. Decision authorization envelope

Proposed immutable envelope:

| Field | Requirement |
|---|---|
| `authorization_id` | Stable unique ID |
| `docket_id` | Existing canonical governance docket |
| `decision_digest` | Exact canonical ratified resolution digest |
| `ratifier_id` | Must resolve to FGT Owner session identity |
| `ratified_at` | Server-recorded UTC timestamp |
| `decision_type` | Typed action family, e.g. RUNTIME_ADMISSION, ACADEMY_CERTIFICATE, SUCCESSION_APPOINTMENT |
| `subject_type` / `subject_id` | Exact agent, certificate, role, experiment, finance package, etc. |
| `action_type` | Exact operation authorized |
| `action_digest` | SHA-256 of canonical immutable action manifest |
| `scope` | Exact department/compartment/role/amount/quantity boundary where relevant |
| `policy_version` | Version of the authorization policy used |
| `expires_at` | Explicit UTC expiry; no implicit indefinite authorization |
| `consumption_policy` | ONE_TIME or REUSABLE_UNTIL_EXPIRY |
| `status` | ACTIVE, CONSUMED, EXPIRED, REVOKED, SUPERSEDED |
| `evidence_refs` | Bounded evidence references; each separately classified as internal/external verified/unverified |

The action manifest must include all authority-bearing details. For runtime admission this includes agent ID, profile/version, department, grants digest, principal manifest digest and allowed compartment. For Academy it includes learner, assessment, certification, rubric/benchmark and evidence digest. For succession it includes role, incumbent, candidate, readiness assessment and evidence digest. For finance it includes entity, period, journal/close package, currency, amount ceilings and no-transfer/no-custody constraints.

## 4. Lifecycle and API contract

### Bind
1. Caller presents a canonical governance docket ID, not a free-form approval string.
2. Service authenticates the FGT Owner session; caller identity is never taken from request JSON.
3. Resolver loads the canonical resolution and verifies `outcome=RATIFIED`, `owner_decision=RATIFY`, `ratifier=FGT`, and the immutable decision digest.
4. A typed authorization envelope is bound to the exact action manifest and digest.
5. The envelope is appended to the canonical governance journal and EventLedger in the same database transaction.
6. No service may bind a rejected, pending, reassessment-requested, expired or revoked decision.

### Resolve
Every protected operation must:
- resolve the reference from the canonical store;
- verify active status and expiry;
- verify FGT ratifier;
- verify exact decision type, subject, action and action digest;
- verify compartment, department and numerical limits;
- verify policy version compatibility;
- reject unknown, legacy, missing or ambiguous references;
- verify session revocation at time of use;
- consume a ONE_TIME authorization atomically with the protected operation.

### Revoke / supersede
- FGT-only, append-only event; never delete or rewrite the original decision.
- Revocation must immediately invalidate subsequent resolution.
- Supersession links the replacement envelope to the prior ID and records the reason.
- Existing side effects are not automatically undone; recovery requires a separate explicit decision.

## 5. Keep three mechanisms distinct

| Mechanism | What it proves | Existing system |
|---|---|---|
| FGT Owner session | Who is authenticated now | `OwnerSessionAuthority` |
| Governance decision authorization | FGT ratified this exact institutional action/scope | `InstitutionalGovernanceEngine` + proposed binding layer |
| Agent tool/action capability approval | A specific R3/R4 tool action is permitted once within scope/limits | `PolicyEngine.approve_action_authenticated` |

Do not use a raw reference string as a substitute for any of these. Do not turn a governance docket into a broad reusable permission grant. Do not use the tool-action approval store to represent constitutional decisions.

## 6. Cross-wave integration map

| Wave | Existing consumer | Required decision binding |
|---|---|---|
| W1 | RuntimeHost principal admission | Exact agent/profile/grants/manifest digest; admission scope and expiry |
| W2 | JARVIS reserved actions / governance follow-through | Exact docket/action binding; no delegation of reserved Owner actions |
| W4 | Academy certificate issuance | Learner + assessment + rubric + evidence digest + certification |
| W4 | Succession appointment | Role + incumbent + candidate + independent readiness digest |
| W5 | Experiment/pilot approval | Experiment manifest + zero-budget ceiling + scope/stop criteria |
| W6 | Marketplace job approval/release | Provider dossier + capability + immutable job contract digest; still no external activation without separate gate |
| W7 | Merit/reward policy changes | Non-financial policy digest; no automatic financial entitlement |
| W8 | Accounting close / treasury proposal | Legal entity + period + journal snapshot + currency/amount/scope; no cash movement |
| W9 | Token readiness decision | Legal/security dossier digest; readiness is not launch/issuance authorization |
| W10 | Founder/institutional research release | Compartment, data source, model and risk policy; personal assets remain FGT-only |
| W11 | Production release/recovery | Exact release artifact, environment, rollback and recovery manifest |

## 7. Migration strategy

- No mass rewrite of all approval fields.
- First inventory each field as one of: AUTHENTICATION_SESSION, GOVERNANCE_DECISION, TOOL_ACTION_APPROVAL, EVIDENCE_REFERENCE, EXTERNAL_PROOF, or LEGACY_UNVERIFIED_REFERENCE.
- Legacy strings remain non-authoritative and are preserved as historical evidence only.
- Any migration to canonical authorization requires a fresh FGT decision; do not infer consent from an old reference.
- Keep service-specific scope rules; the shared resolver verifies the envelope but does not define business policy for every wave.
- Use adapters around existing consumers, not a new governance runtime.

## 8. Required tests before acceptance

1. Valid ratified FGT decision resolves for exact action.
2. Pending, rejected, reassessment-requested and missing docket denied.
3. Wrong Owner/ratifier denied.
4. Subject, action, scope or digest mismatch denied.
5. Expired, revoked and superseded authorization denied.
6. Session revoked after binding but before use denied.
7. ONE_TIME authorization consumed exactly once under concurrency.
8. Duplicate request/idempotency behavior deterministic.
9. Authorization consumption and protected action rollback atomically.
10. Journal/EventLedger append failure rolls back the binding.
11. Legacy arbitrary string references remain non-authoritative.
12. Cross-compartment and Whetzy boundary tests deny by default.

## 9. Implementation sequence

1. Establish exact-SHA executable test baseline (currently BLOCKED).
2. Add the immutable action-binding model to the existing governance engine, with schema migration and focused tests.
3. Add a read-only resolver and audit-only preview; do not activate consumers yet.
4. Integrate W1 runtime admission first because it gates the real agent workforce.
5. Integrate W4 certificate atomicity and succession decision binding.
6. Integrate W5–W10 consumers by wave only when their action manifests are stable.
7. Full regression, concurrency, migration and independent review.
8. FGT acceptance; no permission or financial action becomes active merely because a reference resolves.

## 10. Scope

This document is design-only. No source code, database schema, API or runtime behavior was changed. No tests were executed. It does not authorize agent admission, certificate issuance, succession appointment, marketplace activation, finance operations, token launch or production release.
