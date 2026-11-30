# WI — Consolidated Institutional Release

**Date:** 2026-11-30 (Europe/Athens)  
**Repository:** `Neopram/whetzy-intelligence`  
**Release branch:** `release/wi-single-release-2026-11-30`  
**Target:** `main`  
**Pinned starting point:** `d9b7c076606086d26bfb819629fb058b9ece387a`  
**Status:** CONSOLIDATION OPEN — NOT READY TO MERGE OR DEPLOY

## Purpose

Create one reviewed release candidate from the valid, non-superseded work currently distributed across open pull requests. Preserve source history and existing PRs as provenance. Do not merge directly into `main`, do not discard unmerged work, and do not describe the candidate as tested or operational until exact-SHA evidence exists.

This branch is the single integration lane. The final target is one release PR to `main`, followed by one controlled private deployment after every release gate passes.

## Integration inventory

### Product and security changes to reconcile

| Source PR | Scope | Integration disposition |
|---|---|---|
| #47 | Mission proposal idempotency, exact replay and provenance | Include after source and transaction-path review |
| #49 | Whetzy Mission Control read-boundary audit | Preserve findings and reconcile with #51 |
| #51 | FGT-invoked single-file Whetzy read route and fail-closed boundary | Include only after #49 review, credential and route-boundary review |
| #58 | FGT Founder Direct Line and structured JARVIS Mission Workbench | Include as the JARVIS integration base |
| #59 | Read-only mission lifecycle evidence projection | Include after rebasing/reconciling onto the current #58 content |
| #60 | Reject self-assessed independent reviewers | Include after verifying reviewer and assessor semantics |
| #61 | Verify coordination messages against EventLedger evidence | Include with #58 coordination changes reconciled |

### Audit, documentation and governance changes

| Source PR | Scope | Integration disposition |
|---|---|---|
| #48 | W0 and verification documentation reconciliation | Integrate current-main corrections, not stale snapshots |
| #52 | Adversarial Horas/trabajo and scorecard review | Preserve historical scorecard; adopt evidence-based state model |
| #53 | Model competence benchmark protocol | Preserve protocol; no model/provider activation |
| #54 | Model reconnaissance and defensive doctrine | Preserve reviewed security guidance |
| #55 | PHOENIX adaptive audit programme and handoff | Preserve audit programme and findings; reconcile duplicate index entries |
| #56 | NÉMESIS Headquarters control audit | Preserve inventory and findings; source wiring is not E2E proof |

### Explicit exclusions / special handling

- PR #10 is a historical 62-commit stack with an old base. Do not merge it wholesale; inspect for unique changes not already integrated.
- Closed/superseded PRs #50 and #57 are provenance only unless a unique, still-valid change is demonstrated.
- PR #59 must be reconciled with current PR #58; its previous base is behind/diverged.
- PRs #47, #48, #49, #51, #52, #60 and #61 overlap on `Horas/trabajo.md`; merge the content into one coherent work record without losing dated evidence.
- PRs #48, #49, #52, #55, #58 and #59 overlap on `docs/INDEX.md`; deduplicate links and preserve the correct current authority.
- PRs #51, #58 and #59 overlap on Mission Control source/tests.
- PRs #58 and #61 overlap on coordination source/tests.
- PRs #58 and #59 overlap on Headquarters UI and mission-control tests.
- PRs #48 and #58 overlap on the local verification runbook.
- PRs #48 and #51 overlap on the Whetzy boundary audit/runbook material.

## Required integration order

1. Reconfirm current `main` and every source PR head SHA before each import.
2. Establish the #47 mission-dispatch baseline and review its exact replay invariants.
3. Reconcile #58 JARVIS/coordination and #61 message-integrity changes into one coherent implementation.
4. Reconcile #60 reviewer self-assessment protection with #59 lifecycle acceptance projection; preserve the distinction between the reviewer and the evaluator who assessed the reviewer.
5. Rebase and integrate #59 on the resulting current JARVIS branch; do not merge its stale base as-is.
6. Reconcile #49/#51 Whetzy read-only boundary, source route, credential controls and negative paths.
7. Integrate the #48/#52/#55/#56 documentation and audit evidence, deduplicating shared documentation.
8. Inspect #53/#54 and retain their protocols without enabling providers or external services.
9. Produce a final changed-file inventory, dependency map, migration review, security review and evidence manifest.
10. Freeze one exact candidate SHA and run the complete verification sequence. Any code change after verification invalidates the result and requires a rerun.

## Non-negotiable release gates

- Clean checkout and exact candidate SHA recorded.
- Python, configuration, migration, concurrency, frontend and full unit/integration suites executed with commands, outputs and exit codes retained.
- Browser E2E implemented and executed; a core-only pass is not a full release pass.
- Security and authorization review completed for Founder, Owner, Agent, anonymous and cross-compartment paths.
- Mission dispatch/recovery, coordination tamper resistance, independent review, lifecycle projection and Whetzy read-only paths verified with before/after state assertions.
- Backup and restore tested; EventLedger chain verified after restore.
- Windows bootstrap and private access path executed on the intended host, or a separately approved private cloud target is provisioned.
- Deployment secrets, durable storage, private ingress, monitoring, smoke tests and rollback are evidenced.
- Runtime workers, agent principals, model providers, wallets, finance execution, payments and publication remain disabled unless separately approved and independently gated.

## Verification truth at branch creation

- Starting `main` SHA: `d9b7c076606086d26bfb819629fb058b9ece387a`.
- Source PR tests are authored but not demonstrated as executed.
- Recent Actions workflows for #58/#60/#61 completed in failure with empty job step arrays; no test assertion result can be inferred.
- PR #59 had no workflow run observed for its current head.
- Browser E2E harness is not configured in the inspected candidate documentation.
- No production deployment is claimed.
- This consolidation record itself is documentation, not evidence that the source PRs have been integrated.

## Safety and change policy

- `main` remains untouched throughout consolidation.
- Keep this PR Draft until source integration, conflict reconciliation, exact-SHA verification, independent review and deployment readiness are complete.
- Do not close source PRs until their unique content has been accounted for in this candidate and the final source-to-release mapping is recorded.
- Do not activate external providers, connect Whetzy credentials, start agents/workers, enable wallet/financial/payment execution, publish externally or deploy as part of code consolidation.


## Integration checkpoint — 2026-11-30 16:12 Europe/Athens

**Current release branch HEAD at checkpoint:** `0bfa4eca415aea32c1cdb1e143a0bcdae36099cf`  
**Main remains:** `d9b7c076606086d26bfb819629fb058b9ece387a` (unchanged)  
**Canonical release PR:** #62 — OPEN / DRAFT / NOT READY TO MERGE.

### Source content now represented in this branch

| Source PR | Disposition in release branch |
|---|---|
| #47 | Mission proposal/dispatch idempotency code, bridge docs, tests and Hours record manually imported |
| #48 | Exact-main snapshot, README, W0 corrections, CI trigger semantics, Hours record and runbook reconciliation included; local runbook already matched #58 |
| #49 | Historical Whetzy source-read boundary report, index entry and Hours record included; marked as superseded by #51 route implementation |
| #51 | FGT-only single-file source-read route, Whetzy gateway/reader, RuntimeHost opt-in, DPAPI, Windows scripts, config, docs and gateway/reader/DPAPI/HTTP tests reconciled into the #58/#59 code |
| #52 | Adversarial Horas scorecard report, JSON snapshot, index and Hours record included; no global completion percentage adopted |
| #53 | Model competence benchmark config, protocol, test and Hours record included |
| #54 | Model threat register, provider reconnaissance/defense docs, test and Hours record included |
| #55 | PHOENIX baseline/config, adaptive programme, W0–W4 findings, handoff and document authority ledger included |
| #56 | NÉMESIS charter, Headquarters control audit and machine-readable inventory included |
| #58 | Successfully merged into release branch; FGT Direct Line and structured Mission Workbench |
| #59 | Successfully merged into release branch after #58; read-only mission lifecycle projection |
| #60 | Successfully merged into release branch; reviewer self-assessment guard |
| #61 | Coordination digest/EventLedger integrity changes and tamper tests manually reconciled with #58 JARVIS coordination implementation |

PR #10 remains deliberately excluded pending separate ancestry and unique-change review. Closed/superseded #50 and #57 remain provenance only.

### Manual conflict reconciliations performed

- `Horas/trabajo.md` is an append-preserving combination of the main baseline and the dated #60, #47, #61, #51, #49, #48, #52, #53 and #54 entries.
- `src/wi/coordination.py` combines #58's virtual FGT-only JARVIS recipient with #61's digest and send-event verification for inbox/thread/idempotent replay.
- `src/wi/mission_control.py` combines #58/#59 saved-plan routes and lifecycle projection with #51's exact FGT-only Whetzy source-read route and explicit RuntimeHost/App opt-in.
- `tests/test_coordination.py` preserves JARVIS tests and adds the #61 tamper regressions.
- `tests/test_mission_control.py` preserves #58/#59 integration coverage and adds #51's bootstrap and Owner source-read tests.
- `docs/WI_W0_LIVE_MAIN_RECONCILIATION_2026-11-30.md` combines #48's exact-main correction with #51's FGT source-read implementation boundary.
- `docs/WI_WHETZY_BOUNDARY_CONNECTOR_AUDIT_BATCH_08.md` preserves the earlier findings and records the later source-level Whetzy route implementation.

### Remaining release blockers

1. Run syntax, configuration, migration, unit/integration and concurrency verification against one clean exact candidate SHA; retain report, environment and exit code.
2. Implement and execute browser E2E; source listeners and test authorship are not behavioral proof.
3. Independently review the full authorization surface, especially FGT/Owner distinctions, coordination evidence, JARVIS dispatch, Whetzy source-read scope and failure/revocation paths.
4. Execute Windows bootstrap or provision an explicitly approved private host; configure Owner secrets and private ingress.
5. Exercise backup/restore, EventLedger verification, startup/shutdown and post-deployment smoke/rollback.
6. Keep RuntimeHost, workers, principals, model providers, Whetzy external credentials, wallets, finance execution, payments and publication disabled until separate gates are approved.

**Truth boundary:** tests remain AUTHORED / NOT EXECUTED. No exact-SHA PASS, browser E2E, migration/recovery PASS, real Whetzy connection/read, runtime activation or deployment is claimed.


### Historical PR #10 review — excluded as a stale implementation stack

PR #10 (`feature/agent-runtime-execution-kernel`) was reviewed rather than imported wholesale:

- It contains 62 commits, is 26 commits behind current `main`, and its recorded base is the older `bb51d49097b9f0c00734f32b4b05570a9b5349ec`.
- Its current comparison lists 26 changed paths. Every listed path already exists in current `main`; no unique new path was identified.
- The seven primary source files inspected (`runtime.py`, `owner_auth.py`, `providers.py`, `reconciliation.py`, `scheduler.py`, `missions.py`, `policy.py`) all contain the PR #10 function names in the current-main implementation, except the old private `PolicyEngine._record` helper, which no longer exists as a method in the newer transactional policy implementation. Current-main versions are materially larger and have additional APIs/guards.
- Test-name comparison: all PR #10 tests from runtime, scheduler, providers, reconciliation and missions are present by name in current main. Three older test names do not have a direct name match in the current suites:
  - `test_r3_requires_exact_action_approval`
  - `test_tampered_unknown_and_wrong_audience_tokens_are_rejected`
  - `test_health_reports_read_only_runtime_state`
- These three legacy assertions remain a **coverage review backlog**. They were not copied blindly because the PR #10 fixtures and implementation predate the later Owner/runtime/policy contracts. Their intent must be mapped to current test contracts before adding new regressions.

**Disposition:** PR #10 is superseded as an implementation branch and is not included in the release candidate. This is not a claim that every historical test intent has been independently re-proven. Its source history remains available in the closed PR; no old source file was copied over current main or the release branch.


## Approved WI expansion planning baseline — 2026-11-30

The WI-specific expansion inventory has been reconciled into [WI Approved Expansion Register and Master Crosswalk](WI_EXPANSION_PROPOSAL_REGISTER_AND_MASTER_CROSSWALK_2026-11-30.md), with supporting references in `docs/ROADMAP.md`, the WI-AOS reconciliation/roadmap, WI 3.0, GDI, the global capability matrix and the expansion portfolio.

This is a documentation/planning update only. It does not change release acceptance criteria, add a release scope waiver, close a wave/package, or authorize merge/deployment/provider/runtime/financial activation. The register explicitly corrects WI 3.0 to six stages/24 work packages and GDI to 20 domains/11 work packages. Canonical phases 00–20, AOS-0–11 and WI 3.0 A–F retain separate denominators.
