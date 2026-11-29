# WI GDI-00B — Technical crosswalk and transaction-bound authorization hardening

**Date:** 2026-11-29  
**Repository:** `Neopram/whetzy-intelligence`  
**Canonical line:** PR #25 — `integration/wi-single-release-2026-11-28`  
**Owner:** FGT  
**Scope:** source-level inspection, additive service hardening, tests authored; no runtime activation.

## 1. Executive result

GDI-00B confirms that WI already contains several distinct information systems with useful, non-identical responsibilities. The correct architecture is a governed composition layer, not a second copy of each registry or fetcher.

This tranche also closed a concrete authorization race in the AQIL market-data catalog, experiment registry and research-run pipeline: Owner verification now occurs against the same SQLite connection and active transaction used for each protected read or write. The services additionally reject a configured OwnerSessionAuthority backed by a different database when that database identity is available.

**Validation status:** regression tests were authored and statically reviewed; they have not been executed. No operational readiness or production behavior is claimed.

## 2. Live integration snapshot

- PR #25 remains OPEN / DRAFT / unmerged.
- Integration branch remains `integration/wi-single-release-2026-11-28`.
- Base remains `main`; no merge or deployment was performed.
- The branch ref was read directly before this tranche. The code and documentation commits in this tranche are recorded in the PR history; always re-fetch the branch ref before any later verification.
- GitHub mergeability is metadata only; it is not test evidence.
- Existing manual-only CI and deferred exact-SHA verification policy remain unchanged.

## 3. GDI component crosswalk

| Existing component | Verified responsibility from source | GDI relationship | Boundary / remaining gap |
|---|---|---|---|
| `src/wi/knowledge.py` / KnowledgeStore | Source, document, rights, quarantine, claim and evidence records | Document/evidence corpus | Not a universal market-data payload lake or global provider gateway |
| `src/wi/external_provider_registry.py` | External provider dossiers, capabilities and review lifecycle | Provider identity/capability onboarding | Must not be treated as dataset-specific rights authorization; Owner operations are transaction-bound after this tranche |
| `src/wi/public_web_research.py` | Public-search discovery intake, quota and quarantine | Discovery adapter | Search result is not a verified source or reusable dataset |
| `src/wi/web_ingestion.py` | Bounded HTTPS retrieval and transport safety | Fetch transport primitive | Not a crawler, scheduler, rights engine or canonical registry |
| `src/wi/feed_ingestion.py` | Bounded RSS/Atom parsing | Feed parser | Parsing does not establish rights or truth |
| `src/wi/research_intelligence.py` | Research source/claim/evidence metadata | Research provenance layer | Not a general-purpose acquisition engine |
| `src/wi/institutional_market_data.py` | AQIL provider/instrument/dataset metadata and immutable manifests | Financial dataset catalog | Metadata-only; rights remain `OWNER_RECORDED_UNVERIFIED`; datasets remain quarantined; no payload storage or provider network access |
| `src/wi/aqil_experiment_registry.py` | Immutable preregistration of research hypotheses and dataset references | Research experiment registry | Does not execute experiments or access holdouts |
| `src/wi/aqil_research_pipeline.py` | Immutable walk-forward run plans | Research validation planning | Run remains blocked; execution disabled and holdout untouched |
| `src/wi/institutional.py` | Temporal InstitutionalGraph, DecisionJournal and opportunity projection | Cross-domain relationship and decision evidence | Do not duplicate with an imported graph; continue auditing authenticated access facades and direct internal call paths |
| `src/wi/ledger.py` / EventLedger | Append-only hash-linked event record | Audit spine | Hash chain is tamper-evident, not an external immutable/WORM guarantee |

### Canonical composition rule

1. Source discovery creates a candidate, not an approved source.
2. Provider identity/capability review is separate from dataset rights review.
3. Dataset rights are scoped by dataset, purpose, territory, retention, recipients and redistribution.
4. Retrieval is performed only by an approved adapter through bounded transport.
5. Raw payloads, when later authorized, require immutable source bytes or reproducible object references, hashes, timestamps and retention metadata.
6. Normalization must preserve the raw source representation and record schema/version lineage.
7. Research eligibility is a separate gate; catalog presence does not make a dataset research-ready.
8. Departmental distribution must be purpose-bound, compartment-aware and revocable.
9. InstitutionalGraph receives reviewed entities/relationships with provenance; it is not the raw data lake.
10. EventLedger records consequential lifecycle transitions; it is not a substitute for storing the evidence itself.

## 4. Authorization hardening implemented

### 4.1 `InstitutionalMarketDataCatalog`

- Removed the pre-connection Owner check from provider registration, instrument registration, dataset registration and snapshot reads.
- Provider and instrument writes now acquire `BEGIN IMMEDIATE`, verify the Owner session using that exact connection, and then write the catalog row and event.
- Dataset registration verifies Owner after acquiring its existing write transaction.
- Snapshot reads now begin a read transaction and verify the Owner against that same connection before selecting providers, instruments and datasets.
- When the supplied authority exposes a database path, construction rejects a path that differs from the catalog database.

### 4.2 `AQILExperimentRegistry`

- Owner verification now accepts the active SQLite connection.
- Preregistration verifies the Owner inside the same `BEGIN IMMEDIATE` transaction that checks dataset references, enforces monotonic versions and writes the immutable experiment manifest/event.
- Snapshot reads verify the Owner inside the read transaction.
- Constructor enforces shared database identity when the authority exposes its database path.

### 4.3 `AQILResearchPipeline`

- Run-plan preparation verifies the Owner in the transaction that reads the experiment and dataset manifests.
- The subsequent immutable run-plan/event insert starts a write transaction and re-verifies the session, preventing a session revoked after the read phase from authorizing the write phase.
- The execution-status query and snapshot query verify Owner within their read transactions.
- The existing safety invariant remains unchanged: research execution is disabled, holdout access remains NOT_ACCESSED, and plans remain blocked while rights/data/model-risk gates are unresolved.
- Constructor enforces shared database identity when the authority exposes its database path.

### 4.4 `ExternalProviderRegistry`

- Provider dossier registration and capability recording now verify the live Owner session inside their write transaction.
- Provider and capability inventories verify Owner inside their read transaction.
- Capability Owner approval and provider revocation verify Owner inside the same write transaction as their state transitions and audit events.
- Constructor rejects a mismatched OwnerSessionAuthority database path when available.
- Independent reviewer authorization remains a separate runtime-principal boundary; this tranche did not change reviewer qualification semantics.

### 4.5 Regression tests authored

- AQIL market-data tests assert each protected registration and snapshot operation supplies an active transaction to Owner verification.
- External-provider registry tests assert Owner dossier/capability operations and inventory reads supply an active transaction.
- AQIL experiment-registry tests assert preregistration and snapshot Owner checks are transaction-bound.
- AQIL research-pipeline tests assert read and write authorization checks are transaction-bound.
- Test doubles now accept the optional connection argument and record whether it is inside a transaction.

**All new tests are authored, NOT EXECUTED.** The test assertions do not constitute a runtime result.

## 5. Important architectural observations

### 5.1 AQIL is deliberately metadata-only

The catalog does not store or fetch market-data payloads. Its hard-coded states preserve the distinction between an owner-recorded rights assertion and independently verified rights. Do not loosen these constraints to make a demo appear connected.

### 5.2 Storage topology is not yet unified

The inspected AQIL services use a dedicated SQLite database in their tests and require their OwnerSessionAuthority to share that database for transaction-bound verification. Other WI services use their own configured stores. A future GDI gateway must not force cross-database atomicity by pretending SQLite transactions span files.

Use explicit cross-store patterns instead:
- durable command/outbox intent in the source store;
- idempotent consumer and inbox receipt in the target store;
- correlation IDs and source event references;
- reconciliation for partial completion;
- no dual-write assumption;
- no blind retry of uncertain external effects.

### 5.3 Rights and provenance are separate axes

A SHA-256 digest proves byte identity relative to the hashed bytes; it does not prove source authenticity, legal permission, completeness, semantic correctness or point-in-time validity. These must remain separate evidence fields and review gates.

## 6. Remaining gaps and follow-up audits

| Priority | Gap | Required next evidence |
|---|---|---|
| P0 | Audit every AQIL and research service for Owner checks outside the protected transaction | Call-site inventory, transaction-aware tests, revoked-session negative tests |
| P0 | Confirm all service OwnerSessionAuthority/database pairings | Constructor/configuration inventory and mismatch tests |
| P0 | Verify Mission Control exposes only authenticated AQIL reads and no hidden direct catalog access | Route-to-service call graph and HTTP tests |
| P1 | Reconcile KnowledgeStore, KnowledgeRegistry, SafeWebFetcher, SafePdfFetcher, PublicWebResearch and feed ingestion | Complete symbol/call graph and shared source identity model |
| P1 | Establish one canonical dataset-rights decision contract | Dataset-purpose-territory-recipient-retention policy schema and reviewer provenance |
| P1 | Design historical payload storage without assuming cross-database transactions | Raw object retention, content-addressed references, outbox/inbox and recovery design |
| P1 | Map InstitutionalGraph and DecisionJournal consumers | Authenticated read facade coverage and internal-only call-site proof |
| P2 | Compare source semantic equivalence and entity resolution | Canonical identifiers, provider mappings, temporal validity and confidence model |
| P2 | Build source health and quality scoring | Freshness, completeness, revision, latency, anomaly and provider outage evidence |

## 7. Next wave — GDI-00B completion, then GDI-01 contracts

The next engineering wave must finish the source-to-consumer crosswalk before introducing a central gateway:

1. Inventory all constructors and database paths for the source/evidence/AQIL services.
2. Trace Mission Control and worker call sites to each service.
3. Separate public discovery, approved retrieval, payload persistence, rights review, normalization, graph projection and department distribution.
4. Identify every direct database consumer and every bypass of the intended service facade.
5. Define canonical identifiers and temporal fields without migrating existing tables.
6. Specify an outbox/inbox reconciliation protocol for cross-store delivery.
7. Add read-only architecture and contract tests first; any new ingestion remains disabled by default.
8. Only after the crosswalk is accepted should GDI-01 define additive contracts and schemas.

## 8. Non-activation and release boundaries

- No source connector was activated.
- No external provider, paid API, worker, scheduler or agent loop was started.
- No market payload was fetched or stored.
- No rights status was upgraded.
- No AQIL research run was executed; no holdout was accessed.
- No wallet, exchange, trading, token, signing or financial operation was activated.
- Whetzy was not modified and remains a separate compartment.
- PR #25 was not merged and no deployment occurred.

**Definition of done for this tranche:** source changes and regression tests are present in the integration branch; test execution, exact-SHA verification, independent review and operational validation remain open.


## 9. Mission Control call-graph finding — next P0

A source-level read of `src/wi/mission_control.py` confirms that the AQIL GET routes call the service snapshots for:
- `/api/owner/aqil/research-runs` → `AQILResearchPipeline.snapshot`
- `/api/owner/aqil/experiments` → `AQILExperimentRegistry.snapshot`
- `/api/owner/aqil/market-data/catalog` → `InstitutionalMarketDataCatalog.snapshot`

Those service methods now repeat Owner verification inside their own SQLite read transaction. The Mission Control Owner precheck remains an outer boundary, not the sole authorization.

The same source inspection found a separate gap that must not be hidden: `/api/knowledge/summary`, `/api/knowledge/sources`, `/api/knowledge/documents` and `/api/knowledge/claims` are included in the Owner-only path prefix and perform an HTTP Owner precheck, but the current `KnowledgeStore.summary/list_sources/list_documents/list_claims` methods do not accept an Owner session or verify it within the read transaction. `ResearchIntelligence.summary` and `PublicWebResearch.list/get` are likewise exposed behind Mission Control route-level checks without a demonstrated transaction-bound service authorization contract.

This is not evidence of an unauthenticated public endpoint; it is a service-boundary and revocation-race gap. The next wave must add authenticated read facades at the service layer, pass the exact Owner session from Mission Control, preserve trusted internal call paths, and add revoked-session/no-read regressions. Until then, these services must not be described as fully transaction-authenticated.


## 10. Knowledge and research service read-facade hardening — 2026-11-29

The next portion of GDI-00B has now been implemented additively:

- `KnowledgeStore`: added authenticated read facades for summary, source inventory, document inventory and claim inventory. Each verifies the Owner inside the same SQLite read transaction as its projection.
- `ResearchIntelligence`: added `summary_authenticated`, with transaction-bound Owner verification.
- `PublicWebResearch`: added authenticated list/detail reads. Owner-invoked search now verifies the Owner inside the quota-reservation transaction and again inside the result-persistence transaction.
- Mission Control now passes the exact bearer session to these service methods. The AQIL and GDI routes remain read-only except the explicitly owner-invoked public search action.
- When a persistent OwnerSessionAuthority is configured, verification is bound to the active transaction and the authority database path is checked where supported. When no session authority is configured, the existing bootstrap Owner bearer is verified inside the read transaction; that fallback has no per-session revocation semantics and does not replace the recommended persistent-session configuration.
- Existing internal/trusted methods remain available for service composition; Owner-facing HTTP routes now use the authenticated facades.

Regression coverage was added in Mission Control, PublicWebResearch and ResearchIntelligence tests for transaction-bound checks and revoked-session denial. All tests are **NOT EXECUTED**.

### Remaining GDI-00B gaps

- Audit the full KnowledgeStore write/review lifecycle and internal consumers for actor attribution and whether an authenticated service facade is required at every trust boundary.
- Audit PublicWebResearch search's external provider invocation lifecycle, quota semantics and behavior if the session is revoked during the remote read.
- Add equivalent authenticated read facades to any additional ResearchIntelligence endpoints exposed in future.
- Complete Mission Control route inventory and cross-store consumer graph before GDI-01.


A final return-path check was added to PublicWebResearch: after result persistence, the search operation uses the authenticated detail facade before returning the result. Thus a session revoked during the external search or persistence window cannot receive the stored result through the same call. The external read itself may already have occurred; it is not automatically repeated or reversed.


## 8. Follow-up trust-boundary audit

The focused ResearchIntelligence / KnowledgeStore / InstitutionalGraph findings and revised execution order are recorded in [WI_GDI_00B_RESEARCH_AND_GRAPH_TRUST_BOUNDARY_AUDIT_2026-11-29.md](WI_GDI_00B_RESEARCH_AND_GRAPH_TRUST_BOUNDARY_AUDIT_2026-11-29.md). Owner-ID strings and reviewer-ID strings are not authenticated principals; raw InstitutionalGraph methods remain internal primitives and require a complete caller/facade proof. These are open findings, not closed controls. Tests remain unexecuted.


## 11. Consumer and authorization continuation — exact-ref audit

A follow-up inspection was performed against branch ref `374c4be40b9068814ceb0cb364cd9cd7f6b354d1`. The previous GDI research/graph audit's inspected SHA `9ecba2b493bf0a22d036ad660fd2c3c4c1883fab` is historical; it is not the ref used for this continuation.

The detailed findings are recorded in [GDI-00B consumer and authorization continuation audit](WI_GDI_00B_CONSUMER_AND_AUTHORIZATION_CONTINUATION_AUDIT_2026-11-29.md).

Key implementation findings:

- ResearchIntelligence `promote_claim` still accepts caller-supplied Owner and reviewer identifiers, assesses before opening its promotion transaction, and does not resolve a qualified active reviewer. This remains P0 and is not considered authenticated promotion.
- ResearchIntelligence evidence submission/review methods accept actor/reviewer identifiers as trusted inputs. The submitter-not-reviewer equality check is not an identity or qualification check.
- KnowledgeStore Owner governance methods still include `_require_owner(actor_id)`, which is an ID equality check rather than a live session verification. Connector ingestion must remain a distinct principal and must not be blanket-converted to Owner-only.
- InstitutionalGraph's Owner facade verifies Owner inside the graph transaction, but raw graph primitives remain trusted internal methods. Owner authentication alone does not establish departmental compartment entitlement.
- DecisionJournal authenticated outcome/read methods are distinct from raw internal projections. Do not expose raw projections as agent or HTTP capabilities.

No source implementation was changed by this audit. No test was authored or executed in this documentation-only continuation. No acceptance control is promoted.

### Next code wave — P0

1. Complete the ResearchIntelligence and KnowledgeStore production caller inventory.
2. Determine whether the existing Owner-granted runtime reviewer authority can support research-specific, claim-bound scope and same-transaction revocation checks without a parallel registry. Do not reuse its asset-review categories as a semantic shortcut.
3. Implement Owner-authenticated ResearchIntelligence promotion with eligibility recomputation and the promotion ledger event in one write transaction; fail closed if qualified reviewer proof cannot be established.
4. Add transaction-bound KnowledgeStore Owner governance facades, reviewed-byte read checks and connector/Owner role separation.
5. Prove raw InstitutionalGraph references remain inside trusted composition and add compartment-aware read enforcement from the existing canonical policy.
6. Add negative, concurrency and audit-failure regression coverage; tests remain AUTHORED / NOT EXECUTED until the clean local verification phase.


### KnowledgeStore source-rights revalidation implemented

- `ingest_document` re-reads the source's enabled flag, registered host and current license status after acquiring its SQLite write lock. A stale pre-transaction source read can no longer authorize ingestion after disablement.
- `get_reviewed_document_bytes` verifies document review status and current source enablement/rights in one read snapshot. Previously reviewed bytes are withheld while the source is disabled or its rights are unknown / permission-required.
- Added two targeted regression tests. They are AUTHORED / NOT EXECUTED.
- This is a focused source-rights lifecycle fix, not closure of KnowledgeStore's full actor/reviewer authorization matrix.

- `review_document(ACCEPT)` also rechecks current source enablement and current license status inside its write transaction; a disabled source cannot be promoted into the REVIEWED corpus. A third regression asserts the document remains QUARANTINED after a denied acceptance. AUTHORED / NOT EXECUTED.
