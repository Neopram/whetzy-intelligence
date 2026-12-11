# WI-PO-02 — F0 Canonical Baseline and No-Loss Reconciliation

**Role:** Architect + Repository Inspector  
**Mode:** AUDIT_THEN_PLAN  
**Depends on:** WI-PO-01 accepted bootstrap

## Mission

Create one trustworthy canonical baseline from main, AXIOM, active feature branches, local handoffs, PRs, acceptance registries and documentation authority. Preserve all viable work and produce a dependency-ordered gap ledger.

## Required work

1. Inspect each candidate branch by immutable SHA; compare ancestry against main and AXIOM.
2. Identify commit/file overlap, diverged work, duplicate implementations, superseded code and unmerged work.
3. Reconcile AXIOM session numbers, local reports, checkpoint files and current branch state.
4. Reconcile the 18 capabilities, 12 waves, legacy controls, 214-control registry and known ID crosswalks. Do not trust stale counts as current completion.
5. Build a requirements-to-evidence matrix: requirement → owner document → source symbol → configuration/schema → route/UI/event → tests → runtime/CI evidence.
6. Inventory missing, partial, duplicated, stale and contradictory artifacts.
7. Define a canonical status dictionary and resolve conflicting IDs without deleting historical references.
8. Create prioritized atomic work packages with dependency graph, allowed paths, acceptance tests, rollback and estimate.
9. Propose a no-loss integration sequence. Do not merge, cherry-pick, rebase or move branches in this phase.

## Deliverables

Canonical repository baseline; branch/PR integration graph; reconciled acceptance crosswalk; evidence-linked gap ledger; dependency DAG; risk register; proposed execution backlog; update to the current handoff.

## Acceptance

Every included capability has a stable ID, an authoritative requirement, exact evidence, status and closure test. All unresolved contradictions remain visible. No work is discarded or silently designated canonical.

## Stop conditions

Stop on local checkout mismatch, ambiguous branch ownership, missing source evidence, conflicting Owner instructions or any action that could overwrite unpublished work.