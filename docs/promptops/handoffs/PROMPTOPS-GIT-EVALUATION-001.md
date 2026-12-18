# Handoff — PromptOps Git Inspector & Evaluation 001

## Pinned baseline

- Repository: `Neopram/whetzy-intelligence`
- Parent PR: [#70](https://github.com/Neopram/whetzy-intelligence/pull/70)
- Parent branch: `promptops/trusted-host-adapter-2026-12-18`
- Parent HEAD at branch creation: `69780233c1398c671e74a01239c42850e6703292`
- Current branch: `promptops/git-inspector-and-evaluator-2026-12-18`
- Current PR: [#72](https://github.com/Neopram/whetzy-intelligence/pull/72), OPEN / DRAFT / unmerged.
- Current PR head: `378cd6c9fb7147549780352be1e5379b0ffa9302`.
- Parent branch remains `promptops/trusted-host-adapter-2026-12-18` at `69780233c1398c671e74a01239c42850e6703292`.

## Delivered surface

- `src/wi/promptops_git.py`: read-only exact-HEAD Git inspector with sidecar locking, tree-mode checks, size limits, no-lazy-fetch and immutable blob reads.
- `src/wi/promptops_host.py`: authenticated adapter consumes Git blob bytes and revalidates the observation.
- `src/wi/promptops_governance.py`: pinned-base resolver, reviewer-bound transactional evaluation records and hashed report storage.
- `src/wi/promptops_evaluation.py`: deterministic static evaluator with four registered profiles, profile/category mapping and protected-prompt SECURITY gate.
- `src/wi/runtime_host.py`: private in-process PromptOps composition.
- Focused regression tests: 59 total — 23 registry, 10 Owner host, 15 Git inspector and 11 evaluation cases; **PASS 59/59 on exact HEAD**.
- `scripts/validate_promptops_host.py`: expanded AST boundary validator covering Docker checkout settings, allowlist-before-read, Git mode/size ordering, reviewer preflight order, exact class-bound base resolution and the 59-case test count.
- `.github/workflows/ci.yml`: bounded PromptOps focused-test job, separate from the global final gate.

## Verification evidence

- Exact HEAD: `378cd6c9fb7147549780352be1e5379b0ffa9302`.
- GitHub Actions [50329980397](https://github.com/Neopram/whetzy-intelligence/actions/runs/50329980397): **SUCCESS**.
- Static audit: PASS; private image build: PASS (build only); PromptOps focused subset: **59/59 PASS**.
- No SQLite `ResourceWarning` was observed in the latest focused run.
- Owner-authorized final gate and global WI behavioural/E2E suite: SKIPPED.

## Remaining acceptance work

1. Obtain independent security review of Git origin parsing, checkout-lock coordination, immutable blob pinning, report canonicalization, reviewer-scope enforcement and RuntimeHost non-exposure.
2. Confirm deployment host path/permissions and configure any reviewer grants only through a separate explicit Owner action.
3. Add model-based/golden-set evaluation only as a separate profile with its own datasets, data minimization, budgets and authorization.

Do not expose direct registry methods, create reviewer grants, enable agent tools, publish a route, approve or activate prompts, merge parent PRs, deploy or change `main` within this handoff. No live prompt evolution is enabled.
