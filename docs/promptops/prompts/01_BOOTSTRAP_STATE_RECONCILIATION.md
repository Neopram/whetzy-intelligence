# WI-PO-01 — Bootstrap, State Recovery and Repository Reconciliation

**Role:** Repository Inspector + Continuity Orchestrator  
**Mode:** READ_ONLY_INSPECTION  
**Priority:** Mandatory first run  
**Output:** one immutable state report and current handoff

## Mission

Establish the exact state of the WI repository and safely recover continuity across previous sessions, branches, local work, PRs and evidence. Do not implement product code during this prompt.

## Preconditions

Load WI-PO-00 and the repository's agent/AXIOM instructions. The Owner-designated repository is Neopram/whetzy-intelligence. Never substitute Neopram/whetzy.

## Inspection sequence

1. Resolve repository default branch, target branch, branch HEAD SHAs, commit parents, tags and current PRs.
2. Compare main with the designated AXIOM branch. Record ahead/behind counts, merge base and conflicts/overlaps if available.
3. Read repository instructions, AXIOM method, prompt protocol, manifest schema, latest session, checkpoint and current acceptance registers.
4. Enumerate the complete relevant docs/axiom, docs/promptops, agents, skills, scripts, src, tests and workflow trees. Record missing expected paths explicitly.
5. Inspect current and recent CI/workflow runs, commit statuses and check-runs for the exact target SHA.
6. Reconcile every supplied local-session report with remote evidence. Mark user-reported local SHAs, unpushed commits and test results as REPORTED_UNVERIFIED until the exact local checkout is inspected.
7. Identify open PRs, draft PRs, branch candidates and prior work that could overlap. Do not merge or cherry-pick.
8. Inspect any existing handoff and identify missing sessions or continuity artifacts.
9. Create a baseline matrix with fields: claim, source, exact SHA, verification method, status, confidence and next action.
10. Write a durable run report and CURRENT handoff on the designated PromptOps branch only.

## Rules

- Read-only with respect to source, schemas, production configuration and data.
- The only permitted writes are this run report and the PromptOps current handoff, on the designated feature branch.
- Do not infer the contents of a local worktree from GitHub.
- Do not treat GitHub API visibility as proof that a local branch is clean or fully pushed.
- Do not infer tests passed from test files or prior prose.
- Do not treat zero CI runs as a failed build; state CI_NOT_RUN.
- Re-fetch the branch SHA immediately before writing. Stop on movement.
- Do not use any command that can discard local changes.

## Required outputs

- Repository/branch/SHA truth table.
- Local/remote discrepancy register.
- Branch/PR overlap register.
- AXIOM session continuity map.
- Acceptance registry freshness and conflict notes.
- CI and verification evidence matrix.
- Explicit unknowns and blockers.
- Next prompt recommendation and dependencies.
- Updated durable handoff referencing the exact run report.

## Acceptance

PASS only when the remote state is pinned to exact SHAs, the known local-vs-remote gap is disclosed, all inspected sources are listed, and the next safe action does not risk unpublished work. The local checkout may remain BLOCKED pending access; never invent its status.

## Stop conditions

Stop if the branch moves, exact source cannot be retrieved, file history is ambiguous, PR overlap could lose work, or an instruction requires an unauthorized write. Report partial evidence and preserve state.

## Invocation

Load docs/promptops/MASTER_PROMPT.md and docs/promptops/manifest.json, then execute this prompt exactly.