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
