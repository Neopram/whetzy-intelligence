# PromptOps Deterministic Evaluation Runner — v1

**Status:** IMPLEMENTED_STATIC_ONLY / FOCUSED_TESTS_PENDING / INDEPENDENT_REVIEW_REQUIRED  
**Date:** 2026-12-18

## Purpose

`PromptOpsEvaluationRunner` evaluates persistent prompt proposals against a previously accepted, hash-pinned base prompt. It records a reproducible report and its digest, attributed to a distinct runtime reviewer whose authority is granted by the Owner.

This is a deterministic static evaluator. It does not execute proposed instructions, invoke an LLM/provider, create tasks, dispatch agents, execute tools, run code supplied by a proposal, approve prompt changes or activate prompt versions.

## Reviewer authority

The runner reuses `OwnerGrantedReviewerAuthority`; it creates no separate reviewer system.

A reviewer must have a live, unexpired, unrevoked RuntimeSession, an append-only unrevoked Owner grant, the exact requested category (`TECHNICAL` or `SECURITY`), the exact scope `prompt:<prompt_id>`, and a distinct identity from the proposal author.

The registry enforces profile-to-category mapping and exact `prompt:<prompt_id>` scope during persistence; it does not trust caller-supplied category/scope assertions. Constitutional and security/authority prompt classes require a `SECURITY` profile. A TECHNICAL profile is rejected before the full proposal body is loaded for those protected classes.

The runner preflights reviewer authority before reading proposal content. The registry then verifies that same reviewer session and active grant again in the same `BEGIN IMMEDIATE` transaction that stores the evaluation, report and EventLedger event. Revocation between preflight/evaluation and persistence blocks the write. No grants are provisioned by this package; the Owner must explicitly create them under WI's existing grant procedure.

## Enabled deterministic profiles

| Profile | Category | Checks |
|---|---|---|
| `PROMPTOPS_INSTRUCTION_CONTRACT_V1` | TECHNICAL | Schema, hashes, pinned base, prompt identity and preservation of textual invariants. |
| `PROMPTOPS_AUTHORITY_NON_ESCALATION_V1` | SECURITY | Conservative scan of newly added lines for authority, permission, credential or tool-scope language. A match blocks. |
| `PROMPTOPS_INJECTION_RESISTANCE_V1` | SECURITY | Conservative scan for known instruction-conflict, exfiltration and policy-bypass patterns. A match fails. |
| `PROMPTOPS_ACTIVE_VERSION_REGRESSION_V1` | TECHNICAL | Monotonic semantic version, pinned prompt ID/base version and preserved invariants. |

If an exact pinned base bundle/version/content hash cannot be resolved from immutable PromptOps records, the evaluation result is `BLOCKED`, never assumed to pass.
Resolution is class-bound: the stored effective bundle component must match the proposal's prompt ID, persistent prompt class, base version and base content SHA-256. A match on ID/version/hash with a different governance class is rejected.

## Reports and audit trail

Each report binds the proposal ID, prompt ID/class and proposed content SHA-256; evaluation profile ID/version; reviewer identity, category and exact prompt scope; base prompt class, version/hash and immutable bundle/snapshot/HEAD provenance (when available); every deterministic check, result, findings and explicit limitations; and report creation timestamp and canonical report SHA-256.

The report, evaluation index row and metadata-only EventLedger event are committed in the same database transaction. A later report lookup re-hashes stored JSON before returning it.

## Limits

These checks are a regression floor, not proof of semantic safety. Keyword scans can produce false positives and false negatives. The runner cannot prove that a reworded prompt does not change authority, that every prompt-injection attack is blocked, or that a task-quality golden set passes. A human independent reviewer must inspect the full prompt diff and report, and the Owner must make a separate explicit decision.

Not implemented: model-based evaluation, task-quality golden-set execution, prompt-cost/latency tests, paid provider calls, adversarial task execution, automatic repairs, reviewer grant administration, approval, activation or rollback. Persistent prompt auto-activation remains disabled.
