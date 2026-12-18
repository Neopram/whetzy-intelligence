# WI PromptOps — Adaptive Governance Package 001

**Date:** 2026-12-18  
**Program:** WI-AXIOM-PROMPTOPS  
**Status:** DOCUMENTATION_AND_POLICY_SPECIFICATION_AUTHORED — REVIEW_REQUIRED  
**Repository:** Neopram/whetzy-intelligence  
**Source branch:** execution/wi-code-config-closure-2026-12-04  
**Source HEAD:** 73a0fe46c7655ef53ebb185f0f55320739fb0c07  
**Working branch:** promptops/adaptive-governance-2026-12-18

## Objective

Extend the existing PromptOps system with governed adaptive context refresh and persistent prompt evolution. Reuse the current master prompt, core prompt specifications, prompt manifest, 36-phase protocol and manifest/loop contract. Do not create a replacement prompt framework or a new W00–W17 workstream.

## Preflight findings

- Existing PromptOps documentation and routing manifest are present on the source branch.
- The existing protocol already prohibits self-rewriting system prompts, security policy, approval rules and Owner authority.
- The existing prompt manifest contract already says a prompt manifest is not an authorization token and generated child prompts may narrow, not widen, scope.
- The prompt system remains specification-only; there is no evidence here of a running prompt compiler, evaluator, deployment controller or automatic context refresher.
- The latest source branch HEAD was pinned before editing. The source branch itself is not modified by this package.

## Changes in this package

- Added the adaptive prompt governance specification.
- Added a machine-readable policy and JSON Schema.
- Added WI-PO-10 as a cross-cutting governance prompt, not a new execution phase.
- Updated the PromptOps README, routing manifest and master prompt.
- Updated the existing autonomous prompt-loop protocol and prompt-manifest contract.
- Added an index entry, run record and durable handoff.
- Mapped this work to existing W12, W16 and W17. No workstream or requirement denominator is added.

## Intended behavior

- Refresh factual task context from allowlisted evidence only at a session/work-package boundary.
- Pin the complete effective prompt bundle for each run.
- Generate persistent prompt changes as proposals, not automatic updates.
- Require prompt-specific evaluation, a distinct independent review and explicit Owner approval for persistent changes under v1.
- Never replace prompt instructions mid-run.
- Preserve immutable versions and rollback to a previously accepted version.
- Keep tool-side authorization authoritative.

## Verification boundary

- Documentation and machine-readable policy specification only.
- No WI runtime source, production configuration, credentials or tool permissions changed.
- No prompt compiler, evaluator, context refresher or activation service implemented.
- No behavioral tests were run or authorized by this package.
- JSON/schema validation is to be checked by the repository's static CI after the review branch is opened; a passing static check would not prove runtime automation.
- Independent review remains REQUIRED. This package must not be marked VERIFIED by its author.

## Next allowed action

An independent reviewer should inspect the policy, schema, prompt-class approval matrix, additions to WI-PO-00 and the changes to the existing prompt contracts. If accepted, implement the policy validator and version-pinned context/proposal records as a separate W12/W16 package with tests and a distinct security review. Do not activate automatic prompt updates or edit protected constitutional/security instructions.
