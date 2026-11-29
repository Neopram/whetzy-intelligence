# WI Reality Gap, Conflict and Evidence Register

**Snapshot:** 2026-11-26  
**Status:** open audit register; no implementation acceptance is granted.  
**Related inventory:** [WI Codebase and Documentation Reality Inventory](WI_CODEBASE_AND_DOCUMENTATION_REALITY_INVENTORY_2026-11-26.md).

This file archives differences between code, documents, branches and acceptance systems so they are not lost or silently reconciled.

## 1. Executive reality

| Evidence source | Observed state | What it does not prove |
|---|---|---|
| Current `main` | 223 tree entries; 32 `src/wi` files; 32 tests; 68 docs | That the larger PR #14 implementation is integrated |
| PR #14 head | 512 tree entries; 135 `src/wi` files; 142 tests; 126 docs | That the branch is merged, tests pass or services run |
| PR #20 head | 226 tree entries; 18 capability registry; 0 accepted | That the capability implementation is present in the branch |
| PR #14 old acceptance registry | 205 controls: 3 PASS, 130 IN_PROGRESS, 72 NOT_STARTED | That three whole waves/capabilities are production-ready |
| W10 implementation log | W10.1–W10.8 describe code foundations | That those packages are independently tested or accepted |
| PR #20 description | Tests authored/updated but NOT EXECUTED | That local verification passed |

## 2. Branch and integration discrepancies

### GAP-001 — PR #20 is not the current main tree

- PR #20 head: `7977412a1ddf4e96fea48ff9f205f5a9598a6889`.
- PR #20 base SHA recorded in its metadata: `3390553a993cfed5b0e81482a9c477b0021bdc23`.
- Current main: `bb51d49097b9f0c00734f32b4b05570a9b5349ec`.
- Four current-main paths are absent from #20: old acceptance JSON, old continuation plan, institutional governance integration doc and `src/wi/institutional_governance.py`.
- Seven paths are added on #20, including the new master transformation doc, new 18-capability acceptance registry, local verification runner and its test.

**Required resolution:** compare current main and #20 at file/diff level; preserve unique current-main work; reconcile the old and new acceptance systems; then update the candidate branch by a non-destructive, reviewable integration. Do not merge automatically.

### GAP-002 — PR #14 is a large, separate implementation lineage

- PR #14 head: `04554478208b1ef76ea1ebb338fae092082c4ae6`.
- It is based on the PR #13 lineage, not directly on the current main head.
- Its tree has 289 more paths than current main: 103 additional source paths, 110 tests, 58 docs, 14 config files, two scripts, one UI file and one environment example.
- A commit comparison against current main reports divergence and a large historical commit count; that history count must not be treated as a count of remaining tasks.
- PR #14 remains open and Draft.

**Required resolution:** inspect the stacked PR chain #10–#14 and each diff, identify shared ancestry, unique code, duplicate code and conflicts; produce a no-loss integration graph. No rebase/merge/force-push until explicitly authorized.

### GAP-003 — Other implementation branches are omitted from PR #14

PR #8, #15, #16, #17 and #18 contain separate code/docs/tests. In particular, model orchestration, agent economy and token launch agent functionality are not automatically present in PR #14. Each requires a separate integration assessment. PR #8 was reported non-mergeable; #15 was reported non-mergeable in the refreshed PR metadata. Do not infer branch health from a previous snapshot.

## 3. Acceptance-system mismatch

### GAP-004 — Two registries count different things

**PR #14 legacy registry:** `config/master_continuation_acceptance.json` contains 205 controls:
- PASS: 3
- IN_PROGRESS: 130
- NOT_STARTED: 72

Breakdown:
- G0: 14 (3 PASS, 5 IN_PROGRESS, 6 NOT_STARTED)
- G1: 13 (13 IN_PROGRESS)
- G2: 15 (14 IN_PROGRESS, 1 NOT_STARTED)
- G3: 14 (13 IN_PROGRESS, 1 NOT_STARTED)
- G4: 12 (2 IN_PROGRESS, 10 NOT_STARTED)
- G5: 13 (13 NOT_STARTED)
- G6: 22 (9 IN_PROGRESS, 13 NOT_STARTED)
- G7: 15 (6 IN_PROGRESS, 9 NOT_STARTED)
- G8: 14 (8 IN_PROGRESS, 6 NOT_STARTED)
- G9: 11 (1 IN_PROGRESS, 10 NOT_STARTED)
- G11: 3 (3 NOT_STARTED)
- W3: 20 (20 IN_PROGRESS)
- W4: 10 (10 IN_PROGRESS)
- W8: 9 (9 IN_PROGRESS)
- W9: 10 (10 IN_PROGRESS)
- W10: 10 (10 IN_PROGRESS)

**PR #20 transformation registry:** 18 capabilities:
- IN_PROGRESS: 16
- NOT_STARTED: 1
- BLOCKED: 1
- VERIFIED/accepted: 0

It also tracks 12 waves: 11 IN_PROGRESS and W11 BLOCKED.

The 205-control registry uses G0–G9/G11 and additional W3/W4/W8/W9/W10 control families. It is not a one-to-one representation of the 18 CAP domains or the W0–W11 waves. A PASS on a narrow inventory/diagnostic control is not acceptance of a capability.

**Required resolution:** create a canonical crosswalk table mapping every legacy control to one or more CAP IDs, W-wave IDs, module paths and tests. Preserve unmapped controls. Do not discard the 205-control history or inflate 18-capability acceptance using old PASS labels.

### GAP-005 — Scope closure is not implementation acceptance

W1–W9 scope-closure documents state that their scope is closed for sequencing. They also state that controls remain IN_PROGRESS, independent acceptance is pending, or real external operation is absent. Treat these as planning/sequence closures only. A wave exit requires implementation, integration, executed tests, evidence, risk closure and runbook.

### GAP-006 — Status vocabulary is inconsistent

Legacy controls use PASS / IN_PROGRESS / NOT_STARTED. The 18-capability registry uses NOT_STARTED / IN_PROGRESS / IMPLEMENTED / TESTED / VERIFIED / BLOCKED / APPROVAL_REQUIRED / PRODUCTION_READY. The master plan also uses language such as accepted and production-ready. Normalize the vocabulary and define explicit transition rules; retain historical states as historical evidence.

## 4. W10-specific contradictions and reality boundaries

### GAP-007 — W10 plan header contradicts its implementation log

The W10 plan begins with **Status: PLANNED — implementation not started**, yet the same document includes implementation logs for W10.1 through W10.8 describing code added on 2026-11-25. This header is stale and must be replaced with a derived roll-up, not used as the current status.

### GAP-008 — W10.1–W10.8 are foundations, not accepted capabilities

The logs explicitly retain outstanding items:
- W10.1: retention/export/deletion, HTTP/cross-process privacy tests and independent review remain open.
- W10.2: encrypted provider is fail-closed; export, deletion, backup/restore and privacy review remain open.
- W10.3: source format adapters, derived-dependency validation, independent reconciliation and backup/restore remain open.
- W10.4: descriptive Decimal analytics exist; valuation/FX and independent model-risk review are not established.
- W10.5: catalog metadata exists, but no provider rights are verified and no market data is ingested.
- W10.6: preregistration exists, but experiments are not executable.
- W10.7: reproducible run plans exist, but no backtest has executed; data rights and holdout gates block execution.
- W10.8: paper ledger exists, but independent accounting/replay/concurrency review and test execution remain open.
- W10.9–W10.10 must be inspected against actual source and routes; their presence in a plan or log does not prove full readiness.

### GAP-009 — External data and execution are intentionally disabled

Do not classify the following as bugs merely because they are disabled: paid data, bank/broker/exchange/wallet connections, custody, signing, live orders, transfers, token issuance, public publication, customer outreach and production deployment. They are safe disabled capabilities until separate Owner/legal/security gates are approved. The internal code must still implement fail-closed controls and prove those denials.

## 5. Runtime and code-level findings from targeted source inspection

The inspected PR #14 modules show substantial real foundations, including authenticated session authority, durable task scheduling, authenticated owner sessions, policy grants, Mission Control endpoints, event ledger, accounting, commercial orders, token readiness, Whetzy read gateway and W10 paper/research foundations.

Specific boundaries visible in code:
- Scheduler leases and records tasks; it is not itself the model/tool execution engine.
- Runtime has execution and review entry points; host wiring and configured provider availability must be verified separately.
- Policy rejects legacy unauthenticated string-only grants/approvals.
- Founder personal data intake is owner-only and encryption-provider gated; fail-closed behavior must be tested.
- AQIL run preparation does not equal an executed backtest.
- Paper portfolio does not equal live trading or verified market data.
- Commercial order/payment code does not prove live provider webhook, settlement or fulfillment integration.
- Double-entry book methods do not prove certified accounting, tax compliance or bank reconciliation.
- Token readiness records do not mean a token has been issued or approved.
- Whetzy gateway read grants do not authorize write access.

## 6. Documentation conflicts to reconcile

1. Ten-wave/ten-leap roadmaps versus the 12-wave W0–W11 master transformation.
2. Legacy `MASTER_CONTINUATION_EXECUTION_PROGRAM.md` versus `WI_2_0_MASTER_TRANSFORMATION.md`.
3. PR #19 wave registry versus PR #20 acceptance registry. PR #19 reverses the dependency order of financial operations and token readiness; canonical dependency-safe order is W8 Financial Operations then W9 Token Readiness.
4. 205 legacy controls versus 18 capability domains; require a lossless crosswalk.
5. W10 plan header versus its later W10.1–W10.8 logs.
6. Historical SHA references in audit docs versus current branch heads; all evidence must be pinned to exact SHAs.
7. UI/profile/office descriptions versus runtime presence events; a configured agent/avatar/desk must never be shown as an executing agent without fresh runtime evidence.
8. Whetzy integration documents/configs versus the explicit boundary that the Whetzy repository and production system are out of scope and initial access is read-only.

## 7. Priority order for resolving the register

- P0: baseline/branch/PR ancestry and no-loss integration map.
- P0: acceptance registry crosswalk and canonical status vocabulary.
- P0: identity, authorization, compartment isolation, revocation and kill-switch enforcement.
- P1: runtime/scheduler/worker/provider wiring and Mission Control truthfulness.
- P1: persistence, ledger, migrations, replay and recovery.
- P1: JARVIS, memory, academy, opportunity and business workflows.
- P1: commerce, accounting, finance, token readiness and capital research.
- P2: UI polish, avatar/office interactions, advanced autonomy and expansion features.
- P3: external provider activation, paid resources, legal issuance, live financial actions and production deployment; remain gated pending explicit approvals.

## 8. Closure rule for this register

A gap is resolved only when:
1. the target code/doc path is identified;
2. the exact branch/commit is recorded;
3. a change or explicit no-change decision is documented;
4. relevant tests have actually run;
5. evidence is linked;
6. an independent reviewer checks high-risk work;
7. the acceptance registry and this register are updated together.

No gap is considered resolved by a status label, a prompt completion message or a document-only implementation claim.
