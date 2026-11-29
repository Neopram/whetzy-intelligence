# WI GDI-00B — Consumer and authorization continuation audit
**Date:** 2026-11-29  
**Repository:** `Neopram/whetzy-intelligence`  
**Canonical line:** PR #25 — `integration/wi-single-release-2026-11-28`  
**Inspected branch ref:** `374c4be40b9068814ceb0cb364cd9cd7f6b354d1`  
**Scope:** static source inspection only. No tests, scripts, workers, providers, Actions, deployment, merge or financial operation executed.

## 1. Why this continuation exists

The previous GDI-00B audit correctly identified service-level trust risks in ResearchIntelligence, KnowledgeStore and InstitutionalGraph. This continuation re-opened the live branch ref rather than assuming the SHA quoted by an older audit document was still current.

The branch ref currently resolves to `374c4be40b9068814ceb0cb364cd9cd7f6b354d1`. The earlier audit's inspected SHA (`9ecba2b493bf0a22d036ad660fd2c3c4c1883fab`) is historical and must not be presented as the exact source inspected in this continuation.

No source implementation was changed in this audit. The purpose is to define the next safe code tranche from the actual source contracts and avoid introducing a second reviewer registry or an incompatible authentication abstraction.

## 2. ResearchIntelligence — concrete method boundary

Inspected: `src/wi/research_intelligence.py` and `tests/test_research_intelligence.py`.

| Method | Current behavior | Trust classification / next requirement |
|---|---|---|
| `register_source` | Accepts `registered_by`; persists source and ledger event in one write transaction | Trusted intake primitive; caller identity is not session-authenticated |
| `create_claim` | Accepts `created_by`; persists claim and event atomically | Trusted research-coordinator primitive; not a public authorization boundary |
| `add_evidence` | Accepts `reviewer_id`; persists pending evidence and event atomically | Submission identity is asserted, not authenticated |
| `review_evidence` | Rejects same submitter/reviewer ID; accepts any other reviewer string | **P0**: independence check is not reviewer authentication or qualification |
| `assess_claim` | Recomputes source-group support/refutation and updates status atomically with event | Deterministic internal assessment; actor is fixed service identity, not a human principal |
| `promote_claim` | Compares caller-supplied `owner_id`; accepts reviewer ID string; assesses before opening promotion transaction | **P0**: Owner identity and independent reviewer are not authenticated; eligibility is computed outside promotion transaction |
| `get_source`, `get_claim`, `summary` | Raw service reads without principal verification | Trusted internal projections only until consumer inventory and authenticated facades are complete |
| `summary_authenticated` | Verifies Owner inside a read transaction when persistent authority is configured | Appropriate Owner read facade; bootstrap fallback has no individual revocation semantics |

### Required implementation contract

1. Preserve raw intake and assessment primitives for explicitly trusted internal coordinators; do not pretend a caller-provided actor string is a session.
2. Add an authenticated Owner promotion entry point that verifies the live Owner session on the exact write connection.
3. Recompute the accepted evidence and independent publisher-group eligibility after acquiring the promotion write lock; persist assessment, promotion and EventLedger event in one transaction.
4. Do not accept an independent reviewer ID as proof. Resolve the reviewer through an existing, Owner-granted runtime reviewer authority with an explicit research-review category and claim-bound scope. If that authority cannot prove active session, grant scope and revocation on the same transaction, promotion must fail closed.
5. Keep submitter, reviewer, assessor and Owner promotion authorities separate.
6. Add tests for revoked Owner, revoked reviewer, out-of-scope reviewer, same-person review, concurrent evidence mutation/promotion, duplicate promotion, and ledger failure rollback.

**Important:** the current `OwnerGrantedReviewerAuthority` is scoped to `FUNCTIONAL`, `TECHNICAL`, `SECURITY`, and `LICENSE` asset reviews. It is not automatically a valid research-review authority. Reuse its lifecycle pattern only after a deliberate additive contract; do not silently map research review onto an unrelated category.

## 3. KnowledgeStore — method-level trust separation

Inspected: `src/wi/knowledge.py`.

- Owner governance methods such as source registration, enable/disable and document review currently call `_require_owner(actor_id)`. That method compares an identifier string with the configured Owner ID; it does not prove a live session.
- Some governance writes already use `BEGIN IMMEDIATE` and append the EventLedger event in the same transaction. Atomic audit persistence does not itself authenticate the actor.
- Connector ingestion uses a separate actor identity and quarantines documents. It must not be blanket-converted to Owner-only access; the connector principal and rights gate are distinct.
- Raw `get_source`, `list_sources`, document reads and claim projections are internal methods. Authenticated read facades exist for the Owner-facing Mission Control projections, but that does not make every internal consumer authenticated.
- Document bytes are gated on REVIEWED state. This is a content lifecycle gate, not a department entitlement or a substitute for source-rights verification.

### Required next code tranche

- Inventory every KnowledgeStore public method and every in-repository callsite; classify Owner governance, connector ingestion, independent review, trusted internal projection and test-only use.
- Replace Owner-ID-only governance entry points with additive transaction-bound authenticated façades; retain legacy primitives only for explicit trusted internal composition and make that boundary visible.
- Recheck source enabled/rights state inside the same transaction that persists ingestion, not only in a preceding read.
- Recheck document review/rights state inside the same read transaction that returns bytes.
- Verify reviewer qualification and source/document scope before review writes.
- Add no-mutation/no-read tests for revoked principals and ledger-failure rollback.
- Preserve quarantine, legal-rights uncertainty and no automatic publication.

## 4. InstitutionalGraph and DecisionJournal — facade and compartment boundaries

Inspected: `src/wi/institutional.py` and `docs/WI_INSTITUTIONAL_GRAPH_DECISION_JOURNAL_AUTHORIZATION_AUDIT_2026-11-29.md`.

- `InstitutionalGraphOwnerAccess` is the narrow FGT facade for Owner graph operations.
- Raw graph methods still support trusted internal use without an Owner token. That is acceptable only if raw graph references remain confined to trusted composition code and are not passed to request handlers, agent tools or untrusted plugins.
- Owner verification inside the graph transaction closes the check/use race for the façade, but Owner authentication does not prove entitlement to every departmental compartment.
- The current `neighbors` projection returns edges from all compartments for an authenticated Owner. Departmental callers require a separate compartment-aware read contract; do not expose this projection as a general agent tool.
- DecisionJournal's `resolve` and authenticated read methods use OwnerSessionAuthority. Raw `get` and `brier_scores` remain internal projections.
- DecisionJournal outcome evidence is distinct from agent inference and simulated scenarios. The graph remains a rebuildable projection; EventLedger remains the audit spine.

### Required next code tranche

1. Inventory all graph and DecisionJournal constructors, injected references and method callsites.
2. Prove that Mission Control, RuntimeHost, protocol tools and agent contexts receive only the intended facade/projection.
3. Add a compartment policy parameter to graph reads only after the canonical clearance/compartment service contract is confirmed; fail closed for an unspecified department principal.
4. Add negative wiring tests proving raw graph methods are not exposed through external tool schemas or request contexts.
5. Add cross-compartment denial and Owner-wide read audit tests.
6. Keep graph ingestion review-gated and provenance-linked; no raw document payloads in graph nodes.

## 5. Decision — no duplicate authority subsystem

The next implementation must compose existing systems. It must not create another Owner session store, generic reviewer table, graph database, source catalog or evidence archive.

- Owner identity/session: existing OwnerSessionAuthority.
- Runtime principal/session: existing runtime session authority.
- Reviewer grants: existing Owner-granted reviewer authority, extended only through an explicit compatible research-review contract.
- Source/document rights and quarantine: KnowledgeStore.
- Research claim/evidence lifecycle: ResearchIntelligence.
- Temporal relations: InstitutionalGraph.
- Forecasts and sourced outcomes: DecisionJournal.
- Consequential event audit: EventLedger.

Where a shared SQLite transaction is required, the relevant authorities must share the same database and verify against the exact active connection. Cross-database work must use durable outbox/inbox, idempotency and reconciliation; never imply distributed SQLite atomicity.

## 6. Status after this audit

| Work item | Status |
|---|---|
| Live branch ref re-fetched | COMPLETED — static metadata |
| ResearchIntelligence method boundary inspected | COMPLETED — static only |
| KnowledgeStore method boundary inspected | COMPLETED — static only |
| InstitutionalGraph / DecisionJournal facade contract inspected | COMPLETED — static only |
| Complete production callsite inventory | OPEN |
| Authenticated research promotion implementation | OPEN |
| Research reviewer qualification/scope contract | OPEN |
| KnowledgeStore write and byte-read authorization closure | OPEN |
| Graph raw-reference consumer proof | OPEN |
| Department/compartment read policy | OPEN |
| Regression tests for this continuation | NOT AUTHORED |
| Tests, scripts, Actions or runtime verification | NOT EXECUTED |

No acceptance control is promoted. GDI remains `DOCUMENTED_ONLY` at the unified capability level until the full end-to-end gates are evidenced.

## 7. Next execution order

**Next oleada — P0 implementation, not another gateway design:**

1. Build the complete ResearchIntelligence and KnowledgeStore caller inventory from the branch source tree.
2. Inspect runtime-session verification and Owner-granted reviewer grant/revocation contracts to determine whether same-transaction qualification can be supported without a parallel authority store.
3. Implement authenticated ResearchIntelligence promotion with atomic eligibility recomputation, or leave promotion disabled if reviewer proof cannot be made transaction-bound.
4. Harden KnowledgeStore Owner governance and reviewed-byte reads with transaction-bound identity and rights checks.
5. Trace InstitutionalGraph raw references through Mission Control and RuntimeHost; add compartment checks only against the existing canonical policy.
6. Add targeted regression tests and static wiring guards. Keep all tests labelled AUTHORED / NOT EXECUTED.
7. Update the capability matrix, GDI crosswalk, handoff and release ledger against the exact resulting branch SHA.

No tests, scripts, workflows, workers, providers, Whetzy writes, paid services, financial operations, merge or deployment were executed or activated in this audit.


## 8. KnowledgeStore source-rights revalidation — implemented in this continuation

A narrow, additive hardening was implemented after the static audit:

- `ingest_document` no longer relies on a source-enabled pre-read taken before the write transaction. It acquires `BEGIN IMMEDIATE`, re-reads the source's current host, enabled state and license status, and rejects disabled or `unknown` / `permission_required` rights before persisting the quarantined document.
- `get_reviewed_document_bytes` now reads document review state and current source state in one SQLite read snapshot. It refuses bytes when the source has been disabled or current/document rights are unknown or permission-required, even if the document was previously marked REVIEWED.
- Added two targeted regressions: ingestion after source disablement creates no document row; disabling a source suspends retrieval of previously reviewed bytes.

This closes the stale source-state check/use gap for these two paths. It does **not** authenticate connector identity, replace reviewer qualification, or complete the KnowledgeStore write lifecycle audit. The tests are **AUTHORED / NOT EXECUTED**. No acceptance gate is promoted.


### Follow-on: document review now rechecks live source rights

- `review_document(ACCEPT)` now reads the document and its current source enabled/license state inside the same `BEGIN IMMEDIATE` transaction before marking it REVIEWED.
- A disabled source, or a current `unknown` / `permission_required` license status, cannot be accepted into the reviewed corpus even if the document's earlier ingestion snapshot had a permissive rights label.
- Added a regression proving that attempted acceptance after source disablement leaves the document `QUARANTINED`.
- This third regression is AUTHORED / NOT EXECUTED. The three KnowledgeStore source-rights regressions remain unexecuted.


## 7. Authenticated research promotion tranche — implementation added, integration gate remains open

**Implementation commits:** `e3d06f6cf9c6631063b128b6299a1a1ddc680055` (service) and `2c21e8176bf41617b724a3d508e56b450b13f254` (regressions).

Added `ResearchIntelligence.promote_claim_authenticated()` as an additive Owner-facing promotion boundary:

- Requires the persistent `OwnerSessionAuthority`; the legacy bootstrap token verifier is not accepted for this operation.
- Acquires `BEGIN IMMEDIATE` before verifying the configured FGT Owner session on the exact active SQLite connection.
- Requires an injected reviewer authority implementing `verify_reviewer_in_transaction(session_token, category="RESEARCH", scope="claim:<id>", _connection=db)`. Missing or incompatible authority fails closed.
- Recomputes accepted evidence and independent publisher-group support after acquiring the write lock; the promotion decision no longer relies on a previously stored claim status.
- Rejects a reviewer who submitted evidence for the same claim, requires at least two distinct supporting publisher groups and no accepted refutation, and prevents duplicate promotion.
- Persists claim assessment, promotion row and both EventLedger events in the same transaction. An audit failure rolls back the complete operation.
- Preserves legacy ID-based `promote_claim()` as a trusted internal primitive; it is not upgraded or described as authenticated.

### Regression source added — NOT EXECUTED

Three tests were authored for transaction-bound Owner/reviewer checks, duplicate/revoked/unqualified denial without mutation, and assessment+promotion rollback on ledger failure. These tests use a narrow fake reviewer authority to verify the service contract. They do **not** prove that the production `OwnerGrantedReviewerAuthority` currently implements this contract.

### Explicit remaining P0

- Extend the existing reviewer authority compatibly with a transaction-bound `RESEARCH` category and claim-bound scope, proving runtime session validity and grant non-revocation against the supplied connection. Do not create a second reviewer registry.
- Wire the actual authority into RuntimeHost/ResearchIntelligence and prove both authorities share the same SQLite database.
- Add a negative integration test using the real authority for revoked reviewer, out-of-scope grant, same-person reviewer, and concurrent revocation.
- Complete callsite inventory for all ResearchIntelligence methods and close KnowledgeStore governance/connector/reviewer authority parity.
- No tests, scripts, Actions or runtime operations were executed in this tranche. No acceptance control or GDI capability is promoted to PASS.


## 8. Production reviewer authority extension — code and regression sources added, NOT VERIFIED

**Commits:** `ce49f345556dcc992de80de45b4ddf9d0ea8b3ad`, `57bfff1e561d3964dbb28a88b9e9d9b0af5ab8a7`, `f7833980c6f6264defe2df6aae62cdcd6e01b06a`, `d7ebc64acd07ac12c05f672391236f932e821f6b`, `db1cfdeef3bdd440b21a961021954143a393164f`.

Extended the existing `OwnerGrantedReviewerAuthority` rather than creating another registry:

- Added `RESEARCH` to the existing reviewer category allowlist. It remains an Owner-issued grant; no default reviewer is created.
- Added `verify_reviewer_in_transaction()`: it requires the caller's active SQLite transaction, verifies the live `SessionAuthority` using that exact connection, and resolves a currently active Owner grant for the exact category and scope.
- Requires runtime and Owner session authorities to use the same SQLite database as reviewer grants. Split database wiring fails closed.
- Reviewer grant creation and revocation now acquire `BEGIN IMMEDIATE` before verifying the Owner session; grant creation also verifies the reviewer runtime session on the same connection. This fences concurrent session revocation.
- ResearchIntelligence now reads the canonical `ReviewerIdentity.reviewer_id` returned by the existing authority.

Added real-authority regression sources in `tests/test_review_authorities.py` for transaction-bound verification, category/scope denial, runtime-session revocation and Owner-session revocation. They are **AUTHORED / NOT EXECUTED**.

### Open integration gates — do not mark GDI-00B complete

- The existing `RuntimeHost` currently imports and constructs asset review authorities, but this tranche has not wired a production `ResearchIntelligence` instance and its `OwnerGrantedReviewerAuthority` into a Research API/service boundary. No production callsite has been changed to use the new method.
- The ResearchIntelligence promotion tests still use a contract fake; add an integration test that composes the real OwnerSessionAuthority, SessionAuthority, OwnerGrantedReviewerAuthority and ResearchIntelligence over one database.
- `KnowledgeStore` still has legacy `actor_id`-based governance write methods. Existing authenticated read methods do not prove all write callsites are transaction-bound. Inventory and refactor these paths before claiming authenticated Owner writes.
- Complete EventLedger principal/event actor consistency checks, InstitutionalGraph consumer inventory, department compartment checks, and concurrent revocation integration tests.
- No tests, workflows, scripts or runtime services were executed. No wave PASS, production readiness, merge or deployment is claimed.


### Real authority composition regression source added — NOT EXECUTED

Added `RealAuthorityPromotionIntegrationTests` to `tests/test_research_intelligence.py`. It composes the actual `OwnerSessionAuthority`, `SessionAuthority`, `OwnerGrantedReviewerAuthority`, `ResearchIntelligence` and `EventLedger` against one SQLite file. The authored cases cover successful Owner-approved promotion with a distinct active reviewer and denial after reviewer-grant revocation. These tests remain unexecuted and therefore provide no test-pass evidence.


## Repeatable inventory follow-up — 2026-11-29

A static discovery aid is now available at `scripts/wi_gdi_consumer_inventory.py`. It scans `src/` and `tests/` for target service class definitions, imported constructor aliases, constructor calls and candidate calls to known methods on KnowledgeStore, ResearchIntelligence, InstitutionalGraph, InstitutionalGraphOwnerAccess and DecisionJournal.

The tool deliberately does not claim complete call-graph resolution. It cannot prove receiver type, dynamic reachability, authorization, route exposure or departmental compartment access. Its method matches can include unrelated objects; every candidate requires manual triage. Missing matches do not prove the absence of callers.

Regression source is in `tests/test_gdi_consumer_inventory.py`; both the tool and tests remain unexecuted. The exact reproduction commands and limitations are documented in `docs/WI_GDI_00B_REPEATABLE_CONSUMER_INVENTORY_TOOL_2026-11-29.md`.

**Disposition:** this improves audit repeatability but does not close any P0 authorization gap. Continue the production caller map, EventLedger actor reconciliation, raw graph/journal confinement and real-authority concurrency/revocation evidence. GDI-00B remains IN_PROGRESS.
