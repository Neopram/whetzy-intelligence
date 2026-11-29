# WI GDI-00B — KnowledgeStore and ResearchIntelligence consumer-boundary matrix

**Date:** 2026-11-29  
**Repository:** `Neopram/whetzy-intelligence`  
**Canonical line:** PR #25 — `integration/wi-single-release-2026-11-28`  
**Method:** manual source/route inspection plus correction of the static AST inventory target list. No inventory script, tests or runtime were executed.

## 1. Scope and confidence

This review examined `src/wi/knowledge.py`, `src/wi/research_intelligence.py`, Mission Control GET/POST routing and the GDI AST inventory definitions. Findings below distinguish the HTTP exposure observed in the inspected source from internal Python primitives. The AST inventory remains candidate discovery only; it is not proof of complete call-graph coverage, runtime reachability, authentication or absence of other consumers.

## 2. KnowledgeStore access matrix

| Method family | Current method(s) | Authorization observed | Boundary / disposition |
|---|---|---|---|
| Source governance writes | `register_source`, `enable_source`, `disable_source` | Owner ID equality in legacy path; optional live Owner token verified inside write transaction | Trusted internal primitives. Token path is authenticated; actor-ID-only path must never be exposed to untrusted callers. |
| Document intake | `ingest_document` | Caller-supplied connector actor ID; source enabled/host/rights rechecked under write lock | Trusted connector primitive, not an authenticated user boundary. Keep connector identity and fetch policy in the host adapter. |
| Document bytes | `get_reviewed_document_bytes` | Requires REVIEWED document and currently enabled/licensed source | Rights/review gate is not actor authorization. Treat returned bytes as sensitive internal data. |
| Document review | `review_document` | Legacy Owner ID + reviewer equality; optional Owner token verified in transaction | Owner-governance primitive. The authenticated token path must be used at any future user-facing route. |
| Claims/evidence writes | `create_claim`, `attach_evidence`, `assess_claim` | Caller-supplied creator/actor IDs; assessment optionally checks Owner ID and reviewer equality / Owner token | Trusted internal primitives; IDs are attribution fields, not proof of identity. |
| Publisher perspective | `record_source_perspective` | Legacy Owner ID + reviewer equality; optional Owner token path | Owner-governance primitive; now included in AST inventory. |
| Raw reads | `get_source`, `list_sources`, `list_documents`, `get_claim`, `get_source_perspective`, `list_claims`, `summary` | No method-level caller authentication | Internal/raw read primitives. Do not expose directly to agent or HTTP callers. |
| Owner read facades | `summary_authenticated`, `list_sources_authenticated`, `list_documents_authenticated`, `list_claims_authenticated` | Owner token verified inside the same read transaction | Appropriate current Owner-facing read facades. |
| Source perspective writes | `record_source_perspective` | Owner governance path described above | AST target list omission corrected. |

### HTTP exposure observed

Mission Control classifies `/api/knowledge/*` as Owner-only before dispatch. The inspected GET routes call only the authenticated read facades: `summary_authenticated`, `list_sources_authenticated`, `list_documents_authenticated` and `list_claims_authenticated`. Unknown knowledge GET routes return 404. No `/api/knowledge/*` write route was found in the inspected Mission Control POST handler. This is a source snapshot finding, not a guarantee about external adapters or future code.

## 3. ResearchIntelligence access matrix

| Method family | Current method(s) | Authorization observed | Boundary / disposition |
|---|---|---|---|
| Source intake | `register_source` | Caller-supplied `registered_by` | Trusted host intake primitive; identity is not verified by the method. |
| Claim intake | `create_claim` | Caller-supplied `created_by` | Trusted host intake primitive; identity is not verified by the method. |
| Evidence submission | `add_evidence` | Caller-supplied `reviewer_id` is stored as submitter identity | Trusted host intake primitive; do not treat ID as authenticated principal. |
| Evidence review | `review_evidence` | Caller-supplied reviewer ID; prevents self-review by comparing stored IDs | Legacy/trusted primitive; equality is not authentication. |
| Evidence review facade | `review_evidence_authenticated` | Claim-scoped live reviewer authority verified in the same write transaction; rejects self-review | Preferred reviewer boundary. |
| Assessment | `assess_claim` | Internal deterministic rules; writes fixed `research-assessor` actor attribution | Internal rules primitive, not a human/agent authenticated action. |
| Legacy promotion | `promote_claim` | Caller-supplied Owner ID and independent reviewer ID | Trusted legacy primitive only; string equality is not Owner or reviewer authentication. Must not be exposed. |
| Authenticated promotion | `promote_claim_authenticated` | OwnerSessionAuthority + claim-scoped reviewer authority verified on the same DB transaction; checks corroboration, duplicate promotion and reviewer independence | Preferred promotion boundary. |
| Raw reads | `get_source`, `get_claim`, `summary` | No method-level caller authentication | Internal/raw read primitives. |
| Owner read facade | `summary_authenticated` | Live Owner session verified in the read transaction | Current Owner-facing read facade. |

### HTTP exposure observed

The inspected Mission Control GET handler exposes only `/api/research/summary`, which calls `summary_authenticated`. It is Owner-only before dispatch. No ResearchIntelligence source, claim, evidence or promotion write route was found in the inspected Mission Control POST handler. Authenticated review/promotion methods are internal service facades and are not currently exposed as HTTP endpoints by this handler.

## 4. Important distinction: attachment identity is not method authorization

The recent Mission Control changes enforce that attached KnowledgeStore and ResearchIntelligence objects share the canonical OwnerSessionAuthority instance and configured Owner identity. This prevents authority-object substitution during composition. It does **not** convert legacy ID-based methods into authenticated methods, nor does it authenticate connector identities, evidence submitters, reviewers or raw reads.

## 5. AST inventory correction

`scripts/wi_gdi_consumer_inventory.py` previously omitted KnowledgeStore's `record_source_perspective` and raw `summary` methods from its target-method set. Both are now included. The fixture in `tests/test_gdi_consumer_inventory.py` now asserts discovery of both candidate calls. These are authored static-tool regressions; they have not been executed.

## 6. Required follow-up before GDI-00B closure

1. Produce a complete repository-wide call-site inventory on the authorized local verification phase, including non-Python entrypoints and dynamic wiring.
2. Confirm all connector writers supply a canonical, authenticated service identity rather than a free-form actor string.
3. Keep legacy ID-based mutators and raw reads behind trusted internal adapters; introduce explicit authenticated facades before adding agent/HTTP exposure.
4. Decide whether document-byte retrieval needs a scoped reader facade (department/compartment/claim scope) before any agent-facing parser or retrieval integration.
5. For ResearchIntelligence, bind any future intake API to the correct department and clearance policy; do not equate Owner authority with agent permission.
6. Add negative tests for forged submitter/reviewer IDs and unauthenticated facade calls when the local verification phase is authorized.
7. Do not claim GDI-00B complete until full caller inventory, tests, and documentation reconciliation are completed.

## 7. Verification status

- Static source inspection and code edits only.
- Inventory script and tests: **AUTHORED / NOT EXECUTED**.
- No runtime, scripts, tests, GitHub Actions, workers, providers, paid services, financial operations, deployment, merge or Whetzy writes occurred.


## 8. Canonical database identity at RuntimeHost attachment

A second composition invariant is now enforced alongside canonical Owner authority identity:

- An attached KnowledgeStore must point to the exact Mission Control database path, use the canonical OwnerSessionAuthority object and carry the configured Owner ID.
- An attached ResearchIntelligence must point to the exact Mission Control database path, use the canonical OwnerSessionAuthority object and carry the configured Owner ID, even when no reviewer service is configured.
- The reviewer authority retains its own existing exact database, Owner ID, OwnerSessionAuthority and RuntimeHost SessionAuthority checks.
- Added negative regressions for KnowledgeStore database substitution and ResearchIntelligence database substitution without reviewer service. Existing research attachment fixtures were aligned with the canonical composition contract.
- All new/updated tests are **AUTHORED / NOT EXECUTED**.

This prevents a service from being attached with an isolated SQLite database while appearing to share Mission Control's canonical Owner authority. It does not merge databases or migrate persisted data; it rejects the composition before attachment.


## 9. Reviewed document-byte retrieval and connector identity follow-up

The exact-branch follow-up audit is recorded in [WI_GDI_00B_DOCUMENT_BYTES_CONNECTOR_AND_GRAPH_READ_BOUNDARIES_2026-11-29.md](WI_GDI_00B_DOCUMENT_BYTES_CONNECTOR_AND_GRAPH_READ_BOUNDARIES_2026-11-29.md).

- `get_reviewed_document_bytes()` checks review state and current source/document rights in one read snapshot, but has no caller authentication or department/compartment/claim scope. It returns the complete stored bytes.
- The inspected Mission Control knowledge routes expose metadata through Owner-authenticated facades; no document-byte route was identified. Keep raw byte retrieval internal until an actual consumer and scoped reader grant are established.
- ResearchIntelligence intake persists caller-provided `registered_by`, `created_by` and `reviewer_id` values without authenticating those identities. The authenticated reviewer facade applies only to evidence review; it does not authenticate source/claim/evidence intake.
- No intake adapter or write route was identified in the inspected RuntimeHost/Mission Control surfaces. Do not invent a service identity or expose these methods to agents before an existing canonical principal and adapter are identified.
- This remains source inspection only. No tests, scripts or inventory were run; GDI-00B remains open.


## GDI-00B inventory methodology update — 2026-11-29

The repeatable AST inventory now distinguishes:
- `constructor_assignment`: a receiver is tied to a recognized target constructor by a simple local assignment or direct variable alias;
- `method_name_only`: only the method name matches a target method; receiver class is unresolved and must not be treated as a confirmed consumer.

This distinction is a prioritization aid, not authorization evidence or complete data-flow analysis. The matrix's existing service/route conclusions remain source-inspection findings. The inventory output has not yet been generated from a local checkout, and no caller is reclassified solely from the scanner changes.


## 9. RuntimeHost composition and exposure reconciliation — 2026-11-29

Manual source inspection at the PR candidate HEAD established the following:

- RuntimeHost constructs `InstitutionalGraph`, wraps it in `InstitutionalGraphOwnerAccess`, and places only the Owner facade in the returned host map. The raw graph object is not included in the host result.
- RuntimeHost constructs `DecisionJournal` with the exact RuntimeHost `SessionAuthority` and places the service in the internal host result. Mission Control attachment verifies the same canonical database and exact RuntimeHost SessionAuthority object.
- The host's model-facing `tools` registry is passed into `AgentRuntime`; the inspected tool registration contains the optional public-web research ToolDefinition. Neither InstitutionalGraphOwnerAccess nor DecisionJournal is registered as a model-facing ToolDefinition.
- Mission Control exposes no graph or DecisionJournal HTTP route in the inspected handler. Its KnowledgeStore routes use Owner-authenticated read facades; ResearchIntelligence exposes Owner-authenticated summary only; KnowledgeStore POST namespace fails closed with 405.
- DecisionJournal authenticated runtime write methods derive agent identity/version from the live Runtime session in the write transaction. `create_authenticated` and `create_from_envelope_authenticated` return projections with empty forecast lists; `add_forecast_authenticated` returns only the submitted forecast. The all-forecasts `get_authenticated` / `brier_scores_authenticated` paths require OwnerSessionAuthority. Raw `get`, `brier_scores`, `create`, `create_from_envelope` and legacy `add_forecast` remain trusted internal primitives.
- InstitutionalGraphOwnerAccess requires Owner authentication and an explicit compartment for graph reads; the raw graph methods remain internal primitives. The inspected facade is not exposed as an agent tool or Mission Control route.

**Disposition:** no direct agent or HTTP exposure of raw graph/journal primitives was found in the inspected composition. This is bounded source inspection, not proof about arbitrary future plugins, Python imports or external embedding applications. Keep raw methods private to trusted internal adapters and do not register them as tools.

**Verification:** source inspection only. No tests, runtime, worker, provider or external connector was started.
