# GDI-00B — KnowledgeStore Owner facade regression coverage — 2026-11-29

**Canonical line:** PR #25 — `integration/wi-single-release-2026-11-28`  
**Status:** implementation documentation and regression source added; tests NOT EXECUTED; GDI-00B remains IN_PROGRESS.

## 1. Scope

This tranche strengthens evidence for the existing Owner-token governance paths in KnowledgeStore. It does not create a new authorization system or connector principal. It does not convert connector or research ingestion into Owner-only operations.

The existing KnowledgeStore methods already accept an Owner token for:
- source registration, enablement and disablement;
- document review;
- claim assessment;
- publisher/outlet perspective review.

When persistent OwnerSessionAuthority is configured, these methods verify the live Owner session using the same active SQLite connection that performs the mutation. Caller-supplied actor/reviewer fields are overwritten with the canonical Owner identity on those token-backed paths.

## 2. Regression added

Added `test_authenticated_claim_assessment_and_source_perspective_use_canonical_owner` to `tests/test_knowledge.py`.

The regression:
1. Creates a real OwnerSessionAuthority against the KnowledgeStore database.
2. Registers and enables a source with the Owner token.
3. Ingests a quarantined document through the existing connector-attribution path.
4. Reviews the document using the Owner token while providing deliberately spoofed actor/reviewer strings.
5. Creates a claim, attaches evidence from the reviewed document, and assesses the claim with the Owner token and spoofed attribution values.
6. Records a publisher perspective using the same Owner token and reviewed document citation.
7. Asserts Owner session verification was performed inside an active transaction for each of the five Owner-token operations.
8. Asserts canonical Owner identity is persisted as claim assessor, perspective reviewer and EventLedger actor for the assessment and perspective events.

This complements existing source-registration/enablement/revocation and document-review Owner-session regressions. It is source coverage only: AUTHORED / NOT EXECUTED.

## 3. Bootstrap fallback clarification

Updated the source docstring for KnowledgeStore's shared Owner authorization helper. It now distinguishes:
- persistent OwnerSessionAuthority: the live revocable session is verified through the exact active SQLite connection;
- legacy bootstrap bearer fallback when persistent OwnerSessionAuthority is absent: the environment bearer credential is checked, but individual session revocation is not available.

This is a documentation correction, not a behavior change. It prevents the bootstrap-token fallback from being mischaracterized as a persistent revocable session. Deployment configuration must decide whether persistent sessions are mandatory for a given production profile; this tranche does not silently remove backward compatibility.

## 4. Caller boundary preserved

- Legacy actor-ID governance paths remain trusted internal/compatibility primitives, not session authentication.
- Connector ingestion continues to use its distinct caller attribution and rights/quarantine checks; it is not blanket-converted to Owner-only.
- Research source/claim/evidence intake remains caller-attributed until a real bounded consumer principal and adapter are identified.
- The raw document-byte primitive remains internal-only. A separate Owner-authenticated read facade now exists; no department/compartment/claim/purpose-scoped reader is implemented.
- No Mission Control KnowledgeStore write route was added.

## 5. Remaining work

1. Reconcile all KnowledgeStore methods and callers through the full source/test/script inventory.
2. Add negative/no-mutation coverage for every Owner-token governance mutation where a meaningful separate revocation or audit-failure path is not yet asserted.
3. Identify actual connector and research intake consumers before designing a bounded service principal. Do not invent a principal or expose raw methods.
4. Keep document bytes internal until a department/compartment/purpose entitlement and revocation boundary exists.
5. At final verification, run the exact-HEAD full test suite and inspect all transaction, rights, rollback and revocation failures.

## 6. Verification and safety

- The new regression is AUTHORED / NOT EXECUTED.
- No KnowledgeStore test, script, AST inventory or Actions workflow was run.
- No database or historical EventLedger data was modified by this source-only tranche.
- No connector, external ingestion, worker, runtime loop, paid service, financial operation, deployment, merge or Whetzy repository write occurred.
- GDI-00B remains IN_PROGRESS.


## Owner-authenticated reviewed-byte read facade — 2026-11-29

Added `KnowledgeStore.get_reviewed_document_bytes_authenticated(document_id, owner_token)` as an additive Owner-only read facade.

- Both the raw internal method and the new Owner facade share one transaction-local helper for the document/source join, REVIEWED-state check, current source-enabled check, current source-license check and document-rights check.
- The Owner facade verifies the Owner credential in the same SQLite read transaction before retrieving bytes. When persistent OwnerSessionAuthority is configured, this is a live revocable session check against the same connection.
- The raw get_reviewed_document_bytes method remains unauthenticated and is explicitly internal-only. It must not be used by HTTP handlers, agent tools, workers or plugins.
- No Mission Control route was added. This is not a departmental/agent reader: department, compartment, claim, purpose and non-Owner grant scopes remain unimplemented.

Added `test_authenticated_reviewed_bytes_require_live_owner_session` to `tests/test_knowledge.py`. It composes a real OwnerSessionAuthority, checks active-transaction verification, verifies returned bytes for a reviewed rights-cleared document, proves source disablement suspends retrieval while the Owner session remains valid, and verifies that a revoked Owner session is denied.

The GDI consumer scanner now recognizes `get_reviewed_document_bytes_authenticated`, and its synthetic test asserts discovery of this new facade. These tests are AUTHORED / NOT EXECUTED.


### Persistent-session requirement — fail closed

The Owner byte-read facade now rejects operation when persistent OwnerSessionAuthority is absent. It does not accept the environment bootstrap bearer fallback for complete document bytes. This ensures the byte-read boundary has individual session revocation semantics rather than relying on a long-lived static bootstrap credential.

Added test_authenticated_reviewed_bytes_fail_closed_without_persistent_sessions to tests/test_knowledge.py to assert this refusal. Together with the successful/revoked-session test, both positive and missing-authority paths are now represented in source. Both tests remain AUTHORED / NOT EXECUTED.
