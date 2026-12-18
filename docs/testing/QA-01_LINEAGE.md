# QA-01 — Claim lineage census

**Date:** 2026-12-18  
**Repository:** Neopram/whetzy-intelligence  
**Evidence baseline:** execution/wi-code-config-closure-2026-12-04 @ 73a0fe46c7655ef53ebb185f0f55320739fb0c07  
**Census branch:** qa/claim-lineage-census-2026-12-18  
**Scope:** first material-claim pass across API, architecture, runbooks, product/asset catalogue and release.  
**Disposition:** DOCUMENTARY / SOURCE-TRACED / NOT A QA ACCEPTANCE.

## 1. Executive finding

This census links 40 material claims to their governing ADR or authoritative document, current implementation candidate, consumer and test/evidence location. It is a bounded first pass, not a complete semantic audit of the repository.

The main result is not “QA complete”. It is a map of what can currently be supported and what remains unproven:

- API authorization and several read-only boundaries are visible in current source and have corresponding regression tests authored. The tests were not run in this session.
- Architecture documents deliberately mix accepted incremental decisions with target-state specifications. A listed capability or UI surface is not proof of implementation.
- Agent/runtime and provider activation remain dormant by default; the checked-in runtime-principal manifest is empty.
- Product/asset/review/release primitives exist, but their lifecycle outputs stop at PLANNED, READY_FOR_OWNER_RELEASE_APPROVAL, OWNER_RELEASE_APPROVED_NOT_PUBLISHED or APPROVED_FOR_CHANNEL_CONFIGURATION_NOT_PUBLISHED. These are not published or deployed products.
- The release and runbook documentation contains stale references that must be reconciled before a single release candidate can be frozen.
- The global writer/data-estate inventory is explicitly partial. It is not yet a safe quiescence, migration or recovery acceptance.
- The final behavioral execution gate remains closed.

No claim in this document is promoted to TESTED, OPERATIONAL or PRODUCTION_VERIFIED.

## 2. Source and authority rules

Evidence classes used below:

- **SOURCE-MAPPED:** the implementation path and relevant source condition were inspected at the baseline SHA. This is static source evidence, not a runtime observation.
- **TEST-AUTHORED / NOT-RUN:** a relevant test exists in the source tree, but it was not executed on this baseline in this session.
- **STATIC-CANDIDATE:** scanner output identifies lexical candidates only. It does not prove route reachability, actual mutation, connection identity or storage destination.
- **SPECIFICATION-ONLY:** the document is a design/target contract, not implementation proof.
- **STALE / CONFLICT:** the document or status field is inconsistent with a later branch, code state or release vehicle and must be reconciled.
- **OPERATIONAL-UNKNOWN:** Git source cannot establish the state of the Owner's host, credentials, database, installed tasks, providers, backups or deployment.

A matching test filename, source symbol or route literal is not semantic coverage. A test is not a PASS until it has executed on the exact candidate SHA and retained its result. An append-only trigger or hash chain is not proof against privileged replacement of the entire database or filesystem.

Authority hierarchy for this census: accepted ADRs constrain design; current implementation constrains what the code does; the requirement/acceptance ledger constrains whether a requirement is accepted; runbooks describe procedures and preconditions; session handoffs record evidence and deferred decisions. The documentation index is navigation, not an authority override.

## 3. Repository/branch reconciliation

The supplied continuation details (PR #516, SHA c259080202ad27cdcad128400c136c89142147e7 and branch integration/whetzy-unified-2026-12-06) do not resolve in the GitHub repository available for this review. Neither that branch nor the stated SHA nor PR #516 is present in the accessible repository history.

The verifiable technical-closure line is PR #66:
- State: OPEN / DRAFT / unmerged.
- Head branch: execution/wi-code-config-closure-2026-12-04.
- Head SHA at census start: 73a0fe46c7655ef53ebb185f0f55320739fb0c07.
- Base branch: audit/axiom-wi-2026-12-01.
- Latest handoff before this census: docs/axiom/sessions/AXIOM-162-2026-12-15.md.
- The reported QA-01 path and SESSION_CHECKPOINT.json do not exist on that branch. This census therefore uses the established AXIOM handoff convention and does not pretend the supplied checkpoint was found.

The single-release lane is a different PR, #62:
- OPEN / DRAFT / unmerged.
- Head: release/wi-single-release-2026-11-30 @ 1e628917c31150b7750a9f95472205edb82c4ef4.
- Its base snapshot is main @ d9b7c076606086d26bfb819629fb058b9ece387a.
- GitHub compare reports four commits on main not on that release branch and 292 commits on that branch not on main. This is an ancestry/reconciliation warning, not a merge recommendation.
- PR #66 is a technical-closure programme, not the single-release PR.

PRs #68 and #69 are separate Draft PromptOps work stacked on the PR #66 line. This QA tranche is isolated on a new branch based on the exact PR #66 head; it does not modify main, PR #66, PR #68 or PR #69.

## 4. API claim census

| ID | Material claim and authority | Implementation and consumer | Test/evidence linkage | Disposition |
|---|---|---|---|---|
| API-01 | Mission Control has a constrained local/private network policy. ADR-0001 supports local-first; ADR-0002 reserves control of sensitive access to the Owner. | src/wi/mission_control.py:457-531 validates loopback/private bind mode, exact Host/Origin and minimum Owner/session secret lengths; Handler Host/Origin guards at :718-744. ui/app.js:263-267 sends the Owner bearer on Owner requests. | tests/test_mission_control.py:1599-1608 (same-origin POST) and :1934-1937 (untrusted Host rejection). | SOURCE-MAPPED; TEST-AUTHORED / NOT-RUN. Owner Activation wording is corrected in this branch; no private gateway/tunnel deployment was observed. |
| API-02 | Internal read projections require a verified OWNER principal; /api/health is a deliberately bounded health exception. | src/wi/mission_control.py:746-800 resolves/rate-limits the bearer principal; :800-826 applies the Owner-only path/prefix policy before protected projections. ui/app.js is the browser consumer. | tests/test_mission_control.py:1164-1184 covers a protected route matrix: absent Owner → 401, Agent → 403, Owner → 200; :1186-1192 checks the controlled-local health projection. | SOURCE-MAPPED; TEST-AUTHORED / NOT-RUN. The source guard is centralized for listed/prefixed routes; the 326 route-literal inventory is not a proof of complete semantic route coverage. |
| API-03 | Knowledge Observatory is an Owner-authenticated read surface, not an HTTP ingestion/write API. | src/wi/mission_control.py GET routes at :800 onward; do_POST at :2775 rejects /api/knowledge and descendants with 405 before generic message handling. | tests/test_mission_control.py:1836-1847 verifies Owner access and empty-by-default projections; :1849 onward checks POST/raw-byte write rejection and unchanged persisted counts. | SOURCE-MAPPED; TEST-AUTHORED / NOT-RUN. ADR-0003 and ADR-0008 are supporting evidence/provenance principles, not a claim that semantic RAG is complete. |
| API-04 | Agent presence/mailbox actions must be bound to a verified Agent identity and a ready runtime lifecycle; an Owner session is not an Agent runtime credential. | src/wi/mission_control.py do_POST at :2775 onward validates Agent bearer/role and attached runtime services; src/wi/runtime_host.py:113-285 implements explicit lifecycle state. | tests/test_mission_control.py:417-443, :754-792 and tests/test_runtime_host.py:7-41 cover identity, unregistered principals, prepared-host denial and explicit lifecycle. | SOURCE-MAPPED; TEST-AUTHORED / NOT-RUN. No live Agent principal or worker is inferred from a registered profile. |
| API-05 | The HTTP route inventory is a lexical source census, not a count of fully resolved endpoints. | config/wi_http_route_guard_inventory_2026-12-14.json records 324 anchored guard statements (135 GET, 189 POST), 326 unique literal method/path pairs and 39 guards without a recovered path literal. | docs/axiom/AXIOM146_ROUTE_SERVICE_AND_GLOBAL_WRITER_COVERAGE_2026-12-14.md §2 documents the corrected extraction and supersedes earlier totals. | STATIC-CANDIDATE. Do not label 326 as the number of reachable or independently tested HTTP endpoints. |
| API-06 | Route-to-service and persistence mappings are incomplete. | config/wi_http_route_to_service_candidates_2026-12-14.json records 188 guard blocks with service-key candidates, 113 lexical inherited service-key candidates, 255 guard blocks with candidate domain calls, 227 distinct call expressions, 30 possible mutation-method hints and 7 direct SQLite/file signals. | AXIOM-146 §3 says these are candidates and do not prove reachability, mutation, connection identity or store/root. | STATIC-CANDIDATE / OPEN. Resolve every candidate through constructors, callers, service implementations, transaction boundaries and failure paths before declaring API/data lineage complete. |

| API-07 | Runtime lifecycle start is distinct from worker, mailbox and operations start; Owner action does not itself imply task execution or provider use. | src/wi/mission_control.py:4681-4798 requires attached lifecycle and configured Owner; `/api/owner/runtime/start` reports workers/operations/providers false, while worker start requires lifecycle READY, `worker_execution_ready` and a bounded 1–3 tasks per Agent. Mailbox/operations start are separate managed services. Consumers: RuntimeHostLifecycle, WorkerSupervisor, AgentMailboxProcessingSupervisor and RuntimeOperations. | tests/test_mission_control.py:718-753, :1626-1684 and :1710-1720; tests/test_runtime_host.py:7-41. | SOURCE-MAPPED; TEST-AUTHORED / NOT-RUN. Worker start advertises `provider_calls_possible=true`; the empty default principal manifest prevents inferring active workers today. |
| API-08 | Agent mailbox HTTP operations delegate to an encrypted, session-authenticated, department/task-scoped mailbox with leases and claim-generation fencing. | src/wi/mission_control.py:3620-3670 routes send/claim/ack/respond/process-one; src/wi/mailbox.py:307-310 verifies sessions and :372-418 revalidates sender inside the write transaction; src/wi/mailbox_worker.py:22-61 processes a claimed message and fences stale/uncertain replies. | tests/test_mission_control.py:754-892; tests/test_mailbox.py:99-154 (transaction-bound authorization), :268-322 (stale generation, append-only events and encryption), :507-538 (task scope). | SOURCE-MAPPED; TEST-AUTHORED / NOT-RUN. Hardening candidate: HTTP handler parses a bounded body (20 KB) before delegated service-level Agent verification on send/claim/ack/respond and before process-one verifies its principal. No bypass is established; review whether consistent pre-body 401/403 semantics are required. |
| API-09 | Mission plan proposal is inert; dispatch requires the exact persisted plan digest and a live Owner session, then atomically queues tasks rather than starting execution. | src/wi/mission_control.py:3936-3962 enforces configured Owner and exact payloads; src/wi/mission_plan_dispatcher.py:273-477 verifies Owner in `BEGIN IMMEDIATE`, recalculates plan digest, checks ledger chain/proposal event, current skill evidence and compartment clearance, then writes approval, queue rows and ledger events together. It returns `execution_started=false`. | tests/test_mission_control.py:681-717 rejects a tampered digest and confirms queued/not-started; tests/test_mission_plan_dispatcher.py:102-188, :271-309, :362-425 covers inert proposals, atomicity, clearance/evidence rechecks, session fencing and tamper rejection. | SOURCE-MAPPED; TEST-AUTHORED / NOT-RUN. Queued work is not evidence that a worker was started or a task completed. |
| API-10 | Exact-action approval is a separate Owner gate bound to action identity, scope, digest, quantity/amount caps, session nonce and one-time consumption. | src/wi/mission_control.py:2909-2941 validates Owner and exact payload shape; src/wi/policy.py:154-212 persists nonce/digest against the authenticated session and :233-306 checks scope, replay, expiry, reserved actions and consumption. | tests/test_mission_control.py:653-680; tests/test_policy.py:76-94, :101-123, :130-165. | SOURCE-MAPPED; TEST-AUTHORED / NOT-RUN. An approval token is not a general permission and does not authorize reserved financial/production actions or R5. |
| API-11 | Constitutionally reserved finance POST routes verify the FGT Owner principal before reading/parsing request bodies. | src/wi/mission_control.py:3828-3873 declares the FGT route set, validates `role=OWNER` and `actor_id=FGT`, and only then reads JSON. The verified set contains 22 specific finance paths; this is not a blanket claim for every finance-adjacent route. | tests/test_mission_control.py:2699-2737 sends malformed bodies with Owner/Agent principals and expects 403 before body parsing; invalid bearer receives 401. | SOURCE-MAPPED; TEST-AUTHORED / NOT-RUN. Preserve the exact route set and add a negative test whenever a new reserved-finance route is introduced. |
| API-12 | Period-close approval revalidates Owner authority inside the write transaction, requires independent review and a fresh unchanged snapshot, and does not certify bank authenticity or statutory accounting. | HTTP dispatch at src/wi/mission_control.py:4100-4116 calls the period-close service; src/wi/accounting_period_close.py:177-204 checks Owner inside `BEGIN IMMEDIATE`, requires `REVIEWED_NOT_FGT_APPROVED`, re-snapshots and rejects changed ledger state before locking. Its result explicitly says `bank_authenticity=NOT_VERIFIED` and `statutory_accounting=NOT_CERTIFIED`. | tests/test_mission_control.py:2768-2802; tests/test_accounting_period_close.py:35-64, :78-106. | SOURCE-MAPPED; TEST-AUTHORED / NOT-RUN. CLOSED is an internal period control state, not independent accounting/tax/bank certification. |
| API-13 | Agent presence writes require a currently verified Agent principal, active runtime-principal/profile match and matching runtime version; presence is an event, not a live socket/location feed. | src/wi/mission_control.py:2786-2828 verifies bearer/role, active principal and registered profile version before calling `PresenceService.record`; src/wi/presence.py:36-69 validates configured floor/room/status and appends `agent.location.changed` with a hashed session reference. ui/app.js projects persisted events. | tests/test_mission_control.py:417-443, :1357-1375; tests/test_presence.py:20-58. | SOURCE-MAPPED; TEST-AUTHORED / NOT-RUN. The UI must not infer live movement from profiles, stale events or a configured floor plan. |

## 5. Architecture claim census

| ID | Material claim and authority | Implementation and consumer | Test/evidence linkage | Disposition |
|---|---|---|---|---|
| ARC-01 | The WI OS master architecture is a target constitution/evolution specification, not a statement that all planes or capability families are implemented. | docs/WI_OS_MASTER_ARCHITECTURE_AND_ENGINEERING_CONSTITUTION_1_0_2026-11-29.md explicitly labels itself target/specification. docs/ARCHITECTURE.md is a high-level component map. | ADR-0009: docs/adr/0009-wi-agent-operating-system-evolution.md:3-29 says integration gates remain open and existing services stay authoritative. | SPECIFICATION-ONLY for unimplemented target capabilities. Each capability needs its own source, consumer and test row before maturity is promoted. |
| ARC-02 | WI-AOS composes existing WI authorities; it must not create parallel profile, skill, task, permission, memory, approval, budget or audit authorities. | src/wi/agent_operating_system.py:130-358 builds proposals/contracts and explicitly returns no authorization effect; :361-579 builds context selection/manifests without granting access. | tests/test_agent_operating_system.py:90-177 verifies proposals do not authorize dispatch; :271 onward tests context controls/manifests. | SOURCE-MAPPED; TEST-AUTHORED / NOT-RUN. ADR-0009 is accepted direction, but integration is still gated. |
| ARC-03 | Whetzy, Financial Intelligence and WI Core require explicit data/credential/risk separation; Owner retains reserved authority. | ADR-0002; current Owner governance is implemented in src/wi/institutional_governance.py:240-299 and :607-716. Mission Control governance routes have integration tests. | tests/test_mission_control.py:481-613 checks FGT-only docket access/ratification and rejects Agent/non-FGT paths. | SOURCE-MAPPED; TEST-AUTHORED / NOT-RUN. This does not prove every cross-compartment call path has been semantically audited. |
| ARC-04 | EventLedger is an append-only, hash-chained historical ledger for the Phase 01 prototype; it is not an authentication authority and not a defense against privileged full-database rewrite. | ADR-0003; src/wi/ledger.py:54-78 and :118-170. Its append API explicitly treats actor fields as attribution, not credentials. | EventLedger tests and the writer/transaction inventories are relevant, but the writer audit still classifies many candidate boundaries as unresolved (see RUN-06 and AXIOM-146). | SOURCE-MAPPED with explicit limitation. Never infer authorization from a ledger actor_id or database append-only trigger alone. |
| ARC-05 | Headquarters is an event-backed projection and must not fabricate live Agent presence or movement. | ADR-0007; ui/app.js:1-3 and the presence/rendering projection; Mission Control exposes persisted events/presence. | tests/test_mission_control.py:1349-1375 covers layout/presence projections; runtime-presence tests are elsewhere in the HTTP suite. | Incrementally implemented projection. ADR-0007 explicitly says this is not yet a full 3D/live-agent simulation. A visual floor or registered profile is not proof of a running Agent. |
| ARC-06 | Institutional intelligence services are incremental primitives, not a complete autonomous runtime, research scanner, graph UI or production decision-support system. | ADR-0008; src/wi/runtime_host.py:113-285 and :512 onward provide lifecycle and host composition; services remain separately gated. | tests/test_runtime_host.py:7-41 and :151-204 cover explicit start, empty principal denial, interrupted process and single-live-host boundaries. | SOURCE-MAPPED primitives; end-to-end operational capability remains unverified. |
| ARC-07 | The WI Director permanent-adviser/contestable-office role remains proposed until FGT ratifies ADR-0004; configured reserved-seat labels are not active appointments. | docs/adr/0004-wi-director-constitutional-role.md; src/wi/institutional_governance.py:255-299 requires explicit Owner seat appointment; config/chamber_governance.json contains policy metadata. | docs/WI_REMAINING_ARCHITECTURE_ADR_DOC_AUDIT_BATCH_10.md §3 records the conflicting descriptions and required FGT decision. | STALE / CONFLICT, HIGH. Update conflicting leadership/continuity docs or obtain explicit Owner ratification; do not describe the seat as an existing right. |

## 6. Runbook and operational claim census

| ID | Material claim and authority | Implementation and consumer | Test/evidence linkage | Disposition |
|---|---|---|---|---|
| RUN-01 | Owner activation is staged and local-first; the runbook does not itself enable secrets or providers. | docs/OWNER_ACTIVATION_RUNBOOK.md:1-21 and :35-40 now distinguish default loopback from opt-in private/tunnel modes; src/wi/mission_control.py:457-531 defines the guarded network policy. | tests/test_mission_control.py:1599-1617 and :1934-1937 cover Origin/Host protections. | SOURCE/DOC MAPPED; wording corrected on this branch. Private/tunnel modes are code-level options, not activated deployment evidence. |
| RUN-02 | The runtime-principal manifest is empty and default-disabled; registered profiles are not active Agents, although explicit Owner start routes now exist. | config/runtime_principals.json has principals=[] and default_enabled=false. docs/OWNER_ACTIVATION_RUNBOOK.md:48-63 now describes the runtime as never auto-started and documents explicit Owner start; Mission Control exposes `/api/owner/runtime/start` and `/api/owner/runtime/workers/start`. | src/wi/runtime_host.py:512-558 validates principals/clearance; tests/test_runtime_host.py:35-41 rejects empty principals; tests/test_mission_control.py:1626-1684 covers explicit Owner lifecycle/start. | SOURCE-MAPPED; runbook correction included in this branch. No Owner-host roster/process state was inspected and no Agent is asserted active. |
| RUN-03 | Model/research providers, source ingestion, wallets and live finance are separately gated; merely setting a key is not activation. | docs/OWNER_ACTIVATION_RUNBOOK.md:23-43; provider adapters and readiness projection in RuntimeHost/Mission Control; current config is default-disabled. | tests/test_runtime_host.py:295-351 exercises explicit opt-in/disabled credential boundaries; exact external account quota, billing and connectivity remain untested. | SOURCE/DOC MAPPED; OPERATIONAL-UNKNOWN. No provider was called and no account credential or quota was inspected. |
| RUN-04 | Deployment runbooks describe preparation, not a running release; their topology/history needs refresh. | docs/WI_DEPLOYMENT_AND_OPERATIONS_RUNBOOK_2026-11-29.md:1-60 and :403-474 states PREPARED / NOT RELEASED / NOT RUNNING and records no Access app, DNS, Tunnel or cloud project. It includes both an earlier Railway profile and a later Cloudflare local-tunnel alternative. | src/wi/mission_control.py:457-531 and :542-550 implement guarded network modes; the runbook itself says PowerShell/Tunnel validation was not executed. | STALE / OPERATIONAL-UNKNOWN. The runbook's baseline main SHA and Railway-first sections are historical; select one deployment topology and revalidate account-side configuration before execution. |
| RUN-05 | Backup/recovery is documented but not operationally rehearsed; off-host durability and restore are not proven. | docs/WI_BACKUP_AND_ISOLATED_RECOVERY_RUNBOOK.md records DOCUMENTED / NOT OPERATIONALLY REHEARSED; scripts/backup_wi.py is the backup implementation candidate. | ADR-0003:7 makes migration/restore testing mandatory. AXIOM writer/data-estate findings require cross-store writer and artifact-root reconciliation before a safe global freeze. | OPERATIONAL-UNKNOWN / RELEASE BLOCKER. Do not treat backup code or a manifest as a successful backup/restore drill. |
| RUN-06 | Global writer/quiescence coverage is incomplete; stopping known workers alone is not sufficient. | docs/axiom/AXIOM146_ROUTE_SERVICE_AND_GLOBAL_WRITER_COVERAGE_2026-12-14.md §§3, 7-10; config/wi_http_route_to_service_candidates_2026-12-14.json; writer register remains PARTIAL_STATIC_DISCOVERY, complete=false, quiescence_implementation_present=false, activation_allowed=false. | AXIOM-146 reports 388 functions with SQLite/EventLedger candidates, 539 SQLite write sites and 243 ledger call sites; 152 same-function ledger gaps and 26 helper candidates are triage classifications, not proven defects. | STATIC-CANDIDATE / HIGH OPEN. Resolve attached databases, filesystem roots, subprocesses, startup/shutdown paths and installed host tasks; no quiescence claim is permitted yet. |
| RUN-07 | Behavioral tests must remain deferred until all readiness gates and explicit Owner authorization are satisfied. | config/wi_final_verification_gate.json:1-50 has automatic_test_execution=false, final_suite_authorized=false, candidate_sha=null, all eight readiness gates false and Owner approval false. | Exact HEAD push workflow 49601440913: static audit and private image build jobs SUCCESS; final Owner gate and final behavioral suite SKIPPED. Static job compiled source/test modules and validated schemas/contracts without running tests. | AUTHORITATIVE DEFER. No test discovery/collection/behavioral execution, backup/restore, runtime or deployment is claimed by this census. |

## 7. Product and asset catalogue claim census

| ID | Material claim and authority | Implementation and consumer | Test/evidence linkage | Disposition |
|---|---|---|---|---|
| CAT-01 | Division and product-surface catalogues are inventory contracts, not feature-completion evidence. | docs/WI_DIVISION_PRODUCT_ASSET_CATALOG.md:1-36 defines divisions, UI surfaces, shared services and required per-item truth fields. Line 35 explicitly says a static catalogue entry is not implementation evidence. | Consumer is the future asset/acceptance inventory; no single test proves every listed surface. | SPECIFICATION-ONLY until each item has an owner, implementation, consumer, test, evidence and last-verification timestamp. |
| CAT-02 | Institutional Asset Registry tracks governed lifecycle states and immutable history; it is a low-level service, not a public route. | src/wi/asset_registry.py:35-150 defines states, shared OwnerSessionAuthority and append-only event tables; :176-241 registers with verified session; :256-293 enforces transitions and evidence/approval references. | tests/test_asset_registry.py:58-127, :164-247 cover revocation, Owner checks, approval evidence, health-monitor limits and append-only events. No direct public asset-registry HTTP route is exposed in Mission Control. | SOURCE-MAPPED; TEST-AUTHORED / NOT-RUN. ADR-0002 is the closest authority/isolation decision; the detailed lifecycle is a service contract, not a separately numbered ADR. |
| CAT-03 | Asset development creates a PLANNED work package; it does not grant execution or deployment. | src/wi/asset_development.py:33-58 and :117-190 requires canonical Owner/session/database and creates PLANNED plans only for approved assets. | tests/test_asset_development.py is the source candidate; the lifecycle consumer is ProductLifecycle. | SOURCE-MAPPED; test status NOT-RUN. A plan is not a build, runtime, release or distribution. |
| CAT-04 | ProductLifecycle records metadata for an artifact that already exists; it does not create, execute, publish, distribute or deploy it. | src/wi/asset_lifecycle.py:1-5 and :34-75 explicitly define the boundary and require OwnerSessionAuthority, AssetRegistry and AssetDevelopmentEngine on one file-backed database. | tests/test_asset_lifecycle.py:72-118 checks record-without-release, Owner access, approval/external-enable rejection, plan/hash binding, version monotonicity and immutable rows. | SOURCE-MAPPED; TEST-AUTHORED / NOT-RUN. Result RECORDED_NOT_RELEASE_APPROVED is not release readiness. |
| CAT-05 | Asset review needs four distinct independent categories; even a complete review only prepares an Owner release decision. | src/wi/asset_review.py:75-174 and :218-334; categories are enforced before READY_FOR_OWNER_RELEASE_APPROVAL. | tests/test_asset_review.py:92-101, :134-168, :172-188 covers four approvals, transactional reviewer checks, reviewer independence, duplicate decisions and fail-closed authorship. | SOURCE-MAPPED; TEST-AUTHORED / NOT-RUN. Review approval is not Owner release approval. |
| CAT-06 | Commercial Offer Catalogue is internal metadata only; channel approval is still NOT_PUBLISHED. | docs/COMMERCIAL_OFFER_CATALOGUE.md:1-23; src/wi/commercial_catalog.py:30-94 and :96-238 requires release approval and an authenticated Owner; append-only records. | tests/test_commercial_catalog.py:56-86, :88-160 covers revocation fencing, release prerequisite, DRAFT→APPROVED_FOR_CHANNEL_CONFIGURATION_NOT_PUBLISHED, immutable pricing and duplicate approval. | SOURCE-MAPPED; TEST-AUTHORED / NOT-RUN. No storefront, channel, checkout, payment, fulfillment, entitlement or customer-contact adapter is active. |

## 8. Release claim census

| ID | Material claim and authority | Implementation and consumer | Test/evidence linkage | Disposition |
|---|---|---|---|---|
| REL-01 | Founder release readiness is an immutable Owner approval for one exact product version/manifest, not publication or deployment. | docs/FOUNDER_GATED_RELEASE_READINESS.md:1-36; src/wi/release_readiness.py:26-79 and :79-174 requires authenticated Owner, four approved QA categories, rights/artifact evidence, a fresh FGT-ratified governance docket and atomic re-verification. | tests/test_release_readiness.py:86-159 and :160-203 covers session recheck, no publication, version/digest binding, QA, rights, governance freshness/uniqueness and append-only records. | SOURCE-MAPPED; TEST-AUTHORED / NOT-RUN. Status is OWNER_RELEASE_APPROVED_NOT_PUBLISHED only. |
| REL-02 | Commercial channel configuration approval does not mean the offer was published or sold. | src/wi/commercial_catalog.py:211-238 persists APPROVED_FOR_CHANNEL_CONFIGURATION_NOT_PUBLISHED. | tests/test_commercial_catalog.py:80-86 and :146-150. | SOURCE-MAPPED; TEST-AUTHORED / NOT-RUN. Separate distribution/payment/fulfilment approvals and adapters are absent. |
| REL-03 | The cutover runbook's former PR #25 authority has been corrected: #25 is historical/merged, #62 is a Draft single-release lane, #66 is technical closure, and no current release vehicle is approved or frozen. | docs/WI_SINGLE_RELEASE_CUTOVER_RUNBOOK.md:1-30 now identifies PR #25 as historical, PR #62 as OPEN/DRAFT, PR #66 as technical closure, and requires a newly designated release PR at freeze; later dated sections preserve the old record as history. | PR #25 merged 2026-11-29; PR #62 and #66 remain OPEN/DRAFT. Current branch: `qa/claim-lineage-census-2026-12-18`. | DOCUMENTARY CORRECTION APPLIED. Release authority remains OPEN: reconcile PR #62 ancestry/import set and obtain FGT designation/approval before cutover. |
| REL-04 | PR #62 is the separate single-release integration lane, but remains OPEN / DRAFT / unmerged and is behind current main ancestry. | release/wi-single-release-2026-11-30 @ 1e628917c31150b7750a9f95472205edb82c4ef4, based on main @ d9b7c076606086d26bfb819629fb058b9ece387a. | GitHub compare reports main has 4 commits absent from the release branch and the release branch has 292 commits absent from main. | STALE / RECONCILIATION REQUIRED. Exact imported change-set, exclusions and ancestry must be reviewed before any merge decision. |
| REL-05 | PR #66 is the current technical-closure lane, not the single-release vehicle; it remains OPEN / DRAFT / unmerged. | execution/wi-code-config-closure-2026-12-04 @ 73a0fe46c7655ef53ebb185f0f55320739fb0c07; base audit/axiom-wi-2026-12-01. | GitHub compare against main reports 4 commits on main absent from the branch and 1,727 commits on the branch absent from main. This is ancestry evidence requiring review, not a direct PR diff size. | OPEN / HIGH. Preserve the technical/release separation; do not retarget, rebase or merge by assumption. |
| REL-06 | Exact-HEAD CI evidence is static-only; no behavioral test PASS exists for the census baseline. | Push workflow 49601440913 is bound to the exact HEAD 73a0fe46c7655ef53ebb185f0f55320739fb0c07. | Jobs “Static-only source, schema and governance audit” and “Build private control-plane image only” SUCCESS; “Owner-authorized final execution gate” and “Final behavioural suite” SKIPPED. The static job compiled test modules but did not execute them. | STATIC-CI SUCCESS only. A successful image build does not mean the image was started, published or deployed. |
| REL-07 | No release/deployment state can be inferred from code integration or a private image build. | docs/WI_DEPLOYMENT_AND_OPERATIONS_RUNBOOK_2026-11-29.md:433-474 says no Access app, DNS route, Tunnel or running Mission Control process was created at that snapshot; cutover still requires exact-SHA, recovery, security and Owner gates. | Current source/workflow provides no Owner-attested host, cloud account, DNS, process, task, database or production deployment evidence. | OPERATIONAL-UNKNOWN / RELEASE BLOCKED. Recheck account/host reality only through a separately authorized operational procedure. |

## 9. Cross-cutting gaps and contradictions

1. **API lineage is not closed.** 39 route guards have no recovered path literal; 255 guard blocks contain candidate domain calls; 227 distinct candidate expressions still need call-graph and constructor tracing. The current route inventory is not a complete endpoint-to-consumer-to-store map.
2. **Data-estate/writer lineage is not closed.** AXIOM-146 retains PARTIAL_STATIC_DISCOVERY and activation_allowed=false. The 152 no-same-function-ledger and 26 helper classifications are triage signals, not automatically defects; connection identity and delegated writes must be resolved.
3. **ADR-0004 is unresolved.** The current governance engine requires an explicit appointment; older leadership documents describe the role inconsistently. FGT decision is still required.
4. **Deployment topology is still unselected.** Owner Activation was corrected to describe loopback as default plus guarded local-tunnel/private-service modes. The deployment guide retains dated Railway-first and Cloudflare local-tunnel alternatives; choose one target, reconcile account-side facts and test its controls before activation.
5. **Release authority is still unresolved, not misidentified.** The cutover runbook's current authority block now labels PR #25 historical, PR #62 the Draft single-release lane and PR #66 technical closure. The old PR #25 instructions remain only in clearly marked historical records. PR #62 ancestry/import set and the Owner's current release designation still require reconciliation.
6. **Catalogue maturity is not uniformly evidenced.** The division catalogue is explicitly non-authoritative for implementation. Each listed surface must be tied to a real service, HTTP/UI consumer, test and operational evidence.
7. **Test portfolio mapping is partial.** config/wi_test_portfolio_2026-12-09.json reports 222 test files, 173 source-candidate links, 30 files without established source relation and only 8 files explicitly referenced by at least one requirement. Its summary reports zero full semantic reviews and zero behavioral executions in that inventory session; a separate 22-file targeted review is partial, not complete coverage.
8. **Requirement status is not acceptance.** config/wi_requirement_traceability.json reports 70 requirements across 18 workstreams: 55 DISCOVERED and 15 IMPLEMENTATION_IN_PROGRESS. None of those states is VERIFIED.
9. **Operational facts remain unobserved.** Repository review cannot establish the Owner host's actual processes, scheduled tasks, data directories, database schema, credentials, backups, DNS, provider accounts or deployed SHA.

10. **HTTP authentication ordering is not uniform.** The reserved finance POST set verifies FGT before body parsing. The Agent mailbox handler currently reads a bounded JSON body before the delegated mailbox methods or `process-one` path fully verify the Agent principal. Service-layer session checks and transaction fencing exist; this is a hardening/review candidate, not a proven authorization bypass.

## 10. Next work, ordered by dependency and risk

**P0 — freeze truth before expanding scope**
- Keep final_suite_authorized=false and automatic_test_execution=false until all readiness gates have evidence.
- Refresh the live release authority table: main SHA, PR #62, PR #66, PR #68/#69, base/head ancestry, exact candidate SHA and release decision owner.
- Reconcile the current PR #62 ancestry/import set and obtain FGT designation of an actual release candidate; the obsolete PR #25 top-level instruction has been corrected.
- Reconcile the remaining historical topology alternatives with one selected, independently reviewed deployment target; Owner Activation's source/network-mode wording has been corrected.
- Obtain/record the FGT decision for ADR-0004 or keep all conflicting role language explicitly PROPOSED.

**P1 — complete API and persistence lineage**
- Resolve all 39 route guards without literal paths and the 326 literal method/path pairs.
- Trace each of the 255 service-call candidate blocks through route handler → constructor wiring → service method → database/file/attached DB → EventLedger behavior → consumer.
- Review all 30 mutation-method hints and 7 direct DB/file signals; inspect fall-through, error and rollback paths.
- Reconcile the 388 transaction/ledger candidate functions, especially the 152 no-same-function-ledger and 26 helper candidates, without classifying candidates as defects until connection/call-graph evidence exists.
- Map each route/service claim to its negative and positive test methods and requirement IDs; preserve AUTHORED_NOT_EXECUTED.

**P2 — operational/runbook truth**
- Reconcile tracked CLI/PowerShell entrypoints with separately Owner-attested host process/task and topology evidence.
- Reconcile all attached stores, encrypted artifacts, sidecars and filesystem roots before designing the quiescence admission/drain barrier.
- Complete a reviewed backup/restore/rollback plan and retain actual rehearsal evidence only when explicitly authorized.
- Verify provider/account terms, quota, credentials and network path before any activation; no provider call is implied by readiness metadata.

**P3 — final acceptance**
- Only after documentation, source integration, traceability, operational reality, security/privacy review and recovery are complete: freeze exact SHA, obtain explicit Owner approval, then run the separately authorized full test matrix and browser/operational acceptance.
- Promote a claim to TESTED only with exact-SHA execution evidence; promote it to OPERATIONAL only with a timestamped Owner-attested observation and scope.

## 11. Evidence manifest

The following blobs were read from the census baseline. Blob SHAs bind the source snapshots; they are not proof that tests ran.

| Path | Blob SHA |
|---|---|
| src/wi/mission_control.py | f579b396b27444e39fbbefb5c2d0d1740eeb2003 |
| tests/test_mission_control.py | 01c20853ded25ce4e6b341bc1207fa1408eed135 |
| ui/app.js | b9e12101fa9687238a8f488ce05f208426d96135 |
| config/wi_http_route_guard_inventory_2026-12-14.json | 1b04477ad90e56061c36b5eb46d18a7a74a33dc0 |
| config/wi_http_route_to_service_candidates_2026-12-14.json | 594883ffc14ef3a0bf2ea370c4ab9a5c3d3ed37c |
| docs/axiom/AXIOM146_ROUTE_SERVICE_AND_GLOBAL_WRITER_COVERAGE_2026-12-14.md | read on census branch baseline |
| docs/adr/0001-local-first-zero-cost.md | 6737e10294176bd6bfaa2ab915fff6d26ac6962b |
| docs/adr/0002-division-isolation.md | c49ec2c3eb9dd2a41118a72b5b3c0ec0b612c0b4 |
| docs/adr/0003-append-only-memory-ledger.md | 0bae3f10b38291799fb2f3bb3a8af07bd0d9429c |
| docs/adr/0004-wi-director-constitutional-role.md | e7633c1929e0c86cf72c3e88ecb32a48422f71ef |
| docs/adr/0007-event-backed-headquarters.md | 60de93838e17d9d0f591eced7d4b56b7973b841e |
| docs/adr/0008-institutional-intelligence-services.md | 6102a7af3dd35d2812267029e6add158d26d7165 |
| docs/adr/0009-wi-agent-operating-system-evolution.md | 22e9b94add7edfb9bc183d3d9ceec88e8071b2ab |
| src/wi/agent_operating_system.py | c2c7e2dd2535f4ab8de5770f2a20504611e07bbc |
| tests/test_agent_operating_system.py | f4a389e1219425849102186af314a349e07aa644 |
| src/wi/runtime_host.py | 257c562714372bc71b99c4758a08cc759bbb43ce |
| src/wi/mailbox.py | 978143e7b912f2407e248ea87b83dbef573210c0 |
| src/wi/mailbox_worker.py | 073e53476b203c2fdcf546f8586e77c31ebad9be |
| tests/test_mailbox.py | 705d559e07cd68d334a9fbfbb6dff0ce20d205c4 |
| src/wi/mission_plan_dispatcher.py | a42149b9e7ddb4b83fe372c5a7083aeed9f9e33b |
| tests/test_mission_plan_dispatcher.py | 69b255634854a486e6a2c8a551711af8e1a2c23b |
| src/wi/policy.py | 638d7dcf24b44326059866f3408c39d0d20344a4 |
| tests/test_policy.py | 883ea4d56a0c71080c709bd0e3d8e793d4cb6078 |
| src/wi/presence.py | 775630106c9e2e9af54f1464dcbb685518af44d1 |
| tests/test_presence.py | c3e3f4c93ca2f4cfcc85c47e268f03108ae2805f |
| src/wi/accounting_period_close.py | fd7168c59425cdc48200613f31d198204651f10b |
| tests/test_accounting_period_close.py | 81d40669aff724cb572acf74924904fea0ea96a8 |
| tests/test_runtime_host.py | 2cb2a296c3713d7bddbe15f5d2a87dc17811230d |
| config/runtime_principals.json | 72036244f40830e8bcc73af65d1683abd5d491d0 |
| src/wi/ledger.py | 433cdd65eabd43e65147819890313f2f83a2dcfe |
| src/wi/asset_registry.py | e9508cebb28d99cb4458468f1c571726cae3aabb |
| tests/test_asset_registry.py | 7d31b98c34b0e2e115a8b7c354f3ace10d0e1e79 |
| src/wi/asset_development.py | 8303e175ca3111166321be78a991812150cdb679 |
| src/wi/asset_lifecycle.py | fbc88518f9c434e19c9ba2afa98eca5ea9ca8234 |
| tests/test_asset_lifecycle.py | fe15b1c059cf5e5209c3658c8de1d53d4967d9f3 |
| src/wi/asset_review.py | b8f53ce900b02ceea65250ea7022dec95048c5e7 |
| tests/test_asset_review.py | 9f581a1d4f52a2d3d6d4d769a9c4cece9f9e27b0 |
| src/wi/commercial_catalog.py | e5ec905e44594aac735529ddf487ca74f0c28085 |
| tests/test_commercial_catalog.py | 294e1b629501c78a8d415edab0cc99a4f20f21d4 |
| src/wi/release_readiness.py | 9070d017eccaa4204800f04234c099d51c576eed |
| tests/test_release_readiness.py | f3278ec1a6680ee09984525cd307d0d2d4d8f647 |
| config/wi_final_verification_gate.json | 9a859f8758d12d5ccf46867b706e7a535a1ca42a |
| config/wi_test_portfolio_2026-12-09.json | f0d788d76b2db7e1d435719233e825e21352d1fd |
| config/wi_requirement_traceability.json | d080b7af31dbc4030164fa42a8ac81b8f2f85d69 |
| docs/OWNER_ACTIVATION_RUNBOOK.md (updated on census branch) | 7d1077a7e8c1dc42f8d6ea6f131a2b3952da8e5f |
| docs/WI_DEPLOYMENT_AND_OPERATIONS_RUNBOOK_2026-11-29.md | ebe8d1f845b5174a9301af25b6c534ca5145d196 |
| docs/WI_DIVISION_PRODUCT_ASSET_CATALOG.md | ecb5d7bbb38a7debdb2c3714dfc6d98093ad78c8 |
| docs/COMMERCIAL_OFFER_CATALOGUE.md | 8c49cc0d4e03fe97d1069e481802679057fe3c9c |
| docs/FOUNDER_GATED_RELEASE_READINESS.md | e9f5123c4409d000a97dd7b40b6cb8c61845769f |
| docs/WI_SINGLE_RELEASE_CUTOVER_RUNBOOK.md (updated on census branch) | 268b1b8f78b8ddc4952093fa710fb571a01926c6 |
| docs/WI_REMAINING_ARCHITECTURE_ADR_DOC_AUDIT_BATCH_10.md | cdfea8f4b6ea78056b1d0f3f71d970e75ff552b2 |

## 12. Safety and execution boundary

This tranche is documentation/index/handoff only. No behavioral test discovery, collection or execution was performed. No database was opened, no schema or migration was executed, no host process/task/filesystem was inspected, no backup or restore was run, no worker/provider/account was activated, no Whetzy read/write occurred, no wallet/payment/trading action occurred, and no deployment, merge or production promotion was performed.

**Current QA-01 status: IN_PROGRESS — 40 material claims mapped; semantic coverage, full API/data lineage, runbook reconciliation and operational acceptance remain open.**


## 10. P1 continuation — recovery of the 39 pathless route guards (2026-12-18)

A targeted source reconciliation was performed against the exact Mission Control blob already bound by the AXIOM-146 inventory: `src/wi/mission_control.py` blob `f579b396b27444e39fbbefb5c2d0d1740eeb2003`. All 39 guard records whose own condition contained no path literal were re-opened in source context.

Disposition of those 39 records:

- **38 nested suffix guards:** the enclosing parent guard contains the exact finite `request_path`/ `path` membership set. The nested suffix condition is therefore a branch discriminator inside that parent route family, not a standalone route. The source contexts were recovered for all 38. Families include Customer Success retention; AQIL paper portfolios and market data; mission-plan propose; token-readiness decisions; finance recovery, period close, tax obligations, treasury, accounting controls, documents, chart templates and accounting policies; Agent economy; Marketplace assurance/jobs/providers; support status/legal-hold/redaction; commercial quotes/orders/channels/listings/offers; and asset development/product versions.
- **1 membership guard:** line 3859 checks `request_path in fgt_finance_paths`. The finite set is declared immediately above the guard and contains 21 exact finance paths. The authorization branch verifies `role=OWNER` and `actor_id=FGT` before the shared request-body length check and JSON read. This is source-order evidence, not an executed HTTP test.

This resolves the *missing parent path context* for all 39 lexical records. It does **not** convert 324 guard statements into 324 independent endpoints, prove reachability, settle all overlapping prefix/suffix conditions, or complete the route → constructor → service → connection/store → EventLedger → consumer/test chain. In particular, the 255 service-call candidate blocks and 227 distinct call expressions remain open for semantic tracing. The 30 mutation-method hints and seven direct DB/file signals remain triage candidates.

A small source-quality observation was retained without escalating it to a defect: the support redaction branch tests both `endswith("/redact")` and `endswith("/cases/redact")`; the latter already implies the former. Parent route membership constrains the branch, but the redundant predicate should be simplified only in a separately reviewed code change with a regression test.

**Status change:** API-05/06 remain STATIC-CANDIDATE / OPEN. The 39-record path-context subtask is SOURCE-RECONCILED; no tests were discovered, collected or run, and no persistence mapping is claimed complete.


## 11. P1 continuation — finance service-to-store attribution (2026-12-18)

A second bounded trace followed the high-consequence finance routes through Mission Control composition into RuntimeHost constructors and service implementations.

### Canonical database binding

- `src/wi/mission_control.py:5470-5530` defines `--data-dir` (default `.wi-data`), creates `database = Path(data_dir) / "wi.sqlite3"`, constructs the primary EventLedger/Owner authority on that path, and calls `build_runtime_host(root=ROOT, database=database, ...)` only when `WI_PREPARE_RUNTIME_HOST=true`.
- `src/wi/runtime_host.py:512-523` resolves the supplied database path. The finance service constructors at approximately :731-762 receive this same `database` argument.
- Source therefore establishes a shared canonical SQLite path for the composed services when this prepared host path is used. It does not establish which `--data-dir` or process environment is used on any deployed Owner host.

### Finance service map

| Service key | Constructor / implementation | Persistence evidence | Boundary |
|---|---|---|---|
| `accounting_policy_registry` | `AccountingPolicyRegistry(database,...)` | `accounting_entity_policies`, `accounting_policy_reviews`, `accounting_policy_events`; immutable source terms/reviews/events triggers. | FGT Owner + runtime reviewer; canonical DB checked. |
| `accounting_chart_templates` | `AccountingChartTemplateRegistry(database,..., accounting, policy_registry)` | `accounting_chart_templates`, `accounting_chart_reviews`, `accounting_chart_events`; immutable terms/reviews/events triggers. | Requires same canonical DB as Owner/runtime authorities, DoubleEntryBook and policy registry. |
| `accounting_controls` | `AccountingControlService(database,..., accounting, chart_templates, policy_registry)` | Applied charts, opening balances/events, period locks and control events. | FGT Owner; shared canonical DB; period-close can pass its active transaction into `set_period_lock`. |
| `accounting_documents` | `AccountingDocumentRegistry(database,...)` | Document, payment-evidence, review and event tables; source/payment/review/event immutability triggers. | FGT Owner + runtime reviewer; same database constructor path. |
| `treasury_compartments` | `TreasuryCompartmentRegistry(database,...)` | Compartment versions, reviews and events; immutable source/review/event guards. | FGT Owner + qualified reviewer; canonical DB checked; execution/custody/withdrawals remain explicitly DISABLED in approval result. |
| `tax_obligations` | `TaxObligationRegistry(database,..., policy_registry)` | Obligations, reviews and events; source-term/review/event immutability triggers. | FGT Owner + qualified reviewer; canonical DB equality with policy registry. Filing/payment remain DISABLED; tax treatment UNASSESSED. |
| `accounting_period_close` | `AccountingPeriodCloseService(database,..., accounting, accounting_controls)` | Close packages, reviews and events; snapshot/review/event immutability controls. | FGT Owner + independent runtime reviewer; canonical DB equality across dependencies. Approval reuses the active transaction for period lock and fresh snapshot revalidation. |
| `financial_recovery` | `FinancialRecoveryControlPlane(database,..., artifact_vault, principals)` | Backup receipts and recovery events in the canonical DB; encrypted artifact stored through the vault. | FGT Owner; vault required; three-phase cross-store write described below. |
| `cash_flow_forecast` | `CashFlowForecastService(database,..., accounting, treasury_registry)` | Read transaction over approved treasury classifications and DoubleEntryBook trial balance; no forecast write table in the reviewed implementation. | FGT Owner; canonical DB equality across dependencies; scenario factors are explicit inputs. |

These services use domain-specific event tables; the reviewed constructors do not receive the global EventLedger as a dependency. Their local event tables are not to be silently conflated with the global EventLedger. This is a reconciliation distinction, not automatically a defect: the next review must decide whether the governing ADR/requirement requires global EventLedger coverage, domain-local append-only events, or both for each operation.

### Material cross-store finding — financial recovery

`FinancialRecoveryControlPlane.create_encrypted_backup` is a deliberate three-phase operation:

1. Begin an immediate transaction, authenticate the FGT Owner against that connection, and serialize the canonical SQLite database; then release the DB lock.
2. Call `EncryptedArtifactVault.put` on a separate vault operation. RuntimeHost constructs that vault with `root=database.parent / "protected-artifacts"`.
3. Re-open the canonical DB, begin an immediate transaction, revalidate the Owner session, and atomically write the backup receipt plus `financial_recovery_events` row. Afterward, write a JSON manifest under `protected-artifacts/financial-backup-manifests` using temp-file + replace.

The code explicitly allows an encrypted orphan if Owner revocation occurs between the vault write and receipt phase; it is intended to be discoverable through vault orphan reconciliation. The DB, encrypted artifact and post-transaction manifest are not one atomic transaction. The snapshot lock is released before vault write to avoid re-entering the same DB through another connection. Backup destination/schedule remain unconfigured, and restore remains preview-only/disabled. No backup or restore was executed.

### Data-lineage disposition

This pass statically binds the above finance service keys to the Mission Control data-dir database path and identifies their domain tables/events. It does not prove live host path selection, actual database schema, successful migrations, connection behavior under concurrency, global EventLedger parity, complete writer coverage, artifact encryption readiness, filesystem permissions, backup completeness or restore correctness. Finance service → canonical DB is SOURCE-RECONCILED for the prepared RuntimeHost composition; global writer/event-ledger closure remains OPEN.


## 12. P1 continuation — commercial, provider, marketplace and runtime action lineage (2026-12-18)

A further static pass followed selected high-consequence route-service candidates through the RuntimeHost composition. This is a bounded sample, not all 227 distinct call expressions.

### Shared EventLedger injection confirmed at composition

The prepared RuntimeHost passes the canonical `database` path to the following services and injects the shared EventLedger:

- `MissionPlanDispatcher(database, ledger, ...)`: constructor resolves both paths and rejects a mismatch. Its dispatch path verifies the EventLedger chain and checks the unique proposal event, plan digest and task count in the same DB transaction before creating the durable task batch.
- `ActionReconciler(database, ledger=...)`: constructor rejects a different DB path; reconciliation refuses to operate without the shared EventLedger and re-verifies Owner authority inside the write transaction.
- `AgentMailbox(database, ..., ledger=...)`: constructor rejects a different ledger DB and a SessionAuthority on another DB. The mailbox also maintains its own append-only `agent_message_events` table. Constructor injection alone is not proof every mailbox operation appends the global ledger; method-level call tracing remains required.
- `CommercialOrderService(database, ..., ledger=...)`: constructor enforces same canonical DB when ledger is supplied; authenticated operation and verified payment-event ingestion require it. `commercial_event_ledger.append_commercial_event` explicitly requires the active business transaction, uses allowlisted payload fields and an idempotency projection referencing `ledger_events`. This is a distinct, explicit global-ledger projection path.

### Domain-local event streams without a global EventLedger constructor dependency

- `ExternalProviderRegistry`: receives canonical DB, OwnerSessionAuthority and RuntimeSessionAuthority; schema includes `external_provider_events` with immutable update/delete triggers. No global EventLedger is injected by the RuntimeHost constructor.
- `MarketplaceJobContracts`: receives canonical DB, OwnerSessionAuthority and ExternalProviderRegistry; schema includes `marketplace_job_events` with immutable update/delete triggers. Constructor checks all collaborators share the canonical DB. No global EventLedger is injected.
- `MarketplaceDeliverableAssurance`: receives canonical DB, OwnerSessionAuthority and RuntimeSessionAuthority; schema includes immutable submission, review and assurance event records. No global EventLedger is injected.

The absence of global EventLedger injection is a source fact, not automatically a defect: the next authority reconciliation must determine whether the accepted ADR/ledger requires global EventLedger projection, domain-local append-only events, or both for each aggregate. Do not equate immutable domain event tables with the global hash-chain ledger.

### Operational effect boundaries observed in source

- Provider registry is described as evidence-led dossiers and explicitly grants no external access.
- Marketplace job contracts constrain draft budget to EUR 0 and state that job activation/provider execution are disabled.
- Deliverable assurance explicitly states that review alone does not grant acceptance and payments are disabled.
- Commercial order service records orders and verified provider events without initiating charges or refunds; external provider verification is injectable and required for payment-event ingestion.
- Mission plan planning is inert; dispatch requires authenticated Owner approval of the exact digest and uses a shared transaction for mission, approval, tasks and ledger events.
- Action reconciliation records Owner decisions about uncertain external outcomes; it never retries, replays or executes the external action.

### Data-lineage disposition

The sample now distinguishes three patterns: (1) global EventLedger injected and same-file enforced; (2) domain-local immutable event tables with no global ledger dependency; and (3) explicit domain-to-global projection helper, as in commercial orders. Remaining work includes method-by-method proof of every append and transaction connection, complete 227-call tracing, all 388 SQLite/EventLedger function candidates, and reconciliation of the global writer scanner's scope. No claim is TESTED or operational.


## 13. P1 continuation — repository-wide writer scan artifact and attached-database boundaries (2026-12-18)

### Exact-SHA static scan evidence recovered

The existing source audit summary `config/wi_sqlite_transaction_writer_audit_summary_2026-12-14.json` was recovered and checked against its embedded provenance. It identifies source commit `9fc5a40546afe6ebbd0bfb4f409269a5f572bd97`, workflow run `49278480961`, and the three uploaded artifacts: `ledger-transaction-audit.json`, `eventledger-actor-inventory.json`, and `data-estate-writer-candidates.json`.

The repository-wide candidate artifact summary reports:

- 183 files discovered: 174 Python files parsed, 9 PowerShell files scanned; 0 parse errors.
- 2,254 candidate records: 483 SQLite connection candidates; 612 SQL domain-write candidates; 305 schema DDL candidates; 554 transaction-boundary candidates; 2 ATTACH/DETACH candidates; 250 filesystem mutation candidates; 3 temporary-artifact candidates; 7 subprocess/command candidates; 8 thread/process construction candidates; 11 thread/process/loop-start candidates; 19 PowerShell process/scheduled-task entrypoint candidates.
- Candidate files by category: 110 connection, 96 domain-write, 96 DDL, 104 transaction-boundary, 2 ATTACH/DETACH, 115 filesystem mutation, 2 temp artifacts, 2 subprocess, 7 thread/process construction, 7 loop/process starts and 9 PowerShell files.

The separate SQLite transaction audit remains narrower: top-level `src/wi/*.py` only; 152 modules; 388 functions; 539 write sites; 243 ledger call sites; 0 parse errors. Its 152 no-same-function-ledger classifications, 26 helper candidates and one coordinator candidate are triage labels, not defects. The broader actor inventory reports 174 files and 247 EventLedger append candidates. These are three distinct scanner scopes and must not be conflated.

The summary records validation of the scanner source at commit `9fc5a40546afe6ebbd0bfb4f409269a5f572bd97`, with push and PR workflows on later validation commit `9f36f98bdf1fe175dbf9d60a9d756eb281ff0372` both SUCCESS (runs 49279299307 and 49279304008). This is historical exact-SHA CI evidence for that scanner/source state; it is not a CI result for the current PR #71 HEAD, nor behavioral acceptance.

### Manual ATTACH boundary review

The two scanner ATTACH candidates were manually inspected in source:

1. `src/wi/aqil_authorization.py:connect_aqil_authorized` opens the AQIL domain DB as main and attaches the canonical WI_OPERATING authority DB as `wi_operating_auth` when distinct. It rejects authority-table shadowing in main, verifies required attached authority tables, and begins the read/write transaction on the same connection (`BEGIN` or `BEGIN IMMEDIATE`). Its docstring explicitly treats the attached authority as read/write for transaction locking. This is a two-file transaction boundary whose crash-atomicity assumptions require SQLite journal-mode/filesystem verification before global quiescence claims.
2. `src/wi/founder_portfolio_snapshots.py:FounderPortfolioSnapshotRegistry._authorized_connection` opens the Founder personal DB as main, attaches WI_OPERATING as `wi_owner_auth`, rejects shadow Owner tables, verifies both Owner authority tables, then begins the transaction on that same connection. Constructor checks require separate personal and operational DB paths, Owner sessions on WI_OPERATING and the personal artifact vault on the personal DB. The personal schema contains snapshot metadata and a domain-local `founder_portfolio_events` table; the source comment specifies raw payloads are encrypted artifacts, not plaintext DB records.

Both are attached-database authority transactions, not ordinary one-file SQLite writers. A global drain must account for both database files and the one connection spanning them; Founder additionally has a dedicated encrypted artifact-vault boundary. The source does not establish deployed journal mode, filesystem guarantees, live paths, open connections or process topology.

### Writer scanner coverage and limitations

The scanner source `scripts/wi_data_estate_writer_candidate_inventory.py` explicitly walks tracked `src/` and `scripts/` Python and PowerShell files, parses Python AST and token-scans PowerShell. It labels all records as candidates. It does not import WI modules, open databases, inspect data roots, resolve dynamic SQL/path expressions, prove connection identity, prove scheduled-task installation, or identify untracked external processes. The artifact summary is available, but its full record-level JSON artifact was not present as a tracked repository file in this review. Therefore the 2,254-record detail-level disposition is not claimed complete.

**Disposition:** scanner summary recovered and reconciled; both ATTACH callsites source-reconciled; full record-level writer inventory, call-graph/connection identity, journal-mode/crash behavior, external host topology and quiescence protocol remain OPEN. No behavioral test or host/database inspection was performed.


## 14. P1 continuation — full writer artifact recovered and record-level census (2026-12-18)

### Artifact identity and integrity

The complete GitHub Actions artifact was retrieved from workflow run `49278480961`, artifact ID `16748216528`, name `wi-static-ledger-audit-9fc5a40546afe6ebbd0bfb4f409269a5f572bd97`. GitHub reported SHA-256 digest `e797e63a126e1acf94a7ed76cb84b75b39a8d963f4e107d96cab702b1950193f`, size 100,936 bytes, created 2026-12-14 and not expired at retrieval. The ZIP contains all three expected JSON files: `ledger-transaction-audit.json` (978,444 bytes), `eventledger-actor-inventory.json` (124,805 bytes), and `data-estate-writer-candidates.json` (702,978 bytes). This supersedes the earlier statement that the full record-level JSON was not available to this review. The artifact remains historical static evidence for source SHA `9fc5a40546afe6ebbd0bfb4f409269a5f572bd97`, not evidence for the current PR HEAD.

### Record-level census and triage labels

- The 2,254-record repository-wide inventory has 2,235 records labelled `STATIC_CANDIDATE_REQUIRES_MANUAL_REVIEW` and 19 labelled `STATIC_CANDIDATE_REQUIRES_HOST_RECONCILIATION`; zero parse errors. These are scanner review-status labels, not findings, vulnerabilities, or completed human dispositions.
- All 19 host-reconciliation labels are PowerShell process/scheduled-task entrypoint candidates. The records cover Python invocation/deployment, backup-task registration, Cloudflare tunnel commands, Windows setup/verification and an elevated MSI installer invocation. Static callsites do not prove that any task, installer, tunnel, service or process is installed, configured, running or externally reachable.
- The 2 ATTACH/DETACH candidates are the previously reviewed AQIL authorization and Founder portfolio snapshot connections. They remain cross-file transaction candidates requiring journal-mode, filesystem and crash-atomicity evidence.
- The inventory also contains 7 subprocess/command candidates, 8 thread/process construction candidates, 11 thread/process/loop-start candidates, 3 temporary-artifact candidates and 250 filesystem mutation candidates. These identify review locations only; they do not prove runtime activation, persistence, host topology or that writes target the canonical WI database/data root.
- The 2,235 manual-review records comprise all SQLite connection, domain-write SQL, schema DDL, transaction-boundary, ATTACH/DETACH, filesystem mutation, temporary-artifact, subprocess/command, and thread/process/loop candidates. They must be resolved by exact callsite, effective path/connection identity, transaction scope and owning authority; aggregate counts cannot be interpreted as distinct live writers.

### Separate transaction and actor artifacts — detailed counts

The 388-function SQLite transaction artifact contains 539 write sites and 243 ledger call sites: 194 `TRANSACTIONAL_LEDGER_CANDIDATE`, 152 `DOMAIN_WRITE_WITHOUT_SAME_FUNCTION_LEDGER_CALL`, 26 `DOMAIN_WRITE_WITH_TRANSACTIONAL_HELPER_CANDIDATE`, 1 `DOMAIN_WRITE_WITH_TRANSACTIONAL_COORDINATOR_CANDIDATE`, and 15 `LEDGER_CALL_WITHOUT_DETECTED_DOMAIN_WRITE`. All 152 / 26 / 1 categories remain static classifications requiring helper/call-graph and connection-identity review; in particular, “without same-function call” is not equivalent to “without ledger coverage.”

The separate actor inventory contains 247 EventLedger append candidates across 174 parsed Python files, all labelled `REQUIRES_MANUAL_PRINCIPAL_AND_TRANSACTION_REVIEW`, with zero parse errors. Its purpose is principal/actor and transaction-envelope reconciliation; the labels do not establish that the actor is correct, authenticated, reachable or committed atomically with the corresponding domain write.

### Prioritized disposition and remaining proof

1. Resolve the 19 host-reconciliation candidates against Owner-attested host inventory, scheduled-task state and process/service topology. Until then, host quiescence is UNKNOWN.
2. Resolve all 2 ATTACH sites against both database files, effective journal modes, filesystem guarantees and crash-recovery semantics. Until then, cross-file atomicity is UNKNOWN.
3. Reconcile all 539 write sites with 243 ledger call sites and 247 append candidates by call graph, principal, connection identity and transaction boundary. Domain-local immutable events must remain distinct from the global hash-chain EventLedger unless the accepted ADR explicitly requires projection.
4. Review the 250 filesystem mutation candidates and temporary-artifact sites against canonical data roots, encrypted-vault boundaries, atomic replace semantics and recovery/reconciliation procedures.
5. Reconcile subprocess and thread/loop start candidates with explicit lifecycle gates; source presence alone is not proof of activation.

**Disposition:** the full artifacts are now recovered and their record totals/statuses reconciled. This closes the artifact-retrieval gap only; it does not close individual candidate review, writer identity, global ledger coverage, host topology, database atomicity, quiescence or operational acceptance. No behavioral tests, host/database inspection, process activation, backup/restore or external action was performed. QA remains IN_PROGRESS; all unexecuted tests remain NOT_RUN.


## 15. P1 continuation — 19 PowerShell host candidates and exact callsite dispositions (2026-12-18)

### Scope and method

Reviewed all 19 records labelled `STATIC_CANDIDATE_REQUIRES_HOST_RECONCILIATION` in the recovered artifact against the exact source files at scanner source SHA `9fc5a40546afe6ebbd0bfb4f409269a5f572bd97`. This is source-level semantic triage only. It does not query Windows, enumerate installed tasks/services, inspect process state, or establish that any script was run.

### Exact 19-record disposition

| Source callsite | Static meaning | Disposition / missing host evidence |
|---|---|---|
| `scripts/backup_local.ps1:34` | Invokes `backup_wi.py` for a SQLite online backup. | Real filesystem/DB read and backup write if run; no schedule or execution proven. Verify task state, effective DataDir and backup ACLs on the Owner host. |
| `scripts/deploy_local.ps1:11` | Reads Python major/minor version. | Preflight read-only command; not a WI service start. No host execution evidence. |
| `scripts/deploy_local.ps1:26` | Generates a random secret via Python. | Secret-generation helper used during first bootstrap; writes DPAPI files later in script. No evidence it ran or secrets exist. |
| `scripts/deploy_local.ps1:95` | Starts `wi.mission_control` bound to loopback. | Long-running WI host entrypoint; explicit script invocation required. No process/listener state inspected. |
| `scripts/import_wi_github_app_key.ps1:50` | Invokes Python key-vault writer with PEM path and DPAPI vault path. | Credential mutation if run; source ACL hardening precedes it. No evidence of imported key, vault file or host ACL. |
| `scripts/install_cloudflared.ps1:49` | Starts elevated `msiexec.exe` to install pinned cloudflared MSI. | Privileged machine mutation; gated by script execution/UAC. No installation or elevation evidence. |
| `scripts/install_cloudflared.ps1:64` | Runs installed cloudflared version check. | Read-only version probe after installer path; does not start a tunnel. No execution evidence. |
| `scripts/prepare_cloudflare_tunnel.ps1:108` | Validates generated tunnel ingress configuration. | Validation command only; source explicitly says no DNS route, Access app, public route or tunnel process is created/started. Host config/cert/ACL state unknown. |
| `scripts/register_backup_task.ps1:19` | Constructs a Windows scheduled-task action targeting `backup_local.ps1`. | Registration preparation; not itself proof a task exists. Host Task Scheduler inventory required. |
| `scripts/register_backup_task.ps1:24` | Calls `Register-ScheduledTask`. | Persistent scheduled-task mutation if run. No task inventory, principal, trigger or last-run evidence. |
| `scripts/run_cloudflare_tunnel.ps1:125` | Validates tunnel ingress config. | Validation only; no tunnel process yet. Access-policy attestation switch is a caller assertion, not independent proof of policy. |
| `scripts/run_cloudflare_tunnel.ps1:135` | Starts `cloudflared tunnel run`. | Long-running external network process; gated by explicit script invocation and Access attestation parameter. No process, tunnel or public-ingress state inspected. |
| `scripts/setup_wi_windows.ps1:41` | Reads Python version. | Read-only preflight. No setup execution evidence. |
| `scripts/setup_wi_windows.ps1:57` | Imports WI core modules with Python. | Import/preflight only; not a host start. No execution evidence. |
| `scripts/setup_wi_windows.ps1:104` | Invokes cloudflared installer when `-InstallCloudflared` is supplied. | Conditional privileged install path; no parameter history or installed-state evidence. |
| `scripts/setup_wi_windows.ps1:129` | Invokes backup-task registration unless `-SkipBackupTask`. | Conditional persistent task mutation; no invocation or task state evidence. |
| `scripts/setup_wi_windows.ps1:154` | Invokes deploy script only when `-Start` is supplied. | Conditional Mission Control start; default setup path is preflight/preparation. No invocation/process evidence. |
| `scripts/verify_wi.ps1:13` | Reads Python 3.12 launcher version. | Read-only verifier preflight. No execution evidence. |
| `scripts/verify_wi.ps1:20` | Invokes `verify_wi.py` with forwarded verifier arguments. | Test/verification entrypoint; scanner candidate does not prove which arguments or suites were run. No host execution evidence. |

### Consolidated semantic classes

- 5 read-only/preflight invocations: deploy version, cloudflared version, setup version, setup imports, verify version.
- 2 configuration-validation invocations: tunnel ingress validation in prepare/run scripts.
- 4 persistent/privileged mutation-related callsites: key import, elevated MSI installation, scheduled-task action construction and scheduled-task registration.
- 2 long-running process entrypoints: Mission Control deploy and cloudflared tunnel run; backup execution is a separate bounded command invoked by the backup script/task.
- 3 conditional setup orchestration callsites: setup installer, setup backup-task registration, and setup deploy/start. The verifier invocation is a separate verification entrypoint.

These are overlapping semantic labels, not a partition of the 19 rows: parent/child script invocations overlap, and the scanner records expressions rather than 19 independent services or active processes.

### Updated disposition

All 19 records now have a source-level semantic classification and an explicit host-evidence requirement. Their scanner status remains `REQUIRES_HOST_RECONCILIATION` because source inspection cannot answer whether any Windows task, process, service, installed package, credential vault, tunnel or listener exists. Host quiescence remains UNKNOWN. The next valid evidence must be Owner-attested and read-only: process/service inventory, scheduled-task inventory and last-run metadata, installed cloudflared version, listener inventory, WI data/backup roots and ACLs, and confirmation of any credential-vault presence without exposing secret contents.

**ATTACH boundary note:** both reviewed helpers begin the transaction on the same connection that owns the attached authority schema. This establishes source-level transaction scope, not crash atomicity across files. The deployed journal modes for both files, filesystem characteristics, SQLite runtime version and crash-recovery behavior remain unverified. Keep both paths as a distinct cross-file quiescence domain.

**Disposition:** 19/19 source callsites semantically triaged; 0/19 host states verified. This is not host closure, not quiescence evidence, and not operational acceptance. No script, test, database, host process, task, installer or tunnel was executed.


## 16. P1 continuation — cross-index of EventLedger append candidates and transaction census (2026-12-18)

### Exact cross-artifact join

Joined the 247 actor-inventory append candidates to the 388-function transaction audit by source file and enclosing method/function name. This is a structural cross-index, not a proof of runtime reachability or transaction correctness.

- 244/247 actor candidates (98.8%) match a function record in the transaction audit; the join covers 212 distinct source scopes.
- The 3 unmatched actor records are the EventLedger's own append API definitions in `src/wi/ledger.py` and the audit script's own scan entrypoint. They are scanner infrastructure/primitive definitions, not missing application writer functions.
- Of the 244 matched actor candidates, the enclosing-function audit labels are: 224 `TRANSACTIONAL_LEDGER_CANDIDATE`; 19 `LEDGER_CALL_WITHOUT_DETECTED_DOMAIN_WRITE`; and 1 `DOMAIN_WRITE_WITHOUT_SAME_FUNCTION_LEDGER_CALL`.
- The 19 ledger-only enclosing functions are not automatically suspicious: the scanner did not detect a domain SQL write in the same function. Their callsites still need consumer/transaction tracing, but they must not be added to the 152 no-same-function-ledger domain-write records.
- The single apparent no-same-function case is in the ledger implementation itself: `EventLedger.append_communication_event_in_transaction` writes its communication idempotency projection and delegates canonical hash-chain append to `append_in_transaction`. Its role as a ledger primitive explains why a same-function domain-writer heuristic is not an appropriate defect test here; retain it as an explicit scanner false-positive/primitive disposition, not an uncovered domain writer.

### Actor-envelope review signal

The actor inventory records 244 of 247 candidates with `envelope_argument=NONE`; 3 specify an envelope argument. This is an AST inventory field, not evidence that the event lacks an authorization envelope or that an actor is untrusted. Principal review must inspect the callsite's preceding authorization, actor derivation, immutable identity/version, and active transaction. In particular, `EventLedger.append` documents that actor fields are attribution metadata rather than authentication credentials; callers must enforce authorization themselves. `append_communication_event_in_transaction` requires the canonical database and an active transaction and records the normalized envelope in the hash chain with an idempotency index.

### Updated disposition

This cross-index materially narrows the reconciliation: 244 actor append callsites have a matching transaction-audit function record, while 3 are explained by ledger/audit primitives. It does not prove that the 224 transactional candidates share the intended connection, authenticate the actor correctly, or commit the domain write and EventLedger row atomically. The 152 domain-write functions without a same-function ledger call remain a separate set for helper/call-graph review; the 26 helper and 1 coordinator labels remain candidates, not proven coverage.

**Disposition:** structural join complete for 247/247 actor candidates (244 matched application/ledger function records; 3 primitive/tooling records explained). Principal, callgraph, connection identity and transaction proof remain OPEN. No behavioral tests or runtime database operations were performed.


## 17. P1 continuation — domain-local event writes inside the 152 no-same-function candidates

A targeted table-name cross-check of the 152 `DOMAIN_WRITE_WITHOUT_SAME_FUNCTION_LEDGER_CALL` function records found 73 functions with at least one write to a table whose name contains `event` (73 tables ending in `_events`). One of those is the global `ledger_events` append primitive in `src/wi/ledger.py`; the remaining 72 are domain-local event-table writes, including accounting, treasury, tax, provider registry, marketplace, commercial, support, AQIL, Founder portfolio and other domains. The scanner also identifies a separate write to `communication_event_idempotency` in the EventLedger communication primitive.

This explains why “no same-function EventLedger call” cannot be read as “no event record” or “unlogged mutation”: many of these functions deliberately append a domain-local event row. It also does not establish that the domain-local event is equivalent to the global hash-chain ledger. For each of the 72 local-event writers, the accepted ADR must determine whether local append-only evidence is sufficient or whether a global EventLedger projection is required. Review must then verify that the domain mutation and local event share one connection/transaction, and independently establish any required global-ledger projection.

The 26 helper candidates concentrate in mailbox, governance, executive alerts, owner channel and coordination; their detected helper targets include `_record_event`, `_history` and `_append`. The one coordinator candidate is scheduler task-queue mutation through `_atomic_transition`. These are promising call-graph paths for the next exact-source pass, not proof of transaction identity or append coverage.

**Disposition:** the 152 candidate set is now stratified: 72 domain-local `*_events` writers, one global EventLedger primitive, and the remaining records requiring table/helper/consumer classification. No global-ledger defect count is inferred. ADR-level event-scope decisions and transaction/connection proof remain OPEN.
