# WI W0 — Mission Control Route Contract Review — Batch 58 (GET 79–91)

**Observed:** 2026-11-26  
**Implementation branch:** `feature/master-continuation-execution-program`  
**Current implementation HEAD:** `5b8907227e884697a60d864754e4d059f3043b33`  
**Mission Control source blob:** `306bb2a38862225f6edb1db6ff6d944d6665c2c8`  
**HTTP test blob:** `21344f2798189443a96cbd6c4f2a50b018c1dcd9`  
**UI blob:** `9f68859ae7725c0a96ef557330b7eda550f0cde6`

## 1. Route-pattern reviews

| Matrix row | Method / pattern | Guard and identity | Data/response | UI consumer | Test evidence | Static disposition |
|---:|---|---|---|---|---|---|
| 79 | GET `/api/owner/token-readiness/issuer-dossiers` | FGT Owner; TokenReadiness issuer dossier service required | Issuer dossiers filtered by proposal; launch eligibility remains BLOCKED until legal/issuer evidence complete | `ui/app.js:980` | `test_token_issuer_dossier_http_keeps_whetzy_and_agents_excluded` POSTs dossier, then GETs filtered inventory; asserts Whetzy excluded, agent ownership disabled and BLOCKED | **PARTIAL** — positive filtered GET and exclusion controls covered; empty/limit/foreign-proposal tests remain |
| 80 | GET `/api/owner/token-readiness/legal-dossiers` | FGT Owner; legal dossier service required | Legal dossiers filtered by proposal; legal_conclusion=UNASSESSED until qualified counsel | `ui/app.js:978` | `test_token_legal_dossier_http_is_owner_gated_and_unassessed` asserts wrong Owner=403, FGT create, GET filtered inventory and BLOCKED | **PARTIAL** — direct filtered GET and unassessed state; empty/limit/foreign-proposal tests remain |
| 81 | GET `/api/owner/token-readiness/proposals` | FGT Owner; TokenReadiness service required | Proposal inventory; status RESEARCH_ONLY, issuance DISABLED, launch DISABLED | `ui/app.js:976` | `test_token_readiness_charter_http_is_fgt_only_and_no_launch` checks 401, wrong Owner 403, create and GET inventory | **PARTIAL** — direct GET and no-launch state; pagination/empty/foreign-proposal cases remain |
| 82 | GET `/api/owner/business-studio/workspace` | FGT Owner; BusinessStudio workspace required; limit query | Read-only marketplace/workspace projection; external provider onboarding, public listing and financial actions disabled | `ui/app.js:400` | `test_business_studio_workspace_endpoint_is_owner_only_and_read_only` checks unauthenticated 401, read_only and all external/public/financial controls false | **PARTIAL** — direct route contract and UI consumer confirmed; populated aggregate/provenance and missing-service cases remain |
| 83 | GET `/api/owner/commercial/workspace` | FGT Owner; CommercialWorkspace required; limit query | Read-only commercial snapshot; external effects and financial actions disabled; bank_verified=false | `ui/app.js:753` | `test_commercial_workspace_endpoint_is_owner_only_and_read_only` checks 401, read_only, external/financial disabled, bank unverified and zero orders | **PARTIAL** — direct route contract and UI consumer confirmed; populated/partial-data/error contracts remain |
| 84 | GET `/api/owner/pilots` | Owner session/Owner principal; ReadOnlyPilotRegistry required; limit query | Prepared/accepted read-only pilot inventory | No UI literal | `test_read_only_pilot_inventory_and_detail_are_owner_only` prepares pilot, checks unauthenticated 401 and list row | **PARTIAL** — direct list and detail flow; verify FGT vs generic Owner requirement and limit/error behavior |
| 85 | GET `/api/owner/pilots/{pilot_id}` | Owner session/Owner principal; ID decoded and registry lookup | Single pilot with principals, scope, status and acceptance state | No UI literal | Same pilot test GETs detail, asserts PREPARED/principal IDs, then 404 unknown ID | **PARTIAL** — direct detail and unknown-ID test; encoded slash/foreign-owner/expiry cases remain |
| 86 | GET `/api/owner/models/policy-evidence` | Owner session/Owner principal; ModelPolicyEvidenceRegistry required; type and limit filters | Read-only evidence inventory | No UI literal | `test_model_policy_evidence_inventory_is_owner_only_and_read_only` asserts 401, empty list for type=terms and 400 for unknown type | **PARTIAL** — list, auth and invalid type covered; populated/redaction/limit cases remain |
| 87 | GET `/api/owner/models/policy-evidence/{evidence_id}` | Owner session/Owner principal; registry detail lookup | One immutable policy-evidence record | No UI literal | Matrix links inventory test, but it does not request a detail ID | **GAP / FALSE TEST ASSOCIATION** — direct detail route has no HTTP detail assertion |
| 88 | GET `/api/agent/mailbox/inbox` | Agent bearer required; authenticated Agent identity determines recipient | Inbox messages for authenticated recipient; participant isolation enforced by mailbox service | No UI literal | `test_agent_mailbox_http_send_inbox_outbox_and_owner_oversight` sends as one Agent and GETs recipient inbox, asserts message body | **PARTIAL** — positive recipient flow; cross-compartment, revoked/expired session, unauthorized recipient and at-rest confidentiality need independent tests |
| 89 | GET `/api/owner/resource-budgets/alerts` | Owner session/Owner principal; ResourceBudgetLedger and alert policy required; period query | Read-only alert projection, NORMAL/WARNING/CRITICAL by configured threshold | No UI literal | `test_owner_resource_budget_alert_policy_and_evaluation_http` asserts unauthenticated 401, configures budget/policy, GETs alerts and checks NORMAL/read_only | **PARTIAL** — direct GET and threshold path; boundary, missing-period, overrun and missing-service tests remain |
| 90 | GET `/api/owner/resource-budgets/summary` | Owner session/Owner principal; ResourceBudgetLedger required | Aggregated scope count and auxiliary outstanding units | No UI literal | `test_owner_resource_budget_summary_http_is_authenticated_and_aggregated` checks aggregation and 401 | **PARTIAL** — direct aggregate/authorization test; redaction, zero state, large cardinality and scope isolation remain |
| 91 | GET `/api/owner/models/evidence` | Owner session/Owner principal; ModelEvidenceArchive required; bounded inventory | Archived probe evidence metadata and snapshot digest; raw snapshot content omitted from list | No UI literal | `test_owner_model_probe_archives_snapshot_and_exposes_integrity_checked_evidence` GETs list, checks digest equals probe result and no base64 content, then GETs detail | **PARTIAL** — list/detail integrity and data minimization covered; cross-Owner, tamper, missing archive and pagination remain |

## 2. Route matrix corrections

1. **UI false negatives:** matrix rows 82 and 83 say no UI consumer, but `ui/app.js` contains exact GETs at lines 400 and 753. Update the UI column to YES.
2. **Parameterized path:** row 85 should be `/api/owner/pilots/{pilot_id}`, not a trailing-slash endpoint.
3. **Parameterized path and false test link:** row 87 should be `/api/owner/models/policy-evidence/{evidence_id}`; the linked test only GETs the collection and does not request a detail ID.
4. **Mailbox UI absence:** the inbox endpoint is tested but no current UI literal consumes it. The requested agent chat/protocol UI is therefore not demonstrated by this endpoint alone.
5. **Resource budget UI absence:** alerts/summary are API-only in current `ui/app.js`; no Mission Control resource-budget dashboard consumer was found.

## 3. Security, data and integration findings

- Token issuer/legal/proposal GETs are FGT-only and preserve the no-issuer/no-launch/no-rights state; issuer dossier test explicitly excludes Whetzy and disables agent ownership.
- Business Studio and Commercial workspace are genuinely UI-consumed and read-only; external provider onboarding, public listing, external effects, financial actions and bank verification remain disabled/unverified.
- Pilot inventory/detail tests prove preparation and independent review flow but do not establish an active production pilot or external side effects.
- Model policy evidence collection is Owner-only and filters invalid types; detail retrieval needs direct HTTP tests and ownership/digest verification.
- Agent mailbox inbox returns content to the authenticated recipient. Prior Cycle 4.1 audit found CoordinationFabric subject/body/evidence_json persisted plaintext in SQLite and RuntimeHost factory had no production encryption provider configured. Therefore a successful inbox HTTP test does not close confidentiality-at-rest; verify production provider wiring, ciphertext persistence and crash-safe migration before exposing sensitive coordination content.
- Resource budgets are read-only projections; tests prove configuration and aggregation but not actual provider billing or token-level cost measurement.
- Model evidence list omits raw snapshot payload and binds digest; ensure detail remains owner-scoped and does not expose secrets.
- UI consumer absence for mailbox/resource budgets is a product completeness gap, not an API authorization defect.

## 4. Required remediation backlog

| ID | Priority | Required work |
|---|---|---|
| MC-GET-052 | P1 | Correct UI-consumer matrix for Business Studio and Commercial workspace (rows 82–83) |
| MC-GET-053 | P1 | Parameterize pilot detail route and add encoded-slash/foreign-owner/expiry tests |
| MC-GET-054 | P1 | Add policy-evidence detail GET test; correct false test association |
| MC-GET-055 | P1 | Add mailbox cross-compartment/revocation/at-rest encryption integration tests and verify RuntimeHost encryption-provider wiring |
| MC-GET-056 | P2 | Decide whether to add agent inbox/chat UI; if not, mark API as internal-only |
| MC-GET-057 | P2 | Decide whether to add resource-budget dashboard; if not, mark alerts/summary as API-only |
| MC-GET-058 | P1 | Add model evidence cross-Owner, tamper, missing-archive and pagination tests |
| MC-GET-059 | P2 | Add populated Business Studio/Commercial workspace projections and stale/partial-data behavior tests |

No source correction is made in this batch; remediation remains proposed pending implementation review.

## 5. W0 task updates

- Task 9 (code-to-requirement): **PARTIAL** — 13 further GET patterns traced to services/UI; two UI matrix false negatives found.
- Task 10 (test-to-requirement): **PARTIAL** — one false detail-test association and one confidentiality-at-rest dependency recorded.
- Task 11 (gap backlog): **UPDATED** — mailbox encryption, agent inbox UI and resource-budget UI gaps recorded.
- Task 12 (dependencies): **PARTIAL** — token readiness, Business Studio, CommercialWorkspace, ReadOnlyPilotRegistry, ModelPolicyEvidenceRegistry, AgentMailbox and ResourceBudgetLedger dependencies pinned.
- Task 13 (document verification): pending post-commit fetch.

## 6. Safety

Read-only inspection only. No source, tests, UI, config or route matrix was changed. No tests/CI executed. No token, publication, payment, provider, customer contact, mailbox migration, external communication or Whetzy repository access occurred. No merge/rebase/retarget/force-push/main write.

**Result:** GET rows 79–91 reviewed. UI matrix has two false negatives; policy-evidence detail lacks direct coverage; mailbox encryption-at-rest remains a cross-cycle blocker. W0 remains IN_PROGRESS / NOT ACCEPTED.
