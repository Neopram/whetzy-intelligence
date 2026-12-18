# WI documentation index

This index separates live operational guidance from architecture, domain specifications and historical snapshots. It is a navigation aid, not an authority override.

## Live repository reconciliation — 2026-11-30
- [W0 live main reconciliation](WI_W0_LIVE_MAIN_RECONCILIATION_2026-11-30.md) — exact `main` SHA, PR/CI state, distinct roadmap crosswalks, acceptance-registry limitations, Whetzy read-only boundary, and ordered continuation backlog. This is the current repository snapshot; historical scorecards are not retroactively recalculated.

- [GDI-00B Runtime reviewer composition and authenticated evidence review](WI_GDI_00B_RUNTIME_REVIEWER_COMPOSITION_AND_EVIDENCE_REVIEW_2026-11-29.md)
## AXIOM — audit law and evidence programme

- [WI AXIOM operational law v1.0](WI_AXIOM_METHOD_2026-12-01.md) — mandatory evidence, traceability, preservation and session-closure rules.
- [AXIOM data and persistence map — 2026-12-02](axiom/AXIOM_DATA_PERSISTENCE_MAP_2026-12-02.json) — operational, Founder-personal and AQIL databases; EventLedger, migrations, backup and recovery boundaries.
- [AXIOM Session 001 — baseline and law](axiom/sessions/AXIOM-001-2026-12-01.md)
- [AXIOM Session 002 — document authority](axiom/sessions/AXIOM-002-2026-12-01.md)
- [AXIOM Session 003 — acceptance registry reconciliation](axiom/sessions/AXIOM-003-2026-12-01.md)
- [AXIOM Session 004 — file and source inventory](axiom/sessions/AXIOM-004-2026-12-01.md)
- [AXIOM Session 005 — architecture and dependency topology](axiom/sessions/AXIOM-005-2026-12-01.md)
- [AXIOM Session 006 — API, authorization and UI crosswalk](axiom/sessions/AXIOM-006-2026-12-01.md)
- [AXIOM Session 007 — persistence, EventLedger and recovery](axiom/sessions/AXIOM-007-2026-12-02.md)
- [AXIOM configuration synchronization map — 2026-12-02](axiom/AXIOM_CONFIGURATION_SYNC_MAP_2026-12-02.json) — 74-file configuration inventory, schema/consumer coverage, environment references and sync-contract findings.
- [AXIOM Session 008 — configuration inventory and synchronization](axiom/sessions/AXIOM-008-2026-12-02.md)
- [AXIOM end-to-end execution graph — 2026-12-02](axiom/AXIOM_END_TO_END_EXECUTION_GRAPH_2026-12-02.json) — joins route guards, UI calls, base Mission Control services, optional RuntimeHost and representative persistence flows.
- [AXIOM Session 009 — end-to-end route and runtime composition](axiom/sessions/AXIOM-009-2026-12-02.md)
- [AXIOM request/response/persistence contract — 2026-12-02](axiom/AXIOM_REQUEST_RESPONSE_PERSISTENCE_CONTRACT_2026-12-02.json) — two vertical slices: Owner memory review and financial recovery backup/restore-preview, including UI payloads, authorization, service transactions, audit events and error-state findings.
- [AXIOM Session 010 — request/response/persistence contract](axiom/sessions/AXIOM-010-2026-12-02.md) — partial; one mutation traced statically.

## PromptOps and adaptive prompt governance

- [WI PromptOps operating guide](promptops/README.md) — routing, evidence vocabulary, execution order and runtime boundary.
- [Adaptive Prompt Governance](promptops/ADAPTIVE_PROMPT_GOVERNANCE.md) — run-boundary context refresh, version-pinned prompt bundles, proposal/evaluation/review/Owner-approval lifecycle and rollback.
- [Machine-readable prompt evolution policy](promptops/PROMPT_EVOLUTION_POLICY.json) and [policy schema](promptops/schemas/PROMPT_EVOLUTION_POLICY.schema.json) — specification-only policy and validation contract.
- [WI-PO-10 Adaptive Prompt Governance](promptops/prompts/10_ADAPTIVE_PROMPT_GOVERNANCE.md) — cross-cutting prompt proposal and review procedure.
- [PromptOps Engine Foundation](promptops/ENGINE_FOUNDATION.md) — bounded context snapshot, prompt bundle pinning, append-only proposal/evaluation storage and implementation limits.
- [PromptOps Engine Foundation run](promptops/runs/PROMPTOPS-ENGINE-FOUNDATION-001-2026-12-18.md) — implementation scope, authored tests and verification boundary.
- [PromptOps Trusted Host Adapter](promptops/TRUSTED_HOST_ADAPTER.md) — RuntimeHost composition, immutable Git object reads, authenticated Owner boundary and allowlist.
- [PromptOps Deterministic Evaluation Runner](promptops/PROMPTOPS_EVALUATION_RUNNER.md) — independent reviewer authority, four static profiles and hashed report lifecycle.
- [PromptOps Git Inspector & Evaluation run](promptops/runs/PROMPTOPS-GIT-EVALUATION-001-2026-12-18.md) — implementation scope, focused CI boundary and remaining review work.
- [PromptOps Evaluation report schema](../schemas/wi_promptops_evaluation_report.schema.json) — machine-readable evaluation report contract.

## Current operational authority

- [Current continuation handoff — 2026-11-29](WI_CURRENT_CONTINUATION_HANDOFF_2026-11-29.md) — latest WI branch snapshot, GDI-00B progress, transaction-bound AQIL/provider authorization and next work.
- [AXIOM Session 102 — closure registry coherence](axiom/sessions/AXIOM-102-2026-12-08.md) — requirement/workstream consistency checks, exact-SHA traceability and live verification runbook reconciliation.
- [WI automated completion and final test programme — 2026-12-09](WI_AUTOMATED_COMPLETION_AND_FINAL_TEST_PLAN_2026-12-09.md) — deep state, exact 100-line completion plan, full deferred test portfolio and final gate.
- [AXIOM Session 103 — final test deferral and CI guard](axiom/sessions/AXIOM-103-2026-12-09.md) — fail-closed test-execution gate, static-only CI and local verifier protection.
- [AXIOM Session 107 — W00/W01 live inventory and unknown-session handoff](axiom/sessions/AXIOM-107-2026-12-09.md) — current tracked-tree manifest, test-file portfolio, branch provenance, unresolved traceability and mandatory continuation protocol.

Read these first when reviewing the live implementation or deciding whether a change is safe:

- [Current continuation handoff — 2026-11-28](WI_CURRENT_CONTINUATION_HANDOFF_2026-11-28.md) — live PR #25 baseline, WI-only scope extraction, interrupted governance recovery and next critical path.
- [Historical continuation handoff — 2026-11-28](WI_CONTINUATION_STATUS_2026-11-28.md) — earlier PR #24 snapshot and historical implementation notes; not the live PR #25 state.
- [E2E coverage and looping audit — 2026-11-28](WI_E2E_COVERAGE_AND_LOOP_AUDIT_2026-11-28.md) — code/test/documentation coverage, real versus specified loops, browser E2E gap and acceptance work.
- [Local exact-SHA verification runbook](LOCAL_VERIFICATION.md) — unified zero-cost local verification, Windows commands, report location and evidence rules.
- [Unified local verifier](../scripts/verify_wi.py) — common local/CI runner; reports Git SHA and stages under `.wi-verification/`.
- [Current continuation status — 2026-11-27](WI_CONTINUATION_STATUS_2026-11-27.md) — historical operational snapshot; do not treat its SHA as the live branch head.
- [Scheduler call graph and budget recovery audit](WI_SCHEDULER_CALL_GRAPH_AND_BUDGET_RECOVERY_AUDIT_2026-11-27.md) — repository-wide scheduler callers, queue writers, reservation lifecycle, recovery routes and acceptance gaps.
- [Repeatable scheduler inventory](../scripts/wi_scheduler_call_graph.py) — read-only AST inventory of scheduler calls and direct task_queue SQL writers; output must be reviewed and is not runtime proof.
- [Runtime and Mission Control integration assessment](WI_RUNTIME_AND_MISSION_CONTROL_INTEGRATION_ASSESSMENT_2026-11-27.md) — lifecycle, routes, runtime integration and historical-versus-current findings.
- [Durable task scheduler contract](WI_RUNTIME_SCHEDULER.md) — queue, leases, acceptance and Owner reconciliation invariants.
- [Resource and budget governance](RESOURCE_AND_BUDGET_GOVERNANCE.md) — admission, estimates, measured usage, reservations and recovery.
- [Owner manual configuration map](OWNER_MANUAL_CONFIGURATION_MAP.md) — declarative settings and Owner-only operational controls.
- [Task acceptance authorization audit](WI_TASK_ACCEPTANCE_AUTHORIZATION_AUDIT_2026-11-27.md) — independent reviewer/session requirements and source-level call paths.
- [Headquarters guide](WI_HEADQUARTERS_GUIDE.md) — office projection, presence and Mission Control integration.

**Authority rule:** current PR state and verification claims come from the live PR head, the latest continuation handoff and the local verification report for that exact SHA. Historical documents below must not be used as evidence that the current branch passes tests or is production-ready.

## Global Data Intelligence
- [GDI-00B ResearchIntelligence authenticated intake — 2026-11-29](WI_GDI_00B_RESEARCH_AUTHENTICATED_INTAKE_2026-11-29.md) — Owner-session-bound source, claim and evidence intake; transaction-bound actor attribution; regression tests authored, not executed.
- [GDI-00B repeatable consumer inventory tooling — 2026-11-29](WI_GDI_00B_REPEATABLE_CONSUMER_INVENTORY_TOOL_2026-11-29.md) — standard-library AST discovery tool, regression source and explicit static-analysis limitations; now detects explicit module-alias constructors, regression authored / not executed.
- [GDI-00B InstitutionalGraph and DecisionJournal trust-boundary follow-up — 2026-11-29](WI_GDI_00B_GRAPH_JOURNAL_TRUST_BOUNDARY_FOLLOWUP_2026-11-29.md) — raw primitive exposure, compartment policy, authenticated journal writes and EventLedger actor attribution.
- [GDI-00B DecisionJournal runtime-authenticated write facades — 2026-11-29](WI_GDI_00B_DECISION_JOURNAL_RUNTIME_AUTH_WRITE_FACADES_2026-11-29.md) — canonical runtime actor attribution for decision and forecast writes; tests authored, not executed.
- [GDI-00B KnowledgeStore and ResearchIntelligence consumer-boundary matrix — 2026-11-29](WI_GDI_00B_KNOWLEDGE_RESEARCH_CONSUMER_BOUNDARY_MATRIX_2026-11-29.md) — Method-level trust classifications, observed Mission Control route exposure, legacy-ID caveats and next verification requirements.
- [GDI-00B document bytes, connector identity and graph/journal read boundaries — 2026-11-29](WI_GDI_00B_DOCUMENT_BYTES_CONNECTOR_AND_GRAPH_READ_BOUNDARIES_2026-11-29.md) — Reviewed-byte access, ResearchIntelligence intake identity, graph compartment reads, DecisionJournal disclosure and EventLedger actor attribution.
- [GDI-00B canonical Owner authority binding — 2026-11-29](WI_GDI_00B_RESEARCH_OWNER_AUTHORITY_CANONICAL_BINDING_2026-11-29.md) — Mission Control rejects ResearchIntelligence and KnowledgeStore OwnerSessionAuthority substitution before RuntimeHost attachment; regressions authored, not executed.
- [GDI-00B canonical DecisionJournal RuntimeHost authority binding — 2026-11-29](WI_GDI_00B_DECISION_JOURNAL_CANONICAL_RUNTIME_BINDING_2026-11-29.md) — prevents same-database authority substitution and verifies exact SessionAuthority identity during Mission Control attachment.
- [PR #25 documentation-only base divergence reconciliation — 2026-11-29](WI_PR25_DOCUMENTATION_BASE_DIVERGENCE_RECONCILIATION_2026-11-29.md) — preserves later candidate corrections while recording the four documentation-only main commits; no rebase or merge performed.
- [GDI-00B EventLedger actor attribution inventory — 2026-11-29](WI_GDI_00B_EVENTLEDGER_ACTOR_INVENTORY_2026-11-29.md) — AST candidate inventory, manual service-path provenance classifications, and canonical active-transaction guards; regression tests authored, not executed.
- [GDI-00B EventLedger, InstitutionalGraph and DecisionJournal reconciliation — 2026-11-29](WI_GDI_00B_EVENTLEDGER_GRAPH_JOURNAL_RECONCILIATION_2026-11-29.md) — compartment-scoped authenticated graph reads, DecisionJournal internal/authenticated split, EventLedger read boundary and Owner-gated Mission Control routes.


- [Global Data Intelligence audit](WI_GLOBAL_DATA_INTELLIGENCE_AUDIT_2026-11-29.md) — source-level baseline and implementation gaps.
- [Global Data Intelligence master plan](WI_GLOBAL_DATA_INTELLIGENCE_MASTER_PLAN_2026-11-29.md) — global source strategy, phases and rights-first architecture.
- [GDI-00B technical crosswalk and authorization hardening](WI_GDI_00B_CROSSWALK_AND_AUTHORIZATION_HARDENING_2026-11-29.md) — component boundaries, AQIL transaction-bound Owner authorization and next gates.
- [GDI-00B research and graph trust-boundary audit](WI_GDI_00B_RESEARCH_AND_GRAPH_TRUST_BOUNDARY_AUDIT_2026-11-29.md) — ResearchIntelligence, KnowledgeStore and InstitutionalGraph internal trust boundaries, caller-proof requirements and next tranche.
- [GDI-00B consumer and authorization continuation audit](WI_GDI_00B_CONSUMER_AND_AUTHORIZATION_CONTINUATION_AUDIT_2026-11-29.md) — live-ref source inspection of ResearchIntelligence promotion, KnowledgeStore lifecycle and InstitutionalGraph/DecisionJournal consumer boundaries; no tests executed.
- [Global data source catalog](WI_GLOBAL_DATA_SOURCE_CATALOG_2026-11-29.json) — candidate source directory; entries are not approved or activated connectors.

## Architecture and governance

- [Single-release integration ledger](WI_SINGLE_RELEASE_INTEGRATION_LEDGER_2026-11-28.md) — source PR disposition, branch provenance, conflict decisions, integrated batches and remaining release gates.
- [Single-release cutover runbook](WI_SINGLE_RELEASE_CUTOVER_RUNBOOK.md) — one deployment sequence, topology blocker, smoke tests, Owner approvals and rollback.
- [Virtual Headquarters roadmap](WI_VIRTUAL_HEADQUARTERS_ROADMAP.md) — isometric renderer, staged interaction roadmap and production exclusions.



- [Institutional structure and Business Ventures & Revenue](WI_INSTITUTIONAL_STRUCTURE_AND_BUSINESS_VENTURES_REVENUE.md) — division mandate, six commercial studios, venture accountability and Whetzy/financial separation.
- [Exhaustive PR consolidation and single-release plan](WI_PR_CONSOLIDATION_AND_SINGLE_RELEASE_PLAN_2026-11-28.md) — live open-PR inventory, dependency topology, one integration PR strategy and release gates.

- [Architecture](ARCHITECTURE.md)
- [Master blueprint](MASTER_BLUEPRINT.md)
- [WI system architecture V2](WI_SYSTEM_ARCHITECTURE_V2.md)
- [Implementation contract](IMPLEMENTATION_CONTRACT.md)
- [Enterprise operating model](ENTERPRISE_OPERATING_MODEL.md)
- [Clearance and compartmental security](CLEARANCE_AND_COMPARTMENTAL_SECURITY.md)
- [Founder-gated release readiness](FOUNDER_GATED_RELEASE_READINESS.md)
- [Independent review and quality assurance](INDEPENDENT_REVIEW_QUALITY_ASSURANCE.md)
- [Architecture decision records](adr/) — numbered decisions that explain durable design constraints.

## AXIOM forensic audit

- [AXIOM-015 RuntimeHost administration, revocation propagation and process recovery — 2026-12-02](axiom/sessions/AXIOM-015-2026-12-02.md) — confirms RuntimeAdministration API exposure gap, in-flight provider cancellation boundary and process-manager failure-path test gaps; static inspection only.


- [AXIOM-014 Context governance, runtime credentials and resource budgets — 2026-12-02](axiom/sessions/AXIOM-014-2026-12-02.md) — maps context retention/migration and key-rotation HTTP coverage gaps; records RuntimeAdministration exposure as a scope decision; static inspection only.


- [AXIOM-013 AQIL, Executive Intelligence and Scheduler HTTP coverage — 2026-12-02](axiom/sessions/AXIOM-013-2026-12-02.md) — maps service-level safeguards against missing Mission Control HTTP integration tests for AQIL risk decisions, Executive lifecycle and scheduled dispatch.

- [AXIOM-012 Academy, institutional governance and financial HTTP coverage — 2026-12-02](axiom/sessions/AXIOM-012-2026-12-02.md) — separates tested governance lifecycle paths from Academy write-route and financial recovery HTTP integration gaps; static inspection only.

- [AXIOM-011 RuntimeHost composition and Business Studio HTTP contracts — 2026-12-02](axiom/sessions/AXIOM-011-2026-12-02.md) — prepared-versus-started lifecycle, identity-bound RuntimeHost attachment, and missing HTTP integration coverage for commercial offers, channels, quotes and orders; static inspection only.

## Runtime, agents and institutional services

- [Agent runtime execution kernel](AGENT_RUNTIME_EXECUTION_KERNEL.md)
- [Academy artifact review access contract](WI_ACADEMY_ARTIFACT_REVIEW_ACCESS_2026-11-28.md) — FGT-only, expiring, review-case-bound artifact grants and audited revocation.
- [Agent institution, Academy and venture staffing — 2026-11-28](WI_AGENT_INSTITUTION_AND_ACADEMY_IMPLEMENTATION_2026-11-28.md)
- [Institutional governance docket Mission Control integration — 2026-11-28](WI_GOVERNANCE_DOCKET_MISSION_CONTROL_INTEGRATION_2026-11-28.md)
- [Business Ventures & Revenue Mission Control integration — 2026-11-28](WI_BUSINESS_VENTURES_MISSION_CONTROL_INTEGRATION_2026-11-28.md)
- [Governance decision gates for Ventures and releases — 2026-11-28](WI_GOVERNANCE_DECISION_GATES_VENTURES_RELEASES_2026-11-28.md) — FGT-ratified docket ID/digest required for sensitive venture stages and product releases. — FGT-only division projection, six studios and non-fabricating staffing/revenue state. — FGT-only docket register/detail, recorded events and frontend asset delivery correction. — 39-profile roster, 46 curricula, six commercial studios and activation blockers.
- [Agent qualification and controlled activation runbook](WI_AGENT_QUALIFICATION_AND_ACTIVATION_RUNBOOK.md) — evidence, principal grants, shadow activation and kill switch.
- [Agent mailbox](AGENT_MAILBOX.md)
- [Agent capability ecosystem](AGENT_CAPABILITY_ECOSYSTEM.md)
- [Agent metrics and evaluation](AGENT_METRICS_AND_EVALUATION.md)
- [Agent lifetime, career and CV](AGENT_LIFETIME_CAREER_AND_CV.md)
- [Continuous intelligence coordination](CONTINUOUS_INTELLIGENCE_COORDINATION.md)
- [Autonomous operations layer](AUTONOMOUS_OPERATIONS_LAYER.md)
- [Connector registry](CONNECTOR_REGISTRY.md)
- [External model adapters](EXTERNAL_MODEL_ADAPTERS.md)
- [Historical memory and model continuity](HISTORICAL_MEMORY_AND_MODEL_CONTINUITY.md)

## Whetzy integration

- [Whetzy independent business unit](WI_WHETZY_INDEPENDENT_BUSINESS_UNIT.md)
- [Whetzy product stewardship](WI_WHETZY_PRODUCT_STEWARDSHIP.md)
- [Whetzy read-only integration inventory](WI_WHETZY_READ_ONLY_INTEGRATION_INVENTORY.md)
- [Whetzy GitHub App read-only credential setup](WI_WHETZY_GITHUB_APP_CREDENTIAL_SETUP.md) — one-repository Contents/Metadata read token, current-user DPAPI vault and explicit opt-in; no live connection by default.
- [Whetzy admin / WI gap audit](WHETZY_ADMIN_WI_GAP_AUDIT.md)

Whetzy remains a separate product/security compartment. The integration inventory and stewardship rules do not grant permission for production writes.

## Financial, commercial and venture domains

- [Financial intelligence superdesk](FINANCIAL_INTELLIGENCE_SUPERDESK.md)
- [Financial operations accounting core](FINANCIAL_OPERATIONS_ACCOUNTING_CORE.md)
- [Treasury and Owner communication](WI_TREASURY_AND_OWNER_COMMUNICATION.md)
- [Venture Foundry and revenue discovery](WI_VENTURE_FOUNDRY_AND_REVENUE_DISCOVERY.md)
- [Commercial evidence ledger](COMMERCIAL_EVIDENCE_LEDGER.md)
- [Commercial channel governance](COMMERCIAL_CHANNEL_GOVERNANCE.md)
- [Commercial orders and payment integrity](COMMERCIAL_ORDERS_PAYMENT_INTEGRITY.md)
- [Zero-cost model strategy](ZERO_COST_MODEL_STRATEGY.md)
- [Free and local provider setup](FREE_AND_LOCAL_PROVIDER_SETUP.md)

These are specifications and control designs. They do not prove a provider is active, a business is live, or a financial operation is authorized.

## Roadmaps and historical snapshots

- [Canonical WI transformation roadmap (phases 00–20)](ROADMAP.md)
- [WI-only master transformation execution chain and interrupted-work handoff](WI_MASTER_TRANSFORMATION_EXECUTION_CHAIN_2026-11-28.md)
- [Ten-leap status](TEN_LEAP_STATUS.md)
- [WI ten-leap completion roadmap](WI_TEN_LEAP_COMPLETION_ROADMAP.md)
- [WI V2 implementation status](WI_V2_IMPLEMENTATION_STATUS.md)
- [Master continuation execution program](MASTER_CONTINUATION_EXECUTION_PROGRAM.md)
- [Engineering execution tranche](WI_ENGINEERING_EXECUTION_TRANCHE_2026-11-27.md) — historical execution log; not live branch status.
- [JARVIS executive runtime](JARVIS_EXECUTIVE_RUNTIME.md) — W2 baseline and historical test notes; current verification is controlled by the live continuation status.
- [Runtime readiness guard](WI_RUNTIME_READINESS_GUARD_2026-11-27.md) — dated integration snapshot.
- [W1 continuation packages](W1_CONTINUATION_PACKAGES_1_TO_6.md) — historical package plan.
- Baseline audits and dated wave plans preserve the state and assumptions at their review dates. Do not copy their old SHAs, run IDs, completion claims or test results into a current acceptance report.

## Review checklist

Before declaring any branch complete:

1. Verify the exact live commit SHA and PR base.
2. Run `scripts/verify_wi.py` on a clean checkout and retain the generated report.
3. Run browser E2E and integration/recovery tests required by the relevant roadmap exit criteria.
4. Review the code diff and test coverage; source presence alone is not acceptance.
5. Confirm security, cost, rollback, lifecycle, audit and data-isolation requirements.
6. Keep high-risk changes Draft until all required evidence and Owner approvals exist.

## Current governance hardening

- [Governance ratification freshness and invalidation](WI_GOVERNANCE_RATIFICATION_FRESHNESS_2026-11-28.md) — GOV-13 / WI-GOV-001 policy, migration, invalidation and pending verification.

- [SQLite multi-process, crash-boundary and audit-failure continuation](WI_SQLITE_MULTIPROCESS_AND_AUDIT_FAILURE_CONTINUATION_2026-11-28.md) — authored regression coverage and outstanding verification gates; no test-pass claim.

- [SQLite historical migration matrix](WI_SQLITE_HISTORICAL_MIGRATION_MATRIX_2026-11-28.md) — explicit legacy schema fixtures, additive columns, row preservation and idempotent initialization; tests authored, not executed.


- [MissionStore consumer and shared SQLite contract audit — 2026-11-28](WI_MISSION_STORE_CONSUMER_DATABASE_CONTRACT_2026-11-28.md)

## Global technology intelligence and institutional cognition
- [Global open-source landscape — 2026-11-29](WI_GLOBAL_OPEN_SOURCE_LANDSCAPE_2026-11-29.md) — source-checked initial technology shortlist, limitations and WI dispositions.
- [Repository discovery catalog — 2026-11-29](WI_REPOSITORY_DISCOVERY_CATALOG_2026-11-29.json) — machine-readable repository, branch, license and verification records.
- [Collective Intelligence Fabric — 2026-11-29](WI_COLLECTIVE_INTELLIGENCE_FABRIC_2026-11-29.md) — proposed governed multi-agent council, dynamic swarms, temporal world model and evidence-carrying decisions; not implemented.
- [Non-destructive integration blueprint — 2026-11-29](WI_NON_DESTRUCTIVE_INTEGRATION_BLUEPRINT_2026-11-29.md) — candidate review, sandbox, adapter, migration, rollback and approval gates.
- [Technology Intelligence & Adaptation Doctrine](TECHNOLOGY_INTELLIGENCE_AND_ADAPTATION.md) — standing technology acquisition lifecycle and selection policy.

- [Executive Intelligence read-authorization audit — 2026-11-29](WI_EXECUTIVE_INTELLIGENCE_READ_AUTHORIZATION_AUDIT_2026-11-29.md) — transaction-bound Owner checks for briefing/telemetry snapshots and remaining direct-consumer review.

- [Institutional Governance read-authorization audit — 2026-11-29](WI_INSTITUTIONAL_GOVERNANCE_READ_AUTHORIZATION_AUDIT_2026-11-29.md) — transaction-bound Owner reads for dockets, decision journal, bodies and seats; legacy service disposition.

- [Technology scorecard — 2026-11-29](WI_TECHNOLOGY_SCORECARD_2026-11-29.json) — evidence-gated scoring; unknown dimensions remain null.
- [Global capability matrix — 2026-11-29](WI_GLOBAL_CAPABILITY_MATRIX_2026-11-29.json) — existing WI capability states and genuine gaps.
- [Research evidence ledger — 2026-11-29](WI_RESEARCH_EVIDENCE_LEDGER_2026-11-29.json) — primary-source observations and limitations.
- [Reverse-engineering report — 2026-11-29](WI_REVERSE_ENGINEERING_REPORT_2026-11-29.md) — scoped static architecture lessons from the first shortlist.
- [License and dependency audit — 2026-11-29](WI_LICENSE_AND_DEPENDENCY_AUDIT_2026-11-29.md) — license findings and outstanding component/SBOM review.
- [External project security review — 2026-11-29](WI_SECURITY_REVIEW_EXTERNAL_PROJECTS_2026-11-29.md) — threat model and mandatory sandbox controls.

- [Global open-source discovery wave B — 2026-11-29](WI_GLOBAL_OPEN_SOURCE_DISCOVERY_WAVE_B_2026-11-29.md) — protocols, evaluation, policy, data, quant, blockchain and ERP candidates with license cautions.

- [MissionPlanDispatcher approval authorization audit — 2026-11-29](WI_MISSION_PLAN_DISPATCHER_AUTHORIZATION_AUDIT_2026-11-29.md) — service-level Owner session verification for exact-plan approval and dispatch.

- [Institutional Graph and DecisionJournal authorization audit — 2026-11-29](WI_INSTITUTIONAL_GRAPH_DECISION_JOURNAL_AUTHORIZATION_AUDIT_2026-11-29.md) — reuses existing temporal graph/forecast foundations and closes Owner check/use gaps.

- [OpportunityRegistry approval authorization audit — 2026-11-29](WI_OPPORTUNITY_REGISTRY_AUTHORIZATION_AUDIT_2026-11-29.md) — replaces caller-supplied Owner ID with transaction-bound Owner session verification.

- [WI-CIF 1 Evidence Envelope implementation — 2026-11-29](WI_CIF_1_EVIDENCE_ENVELOPE_IMPLEMENTATION_2026-11-29.md) — pure typed evidence contract and atomic DecisionJournal persistence; not yet RuntimeHost-integrated.

## Global Data Intelligence

- [Global Data Intelligence master plan — 2026-11-29](WI_GLOBAL_DATA_INTELLIGENCE_MASTER_PLAN_2026-11-29.md) — the cross-institutional, free-first architecture, 20-domain coverage model, rights model, data contracts, department gateway and adaptive GDI work packages.
- [Global Data Intelligence repository reality audit — 2026-11-29](WI_GLOBAL_DATA_INTELLIGENCE_AUDIT_2026-11-29.md) — live PR #25 snapshot, current code and call-path findings, rights/ingestion gaps, Signal Lab assessment and release constraints.
- [Global source discovery seed catalog — 2026-11-29](WI_GLOBAL_DATA_SOURCE_CATALOG_2026-11-29.json) — machine-readable 20-domain candidate inventory. Entries are discovery records, not approvals or active connectors.
- [Current continuation handoff — 2026-11-29](WI_CURRENT_CONTINUATION_HANDOFF_2026-11-29.md) — current GDI integration and next safe work order.
- [KnowledgeStore write and caller-identity boundary — 2026-11-29](WI_GDI_00B_KNOWLEDGE_STORE_WRITE_CALLER_BOUNDARIES_2026-11-29.md) — Owner-token governance writes, caller-supplied connector/research attribution, raw byte/read restrictions and scoped Mission Control route findings.
- [ResearchIntelligence caller and review authorization boundary — 2026-11-29](WI_GDI_00B_RESEARCH_INTELLIGENCE_CALLER_REVIEW_BOUNDARIES_2026-11-29.md) — separates caller attribution, deterministic assessment, legacy ID-based operations and transaction-bound reviewer/Owner facades.

GDI is integrated into the existing canonical roadmap and phases 12, 13, 14, 17, 18 and 19. It does not create a second wave denominator.


- [GDI-00B real ResearchIntelligence authority integration — 2026-11-29](WI_GDI_00B_REAL_RESEARCH_AUTHORITY_INTEGRATION_2026-11-29.md) — real Owner/runtime/reviewer authority composition regressions, Mission Control attachment coverage, and expanded AST inventory scope; tests authored, not executed.


- [GDI-00B KnowledgeStore Owner facade regression — 2026-11-29](WI_GDI_00B_KNOWLEDGE_STORE_OWNER_FACADE_REGRESSION_2026-11-29.md) — real OwnerSessionAuthority coverage for claim assessment and publisher-perspective governance writes; bootstrap fallback is explicitly distinguished from revocable sessions; test authored, not executed.


- [GDI-00B Mission Control KnowledgeStore read-only HTTP boundary — 2026-11-29](WI_GDI_00B_MISSION_CONTROL_KNOWLEDGE_READ_ONLY_HTTP_BOUNDARY_2026-11-29.md) — explicitly denies all KnowledgeStore POST paths before generic dispatch; tests authored for no mutation, no message queueing and no raw-byte GET route.


- [GDI-00B KnowledgeStore live-rights revalidation for evidence use — 2026-11-29](WI_GDI_00B_KNOWLEDGE_EVIDENCE_LIVE_RIGHTS_REVALIDATION_2026-11-29.md) — rechecks document review, source enablement and current source/document rights when attaching evidence and assessing claims; four regressions authored, not executed.

- [GDI-00B receiver-aware consumer attribution — 2026-11-29](WI_GDI_00B_REPEATABLE_CONSUMER_INVENTORY_TOOL_2026-11-29.md) — simple constructor-to-variable resolution separates confirmed receiver candidates from broad method-name matches; tests authored / not executed.
- [GDI-00B DecisionJournal module-alias coverage — 2026-11-29](WI_GDI_00B_REPEATABLE_CONSUMER_INVENTORY_TOOL_2026-11-29.md) — scanner class map and regression fixture now include DecisionJournal module-alias construction; tests not executed.\n- [GDI-00B RuntimeHost composition and exposure reconciliation — 2026-11-29](WI_GDI_00B_KNOWLEDGE_RESEARCH_CONSUMER_BOUNDARY_MATRIX_2026-11-29.md#9-runtimehost-composition-and-exposure-reconciliation--2026-11-29) — confirms inspected host composition, tool registry and HTTP exposure boundaries; source inspection only.\n
- [WI Executive Activation Order — 2026-11-29](WI_EXECUTIVE_ACTIVATION_ORDER_2026-11-29.md) — FGT authorization for controlled runtime, provider, financial-intelligence and single-release execution; current blockers and non-delegable financial controls.

- [Provider activation preflight — 2026-11-29](WI_PROVIDER_ACTIVATION_PREFLIGHT_2026-11-29.md) — Owner-only status surfaces report evidence blockers, freshness and credential presence without revealing secrets or probing providers; tests authored, not executed.


## WI Agent Operating System (WI-AOS) — 2026-11-29

- [WI-AOS master reconciliation](WI_AGENT_OPERATING_SYSTEM_MASTER_RECONCILIATION_2026-11-29.md) — point-by-point source reconciliation of all 16 proposed capabilities, existing code owners, implementation gaps, additional requirements, architecture boundaries and integration gates.
- [WI-AOS 12-wave evolutionary roadmap](WI_AOS_WAVE_ROADMAP_2026-11-29.md) — overlays the AOS work programme on canonical phases 00–20 and legacy W0–W11 without replacing or combining their acceptance registries.
- [WI-AOS free GPU and MCP compute assessment](WI_AOS_FREE_GPU_AND_MCP_COMPUTE_ASSESSMENT_2026-11-29.md) — Higgsfield, Hugging Face ZeroGPU, Kaggle, Colab and credit/overage risk; no account or GPU job activated.
- [ADR-0009 — WI-AOS evolutionary architecture](adr/0009-wi-agent-operating-system-evolution.md) — AOS composes existing WI authorities instead of creating duplicate registries, runtimes, task stores or permission engines.
- [AOS planning primitives](../src/wi/agent_operating_system.py) and [regressions](../tests/test_agent_operating_system.py) — side-effect-free team-proposal planner and integrity-checked ContextManifest builder; tests authored, not executed.

 
## WI 3.0 — Institutional Agent Operating System (2026-11-29)
- [WI 3.0 master activation and evolution programme](WI_3_0_MASTER_ACTIVATION_AND_EVOLUTION_PLAN_2026-11-29.md)
- [JARVIS executive operating contract](WI_JARVIS_EXECUTIVE_OPERATING_CONTRACT_2026-11-29.md)
- [Virtual Infrastructure Layer architecture](WI_VIRTUAL_INFRASTRUCTURE_LAYER_ARCHITECTURE_2026-11-29.md)
- [AOS implementation wave roadmap](WI_AOS_WAVE_ROADMAP_2026-11-29.md)
- [Agent Operating System master reconciliation](WI_AGENT_OPERATING_SYSTEM_MASTER_RECONCILIATION_2026-11-29.md)
- [Free GPU and MCP compute assessment](WI_AOS_FREE_GPU_AND_MCP_COMPUTE_ASSESSMENT_2026-11-29.md)

 
## WI 3.0 governance and asset assurance
- [FGT executive directive — WI 3.0 development authorization](FGT_EXECUTIVE_DIRECTIVE_WI_3_0_2026-11-29.md)
- [WI IP and supply-chain assurance programme](WI_IP_AND_SUPPLY_CHAIN_ASSURANCE_PLAN_2026-11-29.md)

 
- [JARVIS MissionContract v1 schema](WI_JARVIS_MISSION_CONTRACT_SCHEMA_2026-11-29.md) and [pure builder implementation](../src/wi/agent_operating_system.py) — deterministic non-authorizing contract, structured input only; tests authored / not executed.

 
- [JARVIS MissionContract v1](WI_JARVIS_MISSION_CONTRACT_SCHEMA_2026-11-29.md) — pure builder, Founder Direct Line source binding, Owner PREPARE audit and non-dispatching preview endpoint.
- Implementation: [jarvis_mission_contracts.py](../src/wi/jarvis_mission_contracts.py), [Mission Control route](../src/wi/mission_control.py), [service regression tests](../tests/test_jarvis_mission_contracts.py).

 
## WI OS — Master Architecture and Local-First Programme (2026-11-29)
- [WI OS Master Architecture & Engineering Constitution 1.0](WI_OS_MASTER_ARCHITECTURE_AND_ENGINEERING_CONSTITUTION_1_0_2026-11-29.md) — eight architectural planes, 40 capability families, design laws, trust boundaries, maturity and certification.
- [WI OS Evolutionary Programme and Wave Crosswalk](WI_OS_EVOLUTIONARY_PROGRAM_AND_WAVE_CROSSWALK_2026-11-29.md) — WI-OS-00–12 mapped to existing phases 00–20, W0–W11, AOS-0–11 and WI 3.0 A–F without combining denominators.
- [WI OS Local-First, Hybrid & Offline Operations Runbook](WI_OS_LOCAL_FIRST_HYBRID_AND_OFFLINE_OPERATIONS_2026-11-29.md) — Windows 11 host, resource budgets, offline intent handling, installation target and recovery.
- [WI OS Master Execution Prompt](WI_OS_EXECUTION_PROMPT_MASTER_2026-11-29.md) — repeatable non-destructive execution mandate for future waves.
- [WI OS child-branch continuation handoff](WI_OS_CONTINUATION_HANDOFF_2026-11-29.md) — exact branch lineage, documents and current blockers.
- [Provider Invocation Outcome Integrity](WI_PROVIDER_INVOCATION_OUTCOME_INTEGRITY_2026-11-29.md) — P0 design and implementation record for preventing blind provider re-execution after uncertain results.
- [Independent Review Reservation & Conflict Controls](WI_INDEPENDENT_REVIEW_RESERVATION_AND_CONFLICT_CONTROLS_2026-11-29.md) — additive reviewer reservation and conflict-of-interest design over canonical TaskScheduler/task_submissions.
- [JARVIS Executive Mission Pipeline Integration](WI_JARVIS_EXECUTIVE_MISSION_PIPELINE_INTEGRATION_2026-11-29.md) — authenticated Founder request → MissionContract → plan preview → exact FGT ratification → canonical dispatch → reviewed result.

- [WI OS Deep System Assurance Atlas — 120 probes](WI_OS_DEEP_SYSTEM_ASSURANCE_ATLAS_2026-11-29.md) — overlooked boot, time, process, storage, security, resource, update, accessibility and business-integrity acceptance checks. All start UNVERIFIED.

- [WI JARVIS Contract-to-Plan Bridge](WI_JARVIS_CONTRACT_TO_DISPATCH_BRIDGE_2026-11-29.md) — source-verified MissionContract → digest-bound inert plan; includes current integration and resource-limit gaps.
- [WI AOS Wave Roadmap](WI_AOS_WAVE_ROADMAP_2026-11-29.md) — 12-wave AOS overlay, wave crosswalk, execution status and evidence gates.

## Deployment and operations

- [Windows private backup operations](../scripts/backup_local.ps1) and [optional daily task registration](../scripts/register_backup_task.ps1) — online SQLite backup outside the live data directory; task activation remains opt-in.

- [Cloudflare Tunnel + Access example](../config/cloudflared-wi.example.yml) and [guarded launcher](../scripts/run_cloudflare_tunnel.ps1) — loopback-bound local origin; requires a pre-created Access application.
- [Install Cloudflare Tunnel client](../scripts/install_cloudflared.ps1) and [prepare protected Tunnel config](../scripts/prepare_cloudflare_tunnel.ps1) — pinned Cloudflare 2026.11.2 MSI with SHA-256 verification and conditional Authenticode validation, user-restricted credentials/config, no DNS or Access mutations.
- The generated ingress requires `originRequest.access.required: true`, exact `teamName` and the Access application AUD; `cloudflared` validates the Access JWT before proxying to WI.
- [WI deployment and operations runbook](WI_DEPLOYMENT_AND_OPERATIONS_RUNBOOK_2026-11-29.md) — private-first topology, exact Host/Origin policy, Railway service plan, persistent SQLite, backups and staged future activation.

- [AXIOM-016 session record — 2026-12-02](axiom/sessions/AXIOM-016-2026-12-02.md) — runtime/task/tool/mailbox revocation boundary; post-provider session revalidation remediation and regression added, not executed.
- [AXIOM-017 Mailbox message lifecycle, leases, retry and retention — 2026-12-02](axiom/sessions/AXIOM-017-2026-12-02.md) — documents claim lease fencing and READ-state recovery gaps; records the AXIOM-016 source remediation and unexecuted regression.
- [AXIOM-018 Mailbox claim fencing and stale-worker protection — 2026-12-02](axiom/sessions/AXIOM-018-2026-12-02.md) — adds a durable claim generation across SQLite, worker and HTTP transitions; regressions authored but not executed.
- [AXIOM-019 Mailbox migration and independent-connection verification — 2026-12-02](axiom/sessions/AXIOM-019-2026-12-02.md) — adds legacy-schema backfill, independent-instance fencing and expired-lease regressions; tests authored but not executed.
- [AXIOM-020 HTTP fencing and uncertain mailbox reply quarantine — 2026-12-03](axiom/sessions/AXIOM-020-2026-12-03.md) — enforces stale/expired generations over HTTP and quarantines uncertain provider outcomes instead of retrying; tests authored but not executed.
- [AXIOM-021 Owner mailbox uncertainty oversight and TTL-safe retention — 2026-12-03](axiom/sessions/AXIOM-021-2026-12-03.md) — exposes append-only uncertainty events to Owner oversight and separates quarantine visibility from TTL-based payload erasure; tests authored but not executed.
- [AXIOM-022 Mailbox uncertainty versus original TTL precedence — 2026-12-03](axiom/sessions/AXIOM-022-2026-12-03.md) — prevents an elapsed message TTL from being reclassified as provider uncertainty; regression authored but not executed.
- [AXIOM-023 Mailbox idempotent response and deterministic event ordering — 2026-12-03](axiom/sessions/AXIOM-023-2026-12-03.md) — verifies duplicate response invariants and orders append-only oversight events by SQLite insertion order when timestamps collide; tests authored but not executed.
- [AXIOM-024 Task-linked send replay after terminal task state — 2026-12-03](axiom/sessions/AXIOM-024-2026-12-03.md) — allows exact idempotent retrieval after task completion while retaining current principal, recipient, department and participant authorization; tests authored but not executed.
- [AXIOM-025 Mailbox concurrency and transaction atomicity — 2026-12-03](axiom/sessions/AXIOM-025-2026-12-03.md) — adds concurrent independent-instance and injected rollback regressions; tests authored but not executed.
- [AXIOM-026 SQLite mailbox storage topology and deployment boundary — 2026-12-03](axiom/sessions/AXIOM-026-2026-12-03.md) — records canonical database placement, connection policy, host-local process exclusion, the single-replica deployment decision and remaining verification.
- [AXIOM-027 Process-level mailbox concurrency and abrupt-exit recovery — 2026-12-03](axiom/sessions/AXIOM-027-2026-12-03.md) — adds independent-interpreter idempotent-send contention and abrupt process-exit rollback regressions; authored, execution pending.
- [AXIOM-028 SQLite online backup snapshot and isolated restore — 2026-12-03](axiom/sessions/AXIOM-028-2026-12-03.md) — adds active-writer snapshot consistency and isolated restore regressions; tests authored, execution pending.
- [AXIOM-029 Mailbox and SQLite assurance closure — 2026-12-03](axiom/sessions/AXIOM-029-2026-12-03.md) — closes the mailbox/storage audit tranche with an evidence matrix; implementation and test authoring complete, runtime verification blocked.
- [AXIOM-010 request/response/persistence contract — 2026-12-02](axiom/AXIOM_REQUEST_RESPONSE_PERSISTENCE_CONTRACT_2026-12-02.json) — static end-to-end traces across Owner memory review, financial recovery, Business Studio and Coordination; tests not executed.
- [AXIOM-010 session record — 2026-12-02](axiom/sessions/AXIOM-010-2026-12-02.md) — findings AX010-001–007 and next route-audit work order.

- [AXIOM-108 session record — 2026-12-09](axiom/sessions/AXIOM-108-2026-12-09.md) — W01 symbol-to-test mapping, main-ahead commit crosswalk, canonical communication-event test authoring and the conditional AgentMailbox-to-EventLedger integration finding; 23 tests authored, none executed.
- [W01 symbol-to-test traceability slice](../config/wi_w01_symbol_test_traceability_2026-12-09.json) — focused source-symbol, test-method, provenance and residual-gap map for communication contract, EventLedger, mailbox, coordination and mailbox worker.

- [AXIOM-109 session record — 2026-12-09](axiom/sessions/AXIOM-109-2026-12-09.md) — runtime-host EventLedger injection verified statically; mailbox send/claim/respond tests and AST composition checks authored, none executed.
- [W01 symbol-to-test traceability slice](../config/wi_w01_symbol_test_traceability_2026-12-09.json) — focused communication writer and primary host composition map; secondary consumers and full repository coverage remain open.

- [AXIOM-110 session record — 2026-12-09](axiom/sessions/AXIOM-110-2026-12-09.md) — source review of mailbox lifecycle projection and transaction coupling; five central-ledger lifecycle/rollback integration cases authored, none executed.

- [AXIOM-111 session record — 2026-12-09](axiom/sessions/AXIOM-111-2026-12-09.md) — remediation of split SQLite/EventLedger transaction boundaries in Pulse, Signals and Whetzy Stewardship; nine deferred regression cases authored, none executed.

- [AXIOM-112 session record — 2026-12-09](axiom/sessions/AXIOM-112-2026-12-09.md) — corrected communication-envelope append detection and same-file helper-delegation triage; tests authored, none executed.

- [AXIOM-113 session record — 2026-12-09](axiom/sessions/AXIOM-113-2026-12-09.md) — reconciles stale InstitutionalGraph audit claims against current atomic writes, Owner façade and existing deferred tests.

- [AXIOM-114 session record — 2026-12-09](axiom/sessions/AXIOM-114-2026-12-09.md) — maps four active privileged services with local immutable domain stores and records the central EventLedger scope decision still required.

- [AXIOM-115 session record — 2026-12-11](axiom/sessions/AXIOM-115-2026-12-11.md) — improves static recognition of nested scheduler mutation callbacks passed to transactional coordinators and begins manual triage of Owner/runtime authority and financial-domain writers; all new tests remain unexecuted.

- [AXIOM-116 session record — 2026-12-11](axiom/sessions/AXIOM-116-2026-12-11.md) — maps CommercialSettlementReconciliation and TaxObligationRegistry, adds canonical database binding and transaction-fenced privileged reads to the former, and records the tax route-test gap; all behavioural tests remain NOT_RUN.

- [AXIOM-117 session record — 2026-12-11](axiom/sessions/AXIOM-117-2026-12-11.md) — maps accounting-document evidence, immutable period-close snapshots and subscription lifecycle controls; adds subscription webhook payload minimization and two deferred regression cases. All behavioural tests remain NOT_RUN.
- [AXIOM-118 session record — 2026-12-11](axiom/sessions/AXIOM-118-2026-12-11.md) — closes canonical Owner database binding and transaction-fenced privileged reads in the RuntimeHost agent-economy policy registry; three deferred regression cases added, none executed.
- [AXIOM-119 session record — 2026-12-11](axiom/sessions/AXIOM-119-2026-12-11.md) — maps RuntimeHost/FGT contribution projection reads to the canonical EventLedger transaction, adds same-database Owner binding and three deferred revocation regression cases; all remain NOT_RUN.
- [AXIOM-120 session record — 2026-12-11](axiom/sessions/AXIOM-120-2026-12-11.md) — closes canonical FGT Owner database binding and transaction-fenced reads for ContributionIntegrityAnalyzer; adds three deferred domain regressions and one HTTP negative-path test, none executed.
- [AXIOM-121 session record — 2026-12-11](axiom/sessions/AXIOM-121-2026-12-11.md) — requires FGT identity in token-readiness, token-disclosure and paper-market constructors, with one deferred regression per service; existing transaction-bound checks and all operational blocks remain.
- [AXIOM-122 session record — 2026-12-11](axiom/sessions/AXIOM-122-2026-12-11.md) — extends direct FGT constructor enforcement to readiness reviews, participation declarations, tokenomics scenarios and contract specs; adds one deferred regression per service.
- [AXIOM-123 session record — 2026-12-11](axiom/sessions/AXIOM-123-2026-12-11.md) — documents the isolated legacy ContributionLedger's unverified actor strings, its lack of RuntimeHost/MissionControl exposure at the reviewed SHA, and a deferred source guard against accidental wiring.
- [AXIOM-124 session record — 2026-12-11](axiom/sessions/AXIOM-124-2026-12-11.md) — transaction-fences Owner/Agent commercial metrics reads, binds both authority databases to the evidence ledger, and stores only canonical five-field payment-event payloads; seven deferred regression cases, all NOT_RUN.
- [AXIOM-125 session record — 2026-12-11](axiom/sessions/AXIOM-125-2026-12-11.md) — supports plain caller-owned SQLite transactions in treasury compartment reads and records superseded versions as immutable local events; one new deferred test, all nine remain NOT_RUN.
- [AXIOM-126 session record — 2026-12-11](axiom/sessions/AXIOM-126-2026-12-11.md) — separates provisional WI completion estimates for code/documentation, cross-component integration and validation/acceptance; records exact-HEAD provenance limits, stale requirement baseline and deferred final test policy.

- [AXIOM-127 session record — 2026-12-12](axiom/sessions/AXIOM-127-2026-12-12.md) — bounds CashFlowForecastService monetary aggregation and scenarios, fails closed for invalid approved asset classifications, maps five deferred forecast regressions and selected MissionControl routes; exact-SHA static CI passes, all behavioral tests remain NOT_RUN.

- [AXIOM-128 session record — 2026-12-12](axiom/sessions/AXIOM-128-2026-12-12.md) — moves FGT authorization for cash-flow and treasury POST routes ahead of body parsing, uses the verified Owner principal for treasury GET, and adds five deferred HTTP boundary regressions for 401/403, payload/size, service availability and no-service-call denial. Static exact-SHA CI passes; all behavioral tests remain NOT_RUN.

- [AXIOM-129 session record — 2026-12-13](axiom/sessions/AXIOM-129-2026-12-13.md) — extends FGT authorization-before-body checks to all 21 finance POST paths, normalizes the 11 FGT finance GET identity/error boundaries and moves Agent authentication ahead of service lookup on seven finance-review POST paths, and reconciles seven previously missing recovery/tax-tracking/treasury-classification paths into the generic Owner POST allowlist while retaining FGT pre-body authorization. Three deferred HTTP regressions added/expanded; exact-SHA static CI passes; all behavioral tests remain NOT_RUN.
- [AXIOM-130 session record — 2026-12-13](axiom/sessions/AXIOM-130-2026-12-13.md) — preserves typed Agent-session revocation as HTTP 401 across seven finance-review domain rechecks and distinguishes revoked Owner authentication (401) from generic domain denial (403) on period-close package detail; adds deferred HTTP regression coverage and W01-F037. All behavioral tests remain NOT_RUN.
- [AXIOM-131 session record — 2026-12-13](axiom/sessions/AXIOM-131-2026-12-13.md) — corrects transaction-bound Owner revocation response mapping across ten FGT finance GET handlers and the shared POST boundary (401 versus domain 403), adds two deferred HTTP regressions and W01-F038; all behavioral tests remain NOT_RUN.
- [AXIOM-132 session record — 2026-12-13](axiom/sessions/AXIOM-132-2026-12-13.md) — reviews finance transaction/idempotency boundaries, maps SQLite integrity conflicts to HTTP 409, adds immutable DB guards to financial backup receipts/recovery events, and records deferred rollback/integrity regressions plus W01-F039/F040; all behavioral tests remain NOT_RUN.
- [AXIOM-133 session record — 2026-12-13](axiom/sessions/AXIOM-133-2026-12-13.md) — preserves a single read snapshot across revenue/settlement projections, enforces canonical SQLite identity for finance workspace dependencies, and records deferred regressions plus W01-F041/F042; all behavioral tests remain NOT_RUN.
- [AXIOM-134 session record — 2026-12-13](axiom/sessions/AXIOM-134-2026-12-13.md) — fixes a shared SQLite transaction read in the commercial payout-to-accounting draft bridge, adds one deferred regression and records W01-F043; provider, bank and accounting evidence remain unverified, all behavioral tests remain NOT_RUN.
- [AXIOM-135 session record — 2026-12-13](axiom/sessions/AXIOM-135-2026-12-13.md) — completes the accounting draft active-transaction fix, binds payment-event replay to canonical payload equality, adds idempotent exact settlement retries and records W01-F044/F045; all behavioral tests remain NOT_RUN.
- [AXIOM-138 session record — 2026-12-13](axiom/sessions/AXIOM-138-2026-12-13.md) — wires commercial order and reconciliation mutations to the canonical EventLedger with exact payload allowlists, same-transaction append/idempotency and rollback; adds seven deferred regressions and W01-F049. Historical records remain unbackfilled; payment provider remains dormant; all behavioral tests remain NOT_RUN.
- [AXIOM-137 session record — 2026-12-13](axiom/sessions/AXIOM-137-2026-12-13.md) — makes pending fulfillment-intent retries recover the same immutable intent without dispatch, adds a deferred regression and W01-F047, and records the missing central EventLedger projection contract as W01-F048; all behavioral tests remain NOT_RUN.
- [AXIOM-136 session record — 2026-12-13](axiom/sessions/AXIOM-136-2026-12-13.md) — separates commercial Owner authorization denial from service unavailability, maps GET/POST revocation to HTTP 401 and records the unresolved refund/fulfillment state policy; tests remain NOT_RUN.
- [AXIOM-139 session record — 2026-12-13](axiom/sessions/AXIOM-139-2026-12-13.md) — audits direct commercial EventLedger composition, allowlisted payload minimization and fail-closed refund/dispute/chargeback behavior after fulfillment; adds three deferred regressions and W01-F050/F051. All behavioral tests remain NOT_RUN.
- [AXIOM-140 session record — 2026-12-13](axiom/sessions/AXIOM-140-2026-12-13.md) — adds a read-only commercial EventLedger projection integrity verifier and six deferred corruption/backup regressions; records W01-F052. No tests or backup/restore operations executed.

- [WI backup and isolated recovery runbook](WI_BACKUP_AND_ISOLATED_RECOVERY_RUNBOOK.md) — Owner-gated manual recovery sequence, isolated-target requirements, integrity checks, abort criteria and explicit production limitations; not operationally rehearsed.
- [AXIOM-141 session record — 2026-12-13](axiom/sessions/AXIOM-141-2026-12-13.md) — fixes Owner retention-token forwarding, hardens local SQLite backup verification and documents the isolated recovery runbook; four deferred tests, none executed.

- [AXIOM data-estate, backup and schema matrix — 2026-12-13](axiom/AXIOM_DATA_ESTATE_BACKUP_SCHEMA_MATRIX_2026-12-13.json) — candidate-branch inventory of three SQLite stores, four artifact roots, single-store backup coverage and schema-version gaps; static, not a live-host inventory.
- [AXIOM-142 session record — 2026-12-13](axiom/sessions/AXIOM-142-2026-12-13.md) — maps WI-OPS, Founder-personal and AQIL persistence, identifies backup/schema coverage gaps, authors four deferred static contract tests and records W01-F055/F056/F057.

- [WI multi-store backup-set and isolated recovery contract](WI_MULTI_STORE_BACKUP_SET_AND_RECOVERY_CONTRACT.md) — design-only contract for three SQLite stores, four logical artifact roots, global writer quiescence, independent manifest attestation and isolated restore.
- [AXIOM-143 session record — 2026-12-13](axiom/sessions/AXIOM-143-2026-12-13.md) — pure non-executing backup planner and manifest validator, nested-root deduplication, seven deferred tests and W01-F058.

- [AXIOM writer and quiescence discovery](axiom/AXIOM_WRITER_QUIESCENCE_DISCOVERY_2026-12-13.md) — partial source-derived register of synchronous/background database and artifact writers, cross-store operations and global barrier requirements.

- [AXIOM-145 session record — 2026-12-14](axiom/sessions/AXIOM-145-2026-12-14.md) — maps Mission Control's threaded HTTP ingress, GET/POST route-guard surface, daemon request-thread lifecycle and Python process entrypoints; records W01-F061 and five deferred static regressions. All tests remain NOT_RUN.
- [AXIOM-145 HTTP writer ingress discovery](axiom/AXIOM_HTTP_WRITER_INGRESS_DISCOVERY_2026-12-14.md) — exact-source static inventory of 326 route-guard conditions, 286 unique literal method/path pairs, Host/Origin/authentication guards, UI crosswalk provenance and missing request-level drain.
- [AXIOM-145 deferred HTTP ingress regressions](../tests/test_data_estate_http_ingress_contract.py) — five source/configuration-only regressions; authored, NOT_RUN.
- [WI data-estate writer registry](../config/wi_data_estate_writer_registry_2026-12-13.json) — updated with Mission Control's HTTP participant; still PARTIAL_STATIC_DISCOVERY and cannot authorize QUIESCED.
- [AXIOM-145 exact-source HTTP route guard inventory](../config/wi_http_route_guard_inventory_2026-12-14.json) — 326 GET/POST source conditions, 323 literal method/path pairs and 42 conditions requiring manual resolution; not a runtime endpoint or writer-completeness proof.
- [AXIOM-146 route-to-service candidate map](../config/wi_http_route_to_service_candidates_2026-12-14.json) — 324 anchored HTTP route guard statements, 326 literal method/path pairs, candidate service references and lexical body ranges; manual review required.
- [AXIOM-146 route-to-service and global writer coverage](axiom/AXIOM146_ROUTE_SERVICE_AND_GLOBAL_WRITER_COVERAGE_2026-12-14.md) — corrected route-guard counts, lexical route-to-service candidates, CI-attested SQLite/ledger audit baseline and remaining host/process gaps.
- [AXIOM-146 session handoff](axiom/sessions/AXIOM-146-2026-12-14.md) — continuation state, Owner constraints, exact evidence provenance and next steps.
- [SQLite transaction/EventLedger audit summary](../config/wi_sqlite_transaction_writer_audit_summary_2026-12-14.json) — compact exact-SHA CI evidence; classifications are static triage, not proven defects.
- [Repository-wide data-estate candidate scanner](../scripts/wi_data_estate_writer_candidate_inventory.py) — read-only AST/PowerShell candidate discovery, wired into static-only CI and awaiting its first updated-HEAD result.
- [AXIOM-147 database path and route-to-store assurance](axiom/AXIOM147_DATABASE_PATH_AND_ROUTE_STORE_ASSURANCE_2026-12-14.md) — resolves Mission Control/RuntimeHost WI-OPS path derivation and the Founder/AQIL attached-database edges; repository-wide connection and route mapping remain partial.
- [AXIOM-147 session handoff](axiom/sessions/AXIOM-147-2026-12-14.md) — records exact starting SHA, resolved evidence, unresolved inventory and safety constraints.
- [AXIOM-147 machine-readable database path resolution](../config/wi_database_path_resolution_2026-12-14.json) — source-derived path expressions and cross-store attachment relationships; not a complete connection-site inventory.

- [AXIOM-148 SQLite connection path attribution — batch 1](axiom/AXIOM148_SQLITE_CONNECTION_PATH_ATTRIBUTION_BATCH1_2026-12-14.md) — 172 of 483 SQLite connection candidates reviewed across ten modules; records WI-OPS bindings, the dual-instance EncryptedArtifactVault and unresolved ResearchSignalService callers.
- [AXIOM-148 session handoff](axiom/sessions/AXIOM-148-2026-12-14.md) — exact source artifact, per-module counts, unresolved 311-callsite backlog and deferred execution policy.
- [AXIOM-148 machine-readable connection attribution](../config/wi_sqlite_connection_resolution_batch1_2026-12-14.json) — exact source blob hashes, callsite line numbers, candidate counts and constructor bindings.
- [AXIOM-148 SQLite connection path attribution — batch 2](axiom/AXIOM148_SQLITE_CONNECTION_PATH_ATTRIBUTION_BATCH2_2026-12-14.md) — 76 additional candidates reviewed; 75 map to WI-OPS, one is ephemeral in-memory validation, and 235 repository candidates remain; LearningMemory was resolved to the Mission Control WI-OPS binding.
- [AXIOM-148 batch 2 session handoff](axiom/sessions/AXIOM-148-BATCH2-2026-12-14.md) — exact source artifact, per-module counts, remaining backlog and Owner safety constraints.
- [AXIOM-148 batch 2 machine-readable attribution](../config/wi_sqlite_connection_resolution_batch2_2026-12-14.json) — exact source blob hashes, callsite line numbers, SQL candidate counts and constructor/store relationships.
- [AXIOM-149 SQLite connection path attribution — batch 1](axiom/AXIOM149_SQLITE_CONNECTION_PATH_ATTRIBUTION_BATCH1_2026-12-14.md) — 60 additional candidates reviewed; 54 bind to WI-OPS, six model-orchestration callers remain unresolved, and ReflectionJournal's artifact-first/DB-second write phase is recorded.
- [AXIOM-149 batch 1 session handoff](axiom/sessions/AXIOM-149-BATCH1-2026-12-14.md) — exact source artifact, per-module counts, remaining backlog and Owner safety constraints.
- [AXIOM-149 batch 1 machine-readable attribution](../config/wi_sqlite_connection_resolution_batch3_2026-12-14.json) — exact source blob hashes, callsite line numbers, SQL candidate counts and constructor/store relationships.
- [AXIOM-150 SQLite connection path attribution — batch 1](axiom/AXIOM150_SQLITE_CONNECTION_PATH_ATTRIBUTION_BATCH1_2026-12-14.md) — 61 additional connections bound statically to WI-OPS; 369/483 reviewed, 114 unreviewed and 20 earlier caller-unresolved sites retained.
- [AXIOM Session 150 — batch 1 handoff](axiom/sessions/AXIOM-150-BATCH1-2026-12-14.md) — exact source artifact, per-module review, deferred tests and Owner safety boundaries.
- [AXIOM-150 batch 1 machine-readable attribution](../config/wi_sqlite_connection_resolution_batch4_2026-12-14.json) — exact source blob hashes, callsite lines, store bindings and candidate triage.
- [AXIOM-151 SQLite connection path attribution — batch 1](axiom/AXIOM151_SQLITE_CONNECTION_PATH_ATTRIBUTION_BATCH1_2026-12-14.md) — 43 additional connections reviewed; 38 bind to WI-OPS and five InstitutionalPulse sites remain caller/store unresolved.
- [AXIOM Session 151 — batch 1 handoff](axiom/sessions/AXIOM-151-BATCH1-2026-12-14.md) — lifecycle/supervisor findings, exact source artifact, deferred tests and Owner safety boundaries.
- [AXIOM-151 batch 1 machine-readable attribution](../config/wi_sqlite_connection_resolution_batch5_2026-12-14.json) — source hashes, callsite lines, connection arguments and candidate triage.
- [AXIOM-152 SQLite connection path attribution — batch 1](axiom/AXIOM152_SQLITE_CONNECTION_PATH_ATTRIBUTION_BATCH1_2026-12-14.md) — 24 additional candidates reviewed across 22 files; 15 WI-OPS-bound, five AQIL-MARKET-DATA, three operator-tool connections and one unresolved legacy ContributionLedger site; cumulative 436/483 reviewed.
- [AXIOM Session 152 — batch 1 handoff](axiom/sessions/AXIOM-152-BATCH1-2026-12-14.md) — exact starting PR head, evidence provenance, deferred test policy and next work order.
- [AXIOM-152 machine-readable connection attribution](../config/wi_sqlite_connection_resolution_batch6_2026-12-14.json) — source blob SHAs, connection lines, store bindings and attached AQIL/WI-OPS authority.
- [AXIOM-152 deferred connection-attribution regressions](../tests/test_data_estate_sqlite_connection_resolution_batch6_contract.py) — eight static source-contract regressions; authored, NOT_RUN.
- [AXIOM-153 SQLite connection path attribution — batch 1](axiom/AXIOM153_SQLITE_CONNECTION_PATH_ATTRIBUTION_BATCH1_2026-12-14.md) — 23 additional candidates reviewed; records Founder-Personal/WI-OPS attached authority and the EventLedger class's two runtime store instances; cumulative 459/483 reviewed.
- [AXIOM Session 153 — batch 1 handoff](axiom/sessions/AXIOM-153-BATCH1-2026-12-14.md) — exact starting PR head, evidence provenance, deferred test policy and next work order.
- [AXIOM-153 machine-readable connection attribution](../config/wi_sqlite_connection_resolution_batch7_2026-12-14.json) — source blob SHAs, connection lines, store bindings and dual-instance EventLedger attribution.
- [AXIOM-153 deferred connection-attribution regressions](../tests/test_data_estate_sqlite_connection_resolution_batch7_contract.py) — eight static source-contract regressions; authored, NOT_RUN.
- [AXIOM-154 SQLite connection path attribution — batch 1](axiom/AXIOM154_SQLITE_CONNECTION_PATH_ATTRIBUTION_BATCH1_2026-12-14.md) — completes manual triage of all 483 scanner-reported SQLite connection callsites; 24 additional candidates reviewed, one TokenLaunchAgent path remains caller/store unresolved.
- [AXIOM Session 154 — batch 1 handoff](axiom/sessions/AXIOM-154-BATCH1-2026-12-14.md) — exact starting PR head, evidence provenance, deferred test policy and next work order.
- [AXIOM-154 machine-readable connection attribution](../config/wi_sqlite_connection_resolution_batch8_2026-12-14.json) — exact source blob SHAs, connection lines, store bindings and unresolved TokenLaunchAgent caller.
- [AXIOM-154 deferred connection-attribution regressions](../tests/test_data_estate_sqlite_connection_resolution_batch8_contract.py) — eight static source-contract regressions; authored, NOT_RUN.
- [AXIOM-155 unresolved SQLite caller reconciliation](axiom/AXIOM155_UNRESOLVED_SQLITE_CALLER_RECONCILIATION_2026-12-14.md) — searches 174 tracked Python files, corrects the JarvisMissionContractService caller finding and narrows the 27 remaining no-caller connection candidates.
- [AXIOM Session 155 — caller reconciliation handoff](axiom/sessions/AXIOM-155-2026-12-14.md) — records the correction, unresolved components and next evidence requirements.
- [AXIOM-155 machine-readable caller reconciliation](../config/wi_unresolved_sqlite_caller_reconciliation_2026-12-14.json) — bounded source-search results for the 27 unresolved connection candidates.
- [AXIOM-155 deferred caller-search regressions](../tests/test_data_estate_unresolved_sqlite_caller_reconciliation.py) — six static AST/source tests; authored, NOT_RUN.
- [AXIOM-156 writer and transaction attribution — batch 1](axiom/AXIOM156_WRITER_TRANSACTION_ATTRIBUTION_BATCH1_2026-12-14.md) — five core modules, 93 SQL-write tokens, 40 DDL, 88 transaction boundaries and external-effect phases; semantic inventory remains partial.
- [AXIOM Session 156 — batch 1 handoff](axiom/sessions/AXIOM-156-BATCH1-2026-12-14.md) — exact source SHAs, startup/migration writers, ledger boundaries and deferred tests.
- [AXIOM-156 machine-readable writer attribution](../config/wi_writer_transaction_attribution_batch1_2026-12-14.json) — candidate line arrays, false-positive classification, transaction summaries and cross-service findings.
- [AXIOM-156 deferred source-contract regressions](../tests/test_writer_transaction_attribution_batch1_contract.py) — nine static regressions; authored, NOT_RUN.
- [AXIOM-156 writer and transaction attribution — batch 2](axiom/AXIOM156_WRITER_TRANSACTION_ATTRIBUTION_BATCH2_2026-12-14.md) — ResourceBudgetLedger, EventLedger, encrypted artifact vault, financial recovery, runtime supervisors and Mission Control ingress; includes W01-F064 source mismatch.
- [AXIOM Session 156 — batch 2 handoff](axiom/sessions/AXIOM-156-BATCH2-2026-12-14.md) — exact-HEAD findings, cross-store risks and deferred work.
- [AXIOM-156 batch 2 machine-readable attribution](../config/wi_writer_transaction_attribution_batch2_2026-12-14.json) — candidate counts, source SHAs and semantic dispositions.
- [AXIOM-156 batch 2 deferred source regressions](../tests/test_writer_transaction_attribution_batch2_contract.py) — nine static tests, authored and NOT_RUN.
- [AXIOM-156 writer and transaction attribution — batch 3](axiom/AXIOM156_WRITER_TRANSACTION_ATTRIBUTION_BATCH3_2026-12-14.md) — ContextRegistry, ScheduleRegistry, AQIL authority attachment, Windows DPAPI, PDF temporary files and backup/task scripts; includes W01-F065.
- [AXIOM Session 156 — batch 3 handoff](axiom/sessions/AXIOM-156-BATCH3-2026-12-14.md) — exact source provenance, cross-store findings and deferred verification.
- [AXIOM-156 batch 3 machine-readable attribution](../config/wi_writer_transaction_attribution_batch3_2026-12-14.json) — candidate counts, source SHAs and semantic dispositions.
- [AXIOM-156 batch 3 deferred source regressions](../tests/test_writer_transaction_attribution_batch3_contract.py) — ten static tests, authored and NOT_RUN.
- [AXIOM-156 AQIL, Founder-Personal and provider governance — batch 4](axiom/AXIOM156_PROVIDER_AQIL_FOUNDER_GOVERNANCE_BATCH4_2026-12-14.md) — experiment/research/paper/risk gates, separate Founder store, external provider approval, GitHub reader and dormant model adapters; includes W01-F067.
- [AXIOM Session 156 — batch 4 handoff](axiom/sessions/AXIOM-156-BATCH4-2026-12-14.md) — provider activation status, source findings and deferred Owner decisions.
- [AXIOM-156 batch 4 machine-readable attribution](../config/wi_provider_aqil_founder_governance_attribution_batch4_2026-12-14.json) — candidate counts, source SHAs and semantic dispositions.
- [AXIOM-156 batch 4 deferred source regressions](../tests/test_provider_aqil_founder_governance_batch4_contract.py) — eleven static tests, authored and NOT_RUN.
- [AXIOM-157 W01-F067 final provider-session boundary](axiom/AXIOM157_W01_F067_FINAL_PROVIDER_SESSION_BOUNDARY_2026-12-15.md) — adds final live-session revalidation after context/manifest preparation and before model-adapter dispatch; runtime/concurrency certification remains pending.
- [AXIOM Session 157 handoff](axiom/sessions/AXIOM-157-2026-12-15.md) — source identities, deferred regressions, revocation semantics and continuation constraints.
- [AXIOM-157 provider-boundary static regressions](../tests/test_w01_f067_provider_boundary_contract.py) — three source-order/compensation checks, authored and NOT_RUN.
- [AXIOM-158 domain event-stream crosswalk](axiom/AXIOM158_DOMAIN_EVENT_STREAM_CROSSWALK_2026-12-15.md) — maps seven local event tables, two AQIL risk record tables, the WI-OPS and Founder-Personal EventLedgers, and the multi-store backup boundary.
- [AXIOM-159 SQLite schema/migration path inventory](axiom/AXIOM159_SQLITE_SCHEMA_MIGRATION_PATH_INVENTORY_2026-12-15.md) — records the exact Git tree/path inventory, limitations of existing AST scanners, partial historical migration coverage, and the next recursive DDL audit.
- [AXIOM-160 per-object SQLite DDL scanner extension](../scripts/wi_data_estate_writer_candidate_inventory.py) — extends the existing recursive scanner with per-object DDL identifiers, index/trigger target candidates, dynamic identifier status and PRAGMA user_version writes.
- [AXIOM-160 deferred DDL scanner regressions](../tests/test_data_estate_ddl_inventory.py) — three synthetic source contracts for multi-statement DDL, dynamic table identifiers and user_version read/write distinction; AUTHORED / NOT_RUN.
- [AXIOM-161 dynamic DDL candidate reconciliation](axiom/AXIOM161_DYNAMIC_DDL_CANDIDATE_RECONCILIATION_2026-12-15.md) — manually resolves all eight dynamic object-name candidates to finite source table sets and resolves Accounting's component-local schema version.
- [AXIOM-162 AQIL market-catalog event immutability](axiom/AXIOM162_AQIL_MARKET_CATALOG_EVENT_IMMUTABILITY_2026-12-15.md) — adds idempotent UPDATE/DELETE guards to `aqil_market_catalog_events` and a deferred append-only regression.
- [AXIOM Session 162 handoff](axiom/sessions/AXIOM-162-2026-12-15.md) — source/test blob provenance, finding disposition and deployed-database verification limit.
- [AXIOM-162 machine-readable remediation record](../config/wi_aqil_market_catalog_event_immutability_2026-12-15.json) — before/after blob provenance, trigger names, regression status and explicit non-execution constraints.
- [AXIOM-162 remediation schema](../config/schemas/wi_aqil_market_catalog_event_immutability.schema.json) — Draft 2020-12 schema for the source fix record.

- [AXIOM Session 161 handoff](axiom/sessions/AXIOM-161-2026-12-15.md) — finite table/action sets, source identities, unknown deployed-database state and required next work.
- [AXIOM-161 machine-readable dynamic DDL resolution](../config/wi_dynamic_ddl_candidate_reconciliation_2026-12-15.json) — eight DDL candidate resolutions plus the Accounting `user_version` source constant.
- [AXIOM-161 reconciliation schema](../config/schemas/wi_dynamic_ddl_candidate_reconciliation.schema.json) — Draft 2020-12 schema for the finite-target reconciliation.


- [AXIOM Session 159 handoff](axiom/sessions/AXIOM-159-2026-12-15.md) — exact source tree, scan boundaries, CI job conclusions, and DDL inventory continuation constraints.
- [AXIOM-159 machine-readable schema/migration inventory](../config/wi_sqlite_schema_migration_path_inventory_2026-12-15.json) — tree counts, migration-path search, scanner scope, exact-SHA CI status, and open findings.
- [AXIOM-159 inventory schema](../config/schemas/wi_sqlite_schema_migration_path_inventory.schema.json) — Draft 2020-12 schema for the structural migration-path record.

- [AXIOM Session 158 handoff](axiom/sessions/AXIOM-158-2026-12-15.md) — exact source snapshot, static findings, limits and next design order.
- [AXIOM-158 machine-readable event-stream crosswalk](../config/wi_domain_event_stream_crosswalk_2026-12-15.json) — compartment, event-table, ledger, trigger, transaction and backup provenance with source blob hashes.
- [AXIOM-158 crosswalk schema](../config/schemas/wi_domain_event_stream_crosswalk.schema.json) — Draft 2020-12 structure for the source-derived event crosswalk.

- [AXIOM-157 runtime revocation regression](../tests/test_runtime.py) — revocation injected after manifest construction, asserting no model call and compensation; authored and NOT_RUN.


