# PromptOps Git Inspector & Evaluation — Run 001

**Date:** 2026-12-18  
**Branch:** `promptops/git-inspector-and-evaluator-2026-12-18`  
**Parent:** PR #70, branch `promptops/trusted-host-adapter-2026-12-18`, base SHA `69780233c1398c671e74a01239c42850e6703292`  
**Status:** IMPLEMENTED / STATIC_CI_PASS / FOCUSED_TESTS_59_OF_59_PASS / INDEPENDENT_SECURITY_REVIEW_REQUIRED

## Objective

Complete the bounded next increment: immutable Git source capture, RuntimeHost composition, independent reviewer-bound deterministic prompt evaluation and focused regression coverage.

## Changes

- Added `TrustedGitRepositoryInspector` with origin/repository validation, full HEAD and clean-worktree checks, OS sidecar lock, exact Git tree-mode validation (regular files only; symlinks/submodules denied), immutable `git cat-file blob` reads, 256 KiB per-file / 1 MiB total limits, no-lazy-fetch mode and observation revalidation.
- Authorized every requested path against the host allowlist before any blob read; updated snapshot construction to consume byte content from exact committed Git blobs rather than mutable worktree files.
- Connected PromptOps registry, inspector, Owner host adapter and evaluator to the private RuntimeHost composition. No HTTP route or agent tool was added.
- Added a code-owned default source allowlist.
- Reused `OwnerGrantedReviewerAuthority` for profile-mapped TECHNICAL/SECURITY and exact-prompt-scope reviewer grants. Metadata-only reviewer preflight precedes full proposal retrieval; reviewer session/grant is verified again in the evaluation write transaction. Protected classes require SECURITY profiles.
- Added immutable hashed evaluation report persistence and lookup verification to PromptOpsRegistry.
- Added four deterministic static evaluation profiles; missing pinned base yields BLOCKED.
- Updated governance policy/schema to state `IMPLEMENTED_STATIC_ONLY` for the evaluator.
- Added 59 focused PromptOps regression cases across registry (23), Owner host (10), Git inspector (15) and evaluator (11), plus a bounded PromptOps-only CI job separate from the global final suite.
- Expanded the AST gate to audit host, inspector, evaluator, runtime wiring and policy declaration.

## Explicit non-goals

No new reviewer grants, HTTP endpoint, default tool exposure, model/provider evaluation, golden-set execution, live task execution, automatic proposal generation, repair loop, Owner approval, prompt activation/rollback, automatic context polling, mid-run prompt replacement, deployment, merge or changes to `main`.

## Verification boundary

- Exact verified HEAD: `378cd6c9fb7147549780352be1e5379b0ffa9302`.
- GitHub Actions run [50329980397](https://github.com/Neopram/whetzy-intelligence/actions/runs/50329980397): **SUCCESS** on the exact HEAD.
- Static source/schema/governance audit: **PASS**.
- Private control-plane Docker image build: **PASS** (build only; not run or published).
- Focused PromptOps regression suite: **59/59 PASS** (`Ran 59 tests in 4.433s`). No SQLite `ResourceWarning` was observed in this run.
- Owner-authorized final execution gate: **SKIPPED**; global final behavioural/E2E suite: **SKIPPED**.
- Independent security review: **REQUIRED**.
- No production credentials, paid providers, data sources or side effects were enabled.
