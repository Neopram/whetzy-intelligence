# GDI-00B — Mission Control KnowledgeStore read-only HTTP boundary — 2026-11-29

**Canonical line:** PR #25 — `integration/wi-single-release-2026-11-28`  
**Status:** implementation and regression source added; tests NOT EXECUTED; GDI-00B remains IN_PROGRESS.

## 1. Source-level route map

The inspected Mission Control GET handler classifies every `/api/knowledge/*` path as Owner-only before dispatch. The only recognized KnowledgeStore HTTP routes are:

| Route | Service operation | Disposition |
|---|---|---|
| `GET /api/knowledge/summary` | `summary_authenticated(owner_token=...)` | Owner-only projection |
| `GET /api/knowledge/sources` | `list_sources_authenticated(owner_token=...)` | Owner-only projection |
| `GET /api/knowledge/documents` | `list_documents_authenticated(owner_token=...)` | Owner-only projection |
| `GET /api/knowledge/claims` | `list_claims_authenticated(owner_token=...)` | Owner-only projection |
| Other `GET /api/knowledge/*` | none | 404 |
| Any `POST /api/knowledge/*` | none | 405, read-only |

No source registration, connector ingestion, claim creation, evidence attachment, document review, claim assessment, reviewer action, or full-document-byte endpoint is exposed by Mission Control.

## 2. POST fall-through hardening

Mission Control's POST handler has a generic coordination/message dispatch fallback after its explicit routes. Without an early namespace guard, an unknown `/api/knowledge/*` POST could reach generic message handling rather than a deliberate knowledge route policy.

Added an early guard immediately after request-path normalization and before the route-specific POST branches:

- The exact `/api/knowledge` base path and every nested `/api/knowledge/*` path return HTTP 405 with a read-only response.
- The body is not interpreted as an Owner action, connector ingestion, research intake, or generic coordination message.
- This is intentionally a namespace-wide deny rule. A future KnowledgeStore mutation API would require a separately designed route, authenticated bounded principal, scope, audit contract and explicit allowlist change.

## 3. Regression coverage

Added `test_knowledge_http_boundary_rejects_posts_and_raw_byte_routes` to `tests/test_mission_control.py`.

The test:
1. Captures counts for EventLedger events, coordination messages, KnowledgeStore sources, documents and claims.
2. Sends Owner-authenticated POST requests to the exact namespace base, source registration, document-byte and claim-review-shaped KnowledgeStore paths, with a payload that could otherwise resemble generic coordination messaging.
3. Requires HTTP 405 for every POST path.
4. Requests a hypothetical document-byte GET route using a valid Owner session and requires HTTP 404.
5. Re-reads the counters and requires exact equality with the pre-request snapshot.

The regression therefore verifies both route refusal and absence of the obvious persisted side effects, including generic message dispatch. It is AUTHORED / NOT EXECUTED.

## 4. Composition findings

- Mission Control constructs a KnowledgeStore instance on its canonical SQLite database and binds the canonical OwnerSessionAuthority.
- The only inspected Mission Control HTTP KnowledgeStore calls are the four authenticated Owner read projections listed above.
- RuntimeHost constructs a separate `KnowledgeRegistry` for runtime knowledge metadata; source inspection of its construction path did not find a KnowledgeStore instance or a direct reference to the KnowledgeStore raw ingestion/byte APIs.
- The raw `KnowledgeStore.get_reviewed_document_bytes()` remains internal-only. The Owner-authenticated byte facade is also not wired to HTTP.
- The source/claim/evidence intake methods continue to accept caller-attributed strings. They must not be exposed as connector, worker or agent capabilities until a real bounded principal and actual consumer are established.
- This is source-level route/composition inspection. No runtime process or HTTP server was started for this audit.

## 5. Changed files

| Path | Change |
|---|---|
| `src/wi/mission_control.py` | Explicit 405 guard for all KnowledgeStore POST paths before generic dispatch |
| `tests/test_mission_control.py` | HTTP denial, no-message/no-event/no-KnowledgeStore-mutation and byte-route 404 regression |
| `docs/WI_GDI_00B_MISSION_CONTROL_KNOWLEDGE_READ_ONLY_HTTP_BOUNDARY_2026-11-29.md` | This audit report |
| `docs/WI_GDI_00B_KNOWLEDGE_STORE_WRITE_CALLER_BOUNDARIES_2026-11-29.md` | Route-boundary addendum |
| `docs/INDEX.md` | Report index |
| `docs/WI_CURRENT_CONTINUATION_HANDOFF_2026-11-29.md` | Continuation section 41 |

## 6. Verification and safety

- The Mission Control regression is AUTHORED / NOT EXECUTED.
- No tests, scripts, AST inventories, Actions, runtime processes or HTTP services were executed or started.
- No knowledge sources, documents, claims, coordination messages, or historical EventLedger rows were changed by this source-only tranche.
- No connector, provider, worker, agent, external ingestion, paid service, financial operation, wallet, signing, trading, external publication or deployment was activated.
- No merge, external deployment or Whetzy repository write occurred.
- The source/test guard closes the currently inspected KnowledgeStore POST namespace against generic dispatch; it does not certify all repository consumers or authorize future connectors.
- GDI-00B remains IN_PROGRESS pending generated and manually reconciled AST inventories, intake-principal design based on real consumers, raw primitive confinement, exact-SHA tests, browser E2E and independent security acceptance.
