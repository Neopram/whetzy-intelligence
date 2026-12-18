# Handoff — PromptOps Git Inspector & Evaluation 001

## Pinned baseline

- Repository: `Neopram/whetzy-intelligence`
- Parent PR: [#70](https://github.com/Neopram/whetzy-intelligence/pull/70)
- Parent branch: `promptops/trusted-host-adapter-2026-12-18`
- Parent HEAD at branch creation: `69780233c1398c671e74a01239c42850e6703292`
- Current branch: `promptops/git-inspector-and-evaluator-2026-12-18`
- PR: pending creation; must remain Draft and target the parent branch.

## Delivered surface

- `src/wi/promptops_git.py`: read-only exact-HEAD Git inspector with sidecar locking and immutable blob reads.
- `src/wi/promptops_host.py`: authenticated adapter consumes Git blob bytes and revalidates the observation.
- `src/wi/promptops_governance.py`: pinned-base resolver, reviewer-bound transactional evaluation records and hashed report storage.
- `src/wi/promptops_evaluation.py`: deterministic static evaluator with four registered profiles.
- `src/wi/runtime_host.py`: private in-process PromptOps composition.
- Focused regression tests: 56 total — 23 registry, 10 Owner host, 13 Git inspector and 10 evaluation cases; authored, pending exact-head execution.
- `scripts/validate_promptops_host.py`: expanded AST boundary validator.
- `.github/workflows/ci.yml`: bounded PromptOps focused-test job, separate from the global final gate.

## Remaining acceptance work

1. Inspect exact-head CI and focused behavioral job result.
2. Independently review Git origin parsing, checkout-lock coordination, immutable blob pinning, report canonicalization, reviewer scope and RuntimeHost non-exposure.
3. Confirm deployment host path/permissions and configure any reviewer grants only through a separate explicit Owner action.
4. Add model-based/golden-set evaluation only as a separate profile with its own datasets, data minimization, budgets and authorization.

Do not expose direct registry methods, create reviewer grants, enable agent tools, publish a route, approve or activate prompts, merge parent PRs, deploy or change `main` within this handoff. No live prompt evolution is enabled.
