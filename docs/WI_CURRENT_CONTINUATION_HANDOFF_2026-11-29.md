# WI current continuation handoff — 2026-11-29
## Global Data Intelligence documentation integration

**Owner / final authority:** Founder / Owner (FGT)  
**Repository:** Neopram/whetzy-intelligence  
**Canonical release PR:** #25  
**Branch:** integration/wi-single-release-2026-11-28  
**Scope:** WI only. Whetzy remains an independent business/security compartment.

## 1. Baseline recovered before documentation integration

- PR #25 was OPEN / DRAFT / unmerged; GitHub reported mergeable=true.
- Audit-start HEAD: 4582abf1f865f53ff1d04b186030979687e504a7.
- Base: main at bb51d49097b9f0c00734f32b4b05570a9b5349ec.
- Compare: 3,586 commits ahead, 0 behind.
- Changed files at audit start: 555.
- Exact-HEAD workflow runs returned: 0.
- Combined status lookup returned 403; CI status is UNKNOWN, not PASS.
- PR #25 reviews: none; inline review threads: none.
- PR #24 and #26 remain open/unmerged; PR #26 roadmap changes are present in PR #25's tree.
- The candidate acceptance registry contains 214 unique controls: 4 PASS, 141 IN_PROGRESS, 67 NOT_STARTED, 2 BLOCKED, 0 WAIVED.
- Legacy wave gates W0–W11: W0–W10 IN_PROGRESS, W11 BLOCKED; all 12 remain unclosed.
- Canonical phases 00–20 are a separate roadmap taxonomy. Ten-leap status is another taxonomy. Never add their denominators together.

Refresh live PR metadata after this handoff commit; the audit-start SHA is not the final documentation HEAD.

## 2. GDI documentation now present in the candidate

1. docs/WI_GLOBAL_DATA_INTELLIGENCE_AUDIT_2026-11-29.md
2. docs/WI_GLOBAL_DATA_INTELLIGENCE_MASTER_PLAN_2026-11-29.md
3. docs/WI_GLOBAL_DATA_SOURCE_CATALOG_2026-11-29.json
4. This handoff.

Updated:
- docs/INDEX.md
- docs/ROADMAP.md
- docs/WI_MASTER_TRANSFORMATION_EXECUTION_CHAIN_2026-11-28.md
- docs/WI_SINGLE_RELEASE_INTEGRATION_LEDGER_2026-11-28.md
- docs/WI_GLOBAL_CAPABILITY_MATRIX_2026-11-29.json
- README.md

GDI is recorded as DOCUMENTED_ONLY at the unified capability level. Existing fragments retain their individual implementation states. No new GDI acceptance control was inserted into the canonical 214-control registry.

## 3. What is actually implemented

- AQIL metadata catalog with immutable provider/instrument/dataset records and Owner authentication.
- Provider rights remain OWNER_RECORDED_UNVERIFIED; providers disabled; datasets QUARANTINED_NOT_RESEARCH_READY; no market payload stored.
- ExternalProviderRegistry records provider legal/capability dossiers, independent review, FGT approval and revocation; it does not grant data acquisition authority.
- KnowledgeStore manages source registration, rights-gated enablement, quarantined documents, claims and evidence review.
- PublicWebResearch performs bounded public search intake, persistent quota, deduplication, hashing, quarantine and audit.
- SafeWebFetcher provides bounded allowlisted HTTPS retrieval with DNS pinning and redirect validation.
- feed_ingestion parses bounded RSS/Atom; it is not a scheduler.
- ResearchIntelligence records source/claim/evidence metadata; it does not fetch URLs.
- InstitutionalGraph stores sourced time-bounded relations; RuntimeHost wiring remains pending per capability matrix.
- AQILResearchPipeline blocks execution until rights and point-in-time payload gates pass.

These foundations are not a global data platform. No common ingestion orchestrator, canonical source/dataset/entitlement registry, normalized global archive, global quality engine, temporal snapshot service or departmental data gateway has been demonstrated.

## 4. External source research status

The initial machine-readable catalog maps 20 domains and seed candidates. This is a discovery inventory, not an exhaustive provider dossier.

Public documentation was checked for Signal Lab, World Bank dataset licensing, Eurostat API behavior, ECB SDMX, SEC EDGAR fair-access rules and OpenAlex API rate limits. Individual terms, quotas, historical coverage, commercial rights and live sample retrieval remain to be verified for each dataset.

Signal Lab is discovery-only. Its publisher documents a public Streamable HTTP MCP endpoint, 27 tools and two review-queue mutation tools. The MCP handshake and tool schemas have not been independently tested. WI must not call suggest_source or feedback during discovery. Catalog licenses do not transfer rights to listed providers' data.

## 5. Immediate work order — challenge before building

### GDI-00A — Repository reality audit
**Status: completed at static-source level.**  
Exact PR/branch snapshot, current modules, core test files, key RuntimeHost/Mission Control call paths, AQIL storage boundary, provider status and initial gaps are recorded.

### GDI-00B — Finish the source/caller/contract crosswalk
**Status: NOT_STARTED.**
- Inspect training-side KnowledgeRegistry versus KnowledgeStore and document their distinct schemas and responsibilities.
- Inspect SafePdfFetcher versus SafeWebFetcher; decide whether they share transport policy or intentionally remain format-specific.
- Trace every callsite and route for feed, PDF, web, search, research, AQIL and external-provider modules.
- Inspect all database ownership, EventLedger boundaries, migrations, retention and backup contracts.
- Inspect source allowlists, config defaults, provider enablement paths and negative authorization tests.
- Reconcile institutional graph, context registry, agent memory and research evidence without duplicating entity/claim stores.

### GDI-00C — Complete source discovery and legal dossiers
**Status: IN_PROGRESS / initial seed only.**
- Expand candidates across all 20 domains and regional/national open-data portals.
- For every provider, verify official operator, API/docs, endpoint, auth, limits, update cadence, history, schema, price, terms, license, commercial use, storage, redistribution, attribution, AI use and revocation.
- Record separate evidence for the catalog compilation and the underlying provider data.
- Verify MCP endpoint handshake/tool schemas without calling mutation tools.
- Test only explicitly permitted public read-only endpoints; no accounts, credentials or paid requests.
- Record unknowns rather than infer them.

### GDI-01 — Architecture decision and contracts
**Blocked pending GDI-00B/00C and FGT design approval.**
- Decide canonical source and dataset IDs and relationships to existing stores.
- Decide whether the global registry extends current tables or is a new bounded module.
- Define dataset-purpose entitlements, rights evidence, expiry and revocation.
- Define temporal/provenance/quality contracts and storage compartments.
- Define migration and rollback strategy before implementation.

### GDI-02 — Registry and gateway
**Not started; requires express implementation approval.**
Build only the minimal source/dataset registry, entitlement evaluator, adapter interface, audit boundary and read-only department gateway justified by the ADR.

### GDI-03 — First end-to-end vertical slice
Select one official macro dataset (World Bank or Eurostat) only after dataset-level rights, history, schema and terms are verified. Demonstrate discovery → entitlement → bounded acquisition → schema validation → provenance → quality → authorized storage → department read → revocation → reproducibility.

### GDI-04 to GDI-10 — Controlled expansion
Companies/markets; blockchain/DeFi; news/events; climate/geospatial/energy/agriculture; science/technology/cyber/regulation; entity resolution/graph/signals; departmental distribution/resilience. The master plan defines the exit criteria. Expand by measured value, not connector count.

## 6. Questions every tranche must answer

1. Why does this component need to exist if an existing module already has similar responsibility?
2. Which exact caller uses it, under which authenticated identity and compartment?
3. What data does it own, and which other service owns the source of truth?
4. Which exact legal clause permits this exact operation and retention?
5. What happens when rights expire after data has been cached or derived?
6. Can a provider's response alter instructions, permissions or routing? It must not.
7. What prevents a direct API call from bypassing the gateway?
8. Are two providers semantically comparable before failover?
9. Can the historical answer be reproduced with the exact dataset version known at that time?
10. What is the measured CPU/RAM/disk/network cost on the current laptop?
11. What happens on duplicate delivery, 429, schema drift, partial page, timeout, disk full and process death?
12. How is Whetzy isolated if WI is compromised or unavailable?
13. What evidence proves the feature works beyond a class, file, route or dashboard?
14. What is the rollback, and can it preserve audit history and prior data?
15. What is the smallest version that proves value without creating permanent maintenance debt?

## 7. Existing WI critical path remains active

GDI does not supersede the release-critical work already in PR #25:
- Governance and exact target/digest/time-bound ratification.
- Scheduler, queue-writer parity, budget reconciliation and crash recovery.
- SQLite transaction, multi-process, migration and restore verification.
- Academy evidence/certificate/artifact authorization.
- Mission Control and Headquarters browser E2E.
- Financial compartment isolation and paper-only research.
- Whetzy read-only boundary.
- Exact-HEAD Python/Node/HTTP/integration suite, independent review and cutover gates.

No tests were executed in this documentation tranche. No exact-HEAD Actions run is claimed. Do not mark any control, wave or phase PASS because the documents now exist.

## 8. Safety and approval boundary

This continuation changed documentation only. No application code, schema, migration, database, dependency, provider setting, credential, allowlist, worker, runtime activation, external account, wallet, trading, payment, deployment or Whetzy repository state was changed.

PR #25 remains Draft. No merge or deployment. The next code change requires a separately approved implementation tranche after the GDI contract/overlap review.

## 7. Latest continuation — GDI-00B and AQIL authorization hardening

**Latest snapshot:** 2026-11-29; re-fetch the branch ref before future work.

### Code completed
- `InstitutionalMarketDataCatalog`: Owner verification now shares the transaction for provider/instrument/dataset writes and catalog snapshot reads.
- `AQILExperimentRegistry`: Owner verification shares the transaction for preregistration and snapshot reads.
- `AQILResearchPipeline`: Owner verification shares the transaction for experiment/dataset reads during run preparation, immutable plan writes, execution-status reads and snapshots. The write phase re-verifies Owner after acquiring its own transaction.
- `ExternalProviderRegistry`: Owner verification shares the transaction for provider dossier creation, capability recording, inventory reads, capability approval and provider revocation.
- AQIL/provider constructors reject OwnerSessionAuthority database-path mismatches when the authority exposes a database path.

### Regression tests authored
- `tests/test_institutional_market_data.py`
- `tests/test_aqil_experiment_registry.py`
- `tests/test_aqil_research_pipeline.py`
- `tests/test_external_provider_registry.py`

These tests are NOT EXECUTED. They are evidence of authored regression intent only.

### Documentation
- `docs/WI_GDI_00B_CROSSWALK_AND_AUTHORIZATION_HARDENING_2026-11-29.md`
- Updated GDI audit, GDI master plan and single-release integration ledger.
- `docs/INDEX.md` includes the GDI audit, master plan, source catalog and GDI-00B report.

### Next wave
Complete the GDI-00B call graph across KnowledgeStore, KnowledgeRegistry, safe web/PDF/feed retrieval, PublicWebResearch, ResearchIntelligence, ExternalProviderRegistry, AQIL construction and Mission Control routes, InstitutionalGraph and DecisionJournal. Identify cross-store boundaries and define outbox/inbox reconciliation before proposing a universal gateway or payload store.

### Safety
No tests or scripts were executed; no workers, providers, paid services, financial operations, wallets, external ingestion, deployment or merge were activated. Whetzy remains untouched. PR #25 remains Draft.


## 8. Mission Control GDI read-path review — next P0

- Confirmed that AQIL Mission Control GET routes call service snapshot methods that now re-check Owner inside the service transaction.
- Found that KnowledgeStore summary/source/document/claim reads, ResearchIntelligence summary, and PublicWebResearch list/get are protected by Mission Control's route-level Owner precheck, but do not yet demonstrate service-level Owner verification inside the same read transaction.
- This is a service-boundary/revocation-race gap, not a claim that the routes are publicly unauthenticated.
- The next implementation wave must add authenticated read facades to those services, pass the exact Owner session from Mission Control, preserve trusted internal call paths where necessary, and add revoked-session/no-read regressions.
- Do not claim GDI-00B complete until this P0 boundary and the remaining cross-store call graph are reconciled.

## 9. Additional test compatibility

The AQIL paper-portfolio test Owner double was updated to accept the optional transaction connection now supplied by the market-data catalog. This is a test-fixture compatibility change only; no test was run.


## 10. GDI service-level read authorization continuation

The service-boundary gap identified in section 8 has been partially closed:

- KnowledgeStore now provides transaction-authenticated summary, source, document and claim read facades.
- ResearchIntelligence now provides a transaction-authenticated summary facade.
- PublicWebResearch now provides transaction-authenticated list/detail facades; Owner-invoked search verifies Owner in the quota transaction and again before result persistence.
- Mission Control passes the exact Owner token to these methods.
- The persistent OwnerSessionAuthority path is preferred. If persistent sessions are not configured, the existing bootstrap bearer is verified inside the read transaction; this fallback has no per-session revocation semantics.
- Tests were authored for transaction-bound reads and revoked-session denial. They remain NOT EXECUTED.

### Current continuation boundary

GDI-00B is not complete. Remaining P0/P1 work includes the KnowledgeStore write/review lifecycle and internal call graph, PublicWebResearch external-read lifecycle during revocation, complete Mission Control route inventory, and cross-store consumer/outbox reconciliation. Do not start GDI-01 schemas or activate data ingestion until those boundaries are reconciled.


### Public search return-path clarification
PublicWebResearch re-verifies Owner in its final authenticated detail read before returning a persisted search result. If the session is revoked while the external read is in flight, the remote request itself cannot be undone, but the result is not returned or retried automatically.


## 11. Exact live GitHub snapshot after the latest tranche

- Branch HEAD: `0b7f75c969912fdb451cb26779d890c82cba30d3`.
- PR #25: OPEN / DRAFT / UNMERGED.
- GitHub PR API: `mergeable=true`, `mergeable_state=clean`.
- Base: `main@bb51d49097b9f0c00734f32b4b05570a9b5349ec`.
- Compare: 3,651 commits ahead, 0 behind.
- PR metadata: 560 changed files, +109,398 additions, -1,505 deletions.
- Exact-HEAD PR-triggered workflow runs returned: 0.
- No tests were executed in this continuation. No passing CI or production readiness is claimed.

This live snapshot supersedes older SHA/count metadata in historical sections above. Re-fetch before the next commit or verification.


## 9. Continuation — Research and graph trust-boundary audit

- Inspected exact candidate SHA `9ecba2b493bf0a22d036ad660fd2c3c4c1883fab` from PR #25, plus `ResearchIntelligence`, `KnowledgeStore`, `InstitutionalGraph`, their tests and Mission Control wiring.
- Added `docs/WI_GDI_00B_RESEARCH_AND_GRAPH_TRUST_BOUNDARY_AUDIT_2026-11-29.md` and indexed it in `docs/INDEX.md`.
- Confirmed Mission Control summary routes call authenticated summary methods. No ResearchIntelligence write route was found in the inspected route/call-site search; no HTTP write bypass is claimed.
- Identified unresolved service-boundary issues: ResearchIntelligence writer/reviewer methods use caller-supplied identity strings; `promote_claim` does not authenticate Owner/reviewer and assesses outside the promotion transaction; KnowledgeStore `_require_owner` compares an Owner ID string; InstitutionalGraph raw methods remain callable without the optional Owner authority, so all production consumers still need façade proof.
- This tranche is an audit/documentation change only. No application code, schema, migration or test was modified or executed. No tests, scripts, Actions, runtime, workers, providers, financial actions, Whetzy writes, merge or deployment occurred.
- GDI-00B remains IN_PROGRESS. GDI remains DOCUMENTED_ONLY at unified capability level. No acceptance control is promoted.
- Next: complete method-to-caller and object-construction inventory for ResearchIntelligence, KnowledgeStore, InstitutionalGraph and DecisionJournal; then implement the smallest authenticated façade/transaction changes justified by that evidence.


## 12. Continuation — GDI-00B consumer and authorization audit

- Re-fetched the integration branch ref before continuing. The inspected ref at audit start was `374c4be40b9068814ceb0cb364cd9cd7f6b354d1`; this supersedes the older SHA quoted inside the preceding research/graph audit.
- Added `docs/WI_GDI_00B_CONSUMER_AND_AUTHORIZATION_CONTINUATION_AUDIT_2026-11-29.md` and indexed it in `docs/INDEX.md`.
- Reconciled the GDI technical crosswalk with the exact source findings.
- ResearchIntelligence: Owner promotion still trusts `owner_id` and `independent_reviewer_id` strings; assessment occurs before the promotion transaction. Evidence review checks only that submitter and reviewer strings differ. These are service-boundary gaps, not evidence of an unauthenticated public HTTP route.
- KnowledgeStore: Owner governance methods still use ID-equality checks in some paths. Connector ingestion, independent review and Owner governance must remain separate authorities.
- InstitutionalGraph: Owner facade is transaction-bound, but raw graph primitives remain internal trusted methods; departmental compartment authorization is not implied by Owner authentication.
- DecisionJournal: authenticated outcome/read facades exist; raw projections remain internal-only.
- No source implementation changed in this audit. No tests, scripts, Actions or runtime verification were executed. No acceptance control was promoted.
- Next P0 code work: complete ResearchIntelligence/KnowledgeStore caller inventory; establish whether existing reviewer authority can support claim-bound research review without a parallel registry; implement transaction-bound promotion or fail closed; harden KnowledgeStore governance and reviewed-byte reads; prove graph facade confinement and compartment policy.

### Exact continuation commits

- Audit document: `967b9f71ca294aeb0b9459de0834db8940003dd0`.
- Documentation index: `d0cfb2c7ca15d7aefe362277dd9cf855cf40c292`.
- GDI crosswalk: `c20d983473fa50b7417ca5196a179021a8d2a624`.
- The branch ref must be re-fetched after the next update; these are intermediate documentation commits, not the final candidate SHA.


### 13. KnowledgeStore source-rights check/use closure — implemented

- `KnowledgeStore.ingest_document` now re-reads the source under `BEGIN IMMEDIATE` and checks registered host, enabled state and current license status before inserting quarantined bytes.
- `KnowledgeStore.get_reviewed_document_bytes` now reads document review status and current source rights in one read snapshot; source disablement suspends retrieval even for previously reviewed documents.
- Added two regression methods in `tests/test_knowledge.py`: ingestion after source disablement must create no row; reviewed bytes must be withheld after source disablement.
- The tests are AUTHORED / NOT EXECUTED. No test or script was run.
- This is a focused rights-lifecycle correction. Full KnowledgeStore actor/reviewer authorization, ResearchIntelligence authenticated promotion and graph consumer/compartment proof remain OPEN.


- Follow-on correction: `review_document(ACCEPT)` rechecks source enablement and current license status under the same write transaction. An already-ingested document cannot become REVIEWED after its source is disabled; the denial leaves it QUARANTINED.
- Added the third regression in `tests/test_knowledge.py`. All three rights-lifecycle regressions remain AUTHORED / NOT EXECUTED.


## 9. GDI-00B continuation — authenticated research promotion boundary

- Service implementation: `src/wi/research_intelligence.py::promote_claim_authenticated`.
- Regression source: three additional tests in `tests/test_research_intelligence.py`.
- Documentation: `docs/WI_GDI_00B_CONSUMER_AND_AUTHORIZATION_CONTINUATION_AUDIT_2026-11-29.md`.
- Owner verification and claim eligibility recomputation occur after `BEGIN IMMEDIATE`; assessment, promotion row and both ledger events commit atomically.
- Reviewer verification is deliberately an injected contract requiring `verify_reviewer_in_transaction(... category="RESEARCH", scope="claim:<id>", _connection=db)`. The existing production `OwnerGrantedReviewerAuthority` has not yet been extended or wired to satisfy this contract. The method therefore fails closed with the current incompatible authority rather than accepting a reviewer ID or silently reusing asset-review grants.
- The tests use a fake authority and are AUTHORED / NOT EXECUTED. They are contract tests, not proof of production reviewer qualification.
- Next: extend the existing reviewer authority in-place with transaction-bound runtime-session/grant checks and research scope; wire it; then add real-authority revocation/scope/concurrency tests. Continue the KnowledgeStore method/callsite matrix and InstitutionalGraph consumer wiring audit.
- This is partial GDI-00B implementation only. No acceptance PASS, wave closure, test pass, release readiness or production readiness is claimed. No Actions, tests, scripts, workers, providers, paid operations, financial actions, merge, deployment or Whetzy writes were performed.


## 10. Reviewer authority continuation — 2026-11-29

- Extended existing `OwnerGrantedReviewerAuthority` with the Owner-granted `RESEARCH` category and exact `claim:<id>` scopes.
- Added transaction-bound reviewer verification using the existing `SessionAuthority.verify(..., _connection=...)`; it fails closed unless runtime sessions, Owner sessions and reviewer grants share the same database.
- Reviewer grant and revocation now verify the Owner session inside the write transaction; grant creation verifies the reviewer runtime session in that same transaction.
- Added real authority regression source for scope/category, runtime revocation and Owner revocation. Not executed.
- Updated ResearchIntelligence to consume canonical `ReviewerIdentity.reviewer_id`.
- **Not complete:** production RuntimeHost/API wiring for ResearchIntelligence; real-composition integration tests; KnowledgeStore legacy actor-ID governance writes; full InstitutionalGraph/DecisionJournal consumer inventory; EventLedger actor consistency and concurrency tests.
- GDI-00B remains IN PROGRESS. No test execution, Actions, workers, providers, financial operations, merge, deployment or Whetzy writes.


### Real authority composition regression source

Added a second integration layer in `tests/test_research_intelligence.py` composing real OwnerSessionAuthority, SessionAuthority, OwnerGrantedReviewerAuthority, ResearchIntelligence and EventLedger over one SQLite database. It covers successful promotion and grant revocation denial. Authored only; not executed. This narrows the prior fake-only gap but does not establish a passing test result or production RuntimeHost/API wiring.


## 11. Runtime reviewer composition and authenticated evidence review — 2026-11-29

- Added `reviewer_authority` and `owner_sessions` to the prepared RuntimeHost composition, reusing the existing `OwnerGrantedReviewerAuthority` instance.
- Mission Control's `attach_runtime_host` now binds that authority to the existing ResearchIntelligence service only after checking the exact database path, canonical Owner identity and exact runtime SessionAuthority instance. Split composition fails closed.
- Added `ResearchIntelligence.review_evidence_authenticated`: claim lookup, live `RESEARCH` / `claim:<id>` reviewer verification, submitter separation, status update and EventLedger append occur in one `BEGIN IMMEDIATE` transaction. Ledger actor identity comes from the verified reviewer principal.
- `promote_claim_authenticated` now defaults to the authority attached by RuntimeHost/Mission Control; explicit injection remains available for tests.
- Regression tests authored for runtime composition, split-database rejection, authenticated review, canonical actor attribution, invalid/revoked-session denial, self-review denial and no mutation after denial. **NOT EXECUTED**.
- New report: `docs/WI_GDI_00B_RUNTIME_REVIEWER_COMPOSITION_AND_EVIDENCE_REVIEW_2026-11-29.md`.
- Current implementation commits in this tranche: `6a5a273b89715222b0d63b4daa29b64687b74998`, `5f6a253bbf7b5b3443dfe873cd44c67be16730e2`, `4454e0ff4ec30cdb5b8a1cbe5d3d31b0bacf497b`, `831b63b4dc2f9dfd6ec3232e46d8b3e16def2466`, `d7b04a1140c223e4c294e62282b58c0b7328ff25`, `140962d36d02f33b75dd1de21951288566555663`, `a2d608d6695e0788c9677518f4dd2affab34bc9b`, and the documentation/index commits that follow.
- GDI-00B remains IN_PROGRESS. KnowledgeStore's legacy actor-ID governance writes, complete research caller inventory, graph/DecisionJournal consumer confinement and actor consistency remain open. No acceptance PASS is claimed.
- No tests, scripts, Actions, runtime, workers, providers, paid operations, financial actions, merge, deployment or Whetzy writes occurred.



## 12. KnowledgeStore Owner-governance transaction continuation — 2026-11-29

- Added optional Owner-session authorization to the six existing governance mutations: source registration, enablement, disablement, document review, claim assessment and source-perspective review.
- On the authenticated path, each mutation begins `BEGIN IMMEDIATE`, verifies the live Owner session on that same SQLite connection, derives the canonical actor/reviewer identity from the verified session, and commits the domain mutation with its EventLedger event.
- Legacy actor-ID invocation remains for trusted internal compatibility and is not an HTTP authorization contract.
- Added regression tests for transaction-bound verification, revoked-session denial without mutation, and canonical Owner attribution despite a spoofed reviewer ID. **NOT EXECUTED**.
- No new HTTP write routes were exposed. Caller inventory and separation of trusted internal primitives from public service boundaries remain required.
- GDI-00B remains IN_PROGRESS; no acceptance PASS is claimed.


## 13. Knowledge and institutional projection composition — 2026-11-29

- Added transaction-bound Owner-session paths to six KnowledgeStore governance writes. Authenticated calls verify Owner inside the same `BEGIN IMMEDIATE` transaction; canonical Owner identity replaces caller-supplied reviewer/assessor IDs.
- RuntimeHost now prepares the existing InstitutionalGraph, FGT-only graph façade and DecisionJournal over the canonical WI database/EventLedger. Mission Control validates database and OwnerSessionAuthority identity before attaching them.
- Mission Control host attachment now validates reviewer, graph and journal dependencies before mutating server references; failed attachment leaves the server unattached.
- Regression tests authored for KnowledgeStore session revocation/canonical actor attribution and Mission Control graph/journal attachment/atomic rejection. **NOT EXECUTED**.
- These graph/journal services remain dormant: no new HTTP route, agent tool, worker or runtime activation.
- Remaining GDI-00B work: inventory all KnowledgeStore and ResearchIntelligence callers; prove raw graph and DecisionJournal methods are not exposed to untrusted callers; review compartment policy and EventLedger actor consistency; add real-authority concurrency/revocation coverage; execute exact-SHA verification.


## 14. RuntimeHost attachment atomicity correction — 2026-11-29

- Mission Control now requires RuntimeHost and the HTTP server to share the exact same OwnerSessionAuthority object before attachment.
- Reviewer, graph, DecisionJournal and OwnerCoordinationBridge dependencies are validated/constructed before any in-memory server reference is changed. Identity failure leaves the server unattached.
- Added tests for canonical Owner authority, graph/journal attachment and no partial mutation on identity mismatch. **NOT EXECUTED**.


## 15. Repeatable GDI-00B consumer inventory — 2026-11-29

- Added `scripts/wi_gdi_consumer_inventory.py`, a standard-library AST discovery tool covering `src/` and `tests/` for KnowledgeStore, ResearchIntelligence, InstitutionalGraph, InstitutionalGraphOwnerAccess and DecisionJournal.
- The report includes target class definitions, imported constructor aliases, constructor calls, candidate method-call references and parse errors. Candidate references require manual triage; they are not proof of receiver type, runtime reachability, authorization or compartment enforcement.
- Added `tests/test_gdi_consumer_inventory.py` for import-alias/constructor/method discovery and explicit parse-error reporting.
- Added `docs/WI_GDI_00B_REPEATABLE_CONSUMER_INVENTORY_TOOL_2026-11-29.md` and indexed it in `docs/INDEX.md`.
- Reproduction commands:
  - `python scripts/wi_gdi_consumer_inventory.py --output .wi-verification/gdi-consumer-inventory.json`
  - `python -m unittest discover -s tests -p test_gdi_consumer_inventory.py -v`
- **Neither command was executed.** The regression source is AUTHORED / NOT EXECUTED. No output inventory, test pass, runtime proof or GDI-00B closure is claimed.
- This is audit tooling only: no application service behavior, schema, database, dependency, provider setting, credential, allowlist, worker, financial operation or Whetzy repository state changed.
- Next: run against the exact candidate checkout in the clean local verification phase; manually reconcile every candidate with RuntimeHost construction, Mission Control routes, worker/agent composition and trusted internal callers. Continue with EventLedger actor consistency, graph/journal confinement and compartment policy.
- GDI-00B remains IN_PROGRESS; no acceptance control or wave is promoted. PR #25 remains Draft, unmerged and undeployed.



## 16. InstitutionalGraph / DecisionJournal trust-boundary audit — 2026-11-29

- Added `docs/WI_GDI_00B_GRAPH_JOURNAL_TRUST_BOUNDARY_FOLLOWUP_2026-11-29.md` and indexed it.
- Reconfirmed that InstitutionalGraph raw primitives still permit calls without OwnerSessionAuthority, while the Owner façade verifies FGT inside the transaction. The façade does not yet enforce departmental compartment membership; raw neighbor reads have no compartment filter.
- Reconfirmed that DecisionJournal Owner-authenticated outcome resolution/read snapshots are transaction-bound. Three explicit runtime-authenticated write alternatives now exist and are bound to the exact RuntimeHost SessionAuthority; legacy write primitives remain trusted-internal only. Raw get/scoring projections remain internal-only.
- This audit identified the DecisionJournal runtime-authenticated write tranche documented in sections 17–19. It did not expose a route, agent tool or worker.
- No tests, scripts, Actions, runtime, workers, providers, financial operations, database mutations, merge, deployment or Whetzy writes occurred during the audit itself.
- GDI-00B remains IN_PROGRESS; graph compartment enforcement, raw primitive confinement and complete EventLedger actor-source reconciliation remain open.

## 17. DecisionJournal runtime-authenticated write facades — 2026-11-29

- Added `DecisionJournal.create_authenticated()`, `DecisionJournal.create_from_envelope_authenticated()` and `DecisionJournal.add_forecast_authenticated()` in `src/wi/institutional.py`.
- Both require the trusted runtime SessionAuthority to share the exact SQLite database, verify the live runtime session after `BEGIN IMMEDIATE`, derive agent ID/runtime version from the verified principal, and append the EventLedger event in the same transaction.
- The authenticated create path derives `decision_owner`; the authenticated forecast path does not accept caller-supplied forecaster identity or runtime version.
- Added six regression methods in `tests/test_institutional.py` and three in `tests/test_decision_envelope.py` for transaction-bound verification, canonical attribution, revocation, authority/database substitution and rollback.
- Added `docs/WI_GDI_00B_DECISION_JOURNAL_RUNTIME_AUTH_WRITE_FACADES_2026-11-29.md` and indexed it.
- **Tests are AUTHORED / NOT EXECUTED.** The authenticated facades are not called by a public route, agent tool or worker. Legacy create/forecast/envelope methods remain trusted internal primitives; raw read-projection confinement remains open.
- No schema, migration, runtime, worker, provider, agent assignment, paid/financial operation, deployment, merge or Whetzy repository state changed. No tests or scripts were executed.
- GDI-00B remains IN_PROGRESS; no acceptance PASS or wave closure is claimed.


## 18. Authenticated DecisionJournal envelope submission — 2026-11-29

- Added `DecisionJournal.create_from_envelope_authenticated()` in `src/wi/institutional.py`.
- The method validates the evidence envelope, verifies SessionAuthority inside `BEGIN IMMEDIATE`, and requires the authenticated agent ID and runtime version to match the envelope's PROPOSER opinion. The canonical principal supplies the stored decision owner and EventLedger actor/version.
- Added three regression methods in `tests/test_decision_envelope.py`: successful proposer/session match with transaction verification, mismatched/revoked principal denial without mutation, and audit-append rollback.
- Together with the six DecisionJournal tests in `tests/test_institutional.py`, nine regression methods cover the three authenticated write facades. **All remain AUTHORED / NOT EXECUTED.**
- The methods are not yet called by Mission Control, an agent tool or a worker. RuntimeHost and Mission Control now enforce exact SessionAuthority object identity during composition; raw read projections and graph compartment enforcement remain open.
- Added the follow-up to `docs/WI_GDI_00B_DECISION_JOURNAL_RUNTIME_AUTH_WRITE_FACADES_2026-11-29.md`. The document is already indexed.
- No tests, scripts, Actions, runtime, workers, providers, paid/financial operations, deployment, merge or Whetzy writes occurred. No schema migration was introduced.
- GDI-00B remains IN_PROGRESS; no acceptance PASS or wave closure is claimed.

## 19. DecisionJournal negative-path expansion — 2026-11-29

- Added two additional tests in `tests/test_institutional.py`: forecast/EventLedger rollback and split-SessionAuthority database rejection.
- The current DecisionJournal runtime-authenticated write tranche contains nine authored regression methods: six in `tests/test_institutional.py` and three in `tests/test_decision_envelope.py`. **None have been executed.**
- The methods still require reviewed production consumer wiring and independent review. RuntimeHost/Mission Control authority identity is now bound, but this does not close GDI-00B.


## 20. PR #25 base divergence reconciliation — 2026-11-29

- Current `main` is four commits ahead of PR #25's recorded base.
- The four paths are documentation only: `docs/INDEX.md`, this handoff, the DecisionJournal facade note and the repeatable consumer inventory note.
- The candidate keeps the later, more complete implementation record and corrected test-discovery command; it does not overwrite these with stale main statements.
- Reconciliation is documented in `WI_PR25_DOCUMENTATION_BASE_DIVERGENCE_RECONCILIATION_2026-11-29.md` and indexed.
- No merge, rebase, cherry-pick or force-push was performed. The PR remains diverged and GitHub reports `mergeable=false`.
- Exact-HEAD PR-triggered workflow runs returned zero. Tests and scripts remain unexecuted.

## 21. Prior live candidate snapshot — superseded

The earlier snapshot in this section is historical and superseded by section 27. Always re-fetch PR #25 metadata and compare current `main` before making merge or release decisions.

## 22. Canonical DecisionJournal RuntimeHost authority binding — 2026-11-29

- `DecisionJournal.__init__()` now accepts and validates the canonical RuntimeHost `SessionAuthority`.
- RuntimeHost constructs the journal with the exact `sessions` object used by agent runtime sessions.
- All three authenticated write methods now reject authority substitution by object identity, even when a substitute authority points to the same SQLite database.
- Mission Control's attachment gate now requires `decision_journal.runtime_sessions is runtime_host["sessions"]`; the check occurs before in-memory attachment.
- Added a positive/negative DecisionJournal authority-substitution regression and a Mission Control no-partial-attachment regression. The positive attachment fixture now uses the same canonical object. These additional tests are AUTHORED / NOT EXECUTED.
- Added and indexed `WI_GDI_00B_DECISION_JOURNAL_CANONICAL_RUNTIME_BINDING_2026-11-29.md`.
- The authenticated-write regression tranche now contains ten methods (seven in `tests/test_institutional.py`, three in `tests/test_decision_envelope.py`); the Mission Control attachment regression is additional. **All new tests remain AUTHORED / NOT EXECUTED.**
- No route, agent tool or worker was added. Raw DecisionJournal read projections remain internal primitives. InstitutionalGraph compartment enforcement and EventLedger actor-source reconciliation remain open.
- No tests, scripts, Actions, runtime, workers, providers, paid/financial operations, deployment, merge or Whetzy writes occurred. No schema migration was introduced.
- GDI-00B remains IN_PROGRESS; no acceptance PASS or wave closure is claimed.


## 23. GDI AST inventory DecisionJournal API correction — 2026-11-29

- Corrected `scripts/wi_gdi_consumer_inventory.py`: its DecisionJournal target map previously listed obsolete method names and omitted the live API.
- Added the complete current set of legacy writes, authenticated writes, Owner read/resolve methods and raw/authenticated Brier projections.
- Expanded `tests/test_gdi_consumer_inventory.py` to detect the DecisionJournal constructor, authenticated envelope write and raw Brier-score read candidate.
- Updated `WI_GDI_00B_REPEATABLE_CONSUMER_INVENTORY_TOOL_2026-11-29.md` with the correction and limitations.
- Tests and script remain NOT EXECUTED. This is static tooling improvement, not proof of call reachability or security closure.
- GDI-00B remains IN_PROGRESS; no acceptance PASS or wave closure is claimed.


## 24. EventLedger actor attribution inventory tooling — 2026-11-29

- Added `scripts/wi_eventledger_actor_inventory.py` to enumerate source-level EventLedger append candidates and their actor/version expressions, event metadata and source scopes.
- Added `tests/test_eventledger_actor_inventory.py` for canonical actor-expression capture, missing identity reporting, scope retention and parse-error visibility.
- Added `WI_GDI_00B_EVENTLEDGER_ACTOR_INVENTORY_2026-11-29.md` and indexed it.
- This is static discovery only. It does not authenticate actor expressions or prove transaction sharing. Tests and script remain NOT EXECUTED.
- Next: classify each candidate as transaction-bound Owner, transaction-bound runtime principal, bounded system principal or legacy caller-asserted identity; do not rewrite historical ledger events.
- GDI-00B remains IN_PROGRESS; no acceptance PASS or wave closure is claimed.

## 25. Fail-closed DecisionJournal canonical binding — 2026-11-29

- `DecisionJournal._require_runtime_authority()` now rejects an unbound journal before accepting a method-supplied authority. Runtime-authenticated writes require the exact canonical SessionAuthority injected at construction.
- Updated DecisionJournal and envelope regression fixtures to use the canonical authority object.
- Added a negative test proving an unbound journal rejects a valid caller-supplied same-database SessionAuthority without persisting a decision.
- The authenticated-write test inventory is now ten methods: seven in `tests/test_institutional.py`, three in `tests/test_decision_envelope.py`. Mission Control attachment tests are additional.
- Tests remain AUTHORED / NOT EXECUTED. No tests, scripts, Actions or runtime were executed.
- GDI-00B remains IN_PROGRESS; no acceptance PASS or wave closure is claimed.

## 26. DecisionJournal authenticated response minimization — 2026-11-29

- `create_authenticated()` and `create_from_envelope_authenticated()` now return only the proposal fields and EventLedger event produced by their own transaction.
- Removed the post-commit call to raw `get()` from both authenticated creation paths. The raw projection includes forecasts from all agents; a concurrent forecast could otherwise be disclosed to a proposal creator.
- Strengthened the existing regression methods by patching raw `get()` to raise during authenticated creation. The ten-method authenticated-write test inventory remains unchanged; no new method count is claimed.
- Tests and scripts remain NOT EXECUTED. GDI-00B remains IN_PROGRESS.


## 27. Live PR #25 snapshot before handoff refresh — 2026-11-29

- PR #25 remains OPEN / DRAFT / UNMERGED; branch `integration/wi-single-release-2026-11-28`.
- Exact candidate HEAD observed: `cb02381ab9181fba27bf9c2525293ffd6d24c8a1`.
- PR metadata: 3,774 commits; 573 changed files; +111,944 / -1,508.
- Comparison against current `main`: 3,774 ahead / 4 behind; status `diverged`.
- GitHub reports `mergeable=false`.
- Exact-HEAD PR-triggered workflow runs: 0.
- Static source-presence checks passed for the canonical DecisionJournal binding, all three authenticated writes, fail-closed unbound behavior, minimized authenticated write responses, RuntimeHost injection, Mission Control identity gate, corrected AST target map, EventLedger inventory artifacts and documentation index references. These checks are not execution tests.
- Authored regression methods: seven DecisionJournal tests in `tests/test_institutional.py`, three envelope tests in `tests/test_decision_envelope.py`, plus Mission Control and inventory-tool tests. None were executed.
- This is a pre-handoff-commit snapshot; refresh live PR metadata after this file update. No merge, rebase, deployment, runtime/worker/provider activation, financial operation or Whetzy write occurred.
- GDI-00B remains IN_PROGRESS. No acceptance control, wave or release is promoted.


## 28. ResearchIntelligence canonical Owner authority attachment — 2026-11-29

- Static inspection confirmed that normal Mission Control startup assigns its exact `OwnerSessionAuthority` instance to both KnowledgeStore and ResearchIntelligence, while RuntimeHost creates the OwnerGrantedReviewerAuthority with the canonical Owner/runtime session authorities.
- Found a missing attachment invariant: `attach_runtime_host()` verified the reviewer authority's OwnerSessionAuthority identity but did not independently verify `research_intelligence.owner_sessions` identity.
- Hardened the attachment gate to require `research_intelligence.owner_sessions is server.owner_sessions`, in addition to the existing reviewer database, Owner ID, runtime-session and reviewer Owner-session identity checks.
- Added `test_runtime_host_attach_rejects_research_owner_authority_substitution_without_partial_mutation`. It asserts rejection before any partial attachment state is committed. **AUTHORED / NOT EXECUTED.**
- Added and indexed `WI_GDI_00B_RESEARCH_OWNER_AUTHORITY_CANONICAL_BINDING_2026-11-29.md`.
- No tests, scripts, Actions, runtime, workers, providers, paid services, financial operations, deployment, merge or Whetzy writes occurred. No schema or persisted data changed.
- This closes one composition identity gap only. It does not complete the ResearchIntelligence/KnowledgeStore caller inventory, graph compartment policy or GDI-00B.


## 29. KnowledgeStore canonical Owner authority attachment — 2026-11-29

- Extended the RuntimeHost attachment gate to validate an attached KnowledgeStore before any in-memory mutation: its configured Owner ID must match Mission Control's coordination Owner, and its `owner_sessions` must be the exact Mission Control `OwnerSessionAuthority` object.
- This mirrors the ResearchIntelligence composition guard added in section 28. Normal Mission Control startup already assigns the canonical authority; the attachment gate now independently enforces it.
- Added `test_runtime_host_attach_rejects_knowledge_owner_authority_substitution_without_partial_mutation`. **AUTHORED / NOT EXECUTED.**
- Updated and re-indexed `WI_GDI_00B_RESEARCH_OWNER_AUTHORITY_CANONICAL_BINDING_2026-11-29.md` to cover both ResearchIntelligence and KnowledgeStore.
- This is object-identity composition hardening only. It does not authenticate KnowledgeStore's legacy actor-ID methods, authorize connector/reviewer operations, or close GDI-00B.
- No tests, scripts, Actions, runtime, workers, providers, paid services, financial operations, deployment, merge or Whetzy writes occurred.


## 30. Research authority guard made unconditional — 2026-11-29

- A follow-up review found the ResearchIntelligence OwnerSessionAuthority identity check was nested under the optional reviewer-authority branch.
- Moved the ResearchIntelligence identity check ahead of that branch: whenever ResearchIntelligence is attached, it must use Mission Control's exact canonical OwnerSessionAuthority, even if the reviewer service is absent.
- Added `test_runtime_host_attach_checks_research_owner_authority_even_without_reviewer_service`. **AUTHORED / NOT EXECUTED.**
- Updated `WI_GDI_00B_RESEARCH_OWNER_AUTHORITY_CANONICAL_BINDING_2026-11-29.md` with the fail-closed optional-service case.
- No tests, scripts, Actions, runtime, workers, providers, paid services, financial operations, deployment, merge or Whetzy writes occurred.


## 31. KnowledgeStore / ResearchIntelligence consumer-boundary matrix — 2026-11-29

- Manually inspected method surfaces in `src/wi/knowledge.py` and `src/wi/research_intelligence.py`, plus Mission Control GET/POST routing.
- Confirmed inspected Mission Control KnowledgeStore GET routes call Owner-authenticated read facades only; no KnowledgeStore write route was found in the inspected POST handler. The inspected ResearchIntelligence route exposes only Owner-authenticated `summary_authenticated`; no source/claim/evidence/promotion write route was found there.
- Classified raw KnowledgeStore ID-based governance methods, connector ingestion, reviewed document-byte retrieval, raw reads and authenticated Owner read facades in `WI_GDI_00B_KNOWLEDGE_RESEARCH_CONSUMER_BOUNDARY_MATRIX_2026-11-29.md`.
- Classified ResearchIntelligence source/claim/evidence intake, legacy reviewer-ID review, authenticated reviewer review, deterministic assessment, legacy ID-based promotion, authenticated promotion and raw/Owner reads in the same document.
- Explicitly recorded that object-identity binding of OwnerSessionAuthority does not authenticate free-form actor/reviewer IDs or raw method calls. No blanket Owner-only restriction was added to connector intake; future adapters must supply canonical authenticated service identity.
- Corrected `scripts/wi_gdi_consumer_inventory.py` to include KnowledgeStore `record_source_perspective` and raw `summary`; expanded the fixture assertions in `tests/test_gdi_consumer_inventory.py`. **AUTHORED / NOT EXECUTED.**
- Added and indexed `WI_GDI_00B_KNOWLEDGE_RESEARCH_CONSUMER_BOUNDARY_MATRIX_2026-11-29.md`.
- No tests, scripts, Actions, runtime, workers, providers, paid services, financial operations, deployment, merge or Whetzy writes occurred.
- GDI-00B remains open: full caller inventory, connector identity verification, document-byte scoped-reader decision, graph compartment policy and authorized local test execution remain outstanding.


## 32. Canonical KnowledgeStore / ResearchIntelligence database attachment — 2026-11-29

- Extended `attach_runtime_host()` so an attached KnowledgeStore must match Mission Control's canonical database path, OwnerSessionAuthority object and configured Owner ID.
- Extended the unconditional ResearchIntelligence composition check to require the same canonical database path, OwnerSessionAuthority object and configured Owner ID, even when no reviewer authority is supplied.
- Preserved the reviewer authority's separate exact database / Owner / OwnerSessionAuthority / RuntimeHost SessionAuthority checks.
- Added regressions for KnowledgeStore database substitution and ResearchIntelligence database substitution without reviewer service. Updated earlier ResearchIntelligence attachment fixtures to satisfy the now-explicit canonical composition contract. **AUTHORED / NOT EXECUTED.**
- Updated `WI_GDI_00B_KNOWLEDGE_RESEARCH_CONSUMER_BOUNDARY_MATRIX_2026-11-29.md` with the new composition invariant and limitations.
- No tests, scripts, Actions, runtime, workers, providers, paid services, financial operations, deployment, merge or Whetzy writes occurred.
- This is fail-closed attachment validation, not a DB migration or a GDI-00B closure.


## 33. Document bytes, connector identity and graph/journal read boundaries — 2026-11-29

- Added `docs/WI_GDI_00B_DOCUMENT_BYTES_CONNECTOR_AND_GRAPH_READ_BOUNDARIES_2026-11-29.md` and indexed it in `docs/INDEX.md`.
- KnowledgeStore `get_reviewed_document_bytes()` enforces REVIEWED state and current source/document rights in one read snapshot, but does not authenticate a caller or enforce department/compartment/claim scope. It returns complete document bytes. No Mission Control byte route was identified; keep the primitive internal until a real consumer and scoped grant are designed.
- ResearchIntelligence source/claim/evidence intake persists caller-provided actor strings. The authenticated reviewer facade protects evidence review only; it does not authenticate intake. No intake adapter or write route was identified in the inspected RuntimeHost/Mission Control surfaces.
- InstitutionalGraph Owner reads authenticate FGT but do not filter graph edges by compartment. No agent-scoped graph read boundary exists in the inspected composition. Do not expose the Owner facade to agents.
- DecisionJournal raw `get()` / `brier_scores()` remain unauthenticated; Owner-authenticated `get_authenticated()` returns all forecasts and is not an agent reader. No HTTP/agent/worker read consumer was established in this inspection.
- No code behavior changed in this tranche; this was source inspection and documentation only. No AST inventory, tests, scripts, Actions, runtime, workers, providers, paid services, financial operations, database writes, deployment, merge or Whetzy writes occurred.
- GDI-00B remains IN PROGRESS. The static inventory and full callsite resolution remain reserved for the authorized local verification phase.


## 34. EventLedger transaction and actor-attribution hardening — 2026-11-29

- Updated `src/wi/ledger.py`: `append_in_transaction()` now rejects a caller connection whose SQLite main database is not the ledger's canonical database and requires an already active caller-owned transaction.
- Clarified in code that `actor_id` / `actor_version` are caller-supplied attribution, not authentication. The caller service must verify its Owner/runtime/bounded-system principal on the same connection. The standalone `append()` helper is explicitly not an authorization boundary.
- Added regressions in `tests/test_ledger.py` for wrong-database connections and missing active transactions. **AUTHORED / NOT EXECUTED.**
- Extended `docs/WI_GDI_00B_EVENTLEDGER_ACTOR_INVENTORY_2026-11-29.md` with manual classifications for the inspected DecisionJournal, InstitutionalGraph, ResearchIntelligence and KnowledgeStore service paths; documented why no caller-constructible generic principal token was introduced.
- Updated `docs/INDEX.md`.
- No historical ledger rows, actor fields, hashes or databases were modified. No test/script/AST inventory, Actions, runtime, worker, provider, financial operation, deployment, merge or Whetzy write occurred.
- This is a local write-contract hardening and partial manual provenance classification, not a complete repository-wide callsite reconciliation. GDI-00B remains IN PROGRESS; tests are not executed.


## 35. KnowledgeStore write and caller-identity boundary — 2026-11-29

- Inspected `src/wi/knowledge.py`, its test module and the KnowledgeStore routes in `src/wi/mission_control.py`.
- Confirmed the Owner-token paths for source registration/enablement/disablement, document review, claim assessment and publisher-perspective review verify the live Owner session inside the write transaction. Legacy actor-ID paths only compare a caller-supplied string with configured Owner ID; they are not session authentication.
- Classified `ingest_document` actor ID, `create_claim` author and `attach_evidence` actor ID as caller attribution, not authenticated connector/research principals. Their current transactions enforce domain invariants but do not authenticate the named caller.
- Confirmed the inspected Mission Control KnowledgeStore routes are Owner-authenticated GET facades only; no KnowledgeStore write route was found in that handler.
- Classified raw reads and `get_reviewed_document_bytes()` as internal-only. The latter checks review state and current source rights in one read snapshot but does not authenticate the caller or enforce department/compartment/claim/purpose scope.
- Clarified these contracts in `src/wi/knowledge.py` docstrings and added `docs/WI_GDI_00B_KNOWLEDGE_STORE_WRITE_CALLER_BOUNDARIES_2026-11-29.md`; updated `docs/INDEX.md`.
- No behavior, schema, migration, route or database changed. No tests, scripts, AST inventory or Actions were executed. Tests remain NOT EXECUTED.
- No worker/provider/runtime/paid/financial operation, deployment, merge or Whetzy write occurred. GDI-00B remains IN PROGRESS; full repository caller inventory and bounded connector/research principal design remain open.


## 36. ResearchIntelligence caller and reviewer boundary — 2026-11-29

- Inspected `src/wi/research_intelligence.py`, its test module and Mission Control route wiring.
- Classified source registration, claim creation and evidence submission as caller-attributed intake without authenticated principal verification.
- Classified legacy `review_evidence` as string-ID self-review prevention only; the transaction-bound `review_evidence_authenticated` facade verifies a live claim-scoped reviewer grant on the same write connection.
- Classified `assess_claim` as deterministic rules assessment, not a human/agent review. Legacy `promote_claim` compares supplied Owner/reviewer IDs but does not authenticate sessions; `promote_claim_authenticated` verifies live Owner and claim-scoped reviewer sessions in one transaction and recomputes eligibility.
- Confirmed the inspected Mission Control route exposes only Owner-authenticated ResearchIntelligence summary; no source/claim/evidence/review/promotion write route was found in that handler.
- Clarified the contracts in `src/wi/research_intelligence.py`; added `docs/WI_GDI_00B_RESEARCH_INTELLIGENCE_CALLER_REVIEW_BOUNDARIES_2026-11-29.md`; indexed it.
- No runtime behavior, schema, migration, route or database changed. No tests/scripts/AST inventory/Actions were executed; tests remain NOT EXECUTED.
- No worker/provider/runtime/paid/financial operation, external ingestion, deployment, merge or Whetzy write occurred. GDI-00B remains IN PROGRESS; full repository caller tracing and bounded intake-principal design remain open.


## 37. EventLedger, InstitutionalGraph and DecisionJournal reconciliation — 2026-11-29

- Added compartment-scoped authenticated graph reads in `src/wi/institutional.py`: the Owner facade now requires an explicit compartment, and the query returns only edges whose edge compartment and both endpoint-node compartments match. Cross-compartment edges are withheld from a single-compartment view. Raw unscoped graph reads remain internal-only.
- Added regression intent in `tests/test_institutional.py` for compartment filtering, cross-compartment endpoint suppression and rejection of an authority-bound unscoped read. Updated existing Owner graph-facade calls to specify the compartment. Tests are AUTHORED / NOT EXECUTED.
- Clarified DecisionJournal source contracts: legacy ID/metadata write methods and raw `get` / `brier_scores` are internal-only; authenticated runtime write facades derive canonical actors in the write transaction; Owner reads remain Owner-only; no agent-scoped forecast reader is claimed.
- Clarified EventLedger `list_events` and `list_events_in_transaction` as internal projections whose caller must authenticate/authorize before returning event payloads.
- Inspected Mission Control GET guards: `/api/events`, `/api/presence` and `/api/agents/{id}/events` are Owner-only before dispatch. No direct graph or DecisionJournal HTTP route was found in the inspected handler.
- Added `docs/WI_GDI_00B_EVENTLEDGER_GRAPH_JOURNAL_RECONCILIATION_2026-11-29.md` and indexed it.
- No tests, scripts, AST inventories or Actions were executed. All authored tests remain NOT EXECUTED. No runtime, worker, provider, financial operation, deployment, merge or Whetzy write occurred.
- This tranche closes the scoped graph/ledger/journal source contracts only. Full repository-wide EventLedger and GDI consumer inventory, manual callsite triage, agent/worker exposure verification, exact-SHA tests and independent review remain open. GDI-00B remains IN PROGRESS.


## 38. Real ResearchIntelligence authority composition and inventory coverage — 2026-11-29

### Implementation and regression sources added

- Added four real-authority integration regressions to `tests/test_research_intelligence.py`:
  - `test_real_owner_runtime_reviewer_research_and_ledger_compose_end_to_end` composes the production OwnerSessionAuthority, SessionAuthority, OwnerGrantedReviewerAuthority, ResearchIntelligence and EventLedger over the same SQLite database; performs claim-scoped evidence review and authenticated Owner promotion; checks canonical ledger actor attribution.
  - `test_revoked_real_reviewer_grant_blocks_promotion_without_mutation` verifies that revoking the exact claim-scoped grant prevents promotion and leaves the claim unverified with no promotion row.
  - `test_revoked_real_owner_session_blocks_promotion_without_mutation` verifies the Owner session revocation path.
  - `test_revoked_real_runtime_session_blocks_evidence_review_without_mutation` verifies runtime-session revocation prevents review and ledger append.
- Added `test_runtime_host_attach_wires_real_research_reviewer_authority_and_shared_sessions` to `tests/test_mission_control.py`. It composes real authorities and verifies Mission Control injects the exact reviewer authority into ResearchIntelligence while the host remains `PREPARED_NOT_STARTED` and workers remain stopped.
- All five methods are AUTHORED / NOT EXECUTED. Their presence is not test-pass evidence.

### Static inventory expansion

- `scripts/wi_gdi_consumer_inventory.py` now scans `src/`, `tests/` and `scripts/`, with `files_by_root` report counts.
- `tests/test_gdi_consumer_inventory.py` adds a synthetic script caller regression. Its fixture newline escaping was inspected and corrected. AUTHORED / NOT EXECUTED.
- `scripts/wi_eventledger_actor_inventory.py` now scans `src/` and `scripts/`, emits per-root counts, and detects dotted receiver components containing `ledger` case-insensitively (including common injected names such as `event_ledger`).
- `tests/test_eventledger_actor_inventory.py` adds script-level `append` and `append_in_transaction` candidates, including missing actor attribution. Its fixture newline escaping was inspected and corrected. AUTHORED / NOT EXECUTED.
- The inventories were not run; no generated report or full callsite reconciliation is claimed.

### Documentation

- Created `docs/WI_GDI_00B_REAL_RESEARCH_AUTHORITY_INTEGRATION_2026-11-29.md`.
- Updated `docs/WI_GDI_00B_RESEARCH_INTELLIGENCE_CALLER_REVIEW_BOUNDARIES_2026-11-29.md`.
- Updated `docs/WI_GDI_00B_REPEATABLE_CONSUMER_INVENTORY_TOOL_2026-11-29.md`.
- Updated `docs/WI_GDI_00B_EVENTLEDGER_ACTOR_INVENTORY_2026-11-29.md`.
- Indexed the tranche in `docs/INDEX.md`.

### Key trust-boundary conclusion

The real reviewer authority and Mission Control injection path now have explicit regression source coverage. ResearchIntelligence source registration, claim creation and evidence submission still accept caller-provided attribution and remain trusted internal intake primitives; no new API, worker tool or agent capability was added. Mission Control still exposes only its Owner-authenticated ResearchIntelligence summary route. Do not expose raw intake or legacy ID-based review/promotion methods.

### Verification and safety

- No tests, inventory scripts, Actions or runtime services were executed.
- New tests remain AUTHORED / NOT EXECUTED; no acceptance control was promoted.
- No worker, agent, provider, connector, paid service, external ingestion, financial operation, wallet, signing, trading, external publication or production deployment was activated.
- No database, migration or historical EventLedger row was changed by this tranche.
- No merge, external deployment or Whetzy repository write occurred.
- GDI-00B remains IN_PROGRESS. The generated full AST inventory and manual candidate triage, KnowledgeStore write/caller closure, and final exact-SHA verification remain open.

### Commit and blob evidence

- Research integration tests: commit `98a16a0e05fbaefeb5d5b6498d8eea6a84f7a4a4`, blob `5a4526ca939e477e08da3ee4480fc7613d19da22`.
- Mission Control composition test: commit `fcd8d8e4063175663dfd7ec69d9ea0d970842401`, blob `4f9397309bba7d05b81174e18e296d45caf4c129`.
- GDI consumer scanner: commit `933a1f71fd2c3a45e4a600a47e21d20f8e5af64e`, blob `f10df9590df9a8875d7c6d04088c59e4a36753ea`.
- GDI consumer scanner test after fixture correction: commit `ba07637eee73c56a8d0ec127e255b5ab15cffe52`, blob `a18831991f4783cd205e39b3cd00ceb2b7e61219`.
- EventLedger actor scanner: commit `d03ebbba72ced72fdc98c97a0a9d746f753771da`, blob `fd103f2de44223fcb82715c73d743643a69f8e66`.
- EventLedger scanner test after fixture correction: commit `65f0522305cd8b6cb101de180b6e94b7e13a470d`, blob `47c2312787b6a916af8e1ec2cd70ea9e24429bf9`.
- Research boundary addendum: commit `020221f43aca474d890b42ce536d0a83e8d282c9`.
- GDI consumer inventory documentation addendum: commit `a0740f966e2cc61993e78dbe4716e9ec3a00aa9f`.
- EventLedger inventory documentation addendum: commit `35b4ecc99355ef1ed1d831f3d7e643a4e46b0393`.
- Integration report: commit `2d96d8124c1ca78b754a52d450e8e76a3cb5936a`.
- Index update: commit `53902fdec49198f0b2bfde33b972a12cc6d6ea49`.

This section must be followed by the exact live PR/HEAD metadata after the continuation commits. Do not reuse the previous HEAD as the current snapshot.


## 39. KnowledgeStore authenticated Owner governance regression coverage — 2026-11-29

- Added test_authenticated_claim_assessment_and_source_perspective_use_canonical_owner to tests/test_knowledge.py.
- The new regression uses a real OwnerSessionAuthority and the existing KnowledgeStore Owner-token paths to register/enable a source, review a document, assess a claim and record a publisher perspective. It supplies deliberately spoofed actor/reviewer fields and checks that persisted reviewer/assessor identity and EventLedger actor attribution come from the verified Owner session.
- It instruments the real OwnerSessionAuthority and asserts that all five Owner-token governance operations pass an active SQLite transaction to session verification.
- Existing KnowledgeStore regressions already cover source registration/enablement, revocation denial for source disablement, and Owner-token document review identity. The new method extends claim-assessment and source-perspective coverage; it does not claim complete write-method coverage.
- Clarified src/wi/knowledge.py _authorize_owner_read documentation: when persistent OwnerSessionAuthority exists, the live revocable session is verified over the exact active DB connection; without it, the compatibility environment bootstrap bearer fallback has no per-session revocation semantics. No runtime behavior changed.
- Created docs/WI_GDI_00B_KNOWLEDGE_STORE_OWNER_FACADE_REGRESSION_2026-11-29.md, added an addendum to docs/WI_GDI_00B_KNOWLEDGE_STORE_WRITE_CALLER_BOUNDARIES_2026-11-29.md, and indexed the new report in docs/INDEX.md.
- Test status: AUTHORED / NOT EXECUTED. No KnowledgeStore tests, scripts, AST inventories or Actions ran.
- No connector intake principal, endpoint, worker capability, departmental/agent document-byte entitlement or Whetzy connector was added; a separate Owner-authenticated byte-read facade is documented in the subsequent section. No database, migration, historical event, external ingestion, paid service, financial operation, merge or deployment occurred.
- GDI-00B remains IN_PROGRESS. Complete repository caller triage, raw-read confinement and exact-SHA final verification remain open.

### Commit and blob evidence

- KnowledgeStore Owner regression: commit 51f50ca582f7b33876cfd06410a70d52546f67b4, blob cca2d34cfe155bd6faa39229bcd656915e535c92.
- KnowledgeStore authorization-helper documentation: commit 445e39e26a5c1f2975677f680bed040f8c7030a0, blob cb2bfbcfa57e2806a1a5b5614488fec90a1c4f0b.
- New KnowledgeStore regression report: commit cd5b9828a71773c0ffec54673cec55e10f7c9bd6.
- KnowledgeStore boundary addendum: commit efa299a772cc6fe8eedad0c1e93c99ee4456d2c0.
- Index update: commit 47b09fea09341711c5516d60ee1259eabacacad9.


## 40. Owner-authenticated reviewed-document byte reader — 2026-11-29

### Code and trust boundary

- Added KnowledgeStore._get_reviewed_document_bytes_in_transaction() to centralize the existing document/source join and review/rights checks on a caller-owned SQLite transaction.
- Kept get_reviewed_document_bytes() as an explicitly internal-only raw primitive. It still does not authenticate a caller or enforce department, compartment, claim or purpose scope.
- Added get_reviewed_document_bytes_authenticated(document_id, owner_token). It requires persistent OwnerSessionAuthority, begins a read transaction, rejects the legacy bootstrap bearer fallback, verifies the live revocable Owner session on that exact connection, and then calls the shared transaction-local rights/review helper.
- The authenticated facade is Owner-only. It is not a departmental or agent reader, and no Mission Control HTTP route was added.
- Clarified KnowledgeStore authorization documentation: the shared helper retains a bootstrap bearer fallback for legacy governance paths, but the new full-byte reader requires persistent OwnerSessionAuthority and rejects that fallback.
- Added test_authenticated_reviewed_bytes_require_live_owner_session and test_authenticated_reviewed_bytes_fail_closed_without_persistent_sessions to tests/test_knowledge.py. The real OwnerSessionAuthority is instrumented to prove transaction-bound verification; the tests cover successful retrieval, suspension after source disablement while the Owner remains valid, rejection after Owner-session revocation and denial when persistent session authority is absent. AUTHORED / NOT EXECUTED.

### Inventory and documentation

- Added get_reviewed_document_bytes_authenticated to the KnowledgeStore method inventory in scripts/wi_gdi_consumer_inventory.py.
- Expanded tests/test_gdi_consumer_inventory.py's synthetic fixture/assertions to require discovery of the authenticated byte-read facade. AUTHORED / NOT EXECUTED.
- Updated docs/WI_GDI_00B_KNOWLEDGE_STORE_WRITE_CALLER_BOUNDARIES_2026-11-29.md to distinguish raw internal byte retrieval from the new Owner-only read facade.
- Updated docs/WI_GDI_00B_KNOWLEDGE_STORE_OWNER_FACADE_REGRESSION_2026-11-29.md and docs/WI_GDI_00B_REPEATABLE_CONSUMER_INVENTORY_TOOL_2026-11-29.md.
- No raw-read API, worker/agent tool, connector route or departmental entitlement was added.

### Verification and safety

- Tests, scripts, AST inventories and Actions remain NOT EXECUTED.
- No database or historical EventLedger data was modified; no external ingestion or connector was activated.
- No worker, agent, provider, paid service, wallet/signing, trading, financial operation, merge, external deployment or Whetzy write occurred.
- This closes only the Owner-authenticated byte-read service facade at source/test level. Departmental and purpose-scoped reads, raw-reader confinement, complete KnowledgeStore caller triage and exact-SHA verification remain open. GDI-00B remains IN_PROGRESS.

### Commit and blob evidence

- KnowledgeStore Owner byte-reader code (including persistent-session requirement): commit c1bf5282344f98023ac6654dc3f3b1ba186e8b15, blob e0ee2cdfa0b0dc490efda9cc1ad99899149da72a.
- KnowledgeStore byte-read tests (source-disablement, Owner revocation and missing persistent authority included): commit 4e21944d51fd94c4c75ba0366da325fa811b069e, blob 8a9dc1b94eef7ec9756c33ea42aed21284c92493.
- GDI consumer scanner target: commit 762b92fd8daab91d7a653591df36920603045f13, blob 2aea81adf9bb40cf23aaa1730e97f88dbaec60e3.
- GDI consumer scanner regression: commit 673526eccd21ad4e41dada12865f75cb36f6b675, blob b089ca2d5622d8175b4e89589ae22394db214efa.
- KnowledgeStore regression report (Owner-only byte reader, revocation and rights revalidation): commit 79ecfab082999404d51b76451ed3e8bc20783993, blob 740c201c8a145daf0bf3a4bbb6a8a4d7736873d1.
- KnowledgeStore boundary matrix (raw vs Owner-only byte reader and persistent-session requirement): commit 82374db0bb62619e2201ad594c4bc9b485c958d4, blob d9c29c5e4844dee41faddd22ec050653ec447c78.
- Repeatable inventory documentation: commit caccd8c7d78f71bbb63ade5b565fabad1e34b508, blob 87e9b21dede8b2d35073fff714c932dbf1099492.


## 41. Mission Control KnowledgeStore read-only HTTP enforcement — 2026-11-29

### Code hardening

- Added an early guard in `src/wi/mission_control.py` immediately after POST path normalization. The exact `POST /api/knowledge` base path and every nested `POST /api/knowledge/*` path return HTTP 405 before reaching the generic POST/coordination-message fallback.
- The four existing KnowledgeStore GET routes remain Owner-authenticated service projections: summary, sources, documents and claims.
- Unknown KnowledgeStore GET paths, including a hypothetical document-byte endpoint, remain 404. The authenticated Owner byte-read service facade is not exposed over HTTP.
- Source inspection found Mission Control constructs the canonical KnowledgeStore instance and binds the canonical OwnerSessionAuthority. RuntimeHost constructs its separate KnowledgeRegistry; its inspected construction path did not create KnowledgeStore or call the KnowledgeStore raw ingestion/byte APIs. This is static composition evidence only, not a proof against dynamic or indirect callers.
- No KnowledgeStore write route, connector principal, worker tool, agent tool or byte-read route was added.

### Regression source

- Added `test_knowledge_http_boundary_rejects_posts_and_raw_byte_routes` to `tests/test_mission_control.py`.
- The test sends Owner-authenticated POST requests to the exact namespace base, source, document-byte and claim-review-shaped KnowledgeStore paths and requires HTTP 405.
- It requests a hypothetical raw-byte GET path with a valid Owner session and requires HTTP 404.
- Before and after the requests, the test compares counts for EventLedger rows, coordination messages, KnowledgeStore sources, documents and claims. All counts must remain equal, so generic message fallback and KnowledgeStore mutation are both guarded.
- Test is AUTHORED / NOT EXECUTED.

### Documentation

- Created `docs/WI_GDI_00B_MISSION_CONTROL_KNOWLEDGE_READ_ONLY_HTTP_BOUNDARY_2026-11-29.md`.
- Added a route-boundary addendum to `docs/WI_GDI_00B_KNOWLEDGE_STORE_WRITE_CALLER_BOUNDARIES_2026-11-29.md`.
- Indexed the new report in `docs/INDEX.md`.

### Verification and safety

- No tests, scripts, AST inventories, Actions, runtime processes or HTTP services were executed or started.
- No KnowledgeStore rows, coordination messages or historical EventLedger rows were changed by this source-only tranche.
- No connector, provider, worker, agent, external ingestion, paid service, financial operation, wallet, signing, trading, external publication, merge, external deployment or Whetzy repository write occurred.
- This closes the HTTP POST fall-through risk for the inspected KnowledgeStore namespace at source/test level. It does not complete the repository-wide caller inventory or authorize a future connector.
- GDI-00B remains IN_PROGRESS pending generated/manual AST inventory review, real intake-principal requirements, raw primitive confinement, exact-SHA tests, browser E2E and independent security acceptance.

### Commit and blob evidence

- Mission Control read-only POST guard, including the exact namespace base path: commit `0df3fece6a558f42d67e38db2c135f68de55d60c`, blob `c32c6ecc06a4d18511df72770c098635b88d4079`.
- Mission Control HTTP regression (including the exact namespace base path): commit `9f5b75bad86d267b61ee305ab22acb60401d3b38`, blob `3d18963e067e3d6d957eb68eb2ad1113b9e9007f`.
- New route-boundary report, including exact base-path refusal: commit `00bfef3728154ee676d77fc5ab0e00dc99ac5252`, blob `917bac700351b1213c499f9990ecdcef8b5d4d15`.
- KnowledgeStore caller-boundary addendum: commit `870d9091a87aac188bc919c316e681ec3e503596`, blob `fb2e6c0afea611c99dc6f1c700b0110f669d9cbc`.
- Index update: commit `8707f182715eb9f2785ba041f4e793ca20d93c30`, blob `c6ff7b80e103b923a0f7858ae9bd72f5f3726d66`.

The exact PR #25 head and acceptance registry snapshot must be fetched after this section is committed; do not reuse the previous HEAD metadata.


## 42. Exact candidate snapshot after KnowledgeStore HTTP boundary — 2026-11-29

- Canonical PR: [#25](https://github.com/Neopram/whetzy-intelligence/pull/25), branch `integration/wi-single-release-2026-11-28`, target `main`.
- Exact candidate HEAD fetched after the section 41 boundary work: `135b8ea01c63c45c7ce55ffc1ce2f0644e086868`.
- PR metadata: OPEN, DRAFT, unmerged, `mergeable=false`; 3,880 commits; 582 changed files; +113,964 / -1,516.
- Exact-HEAD pull-request workflow runs returned: 0. No passing CI or test execution is inferred.
- Re-fetched source confirms the namespace-wide POST guard is placed before generic POST dispatch and denies both `/api/knowledge` and nested paths. The regression test is present and checks 405, hypothetical raw-byte GET 404, and unchanged EventLedger/message/KnowledgeStore row counts.
- Re-fetched at this HEAD: `src/wi/mission_control.py`, `tests/test_mission_control.py`, `docs/INDEX.md`, and `docs/WI_GDI_00B_MISSION_CONTROL_KNOWLEDGE_READ_ONLY_HTTP_BOUNDARY_2026-11-29.md`. This is source-presence verification only; the test was not run.
- Tests and static inventory scripts remain deferred to the authorized final verification phase. The new HTTP regression is AUTHORED / NOT EXECUTED.
- No Actions were triggered; no runtime/HTTP service/worker/provider was started; no connector, external ingestion, paid service, financial operation, wallet, signing, trading, external publication, merge, deployment or Whetzy write occurred.
- This tranche closes the inspected KnowledgeStore HTTP POST fall-through risk at source/test level only. GDI-00B remains IN_PROGRESS: generated and manually reconciled AST inventories, raw primitive confinement, bounded intake-principal design, exact-SHA tests, browser E2E and independent security acceptance remain open.


## 43. KnowledgeStore live-rights revalidation at evidence attachment, assessment and perspective creation — 2026-11-29

### Finding

A reviewed document could be attached to a claim while current rights checks were not repeated, and claim assessment counted stored evidence rows without rejoining the current document/source state. Disabling a source or restricting a source/document right after evidence attachment could therefore leave stale evidence eligible for a later `SUPPORTED` / `CONTRADICTED` / `CONTESTED` assessment.

### Code hardening in src/wi/knowledge.py

- Added `_require_current_reviewed_document(row)` and `_get_current_reviewed_document_row(db, document_id)` to centralize the current eligibility test.
- Eligibility now requires: document remains `REVIEWED`; source remains enabled; current source license is not `unknown` or `permission_required`; document rights are not `unknown` or `permission_required`.
- The reviewed-byte read helper now reuses the same current-rights helper, so retrieval and evidence use cannot drift on review/rights rules.
- `attach_evidence()` uses the helper inside the same `BEGIN IMMEDIATE` transaction as evidence insertion/EventLedger append. A source disabled after document review is denied before an evidence row/event is written.
- `assess_claim()` joins every attached claim-evidence row to the current document and source state inside the assessment write transaction. Every row must pass the shared eligibility gate before support/refutation counts are calculated. Stale or restricted evidence blocks assessment before claim status, review rows or EventLedger assessment events are mutated.
- `record_source_perspective()` now uses the same helper for every cited document, so a previously reviewed document whose source has since been disabled or restricted cannot support a new publisher perspective.
- Updated method docstrings to state that evidence actor IDs remain caller attribution and do not authenticate a researcher.

### Regression source added

Five tests were added to `tests/test_knowledge.py`:

1. `test_attach_evidence_rechecks_current_source_rights` — refuses attachment after source disablement; no claim-evidence row or evidence-attached event is added.
2. `test_assess_claim_rejects_evidence_after_source_disablement` — denies assessment after source disablement and asserts the claim stays UNVERIFIED with no review row or assessment event.
3. `test_assess_claim_rejects_evidence_after_source_license_restriction` — denies assessment after source license changes to permission_required; no claim/review/ledger mutation occurs.
4. `test_assess_claim_rejects_evidence_after_document_rights_restriction` — denies assessment after document rights change to permission_required; no claim/review/ledger mutation occurs.
5. `test_source_perspective_rejects_evidence_after_source_disablement` — refuses a new publisher perspective after source disablement; no perspective row or perspective-reviewed ledger event is written.

All five methods are AUTHORED / NOT EXECUTED.

### Documentation

- Created `docs/WI_GDI_00B_KNOWLEDGE_EVIDENCE_LIVE_RIGHTS_REVALIDATION_2026-11-29.md`.
- Added an evidence-lifecycle boundary addendum to `docs/WI_GDI_00B_KNOWLEDGE_STORE_WRITE_CALLER_BOUNDARIES_2026-11-29.md`.
- Indexed the new report in `docs/INDEX.md`.

### Scope limits and safety

- This revalidates document/source use rights. It does not authenticate `attach_evidence(actor_id=...)`; raw intake remains a trusted internal primitive and no new connector/research principal or route was invented.
- Historical evidence rows, reviews, documents, claims and EventLedger records are not rewritten when rights change. The new gate prevents restricted/stale evidence from being used as currently eligible evidence until the underlying rights state is legitimately restored.
- No tests, scripts, AST inventories, Actions, runtime processes or HTTP services were executed or started.
- No database, migration, historical evidence row, review record or ledger event was modified by this source-only tranche.
- No connector, ingestion provider, worker, agent capability, paid service, financial operation, wallet, signing, trading, external publication, merge, external deployment or Whetzy repository write occurred.
- GDI-00B remains IN_PROGRESS pending full caller inventory, exact-SHA tests, browser E2E and independent security acceptance.

### Commit and blob evidence

- KnowledgeStore evidence eligibility and claim-assessment hardening: commit `fd6779d021663b4155ed7ec323cbcfdfa870f330`, intermediate blob `2e48dd3279bb528bfc609834c0fbc1522222e8dd`.
- Final KnowledgeStore code including shared source-perspective rights validation and method-contract docstrings: commit `2b84f4d4022e9c750db7177b23b51821b0b8de2d`, blob `621dd98466a3a80116efb8989d62e496179dc3ed`.
- Five evidence-rights regressions including source-perspective creation: commit `b1dc92206c1860663e708481dbb9c9c1a53878dd`, blob `5bcc2c5cf94c709c1c797009adbfe06ab1641502`.
- Updated GDI report including source-perspective live-rights validation: commit `a231cd87b101cda13c37ec11b17235af17233568`, blob `3b948da17be5fc56e0d96267c53096f9de762735`.
- KnowledgeStore boundary addendum including source-perspective rights validation: commit `691b3532ce7dde0af549f25d8daa87dd855d41e0`, blob `00114a70bc66b87906ac046ff932c25275fd5152`.
- Index update: commit `cb361b7cf5eb2f58f1c2b54f99414929074feeea`, blob `ffa81b0f707986620530f0d9be48cd5f28155e9c`.

Fetch exact live PR #25 metadata after this section commit; do not reuse the previous HEAD snapshot.


## 44. Exact candidate snapshot after KnowledgeStore evidence-rights revalidation — 2026-11-29

- Canonical PR: [#25](https://github.com/Neopram/whetzy-intelligence/pull/25), branch `integration/wi-single-release-2026-11-28`, target `main`.
- Exact candidate HEAD after the KnowledgeStore evidence, perspective and documentation commits: `baae1819cbe36966f378b8a40f4fc0219c7c4dad`.
- PR metadata: OPEN, DRAFT, unmerged, `mergeable=false`; 3,895 commits; 583 changed files; +114,317 / -1,516.
- Pull-request workflow runs returned for this exact HEAD: 0. No green CI or executed-test evidence is inferred.
- Canonical continuation acceptance registry: 214 controls — 4 PASS, 141 IN_PROGRESS, 67 NOT_STARTED, 2 BLOCKED. This tranche promoted no control.
- The five current-rights regressions in `tests/test_knowledge.py`, the shared KnowledgeStore eligibility helper and its use by byte retrieval, evidence attachment, claim assessment and source-perspective creation are present at this candidate ref. They remain AUTHORED / NOT EXECUTED.
- Mission Control's read-only KnowledgeStore POST guard and its no-fall-through regression are also present. The guard refuses the exact `/api/knowledge` base path and nested paths before generic coordination dispatch.
- No tests, scripts, AST inventories or Actions were run. No runtime, HTTP service, workers, providers, connectors, external ingestion, paid service, financial operation, merge, deployment or Whetzy write occurred.
- This remains an implementation candidate, not an accepted or production-verified release. GDI-00B and all twelve legacy wave gates remain open.


## 45. ResearchIntelligence Owner-authenticated intake facades — 2026-11-29

### Code and trust boundary

- Added `_authenticated_owner_id(db, owner_token)`, which requires persistent OwnerSessionAuthority, verifies the live session on the exact active SQLite connection and checks the configured ResearchIntelligence Owner.
- Added `register_source_authenticated`, `create_claim_authenticated` and `add_evidence_authenticated`. Each begins an immediate write transaction, verifies the Owner in that transaction, persists the canonical verified Owner ID and appends the EventLedger event atomically.
- The authenticated evidence intake records the Owner as submitter, not as independent reviewer. Existing claim-scoped reviewer authentication and separate Owner/reviewer promotion gates remain unchanged.
- Legacy `register_source`, `create_claim` and `add_evidence` remain trusted internal primitives with caller-attributed IDs. No connector, HTTP route, worker capability or agent intake principal was invented.

### Regression source and inventory

- Added `test_authenticated_intake_binds_owner_identity_and_transaction` and `test_authenticated_intake_rejects_revoked_or_missing_owner_session_without_mutation` to `tests/test_research_intelligence.py`.
- Tests cover three transaction-bound Owner checks, canonical actor attribution in the domain rows and EventLedger, and fail-closed denial without source/claim mutations.
- Added all three facades to `scripts/wi_gdi_consumer_inventory.py`; expanded the synthetic operational-script inventory regression to detect calls to them.
- Tests and inventory scripts remain AUTHORED / NOT EXECUTED. No AST report was generated.

### Documentation and limits

- Created `docs/WI_GDI_00B_RESEARCH_AUTHENTICATED_INTAKE_2026-11-29.md` and indexed it in `docs/INDEX.md`.
- This tranche establishes a bounded Owner-only intake path; it does not complete repository-wide consumer reconciliation or make the legacy primitives safe for untrusted callers.
- GDI-00B remains IN_PROGRESS pending generated/manual AST triage, raw primitive confinement, exact-SHA tests, browser E2E and independent security acceptance.
- No runtime, HTTP service, worker, provider, connector or external ingestion was started. No paid service, financial transaction, wallet/custody action, signing, trading, merge, deployment or Whetzy write occurred.

### Commit and blob evidence

- Authenticated intake implementation: commit `b9e5eaa63d82ad096f90c8aad49dda0a282ce6a3`.
- Authenticated intake regression tests: commit `ceeb9f580beab6636ec3ca3570e8c9611afa58db`.
- GDI target method inventory: commit `94dfb7ed216ddef5cae413c68347d8c1a2d93f85`.
- GDI synthetic consumer regression: commit `a30cb61aa08472a9db68d88f5d6aeace8c6e046f`.
- New report: commit `c40a9ee55bd757dd729f2061990d341a5b3e6a96`.
- Index update: commit `9ee8179a5add25c35dd1b24eb60d3fa51c220630`.

Fetch exact PR metadata and verify all files after this section commit; do not infer acceptance from the presence of code or tests.


## 46. Expanded Founder authorization and release gates — 2026-11-29

### Authorization change recorded

- Founder explicitly authorized the WI operator to proceed with code integration and, when the release gates are satisfied, merge, production deployment, worker startup, provider activation and financial-service activation. This supersedes the earlier blanket prohibition on those categories of action.
- This is permission to perform those actions when technically and operationally justified; it is not an instruction to bypass readiness gates or to activate every subsystem immediately.
- Financial-service activation does not authorize custody transfers, wallet signing, trading, investment execution, movement of funds, irreversible financial commitments or third-party payments. Those remain separate, transaction-specific Founder approvals.
- Whetzy remains isolated unless a separately documented integration boundary and explicit scope are approved. No Whetzy writes are included in this authorization.
- No merge, deployment, worker startup, provider activation or financial-service activation was performed in the current tranche. The PR is still draft and GitHub reports `mergeable=false`; tests remain unexecuted and production readiness has not been established.

### Latest implementation tranche

- ResearchIntelligence now has Owner-session-bound source, claim and evidence intake facades. Tests include fake-authority transaction contract coverage and a new source-authored integration test using the real `OwnerSessionAuthority`, canonical FGT actor attribution, revocation and no-write-after-revocation assertions.
- Updated GDI inventory targets and synthetic inventory regression for the three authenticated methods.
- Dedicated report and index entry updated. Tests and AST inventory remain AUTHORED / NOT EXECUTED.

### Verification status

- Authorization is recorded; no deployment or activation is implied by this record.
- GDI-00B remains IN_PROGRESS. Raw legacy intake remains trusted-internal only; all consumers must be identified and manually reconciled before enabling untrusted ingestion.
- Merge gate: PR must become mergeable, required review and exact-SHA verification must be satisfied.
- Production gate: reproducible tests, browser E2E, security review, backup/restore and rollback evidence, runtime health checks and explicit release readiness.
- Financial gate: service activation may be considered after production readiness, but actual fund movement, custody, signing, trading and irreversible transactions require separate explicit approvals.



## 47. Exact PR #25 candidate snapshot after expanded authorization — 2026-11-29

- PR #25 remains OPEN, DRAFT and unmerged; branch `integration/wi-single-release-2026-11-28`, base `main`.
- Exact candidate HEAD before this snapshot record: `50167999c6d5dd8219c44f56a7743d0761ffbdf9`.
- GitHub metadata: 3906 commits; 584 changed files; +114602 / -1516; mergeable=false.
- This tranche adds ResearchIntelligence authenticated intake facades and three authored regression methods, including a real OwnerSessionAuthority composition test; updates the GDI consumer scanner and synthetic regression; and records expanded Founder authorization with separate release/financial gates.
- Tests and inventory scripts remain NOT EXECUTED. No workflow result is being represented as a pass.
- No merge, production deployment, worker startup, provider activation, financial-service activation, fund movement, custody, signing, trading, external ingestion or Whetzy write was performed.
- The expanded authorization permits these categories of action when readiness is demonstrated; it does not waive mergeability, security, test, rollback, production health or transaction-specific financial approval gates.


## 48. GDI-00B module-alias constructor inventory hardening — 2026-11-29

- Re-fetched PR #25 at exact candidate `d6d03b56e7cff58c80265493d82a9ce305b9bc47`; branch `integration/wi-single-release-2026-11-28`; PR OPEN / DRAFT / unmerged / `mergeable=false`; 3,907 commits; 584 changed files.
- Re-fetched the GDI AST inventory, test fixture, index and this handoff from that exact branch ref before editing.
- Found a concrete discovery gap: the scanner recognized `from wi.knowledge import KnowledgeStore as Store`, but missed an explicitly aliased module constructor such as `import wi.knowledge as knowledge_module; knowledge_module.KnowledgeStore(db)`.
- Added explicit module-alias tracking for target modules and constructor candidate emission; the module map handles all target classes in `institutional.py`, including InstitutionalGraphOwnerAccess; expanded the regression fixture and updated the scanner report and `docs/INDEX.md`.
- Exact candidate Git tree contains 322 Python files: 144 under `src/`, 168 under `tests/`, 10 under `scripts/`. The scanner roots therefore cover all current Python paths in the tree; this does not prove complete dynamic call-graph coverage.
- Regression is AUTHORED / NOT EXECUTED. No AST inventory output was generated and no acceptance status is promoted.
- The 214-control historical acceptance snapshot remains 4 PASS / 141 IN_PROGRESS / 67 NOT_STARTED / 2 BLOCKED, but the available `config/master_continuation_acceptance.json` declares a different branch (`feature/master-continuation-execution-program`) and baseline date 2026-11-24; it is not treated as the canonical PR #25 acceptance registry. The 18-capability transformation registry is a separate instrument and is not substituted for the 214-control matrix.
- No tests, scripts, Actions, runtime, worker, provider, connector, paid service, financial action, merge, deployment or Whetzy write was executed or activated.
- Next: generate the scanner output from a local checkout of this exact SHA during the planned verification tranche, manually classify every candidate by concrete receiver/composition/route/worker boundary, then close only evidenced P0 gaps. Keep PR #25 Draft.


## 49. Exact candidate snapshot after GDI module-alias inventory hardening — 2026-11-29

- Exact PR #25 HEAD: `35e98689b202c90f28b73bf051b508e81ad2a359`; branch `integration/wi-single-release-2026-11-28`; base `main@bb51d49097b9f0c00734f32b4b05570a9b5349ec`.
- PR metadata: OPEN / DRAFT / unmerged / `mergeable=false`; 3918 commits; 584 changed files; +114695 / -1516.
- Final scanner implementation commit: `812b5c02cef437631484d9896d39aace328d5419`. It discovers explicit module-alias constructors for KnowledgeStore, ResearchIntelligence, InstitutionalGraph and InstitutionalGraphOwnerAccess.
- Module-alias regression expansion commit: `80743d02c31cb1a23b4cdd5df7f0cfe193a50a8b`; fixture newline correction commit: `35e98689b202c90f28b73bf051b508e81ad2a359`. The final test source was re-fetched at this exact HEAD and confirms the fixture writes valid Python source with newline escapes.
- Report commit: `f582f7b90691664d2de57a3108157fa56504dd16`; index commit: `7cce24efd0779ae196c5c2e1cac75fa8bc9c35a9`; handoff commit preceding this snapshot: `c25ef2ed1253e3d9a042d1ffd5c1229b78814dd8`.
- Exact-HEAD pull-request workflow runs returned: 0. The combined commit-status endpoint returned HTTP 403 (integration permission limitation); no CI conclusion is inferred from that endpoint.
- Regression remains AUTHORED / NOT EXECUTED; no inventory output generated. No acceptance control promoted.
- No merge, deployment, runtime, worker, provider, connector, financial service, external ingestion, fund movement, custody, signing, trading or Whetzy write occurred. Keep PR #25 Draft and unmerged.


## 50. GDI-00B receiver-aware static consumer attribution — 2026-11-29

- Re-inspected the exact-head inventory implementation and service/route composition. Found that the scanner emitted every matching method name once for every target class defining it; this created noisy candidate inflation and did not establish the receiver class.
- Added simple constructor-assignment resolution and direct variable-alias propagation to the AST visitor. Candidate records now distinguish `constructor_assignment` from `method_name_only`.
- Added a synthetic regression that constructs KnowledgeStore, aliases its variable, verifies the alias call resolves to KnowledgeStore, and verifies an unrelated receiver remains unresolved.
- The analysis is deliberately conservative and is not a Python type/data-flow proof. Branch-sensitive reassignment, nested attributes, factories, dependency injection, interprocedural returns, dynamic imports and reflection remain outside the resolver.
- Updated the inventory limitations, report and `docs/INDEX.md`.
- Tests remain AUTHORED / NOT EXECUTED. No repository-wide inventory generated, no CI run, no acceptance control promoted.
- Static review of Mission Control still shows KnowledgeStore GET facades Owner-authenticated, POST namespace fail-closed at 405, and ResearchIntelligence exposed only through Owner-authenticated summary in inspected routes. This is source inspection only, not a dynamic HTTP test.
- RuntimeHost creates and attaches canonical graph / DecisionJournal services; raw graph and DecisionJournal methods remain trusted-internal primitives. No agent-scoped DecisionJournal forecast reader was identified in inspected source.
- Next: use the receiver-aware report from an exact local checkout, manually reconcile all consumers, and then add missing authenticated façades or prevent accidental public exposure where evidence warrants. Keep PR #25 Draft/unmerged pending tests and CI.


## 51. Final exact-head snapshot — receiver-aware inventory and fixture correction — 2026-11-29

- PR #25 exact HEAD: `15a3e488d08e86f6ca2cb038beaf072f1ebcdb3b`; branch `integration/wi-single-release-2026-11-28`; base `main@bb51d49097b9f0c00734f32b4b05570a9b5349ec`.
- PR state: OPEN, merged=false, draft=true, mergeable=false; 3925 commits; 584 changed files; +114824 / -1516.
- Final scanner implementation commit: `bb164a4aaed32e328a428496e9d3cbac3cc5296c`.
- Receiver-aware regression commit: `68c2a561c94ca8cc2b1ecb976993850b3924b93b`; fixture newline correction commit: `15a3e488d08e86f6ca2cb038beaf072f1ebcdb3b`. The final test source was re-fetched at this exact HEAD and the fixture now contains valid Python newline escapes.
- Latest exact-HEAD workflow runs: 0. No tests were executed. The source correction is not a test result.
- Report and boundary matrix now explain that method-name-only matches are unresolved candidates, not confirmed consumers. No consumer is promoted to a confirmed runtime caller based only on AST output.
- GDI-00B remains IN_PROGRESS. No acceptance control promoted. No merge, deployment, worker, provider, connector, financial service, external ingestion, fund movement, custody, signing, trading or Whetzy write occurred.


## 52. GDI-00B DecisionJournal module-alias constructor coverage — 2026-11-29

- Re-inspected the target class registry against `src/wi/institutional.py` and found that DecisionJournal was a method target and direct-import constructor target but missing from the `wi.institutional` module-alias constructor map.
- Added DecisionJournal to the module-alias class map and expanded the regression fixture to assert detection of all four supported constructors: KnowledgeStore, InstitutionalGraph, InstitutionalGraphOwnerAccess and DecisionJournal.
- Updated the inventory report, index and continuation handoff.
- Tests and scanner remain AUTHORED / NOT EXECUTED. No repository-wide report was generated. No acceptance control promoted.
- Next: reconcile exact runtime composition and all method callers; static constructor recognition is not an authorization boundary.


## 53. GDI-00B RuntimeHost consumer/exposure reconciliation — 2026-11-29

- Re-fetched exact candidate source for RuntimeHost, Mission Control, InstitutionalGraph/OwnerAccess and DecisionJournal. Traced the service constructors into the host result, AgentRuntime tool registry and Mission Control attachment.
- RuntimeHost places only `InstitutionalGraphOwnerAccess` (not the raw graph) in the host result. The Owner facade requires Owner token and compartment-scoped graph reads.
- RuntimeHost places DecisionJournal in the internal host result and binds it to the exact RuntimeHost SessionAuthority. Mission Control attachment verifies canonical DB and exact SessionAuthority identity.
- Inspected model-facing tool registration: neither graph access nor DecisionJournal is registered as a ToolDefinition. The inspected Mission Control handler exposes no graph or DecisionJournal route. KnowledgeStore and ResearchIntelligence route findings remain as documented in the boundary matrix.
- Inspected DecisionJournal authenticated return projections: authenticated runtime writes do not return all forecasts; the all-forecast read requires OwnerSessionAuthority. Raw projections remain trusted internal methods.
- Added a static inventory regression for a class attribute constructed in `__init__` and called from a different instance method; this exercises the existing class-scoped `self.<attribute>` receiver resolver.
- Updated the GDI inventory report, consumer boundary matrix, index and handoff.
- Static regression authored / not executed. No runtime, test, worker, provider, connector, merge, deployment, financial action or Whetzy write occurred. No acceptance control promoted.
- Next: continue tracing non-Python/configuration entrypoints and all consumer candidates, then run the inventory and tests in the final verification tranche.


## 54. Exact HEAD after RuntimeHost reconciliation and scanner fixture normalization — 2026-11-29

- PR #25 exact HEAD: `bf87475c19dde66c44f1dcfaf7a9a5978e22d602`; branch `integration/wi-single-release-2026-11-28`; base `main@bb51d49097b9f0c00734f32b4b05570a9b5349ec`.
- PR metadata: OPEN, merged=false, draft=true, mergeable=false; 3939 commits; 584 changed files; +114931 / -1516.
- The scanner now recognizes DecisionJournal module-alias construction and class-scoped `self.<attribute>` receivers initialized in another method. The module-alias fixture covers KnowledgeStore, InstitutionalGraph, InstitutionalGraphOwnerAccess and DecisionJournal.
- Added cross-method regression for `self.journal = DecisionJournal(...)` in `__init__` and `self.journal.create_from_envelope_authenticated(...)` in another method. Fixture source was re-fetched at this exact HEAD and newline literals were normalized; excerpt:
  
```python
    def test_inventory_resolves_cross_method_self_attribute_service_receiver(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            scripts = root / "scripts"
            scripts.mkdir(parents=True)
            (scripts / "journal_host.py").write_text(
                "from wi.institutional import DecisionJournal\n"
                "class JournalHost:\n"
                "    def __init__(self, database, ledger, sessions):\n"
                "        self.journal = DecisionJournal(database, ledger, runtime_sessions=sessions)\n"
                "    def submit(self, envelope, sessions, token):\n"
                "        return self.journal.create_from_envelope_authenticated(\n"
                "            envelope, runtime_sessions=sessions, runtime_session=token)\n",
                encoding="utf-8",
            )
            report = build_inventory(root)
```

- RuntimeHost/HTTP composition review: graph raw object is not in the host result; only InstitutionalGraphOwnerAccess is. DecisionJournal is in the internal host result and bound to the exact RuntimeHost SessionAuthority. Mission Control validates canonical DB/session identity. Neither is registered in the inspected model-facing ToolDefinition registry; no graph/DecisionJournal HTTP route was found in the inspected handler.
- DecisionJournal authenticated runtime write methods return only empty-forecast projections / the current forecast; Owner-authenticated read facade is required for all forecasts. Raw projections remain trusted internal.
- Tests remain AUTHORED / NOT EXECUTED; no AST inventory report generated; no CI workflow runs observed. No acceptance control promoted.
- No merge, deployment, runtime, worker, provider, connector, financial operation or Whetzy write occurred.


## 55. FGT executive activation order and deployment/worker readiness — 2026-11-29

- FGT explicitly authorized continuation toward merge, controlled worker/runtime activation, eligible provider enablement, financial-intelligence service activation and one deployment. This supersedes earlier "Owner approval pending" wording, not technical/security gates or the individual Owner approval required for financial execution.
- Created `docs/WI_EXECUTIVE_ACTIVATION_ORDER_2026-11-29.md`, indexed it, and appended the current authorization/readiness state to `docs/WI_SINGLE_RELEASE_CUTOVER_RUNBOOK.md`.
- Resolved PR/main ancestry divergence with merge commit `843265b650a007be5cfaeb44578bb365d2a76cc1` (parents: former PR head `11203855ab9fe5565c55f5c45d7ffbad0109ff8a` and main `9365ade014114d50c90f57c3048faf9779199f9d`). Tree preserved the reconciled PR branch; current PR metadata after synchronization reported mergeable_state=clean, mergeable=true, 0 behind. This is a branch ancestry merge only; PR #25 has NOT been merged into main.
- Activation audit at this exact candidate: runtime principals empty; Headquarters assignments empty; all model providers disabled with terms/quota/benchmark evidence absent; Tavily disabled and `WI_TAVILY_API_KEY` not provisioned; wallets/chain adapters remain design-only, read-only by policy, live execution disabled.
- Mission Control is loopback-only. No Vercel project is connected for `Neopram/whetzy-intelligence`. Railway app integration is available but not connected; a connection prompt was offered to FGT. No actual deployment target/team/storage is established.
- Attempted to obtain a shallow local checkout to run the exact-SHA verifier; the execution environment could not resolve `github.com`, so checkout failed. Do not report local tests as run.
- GitHub Actions workflow is `workflow_dispatch` only. No PR workflow runs were returned. This connector does not expose a workflow-dispatch action; no exact-SHA CI result can be claimed.
- Consequently no workers/runtime, providers, live financial services, wallet, transactions, deployment or PR merge were started. Research/paper financial capabilities remain distinct from live external execution. No Whetzy writes.
- Demonstrations remain deferred per FGT instruction. Continue exact-source closure and prepare secure private runtime provisioning after Railway is connected; do not expose loopback Mission Control publicly.


## 56. Exact candidate after FGT order documentation — 2026-11-29

- PR #25 exact HEAD at this handoff: `b09cdc574489c67a35ff9b9a0858b78e4a51cfdf`.
- Base: `main@9365ade014114d50c90f57c3048faf9779199f9d`; branch ancestry comparison: 3945 ahead / 0 behind; GitHub mergeability: `mergeable=true`.
- PR status: OPEN, draft=true, merged=false; 3945 commits, 585 changed files, +114424 / -1537.
- Main ancestry sync: merge commit `843265b650a007be5cfaeb44578bb365d2a76cc1` has the previous integration head and main commit `9365ade014114d50c90f57c3048faf9779199f9d` as parents. No changed source tree was discarded.
- FGT executive authorization is recorded in `docs/WI_EXECUTIVE_ACTIVATION_ORDER_2026-11-29.md`, `docs/WI_SINGLE_RELEASE_CUTOVER_RUNBOOK.md`, the index and PR description.
- Verification status remains unchanged: exact-SHA tests NOT EXECUTED; PR-triggered workflow runs=0; no local checkout (network DNS failure); no CI result claimed.
- Vercel workspace has no WI project (search by repo and "whetzy" both returned zero). Railway integration has been suggested but is not connected. No deployment target or persistent volume exists.
- Workers/providers/financial integrations remain dormant due absent runtime principals, signing secret, provider credentials/terms/quota/benchmarks and secure host. No live wallet, custody, signing, transfer or trade is enabled.
- Final merge/deployment remain blocked by missing exact-SHA verification, independent reviews and private topology. The explicit FGT approval itself is no longer pending.


## 57. Provider activation preflight hardening — 2026-11-29

- Reused the existing provider_readiness module and Mission Control Owner-only GET routes; no duplicate provisioning or activation subsystem was introduced.
- Strengthened model-catalog readiness with host credential presence, local Ollama host evidence, terms/quota/benchmark references and SHA-256 hashes, 24-hour default freshness, positive quota, benchmark version and PUBLIC data-class checks.
- Strengthened research-provider readiness with enabled status, host credential presence, positive quota, fresh terms/quota evidence and PUBLIC data allowance.
- Both reports explicitly state CONFIGURATION_ONLY, network_probed=false, and secret_values_exposed=false. They do not connect or start providers.
- Added seven regression methods for secret redaction, fail-closed disabled entries, fresh evidence, stale evidence, local Ollama evidence, research setup blockers and a review-ready research-provider record.
- Added WI_PROVIDER_ACTIVATION_PREFLIGHT_2026-11-29.md, indexed it, and recorded it here.
- Tests are AUTHORED / NOT EXECUTED. No provider, runtime, worker, external connector, wallet, live financial operation, merge, or deployment was activated.


### Provider preflight test-scope correction

- Rechecked the seven provider-readiness regression fixtures and corrected two fixtures that inadvertently left the catalog enablement flag false while intending to exercise the all-prerequisites-satisfied path.
- The complete Gemini and Ollama fixtures now set enabled/available true, assert that configuration is eligible for Owner review, and still assert that no network probe occurred. A separate negative test retains the disabled-catalog denial.
- Test source remains AUTHORED / NOT EXECUTED.


### Preflight output semantics hardening

- Retained legacy status fields for Mission Control compatibility, but tightened free_quota_verified so it requires a positive quota plus a current timestamped quota evidence reference and SHA-256, not just a catalog boolean.
- Both model and research-provider rows now explicitly return connectivity_verified=false; a ready catalog is not treated as a live connection.
- Added regression assertions for non-connectivity and evidence-backed free-quota status. Authored / not executed.


## 58. Exact candidate after provider activation preflight hardening — 2026-11-29

- Exact PR #25 HEAD at this handoff: `c8c89dc12aaf0f6d3b70a4ae59418745f7686fad`.
- Branch: `integration/wi-single-release-2026-11-28`; base: `main@9365ade014114d50c90f57c3048faf9779199f9d`.
- PR #25 is OPEN / DRAFT / unmerged / mergeable=true; GitHub compare reports 3,960 commits ahead and 0 behind. Changed files: 586; +114,822 / -1,537.
- Exact-HEAD workflow runs: 0. PR review count: 0. Exact-SHA tests: NOT EXECUTED.
- Provider preflight files re-fetched at this exact HEAD:
  - `src/wi/provider_readiness.py` blob `1332703e88fee1cd721d4d7dfc6fba9e355ab428`.
  - `tests/test_provider_readiness.py` blob `571169b99da4c69345a1a3e9d8bfa3b18d10a048`.
  - `docs/WI_PROVIDER_ACTIVATION_PREFLIGHT_2026-11-29.md` blob `3c3407683ea8998aaa4323da23830e855ecca091`.
- Seven provider-readiness regression methods exist in source. They distinguish secret presence from secret disclosure, disabled entries, fresh and stale evidence, local Ollama evidence, research setup and non-connectivity. All are AUTHORED / NOT EXECUTED.
- Readiness API remains configuration-only; model and research rows explicitly return `connectivity_verified=false`; provider quota is not marked verified without positive remaining quota and a fresh timestamped evidence reference plus SHA-256.
- FGT activation order remains recorded and linked from the cutover runbook, index and PR description. User authorization is RECEIVED; no workers/runtime, providers, external financial connectivity, deployment or PR merge was activated.
- Deployment blockers persist: Vercel has no WI project, Railway connection has not been confirmed, and Mission Control remains loopback-only. Exact-SHA verification, independent review and private deployment topology remain release gates.
- Demonstrations remain deferred until the end per FGT direction.

 
## WI 3.0 plan-first continuation — 2026-11-29

### Exact source baseline before documentation writes
- Canonical PR #25: OPEN / DRAFT / unmerged; head e136d81d79654f60360cc05530e767b271119689; base main@9365ade014114d50c90f57c3048faf9779199f9d.
- Evolution branch: feat/wi-aos-evolution-2026-11-29; baseline head 8b11cf503813f3dcd50ca177436d310195bc577c; 27 commits ahead / 0 behind PR #25 at the inspected merge base.
- The AOS branch changes remain a child evolution line; main and PR #25 were not modified by this planning tranche.

### New documents created before implementation
- WI_3_0_MASTER_ACTIVATION_AND_EVOLUTION_PLAN_2026-11-29.md — six stages A–F, 18 work packages, P0/P1/P2 backlog, cross-plane authorities, acceptance matrix, zero-budget policy and exit gates.
- WI_JARVIS_EXECUTIVE_OPERATING_CONTRACT_2026-11-29.md — role separation, existing surfaces, channel convergence, Founder intent to mission lifecycle, external-channel constraints.
- WI_VIRTUAL_INFRASTRUCTURE_LAYER_ARCHITECTURE_2026-11-29.md — host/workload/placement/resource/secret/snapshot contracts, adapter design, isolation, recovery and fake-adapter-first rollout.

### Existing documents reconciled
- WI_AGENT_OPERATING_SYSTEM_MASTER_RECONCILIATION_2026-11-29.md: corrected dispatch-time evidence and load-balancing status; recorded runtime-time evidence and stale-event scan gaps; reconciled JARVIS, mailbox, Academy and VM source reality.
- WI_AOS_WAVE_ROADMAP_2026-11-29.md: AOS-4 updated to evidence-aware dispatcher integration; AOS-5 through AOS-8 status corrected to existing foundations plus current gaps.
- JARVIS_EXECUTIVE_RUNTIME.md: clarified Chief of Staff / FGT / WI separation, three internal communication planes and non-connected external channels.
- INDEX.md and ROADMAP.md now link the WI 3.0 programme and contracts.

### Implementation priorities now fixed
1. Remove the fixed 1,000-row cap from the Career skill-stale event check with a streaming correctness-preserving query.
2. Persist the exact assessment ID/runtime generation selected at dispatch into the task payload and execution audit.
3. Revalidate canonical Academy evidence immediately before provider invocation in AgentRuntime; stale/invalid evidence must block before a provider call.
4. Add negative tests for post-dispatch staleness, generation mismatch, malformed events, missing registry and no-provider-call guarantees.
5. Connect independent reviewer proposals and ContextManifest to canonical runtime/review lifecycle only after their source contracts are mapped.

### Verification and activation
- Documentation and code presence do not constitute executed test results.
- No local exact-SHA suite, GitHub Actions run, browser E2E, migration/recovery drill or independent security review is claimed.
- No runtime process, worker, external channel, model provider, GPU job, VM, paid service, deployment, merge or Whetzy write was activated.
- Continue only on the evolution branch until a coherent Draft child PR can target PR #25's integration branch. Keep PR #25 Draft and main unchanged.

 
## P0 qualification-integrity implementation — 2026-11-29

### Source changes
- src/wi/training.py — removed LIMIT 1000 from career.skill.staled validation; cursor streamed; malformed/non-object event payload fails closed.
- src/wi/mission_plan_dispatcher.py — copied complete selected assessment snapshot into durable task payload in the same transactional dispatch, matching the task.queued event.
- src/wi/runtime.py — added required same-database KnowledgeRegistry, RuntimeQualificationChanged, post-claim evidence validation, final pre-provider session/evidence validation, audit event and artifact qualification metadata. Stale qualification is blocked for Owner reconciliation, never auto-retried.
- src/wi/runtime_host.py — injects the canonical KnowledgeRegistry into AgentRuntime.
- tests/test_training.py — regression beyond previous 1,000-event scan window.
- tests/test_mission_plan_dispatcher.py — verifies equality between persisted task payload and task.queued evidence.
- tests/test_runtime.py — Academy evidence fixture, updated AgentRuntime construction to inject canonical registry, stale-after-dispatch and stale-after-model-selection no-provider-call tests, artifact evidence provenance assertions.

### Safety/compatibility note
- Runtime manually enqueued tasks now also require a current independent assessment for the exact runtime generation, even when they do not carry the full dispatch evidence snapshot. Tasks created by MissionPlanDispatcher carry all pin fields and must match them exactly.
- The final evidence validation is the last local pre-provider boundary. It cannot retroactively stop a provider request already in flight if revocation arrives after this boundary; that remains a separate in-flight cancellation/reconciliation concern.
- Final preflight failure releases model/compute budget reservations and local provider request quota before provider invocation.

### Test state and operational state
- Regression tests have been authored and fixtures updated, but no test suite was executed in this session. Do not mark any test passed.
- CI remains manual/workflow_dispatch only; no Actions run was dispatched.
- PR #25 remains Draft and unchanged; main is unchanged.
- No worker, provider, external channel, GPU, VM, deployment, paid service, live financial capability or Whetzy write was enabled.
- Continue with independent reviewer lifecycle and ContextManifest runtime binding only after checking current scheduler/reviewer and ContextRegistry contracts.

 
## Context provenance and independent reviewer evidence — 2026-11-29

### Source changes in this tranche
- src/wi/context_registry.py — retrieval results and context.retrieved audit events now include a SHA-256 fingerprint of the effective context ACL, including the requested maximum data class and freshness window.
- src/wi/agent_operating_system.py — ContextManifest references preserve optional source_sha256 and acl_policy_hash digests.
- src/wi/runtime.py — revalidates exact context refs immediately before provider invocation; constructs/validates hash-addressed ContextManifest; stores it in the resulting artifact; returns and correlates manifest hash and skill assessment ID; provider is suppressed and task is BLOCKED_RECONCILIATION when context changes.
- src/wi/scheduler.py — runtime.result.persisted ledger metadata includes context manifest hash and skill assessment ID; reviewer eligibility now uses the canonical KnowledgeRegistry in the same review transaction.
- tests/test_context_registry.py — checks ACL fingerprint in results and ledger receipt.
- tests/test_agent_operating_system.py — checks source/ACL digests retained and verified in manifest.
- tests/test_runtime.py — checks manifest artifact/run correlation and no provider call after context ACL revocation.
- tests/test_scheduler.py — checks stale reviewer evidence cannot accept submission.

### Reviewer lifecycle boundaries
- Independent reviewer authentication and evidence validation at the final review boundary now exist.
- Named reviewer preassignment, load reservation, conflict-of-interest graph and availability fallback are not yet implemented.
- The AOS team reviewer is still a non-authorizing proposal, not an assignment.

### Remaining operational state
- All newly authored regression tests are NOT EXECUTED in this environment.
- No local exact-SHA suite, GitHub Actions run, browser E2E, migration/recovery drill or independent security review is claimed.
- The branch remains a reviewable feature branch. PR #25 remains Draft and unchanged; main unchanged.
- No runtime, process, provider, worker, channel, GPU job, VM, paid service, deployment, live financial capability or Whetzy write is enabled.

 
## Governance authorization and IP assurance documents — 2026-11-29

- Added FGT_EXECUTIVE_DIRECTIVE_WI_3_0_2026-11-29.md. It records the broad development authorization for repository-local, reversible research/code/tests/docs and draft PR activity. It explicitly does not override law, privacy, security, cost, data compartment or the constitutional T4 boundary; it is not itself a statutory instrument or legal ownership agreement.
- Added WI_IP_AND_SUPPLY_CHAIN_ASSURANCE_PLAN_2026-11-29.md covering contributor provenance, signed assignments, dependencies/SBOM, licensing, model/dataset rights, secret controls, data compartment, brand/domain and recovery.
- INDEX.md and ROADMAP.md link both governance documents.

 
## Draft child PR opened — 2026-11-29

- PR #27: https://github.com/Neopram/whetzy-intelligence/pull/27
- Title: feat(wi): evolve WI 3.0 runtime evidence and context provenance
- State: OPEN / DRAFT / unmerged.
- Base: integration/wi-single-release-2026-11-28 at e136d81d79654f60360cc05530e767b271119689 (the head of canonical PR #25 at creation time).
- Head branch: feat/wi-aos-evolution-2026-11-29 at 12092be1cb4139e02afd38ee794f52d665088dfc (the head at PR creation time).
- Compare at PR creation: 76 commits ahead, 0 behind, 28 changed files, +3,619 / -81.
- Parent PR #25 remains OPEN / DRAFT / unmerged; PR #27 is a child review tranche and not a second release target.
- GitHub Actions workflow runs associated with the PR-creation head: none returned. Combined commit status was not accessible to this integration (403). No test status is inferred.
- PR #27 has no merge approval. It must remain Draft until full exact-SHA tests, independent security/reliability review, documentation reconciliation, and recovery evidence are supplied.

 
### Reviewer selection refinement
- TaskScheduler now iterates over both eligible review skill types (audit and independent-review) and selects one with current canonical assessment, rather than failing merely because the alphabetically first skill is stale.
- Added a regression proving that stale audit evidence can fall back to a current independent-review assessment and the audit event records the chosen evidence. This test remains AUTHORED / NOT EXECUTED.

 
## JARVIS MissionContract v1 — implementation handoff (2026-11-29)

### Files changed
- docs/WI_JARVIS_MISSION_CONTRACT_SCHEMA_2026-11-29.md — schema and HOLD/approval/dispatch invariants.
- docs/WI_JARVIS_EXECUTIVE_OPERATING_CONTRACT_2026-11-29.md — records structured builder and gaps.
- src/wi/agent_operating_system.py — adds build_mission_contract(), a deterministic side-effect-free structured-input builder.
- tests/test_agent_operating_system.py — five MissionContract regression groups plus explicit empty-scope-out denial.

### Builder guarantees
- Does not parse language, authenticate users, create missions, call policy, access a database/network/model or dispatch.
- Retains only founder_request_id + SHA-256 request fingerprint, not original message content.
- Requires explicit positive scope_in and non-empty scope_out.
- Validates unique deliverables, acceptance criteria, risk/data/autonomy, tool allowlist (no wildcard), resource bounds and timezone-aware timestamps.
- EUR defaults to zero. Positive EUR values are preserved exactly as a float and force HOLD; sub-cent values cannot round to zero and bypass the hold.
- Always owner_approval_required=true, dispatch_permitted=false, authorization_effect=NONE.
- HOLD for open questions, reserved actions, T4 or non-zero EUR spend.

### Test and runtime status
- MissionContract regression tests are AUTHORED / NOT EXECUTED.
- No natural-language parser, Founder Direct Line route/UI, mission persistence, PolicyEngine approval or dispatcher handoff has been added.
- No worker/provider/model/channel/VM/deployment activated; no financial operation or Whetzy write.

 
## JARVIS structured MissionContract API integration — 2026-11-29

### Files changed
- `src/wi/jarvis_mission_contracts.py` — Owner/source-bound contract preparation; reads the original coordination message by exact ID, verifies FGT sender, recomputes full payload digest and binds the pure contract.
- `src/wi/mission_control.py` — Owner-authenticated `POST /api/owner/jarvis/mission-contract/propose`; error classes mapped to 400/403/404/409/503.
- `tests/test_jarvis_mission_contracts.py` — tests for deterministic response, no dispatch/persistence, EUR spend HOLD, non-Owner, non-Founder source, tampered body, missing message, caller-supplied hash, default-deny authority and database split.
- `tests/test_agent_operating_system.py` — MissionContract tests also require explicit scope_out.

### Security/side-effect boundary
- MissionContract source hash is computed from stored CoordinationFabric message content + canonical metadata; the client cannot supply the source hash.
- Only ExecutiveAuthority's append-only mandate audit is written. No MissionStore/task_queue record is created.
- No dispatcher, provider, worker, mailbox process or external channel is invoked.
- The endpoint accepts structured proposal fields only; no LLM is used to parse Founder text.
- A successful proposal is not an approval and cannot dispatch.

### Test state
New tests remain AUTHORED / NOT EXECUTED. No claim of route tests, integration tests, CI or suite passing.

 
### Founder Direct Line source integrity hardening
- MissionContract preparation now verifies the message row and exact `coordination.message_sent` audit event in one SQLite read snapshot, runs full EventLedger hash-chain verification, requires sender FGT and recipient JARVIS, requires a valid stored SHA-256 payload digest and reconciles event metadata with the message row.
- The pure MissionContract builder now sets `source_verified=false`; only `JarvisMissionContractService` can set it true after Owner-session/source/ledger checks.
- Added tests for duplicate/mismatched source ledger events, source row versus audit event digest drift, a non-JARVIS recipient, tampered EventLedger chain, and missing required proposal fields. All are AUTHORED / NOT EXECUTED.
- Important precision: the EventLedger is a tamper-evident hash chain with actor attribution, not an identity signature. Authentication derives from the FGT Owner session and the trusted CoordinationFabric send path; the ledger adds provenance and integrity.


## 59. JARVIS Contract-to-Plan integration and persisted-plan integrity — 2026-11-29

**Parent candidate:** PR #25 / `integration/wi-single-release-2026-11-28`  
**Evolution PR:** #27 / `feat/wi-aos-evolution-2026-11-29`  
**Baseline before this tranche:** `ff9f8d3c08fbc68ac3b1f8893022169d2f3e0aa8`

### Implemented in this tranche

- Added `JarvisMissionPlanBridge` to connect the existing source-verified MissionContract service to the existing MissionPlanDispatcher.
- Added authenticated Mission Control endpoint `POST /api/owner/jarvis/mission-plan/propose`.
- Required FGT Owner authentication, a stored Founder Direct Line source ID, a structured MissionContract proposal, and a bounded task DAG.
- Enforced exact department/compartment mapping, objective/mission identity, task risk/data-class ceilings, mandatory acceptance-criteria coverage and a conservative maximum-ready-frontier check against `max_parallel_tasks`.
- HOLD contracts remain non-persisted. READY contracts create an inert plan in `AWAITING_APPROVAL`; response explicitly reports `dispatch_permitted=false` and `execution_started=false`.
- Extended the canonical plan document to include the authenticated normalized contract snapshot. Plan SHA-256 binds both the contract and task graph; the proposal ledger event records the contract digest and Founder request ID/hash.
- Hardened Owner dispatch: recompute the plan document digest, verify the EventLedger hash chain in the same transaction, require exactly one matching proposal event, and revalidate the embedded contract digest/provenance before approval/task inserts.
- Existing direct plan proposal API remains compatible; legacy unbound plans do not claim a contract binding.

### Tests authored — not executed

- Valid Founder contract compiles into an inert plan and preserves contract/plan digest relationship.
- HOLD contracts persist no mission or task rows.
- Task data/risk exceeding contract ceilings is rejected.
- Missing acceptance criteria are rejected.
- Parallel DAG frontier above contract cap is rejected.
- Tampering with persisted plan content prevents dispatch before approval/task creation.
- Existing non-contract plan and dispatcher tests are retained.

### Verification status and known limitations

- No Python/Node tests were executed in this environment.
- No exact-HEAD Actions result, CI PASS, browser E2E, migration/recovery drill, load test or independent security review is claimed.
- The bridge bounds maximum ready-frontier width, but runtime-wide enforcement for `max_model_calls`, `max_wall_clock_seconds`, `max_context_tokens`, and `max_artifact_bytes` remains open; stored ceilings are not active quotas.
- Natural-language mission interpretation, agent-team optimization, reviewer reservation/conflict graph, live runtime/provider integration and Mission Control UX remain subsequent work.
- No runtime, worker, provider, external channel, GPU, VM, paid service, deployment, merge, financial operation or Whetzy write was activated. Budget remains EUR 0.

### Next execution order

1. Execute `tests/test_mission_plan_contract_bridge.py` and `tests/test_mission_plan_dispatcher.py` on the exact PR #27 HEAD.
2. Run the complete Python suite and manual-only Node contract suite; preserve raw reports and exact SHA.
3. Perform independent review of SQLite hash-chain cost, source-row trust boundary, task acceptance mapping and concurrency frontier.
4. Add runtime-wide mission resource metering before any worker/provider activation.
5. Continue AOS-3 natural-language interpretation only after a strict parser / LLM proposal boundary is defined; no free-form text is executable.
6. Reconcile this tranche into the single release candidate only after tests and review. Keep PR #25, PR #27 and main unchanged in merge state.


## 60. Explicit task scope mapping, plan append-only integrity and runtime tool gate — 2026-11-29

### Additional code evolution

- Contract-bound task objects now require an exact `scope_ref` from the MissionContract `scope_in` list and one or more exact `deliverable_refs`.
- The bridge validates the task DAG using the canonical compiler after removing only these compiler metadata fields; the mapping itself is persisted inside the canonical plan JSON and is covered by the plan SHA-256.
- Every declared deliverable must be mapped to at least one task, and acceptance criteria must be satisfied by the tasks mapped to that deliverable. Global acceptance tests must also be covered. Contract `scope_in` and `scope_out` overlap is rejected by the pure builder and dispatcher snapshot verifier.
- MissionPlanDispatcher creates SQLite immutability triggers: plan identity/content fields cannot be changed after proposal and plan rows cannot be deleted. Dispatch still recomputes canonical SHA-256 and checks EventLedger provenance so the trigger is not the only integrity control.
- AgentRuntime now applies the contract's mission-level `allowed_tools` list in `execute_tool`, verifies the persisted plan and contract digests, requires the plan state to be `DISPATCHED`, and repeats the check immediately before adapter invocation. Legacy missions without a contract snapshot retain their existing policy path.

### Regression additions authored — not executed

- Scope reference must belong to `scope_in`.
- Every deliverable and its acceptance criteria must be represented by assigned tasks.
- Overlapping included/excluded scope is rejected.
- Mission plan rows reject direct content update and deletion.
- Contract-bound tool invocation is denied when absent from the allowlist and when plan/contract digests are tampered.
- Existing contract proposal, Owner dispatch, replay, and plan tamper checks are retained.

### Remaining limitations

- Mission-wide `max_model_calls`, `max_wall_clock_seconds`, `max_context_tokens`, and `max_artifact_bytes` still need a shared runtime reservation/reconciliation ledger and exact fault/concurrency tests.
- Scope mapping is an explicit human/structured assertion; the bridge does not infer semantic equivalence between free-form task text and scope wording. The Owner must review the task-to-scope/deliverable map.
- Runtime tests are authored, not executed; no CI PASS, exact-SHA suite, E2E, crash recovery or independent security review is claimed.

## 61. WI OS child tranche — provider outcome integrity and local-first programme (2026-11-29)

The WI OS child tranche is preserved from the former #29 head `58890acb8e0e9f725af3f88dc6fd11d79f362b21` and is reconciled with the latest PR #27 parent `a29b01b23cb88a72d41b2876898a835337810fc3`.

### Source implementation carried forward

- `src/wi/runtime.py`: tracks provider adapter invocation and structured response receipt. An invoked request without a trusted response is classified as `provider_outcome_unknown`; a response that cannot be durably committed is `provider_result_uncommitted`.
- `src/wi/scheduler.py`: both ambiguous outcome codes transition to `BLOCKED_RECONCILIATION`, preventing automatic retry of a possibly processed/billed request.
- `tests/test_runtime.py` and `tests/test_scheduler.py`: regression coverage authored for timeout, transport failure, cancellation, response persistence failure, and estimated provider/auxiliary compute budget settlement.
- The existing pre-invocation retry policy remains separate. No exactly-once provider execution or billing guarantee is claimed.

### Documentation carried forward

The WI OS architecture constitution, WI-OS-00–12 programme crosswalk, Windows Local-First/Hybrid/Offline runbook, master execution prompt, 120-probe assurance atlas, independent reviewer reservation/conflict design, JARVIS pipeline integration contract and provider outcome design remain included and indexed.

Reviewer reservation/capacity/conflict checks remain design-only. A canonical organizational conflict-of-interest source and complete reservation lifecycle have not been implemented.

### Verification and activation

All affected tests remain AUTHORED / NOT EXECUTED / NOT ACCEPTED. No CI PASS, local Windows test, browser E2E, process-kill/restart drill, independent security review or production readiness is claimed. No worker, provider, GPU job, paid service, external channel, financial operation, deployment or Whetzy write is activated.

## 62. PR #29 ancestry reconciliation — 2026-11-29

The former PR #29 child head was `58890acb8e0e9f725af3f88dc6fd11d79f362b21`. It was based on PR #27 at `ff9f8d3c08fbc68ac3b1f8893022169d2f3e0aa8`, while PR #27 later advanced to `a29b01b23cb88a72d41b2876898a835337810fc3` with the JARVIS Contract-to-Plan bridge and persisted-plan integrity work.

The reconciliation preserves both commit histories as parents of a new merge commit. Its tree starts from the latest PR #27 candidate and carries all 20 paths changed by the WI OS child tranche, with the three shared documents (INDEX, AOS roadmap and continuation handoff) reconciled rather than blindly overwritten. Original PR #29 and its former head remain available as provenance.

PR #25 and `main` are not modified by this reconciliation. The branch remains a Draft review candidate until exact-SHA tests and independent review are performed.

## 63. WI OS assurance atlas and Windows Home host constraints — 2026-11-29

The WI OS Deep System Assurance Atlas defines 120 falsifiable probes across boot, identity, process, task, resources, data, network, security, applications, user experience, observability, resilience and institutional/business outcomes. These probes are requirements, not completed acceptance evidence; each starts UNVERIFIED.

The Local-First runbook reflects Windows 11 Home: Windows Sandbox is not treated as an available baseline. Windows Job Objects may support process-tree/resource/lifecycle control but are not a complete security boundary. Stronger token, filesystem and network isolation remains a design and verification requirement.


## 64. Exact reconciled WI OS branch checkpoint — 2026-11-29

- PR #27 parent at reconciliation: `a29b01b23cb88a72d41b2876898a835337810fc3`.
- Earlier child reconciliation checkpoint: `0e875a12b06b6c391b1329f53ab56081b803c346`.
- Final two-parent reconciliation commit: `45b5f342cf92e4b972e36d60c3a4e129e15beee6`, with parents PR27 `a29b01b23cb88a72d41b2876898a835337810fc3` and prior WI OS checkpoint `0e875a12b06b6c391b1329f53ab56081b803c346`.
- Its tree preserves the latest JARVIS scope/deliverable and exact DAG-antichain work from PR27, and preserves the provider invocation outcome classification and scheduler reconciliation work from the WI OS child.
- Runtime merge was explicit: latest PR27 `_assert_mission_tool_allowed` logic and WI OS `provider_outcome_unknown` / `provider_result_uncommitted` logic coexist in `src/wi/runtime.py`; the corresponding parent tool-allowlist tests and child provider-outcome tests coexist in `tests/test_runtime.py`.
- GitHub comparison immediately after reconciliation: PR29 branch 51 commits ahead / 0 behind PR27; merge base is exactly `a29b01b23cb88a72d41b2876898a835337810fc3`; 20 WI OS paths changed; PR29 reports mergeable=true.
- `main` remains `9365ade014114d50c90f57c3048faf9779199f9d`. PR #25 and PR #27 remain OPEN / DRAFT / unmerged. PR #29 remains OPEN / DRAFT / unmerged. No force-push, merge to main or deployment occurred.
- Exact-SHA Python/Node tests, browser E2E, crash/restart recovery and independent security review remain NOT EXECUTED / NOT ACCEPTED. The authored tests must not be reported as passing.


## 65. Static integration review and verification boundary — 2026-11-29

### Static source review completed (not execution evidence)

The reconciled PR #29 tree was re-fetched and inspected at its exact GitHub branch reference. The following source-level controls are present together:

1. **JARVIS contract → plan integrity (PR #27):** source-verified Founder Direct Line request, structured MissionContract, contract-to-plan bridge, canonical dispatcher, digest-bound plan/contract snapshot, exact task-to-scope/deliverable bindings, append-only plan content, and Owner-controlled dispatch.
2. **DAG concurrency correctness (PR #27):** maximum antichain width is calculated over transitive reachability using bipartite matching/Dilworth's theorem. The regression source covers a graph whose maximum antichain is larger than its Kahn-layer maximum.
3. **Runtime tool authority (PR #27):** contract-bound tool calls validate plan/contract digest and DISPATCHED state, then enforce the exact MissionContract `allowed_tools` list at the runtime boundary and immediately before adapter invocation.
4. **Provider outcome integrity (WI OS child):** runtime distinguishes adapter-invoked/no-trusted-response (`provider_outcome_unknown`) from response-received/result-not-committed (`provider_result_uncommitted`). Scheduler routes both to `BLOCKED_RECONCILIATION`; the child tests assert no blind retry and estimated provider/auxiliary budget settlement.
5. **Regression source retained:** `tests/test_mission_plan_contract_bridge.py`, `tests/test_mission_plan_dispatcher.py`, `tests/test_runtime.py`, `tests/test_scheduler.py`, and `tests/test_jarvis_mission_contracts.py` include the respective parent/child cases.

This is a static source-presence and integration review only. It is not a result from Python execution, CI, browser E2E, concurrency stress, database fault injection or independent security review.

### Static review items still requiring independent challenge

- Verify that all production tool invocation paths pass through `AgentRuntime.execute_tool` and cannot bypass the contract allowlist.
- Verify that RuntimeHost, MissionPlanDispatcher and AgentRuntime share the intended canonical SQLite database and that no alternate writer can bypass plan immutability triggers.
- Challenge EventLedger chain verification and proposal-event uniqueness under concurrent dispatch/replay.
- Review provider cancellation/transport wrappers to ensure the adapter invocation marker is set at the narrowest truthful boundary and provider receipts are handled without leaking sensitive payloads.
- Add process-restart tests proving uncertain outcomes remain blocked and Owner reconciliation is required after restart.
- Add transaction/race/fault-injection tests for task dispatch, reservations, artifact persistence and ledger append.

No defect was confirmed by executing these paths; those are explicitly open review requirements, not asserted vulnerabilities.

## 66. Exact-SHA verification attempt and blocked execution — 2026-11-29

### Current checkpoint before this record

- PR #27 branch: `a29b01b23cb88a72d41b2876898a835337810fc3`.
- Reconciled PR #29 two-parent source merge: `45b5f342cf92e4b972e36d60c3a4e129e15beee6`.
- PR #29 branch head when this verification review began: `23332699323fc0458bdf2de8e5529df546a96768`.
- PR #29 direct branch comparison: 52 commits ahead / 0 behind PR #27; GitHub reported mergeable=true.
- `main`: `9365ade014114d50c90f57c3048faf9779199f9d`.
- PR #25, #27 and #29 remain OPEN / DRAFT / unmerged.

### Why test execution could not be claimed

- `.github/workflows/ci.yml` is intentionally `workflow_dispatch`-only. The available GitHub connection in this session exposes workflow-run reads and job reruns, but no workflow-dispatch action.
- The local verification container has Python 3.13 and Node 22, meeting the verifier's minimum versions, but DNS/network resolution for GitHub failed; a complete exact-SHA clone could not be fetched.
- The official `scripts/verify_wi.py` requires a complete Git checkout to record the exact HEAD and clean working tree. A partial set of downloaded files would not be a valid substitute.
- The verifier currently reports browser E2E as `NOT_CONFIGURED` unless a Playwright dependency, config and browser tests exist. No such E2E harness is evidenced on this candidate.
- The available workflow-run lookup is filtered to PR-triggered runs and returned an empty list for the reviewed SHA. Because this candidate workflow is `workflow_dispatch`-only, that lookup cannot confirm whether a manual run exists; the current connection exposes no manual dispatch action or general manual-run listing. This session did not launch a workflow.

Therefore focused tests, the full Python/HTTP suite, Node contract tests and the unified verifier remain **NOT EXECUTED**. No PASS/FAIL count, acceptance promotion or release readiness is inferred.

### Exact commands for the clean Owner checkout

From a clean checkout of `feat/wi-os-constitution-local-first-v2-2026-11-29`, record `git rev-parse HEAD` first and confirm it equals the live branch SHA. Then execute:

```powershell
$env:PYTHONPATH = "src"
python -m unittest discover -s tests -p "test_jarvis_mission_contracts.py" -v
python -m unittest discover -s tests -p "test_mission_plan_contract_bridge.py" -v
python -m unittest discover -s tests -p "test_mission_plan_dispatcher.py" -v
python -m unittest discover -s tests -p "test_runtime.py" -v
python -m unittest discover -s tests -p "test_scheduler.py" -v
python scripts/verify_wi.py
```

Record stdout, exit codes, test counts and the exact SHA. The verifier's expected core result may be `CORE_PASS_BROWSER_E2E_GAP`; that is not a full E2E pass. Do not use `--require-browser-e2e` to claim completion until the Playwright harness has been implemented and executed.

### Acceptance boundary

No new acceptance control is marked PASS by this static review. Do not merge PR #25/#27/#29, deploy, activate workers/providers, enable external channels or enable financial operations based on this checkpoint. The next valid closure evidence is an exact-SHA local test report plus independent review and recovery/E2E evidence.


## 67. Final documentation tip after verification review — 2026-11-29

- WI OS source reconciliation remains commit `45b5f342cf92e4b972e36d60c3a4e129e15beee6`, with current PR #27 `a29b01b23cb88a72d41b2876898a835337810fc3` as first parent and prior WI OS checkpoint `0e875a12b06b6c391b1329f53ab56081b803c346` as second parent.
- The child branch's documentation-only checkpoint from the static review was `a7514e100ce53a310881309bc454fdd00a10106f`; the child continuation handoff was then refreshed to correct the historical JARVIS status and exact lineage. Re-fetch the live branch SHA before any further code or test run.
- Direct compare at the prior checkpoint: 53 commits ahead / 0 behind PR #27; exact merge base `a29b01b23cb88a72d41b2876898a835337810fc3`; GitHub reported PR #29 mergeable=true.
- Static source review found the parent DAG/scope/tool gates and child provider outcome guards together in the reconciled tree. A separate algorithm sanity check compared the maximum-antichain calculation against brute force across 1,024 generated five-node DAGs; this is supplemental reasoning evidence only, not a repository test or CI result.
- Exact-SHA Python/Node and browser E2E remain NOT EXECUTED. The unified verifier's E2E state remains NOT_CONFIGURED. No acceptance control is promoted.


## 15. High-level roadmap/documentation reconciliation — 2026-11-29

The following six documents were reviewed and corrected against the implemented parent PR #27 source rather than leaving the former preview-only description:

- `docs/ROADMAP.md`: separates the non-persisting MissionContract preview route from the authenticated MissionPlan proposal route and the separate Owner dispatch transition.
- `docs/WI_3_0_MASTER_ACTIVATION_AND_EVOLUTION_PLAN_2026-11-29.md`: preserves the pure builder's side-effect-free guarantee while documenting the implemented plan bridge.
- `docs/WI_AGENT_OPERATING_SYSTEM_MASTER_RECONCILIATION_2026-11-29.md`: corrects the former claim that MissionPlan persistence and digest-bound plan preview were future work.
- `docs/WI_OS_EVOLUTIONARY_PROGRAM_AND_WAVE_CROSSWALK_2026-11-29.md`: distinguishes implemented structured plan proposal from remaining natural-language interpretation and approval/status UX.
- `docs/WI_JARVIS_CONTRACT_TO_DISPATCH_BRIDGE_2026-11-29.md`: updates the concurrency rule to exact maximum antichain width and records task scope/deliverable/runtime tool guards.
- `docs/WI_JARVIS_EXECUTIVE_MISSION_PIPELINE_INTEGRATION_2026-11-29.md`: records the structured path implemented so far and the remaining acceptance work.

The preview route remains non-persisting/non-dispatching. The separate mission-plan proposal route persists only an inert AWAITING_APPROVAL plan; exact FGT Owner dispatch is still required to enqueue tasks. Natural-language interpretation, end-to-end approval/status/report UX, runtime-wide mission budgets, reviewer conflict lifecycle and exact-SHA verification remain open.

All implementation test sources remain AUTHORED / NOT EXECUTED / NOT ACCEPTED. This documentation correction promotes no acceptance control.


## 68. Provider-outcome audit race closure — 2026-11-29

A focused runtime review found that an Owner cancellation can commit while a provider adapter is still in flight. If the adapter subsequently times out, the task is already non-RUNNING; the fallback `runtime.execution.failed` event previously retained only `error_code`, dropping the provider invocation/outcome metadata required for reconciliation. The task was not automatically replayed, but the audit evidence was incomplete.

Implemented on this WI OS branch:
- The common failure payload now records `provider_invoked`, explicit `provider_response_received`, `provider_outcome` (`UNKNOWN` or `RESPONSE_RECEIVED_NOT_COMMITTED`), provider, model and attempt count whenever the adapter was invoked.
- Both failure paths (normal scheduler transition and already-transitioned task fallback) append the same bounded failure payload; the fallback no longer truncates it to `error_code`.
- Added `test_provider_timeout_after_owner_cancels_task_preserves_outcome_audit`: an adapter cancels the running task through the Owner path and then raises a timeout. The regression asserts the task remains CANCELLED (no automatic retry), the event preserves UNKNOWN invocation evidence, provider/compute reservations settle as estimated consumption, and the ledger hash chain verifies.

**Verification boundary:** code and regression test are committed, but the test has NOT been executed. The exact candidate SHA `bb4b9b9620493d34d125f0ed84d1a7489e34f9d6` has no Actions run. PR #29 has no submitted reviews or inline review threads. Keep the PR Draft; do not infer acceptance from authored tests or mergeability.

Actions evidence was rechecked through the repository-wide runs endpoint: the latest visible run on PR #28 (`7f2c11f9e9f381f9231a979ff8d0b75cc740fd82`, run `46278610352`) concluded `failure`, but its `unit-tests` job had zero steps and an empty log. This is a pre-step runner/workflow failure, not evidence that the test suite failed or passed. The child WI OS branch's `ci.yml` is manual `workflow_dispatch` only; no dispatch capability is exposed by this connection.

At this checkpoint: WI OS branch is 64 commits ahead / 0 behind PR #27, with merge base `a29b01b23cb88a72d41b2876898a835337810fc3` and 21 changed paths. `main` remains `9365ade014114d50c90f57c3048faf9779199f9d`. PR #25, #27, #28 and #29 remain OPEN / DRAFT / unmerged; Whetzy remains untouched.


## 69. Task-scoped reviewer clearance enforcement — 2026-11-29

Static review of the submission-review and final-acceptance paths found that authenticated reviewers were checked for department and Academy review-skill evidence, but the scheduler did not explicitly require their C0–C5 clearance/compartment to cover the task's own security scope.

Implemented on the WI OS child branch:
- Imported the canonical `authorize_clearance` policy into `src/wi/scheduler.py`.
- `review_submission` now reads the authoritative task `payload_json` inside its existing `BEGIN IMMEDIATE` transaction and passes that scope to `_resolve_independent_reviewer`.
- The shared reviewer resolver (also used by final `complete`) validates the principal's clearance level and explicit compartment grant against task compartment, risk and data class. Missing/invalid task scope or missing/mismatched reviewer grants fails closed before status mutation.
- Review qualification metadata includes required/effective clearance and the evaluated task scope; no sensitive context content is added.
- Added regression `test_reviewer_without_task_compartment_is_denied_before_acceptance`; it checks the decision is denied, the task remains AWAITING_REVIEW, the submission remains PENDING and the ledger chain remains valid.
- Updated scheduler/runtime test fixtures to express explicit reviewer clearance grants.
- Updated `docs/WI_INDEPENDENT_REVIEW_RESERVATION_AND_CONFLICT_CONTROLS_2026-11-29.md` to distinguish this implemented safeguard from still-missing named reservations and organizational conflict controls.

**Verification status:** these tests are authored, not executed. Exact-SHA Python tests and unified verifier remain outstanding. This does not claim named reviewer assignment, reservation/capacity/expiry/reassignment, conflict clearance or full independent-review completion.


## 70. Reviewer clearance guard expanded to both decision surfaces — 2026-11-29

Continued security review found that identity + Academy reviewer qualification alone did not prove the reviewer had clearance to access the task's compartment/risk/data class. The scheduler now enforces the task's persisted scope on both decision surfaces.

Implemented:
- `src/wi/scheduler.py` imports the canonical `authorize_clearance` helper.
- Inside the existing active SQLite transaction, `review_submission` loads `payload_json` and the common `_resolve_independent_reviewer` validates explicit principal clearance/compartment against the task's compartment, risk and data class.
- `complete` already passes its persisted task row to the same resolver, so final acceptance is protected by the identical check.
- Missing/malformed scope, missing clearance attributes, insufficient clearance or missing compartment membership is fail-closed before task/submission mutation.
- The review qualification event carries required/effective clearance and evaluated scope metadata.
- Added `test_reviewer_without_task_compartment_is_denied_before_acceptance` and `test_final_acceptance_rejects_evaluator_without_task_compartment`. The latter verifies RUNNING status and original lease survive denial and that no `task.accepted` event appears.
- Test fixtures now explicitly declare reviewer grants; RuntimeTests' reviewer has C2 / RESEARCH for its R1 RESEARCH task.

This is scoped identity/clearance enforcement only. It does NOT implement reviewer preassignment, load/capacity reservation, expiry/reassignment or an authoritative organizational conflict source; no claim of full conflict-cleared independence is made.

**Verification remains outstanding:** both regressions and the entire candidate suite are authored, not executed on exact SHA. Continue to hold PR #29 Draft and do not promote acceptance status. Current code/doc branch SHA must be re-read after this handoff write.


## 71. Reviewer qualification evaluator conflict guard — 2026-11-29

A further independence review found that Academy qualification already blocks self-certification (the evaluator cannot equal the learner/reviewer), but did not by itself prevent the task author from evaluating the same reviewer's audit qualification for the task they authored.

Implemented in the shared scheduler reviewer resolver:
- A current assessment is eligible only when its evaluator differs from the reviewer (KnowledgeRegistry invariant) and from the task's assigned author.
- If all otherwise-current review-skill assessments were evaluated by the task author, reviewer resolution denies the review before any task/submission mutation.
- Added regression `test_task_author_cannot_certify_the_reviewer_for_the_same_task`: it changes the reviewer's current Academy assessment evaluator to the task author, asserts review rejection, PENDING submission, AWAITING_REVIEW task and valid ledger chain.
- Updated the reviewer independence control document with the task-specific guard and its boundary.

This closes a known assessment-provenance conflict; it does not prove organizational independence or resolve shared incentives/relationships. Authoritative conflict declarations and named reviewer assignment/capacity/expiry/reassignment remain open.

**Verification remains outstanding:** the regression is authored, NOT EXECUTED. Exact-SHA Python tests, unified verification, browser E2E and independent security/recovery review remain release gates. Keep PR #29 Draft.


## 72. Reviewer qualification conflict and test-contract completion — 2026-11-29

Further reviewer-independence review found that KnowledgeRegistry prohibited self-certification (evaluator != reviewer), but the scheduler had not prohibited the task author from certifying the reviewer for that same task. The scheduler now filters otherwise-current audit/independent-review assessments when `assessment.evaluator_id == task.assigned_agent_id`; if no other eligible skill assessment remains, reviewer resolution fails closed before mutation.

Added regression `test_task_author_cannot_certify_the_reviewer_for_the_same_task`: the author is set as evaluator for the reviewer's current skills; review is denied and the task/submission remain unchanged. Documentation now distinguishes this task-specific provenance conflict guard from the still-missing organization-wide conflict graph.

A test-contract review also found older mocked session principals omitted the newly mandatory clearance/compartment fields. Updated remaining scheduler test doubles to declare explicit C0/PUBLIC grants (or no grant for the negative fixture), preserving the intended test scenario for:
- production review with a qualified principal;
- final acceptance with a qualified evaluator;
- unqualified reviewer rejection;
- runtime-version mismatch.
The positive review regression now asserts that the ledger qualification metadata records `required_clearance=C0`, `effective_clearance=C0`, `PUBLIC`, `R0` and `PUBLIC` data class.

**Verification remains outstanding:** all code/tests/doc changes are committed but tests have NOT been executed. The exact candidate SHA must be re-read after these writes. Keep PR #29 Draft.


## 73. Immutable submission-author binding for reviewer independence — 2026-11-29

A further race/identity review found that task reviewer conflict checks used the current `task_queue.assigned_agent_id`. The actual author of a submitted artifact is stored separately in `task_submissions.agent_id`; a reassignment after submission could make those identities diverge.

Implemented:
- `_resolve_independent_reviewer` now requires an explicit `task_author_id`.
- `review_submission` loads the current PENDING submission row first, inside the existing `BEGIN IMMEDIATE` transaction, and passes `task_submissions.agent_id` to the resolver. Self-review and qualification-evaluator exclusion are bound to the actual submitter.
- `complete` passes the verified lease-owning `agent_id` as the author identity.
- The task author must not be the reviewer and must not be the evaluator of the reviewer's qualifying Academy assessment.
- Extended `test_task_author_cannot_certify_the_reviewer_for_the_same_task`: after submission it changes the queue assignment to `agent-b`, while the persisted artifact author remains `agent-a`; a reviewer qualification evaluated by `agent-a` must still fail closed.

The current assignment is no longer treated as proof of who authored the already-submitted artifact. Organizational relationship/conflict checks and the named reservation lifecycle remain separate outstanding work.

**Verification remains outstanding:** new and updated tests have not been executed. Keep PR #29 Draft.


## 74. Reassignment-safe artifact author identity — 2026-11-29

The reviewer resolver no longer infers the author solely from mutable `task_queue.assigned_agent_id`.
- The resolver takes a required explicit `task_author_id`.
- `review_submission` fetches the PENDING `task_submissions` row before reviewer resolution within the same transaction and binds the author to persisted `agent_id`.
- `complete` binds the author to the worker owning the verified lease.
- The task-author qualification-evaluator guard and self-review guard now use this explicit author identity.
- Extended `test_task_author_cannot_certify_the_reviewer_for_the_same_task`: after submission the queue assignment changes to `agent-b`; the original submitter `agent-a` is still denied as reviewer and cannot serve as evaluator of the reviewer's qualifying Academy evidence.

This closes a specific mutable-assignment identity gap. It is not a substitute for the organization-wide conflict graph, named reviewer reservations, or full reviewer capacity/expiry/reassignment workflow.

**Current candidate after this section's code and test updates:** re-read branch head; exact-SHA tests have not run. PR #29 remains Draft.


## 75. Final acceptance task-author qualification regression — 2026-11-29

Added `test_task_author_cannot_certify_final_acceptance_evaluator` for the terminal `complete` path. It sets the current reviewer's Academy assessment evaluator to the same worker who owns the task lease, invokes `complete` with that reviewer, and asserts:
- reviewer resolution fails closed because no qualifying review skill remains independent of the task author;
- task state stays RUNNING;
- the original lease owner and token remain unchanged;
- no `task.accepted` event is appended;
- the EventLedger chain remains valid.

Together with the reassignment-safe `review_submission` regression, both independent review and final acceptance now explicitly test task-author qualification conflicts.

**Verification remains outstanding:** source/test are committed, but this test and the full exact-SHA suite are NOT EXECUTED. PR #29 stays Draft.
