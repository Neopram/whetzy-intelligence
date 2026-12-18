# PromptOps Git Inspector & Evaluation — Run 001

**Date:** 2026-12-18  
**Branch:** `promptops/git-inspector-and-evaluator-2026-12-18`  
**Parent:** PR #70, branch `promptops/trusted-host-adapter-2026-12-18`, base SHA `69780233c1398c671e74a01239c42850e6703292`  
**Status:** IMPLEMENTATION_AUTHORED / FOCUSED_TESTS_PENDING / INDEPENDENT_REVIEW_REQUIRED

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
- Added 57 focused PromptOps regression cases across registry (23), Owner host (10), Git inspector (13) and evaluator (11), plus a bounded PromptOps-only CI job separate from the global final suite.
- Expanded the AST gate to audit host, inspector, evaluator, runtime wiring and policy declaration.

## Explicit non-goals

No new reviewer grants, HTTP endpoint, default tool exposure, model/provider evaluation, golden-set execution, live task execution, automatic proposal generation, repair loop, Owner approval, prompt activation/rollback, automatic context polling, mid-run prompt replacement, deployment, merge or changes to `main`.

## Verification boundary

- Focused behavioral tests: 57 AUTHORED; exact-HEAD CI pending.
- Global final behavioral suite: remains gated and is not part of this bounded subset.
- Independent security review: REQUIRED.
- No production credentials, paid providers, data sources or side effects were enabled.
