# PromptOps Trusted Host Adapter — v2

**Status:** IMPLEMENTED / FOCUSED_TESTS_PENDING / INDEPENDENT_SECURITY_REVIEW_REQUIRED  
**Date:** 2026-12-18  
**Scope:** Owner-authenticated run-boundary snapshots and immutable bundle/proposal persistence.

## RuntimeHost composition

`build_runtime_host()` composes `PromptOpsRegistry`, `TrustedGitRepositoryInspector`, `PromptOpsHostAdapter` and `PromptOpsEvaluationRunner` into its private in-process registry when the canonical FGT Owner authority and runtime reviewer authority are available. These are not HTTP routes or default agent tools. The public RuntimeHost status projection remains an allowlisted DTO; the private host registry must never be serialized or exposed to agents.

## Trusted Git provenance

`TrustedGitRepositoryInspector` is a concrete read-only Git implementation fixed to `Neopram/whetzy-intelligence`. It validates the configured checkout root, origin URL, attached branch and full 40-character HEAD, and reports dirty worktrees as non-clean.

A capture holds an OS sidecar lock in the Git metadata directory (POSIX `flock`, Windows `msvcrt.locking`). Source bytes are read with `git cat-file blob <observed-head>:<path>`, so hashes bind to immutable commit objects rather than a mutable worktree. The adapter re-inspects branch, HEAD and cleanliness before persisting the snapshot. Inspection failures and observed drift fail closed.

Git commands are local and read-only; the inspector never fetches, checks out, writes refs, modifies the index or calls a provider. Commands use bounded subprocess timeouts, disabled interactive prompts and `shell=False`.

The lock is advisory: another process that ignores the sidecar lock can still mutate refs/index/worktree. Committed content remains pinned to the observed immutable commit object, and the adapter verifies the checkout observation again before persistence. Host integrity and correct lock-file permissions remain operational requirements.

## Source allowlist

The host adapter provides a code-owned default allowlist for WI repository instructions and PromptOps policy/master/suite material. Request data may select only from that list. A request, agent or prompt cannot add source paths.

The snapshot path validator rejects traversal, symlinks, selected secret/private directories, non-UTF-8 content, oversized sources and common credential patterns. Secret detection is heuristic, not complete DLP. Never add credentials, private data, runtime databases or unreviewed uploads to the allowlist.

## Identity and transaction boundary

The adapter accepts an Owner session, never a caller-provided actor identity. It derives the audit actor from the verified session, and the registry verifies that token again after `BEGIN IMMEDIATE` on the exact SQLite connection used for the PromptOps record and EventLedger event. Owner sessions, registry and ledger must share one canonical SQLite file.

The lower-level registry APIs still permit explicit internal attribution-only use when no authentication arguments are supplied. These are not authorization boundaries. API/agent callers must never receive direct access to registry write methods.

## Exposed operations and disabled capabilities

The Owner adapter exposes only `capture_context`, `pin_effective_bundle` and `submit_change_proposal`. It has no reviewer-grant creation, evaluation, approval, activation, rollback, automatic polling, mid-run replacement, tool execution, agent dispatch or public HTTP route.

Reviewer grants remain governed by the existing Owner-controlled `OwnerGrantedReviewerAuthority`; no reviewer grants are preconfigured or silently created here.

## Verification boundary

The bounded PromptOps-focused CI job covers the host adapter, Git inspector, registry and deterministic evaluator. It is separate from the repository's global final verification gate. A passing focused job is not proof that WI's full behavioral/E2E matrix passed.

Independent security review remains required for Git lock semantics, the host source allowlist, same-transaction Owner/reviewer fencing and non-exposure of internal RuntimeHost objects.
