# KnowledgeStore write and caller-identity boundary — 2026-11-29

**Scope:** static source inspection and contract clarification on the canonical PR #25 branch.  
**Status:** partial GDI-00B crosswalk; not a complete caller inventory or security certification.

## Executive finding

KnowledgeStore contains two materially different classes of write paths:

1. Owner governance operations that accept an `owner_token` and verify the live Owner session on the same SQLite transaction used for the mutation.
2. Legacy/internal compatibility paths that accept caller-provided actor/reviewer strings. The legacy Owner guard only compares the supplied string with configured `owner_id`; it does not authenticate a session or prove the caller controls that identity.

Connector and research intake paths also persist actor strings as attribution. They do not authenticate a connector, researcher, department or runtime principal.

These distinctions must remain explicit. An actor field in a ledger event or domain row is provenance supplied by the caller, not an authorization credential.

## Inspected operations

| Operation | Current boundary | Disposition |
|---|---|---|
| `register_source`, `enable_source`, `disable_source` | Optional `owner_token` path verifies Owner in the write transaction; legacy `actor_id` path only compares the configured Owner ID | Use token path from external governance adapters; legacy path internal/compatibility only |
| `review_document`, `assess_claim`, `record_source_perspective` | Optional `owner_token` path verifies Owner in the write transaction and derives reviewer identity from the verified session; legacy string path is not session authentication | Same restriction; do not expose legacy path |
| `ingest_document` | Connector-supplied `actor_id`; transaction checks source enablement, registered host and rights state, but does not authenticate the connector | Trusted ingestion adapter only; requires bounded transaction-bound connector identity before external exposure |
| `create_claim` | Caller-supplied `created_by`; no principal authentication | Research intake primitive only; adapter identity contract remains open |
| `attach_evidence` | Caller-supplied `actor_id`; checks reviewed document state and writes evidence + ledger atomically, but does not authenticate the researcher | Research intake primitive only; adapter identity contract remains open |
| `get_reviewed_document_bytes` | Enforces REVIEWED state and current source/document rights in one read snapshot; no caller auth or department/compartment/claim/purpose scope | Internal primitive only; no direct agent/API exposure |
| `get_reviewed_document_bytes_authenticated` | Verifies Owner credential in the same read transaction, then reuses the same REVIEWED/current-rights helper | Owner-only read facade; no department/agent scope and no HTTP route |
| Raw `get_*`, `list_*`, `summary` methods | Unauthenticated service-level reads | Internal only; use the transaction-authenticated Owner read facades for Mission Control |
| `summary_authenticated`, `list_sources_authenticated`, `list_documents_authenticated`, `list_claims_authenticated` | Verify Owner session in the same read transaction | Current Owner read facade |

## Mission Control route finding

The inspected `src/wi/mission_control.py` KnowledgeStore GET routes call only:

- `summary_authenticated(owner_token=...)`
- `list_sources_authenticated(owner_token=...)`
- `list_documents_authenticated(owner_token=...)`
- `list_claims_authenticated(owner_token=...)`

No KnowledgeStore write route was found in the inspected Mission Control handler. This is a scoped inspection result, not proof that no other module, script, test helper or future adapter calls the raw methods.

## Changes in this tranche

- Clarified the module-level security contract in `src/wi/knowledge.py`.
- Documented that `_require_owner(actor_id)` is a legacy identity-string comparison, not live session authentication.
- Marked connector actor attribution, research claim authorship and evidence attachment attribution as non-authenticating.
- Kept the raw reviewed-byte primitive internal-only and added a separate Owner-authenticated byte-read facade; neither rights/review checks nor Owner-wide access establishes department/agent compartment entitlement.
- No runtime behavior, schema, database, migration, route, connector or permission was changed.

## Required next work

1. Complete repository-wide caller inventory for every KnowledgeStore raw write/read method, including scripts, worker adapters, research pipelines, tests and non-Mission-Control routes.
2. Identify the actual connector and research intake consumers before designing a bounded principal. Do not invent a generic principal or treat a string ID as authentication.
3. For each real consumer, define principal type, allowed operations, department/compartment, purpose, source scope, revocation behavior and same-transaction verification.
4. Decide whether document bytes need any non-Owner consumer. If yes, design a scoped grant and auditable read contract before exposing bytes.
5. Add negative authorization and revocation tests for each implemented adapter, then execute them only during the authorized exact-SHA local verification phase.
6. Reconcile this contract with ResearchIntelligence and EventLedger so actor attribution remains consistent end-to-end.

## Verification and safety

- Source inspection only; no test, script, AST inventory or workflow was executed.
- No test-pass claim is made. Existing and newly authored tests remain subject to exact-SHA execution.
- No provider, worker, runtime, paid service, external ingestion, financial operation, wallet, deployment or merge was activated.
- Whetzy remains untouched and isolated.
- GDI-00B remains IN PROGRESS. This report does not authorize GDI-01, a universal gateway, or exposure of raw KnowledgeStore primitives.


## Owner-token claim/perspective coverage and bootstrap fallback clarification — 2026-11-29

Added `test_authenticated_claim_assessment_and_source_perspective_use_canonical_owner` to `tests/test_knowledge.py`. It composes a real OwnerSessionAuthority with the existing KnowledgeStore token paths for source registration, enablement, document review, claim assessment and publisher-perspective review. The test deliberately passes spoofed actor/reviewer strings and asserts the resulting claim assessor, perspective reviewer and corresponding EventLedger actors are derived from the verified Owner identity. It also asserts the Owner authority receives the active caller-owned transaction for all five token-backed operations. The test is AUTHORED / NOT EXECUTED.

Source review also found that the common Owner authorization helper retains a compatibility fallback when persistent OwnerSessionAuthority is absent: it validates the configured environment bootstrap bearer token. That fallback is distinct from a live, individually revocable OwnerSessionAuthority session. The source docstring now explicitly records this distinction. No behavior or compatibility was changed.

The separate regression report is [WI GDI-00B KnowledgeStore Owner facade regression — 2026-11-29](WI_GDI_00B_KNOWLEDGE_STORE_OWNER_FACADE_REGRESSION_2026-11-29.md).

No connector principal, ingestion endpoint, raw document-byte reader or public write route was added. GDI-00B remains IN_PROGRESS; the test is NOT EXECUTED.


### Reviewed-byte facade hardening — persistent session required

The new get_reviewed_document_bytes_authenticated facade now requires a configured persistent OwnerSessionAuthority and fails closed when it is absent. Unlike legacy Owner-token governance methods that retain the documented bootstrap bearer compatibility fallback, this sensitive full-byte read does not accept a static bootstrap credential. The exact Owner session is verified through the active read transaction, then the shared helper rechecks current document/source review and rights state.

Regression source now covers successful retrieval, source-disablement denial while the Owner session is still valid, session-revocation denial and missing persistent authority. Tests remain AUTHORED / NOT EXECUTED. Department/agent-scoped reads remain unimplemented; no route exposes the method.


### Mission Control HTTP read-only guard — 2026-11-29

Mission Control now rejects POST to the exact `/api/knowledge` base path and every nested `/api/knowledge/*` path with HTTP 405 before the generic POST/coordination-message fallback. The four existing GET routes remain Owner-authenticated service projections. Unknown KnowledgeStore GET paths, including a hypothetical document-byte route, remain 404. This prevents a caller-supplied KnowledgeStore-shaped body from being interpreted as an unrelated message action.

Added `test_knowledge_http_boundary_rejects_posts_and_raw_byte_routes` in `tests/test_mission_control.py`. It asserts 405 for source/document/claim-shaped POSTs, 404 for a hypothetical full-byte GET route, and unchanged counts for EventLedger events, coordination messages, sources, documents and claims. AUTHORED / NOT EXECUTED.

Source review confirms RuntimeHost builds a separate KnowledgeRegistry, not a KnowledgeStore, and no direct RuntimeHost KnowledgeStore ingestion or byte-read call was found in the inspected construction path. This is scoped static inspection, not proof of no dynamic or indirect caller.

See [Mission Control KnowledgeStore read-only HTTP boundary — 2026-11-29](WI_GDI_00B_MISSION_CONTROL_KNOWLEDGE_READ_ONLY_HTTP_BOUNDARY_2026-11-29.md). No write endpoint, connector identity, worker tool, agent capability or document-byte route was added.


### Live source/document rights are now revalidated at evidence use — 2026-11-29

Closed a stale-rights gap between initial document review and later evidence operations:

- `attach_evidence()` now uses the shared transaction-local document eligibility check. It requires the document to remain REVIEWED, the source to remain enabled, and both current source license and document rights to remain outside `unknown` / `permission_required` before inserting evidence and its EventLedger event.
- `assess_claim()` now joins every attached evidence row to its current document and source inside the same `BEGIN IMMEDIATE` transaction. It validates all attached evidence before calculating SUPPORTS/CONTRADICTS counts. Stale/restricted evidence blocks the assessment before claim status, review rows or ledger events are written.
- The shared eligibility helper is also reused by raw internal byte retrieval and the Owner-authenticated byte-read facade, keeping current review/right checks consistent.
- Historical evidence, review and ledger records are not rewritten when rights change. The new checks deny their use as currently eligible evidence until the rights state is legitimately restored.
- Four regression tests were authored in `tests/test_knowledge.py`: attachment after source disablement; assessment after source disablement; assessment after source license restriction; and assessment after document-rights restriction. All are AUTHORED / NOT EXECUTED.

This is a current-rights/domain-integrity check, not a researcher authentication change. `attach_evidence(actor_id=...)` still records caller attribution and remains behind a trusted internal adapter. No connector or intake route was exposed.

See [KnowledgeStore live-rights revalidation for evidence use — 2026-11-29](WI_GDI_00B_KNOWLEDGE_EVIDENCE_LIVE_RIGHTS_REVALIDATION_2026-11-29.md).


### Publisher/source perspective evidence uses the same live-rights gate — 2026-11-29

Extended the shared current-review/source-rights validation to `record_source_perspective()`. Every cited document must still be REVIEWED, its source must remain enabled, and current source/document rights must remain cleared. Validation is performed inside the same write transaction as the perspective row and EventLedger event.

Added `test_source_perspective_rejects_evidence_after_source_disablement` to `tests/test_knowledge.py`. It confirms that a previously reviewed document whose source has since been disabled cannot be used to create a new perspective, and that neither a perspective row nor a corresponding ledger event is written. AUTHORED / NOT EXECUTED.

The live-rights revalidation tranche now has five regression methods covering evidence attachment, claim assessment after source disablement/license restriction/document-rights restriction, and publisher-perspective creation after source disablement. All remain AUTHORED / NOT EXECUTED.
