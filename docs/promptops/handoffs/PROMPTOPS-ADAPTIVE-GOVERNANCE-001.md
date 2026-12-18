# WI PromptOps — Adaptive Governance Handoff

**Run:** PROMPTOPS-ADAPTIVE-GOVERNANCE-001  
**Date:** 2026-12-18  
**Status:** SPECIFICATION_AUTHORED_REVIEW_REQUIRED  
**Repository:** Neopram/whetzy-intelligence

## Source identity

- Source branch: execution/wi-code-config-closure-2026-12-04
- Source HEAD before this package: 73a0fe46c7655ef53ebb185f0f55320739fb0c07
- Working branch: promptops/adaptive-governance-2026-12-18
- Base is the exact PR #66 head, not main.

## Objective and decision

Extend the existing WI PromptOps system rather than create a competing one. Separate automatically refreshed factual context from persistent prompt-text changes. Pin every effective prompt bundle for the duration of a run. Persistent prompt changes are proposal-only until evaluation, independent review and explicit Owner approval. No mid-run prompt replacement.

## Changed scope

- Adaptive prompt governance specification and machine-readable policy/schema.
- Cross-cutting WI-PO-10 prompt for handling prompt-change proposals.
- Links/rules added to the existing PromptOps README, manifest and master prompt.
- Governance sections added to the existing autonomous prompt-loop protocol and prompt-manifest contract.
- Run record and index entry.

## Status distinctions

- Specification: AUTHORED.
- Runtime implementation: NOT_IMPLEMENTED.
- Context auto-refresh: NOT_IMPLEMENTED.
- Persistent prompt proposal generator/evaluator: NOT_IMPLEMENTED.
- Automatic persistent prompt activation: DISABLED BY POLICY.
- Independent review: REQUIRED / NOT YET RECORDED.
- Behavioral verification: NOT RUN.

## Next action

Review the package independently. Only after acceptance, implement a separate bounded W12/W16 package for schema validation, immutable prompt versions, run-boundary context snapshots, exact bundle hashing, append-only proposal/evaluation records and rollback. Preserve the existing prompt execution policy and deferred final-test gate.
