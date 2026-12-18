# WI PromptOps — Engine Foundation 001

**Date:** 2026-12-18  
**Run:** WI-PROMPTOPS-002  
**Status:** IMPLEMENTATION_AUTHORED — NOT TESTED — REVIEW_REQUIRED  
**Branch:** promptops/engine-foundation-2026-12-18  
**Base:** promptops/adaptive-governance-2026-12-18 at 7ed73bdca01fd80b3f957d613a2655f61f907888

## Objective

Turn the design direction from PR #68 into a bounded library foundation for evidence-bound context snapshots, effective prompt bundle pinning, immutable proposal/evaluation records and policy validation. Do not enable automatic prompt changes.

## Files added or changed

- src/wi/promptops_governance.py: snapshot builder/verifier, effective-bundle builder/verifier, proposal validator and SQLite/EventLedger registry.
- tests/test_promptops_governance.py: 23 authored regression cases. All remain NOT_RUN under current test deferral.
- scripts/validate_promptops_policy.py: static policy/schema/routing consistency audit.
- Four JSON Schemas under schemas/wi_promptops_*.
- .github/workflows/ci.yml: include PromptOps-targeted PRs in static CI and run the policy audit. Final behavioral test job and authorization gate are unchanged.
- docs/promptops/ENGINE_FOUNDATION.md, run/handoff updates and index references.

## Security and persistence decisions

- PromptOps records share the canonical EventLedger SQLite file; no separate database is introduced.
- Context, bundle, proposal and evaluation rows are append-only under SQL UPDATE/DELETE triggers.
- Domain write and EventLedger metadata append occur in one SQLite transaction.
- No method approves or activates a prompt change.
- Every run bundle binds source refs to the exact context HEAD and pins context, policy, tool-policy and prompt content hashes.
- Context snapshots accept only a trusted host allowlist and reject observed SHA drift.
- Actor values remain attribution only; host authentication must occur before write methods are exposed.

## Verification boundary

- Python behavioral tests: AUTHORED / NOT_RUN.
- Static compile and schema/policy CI: pending for the final PR head. No behavioral test execution is authorized by this package.
- No test runner was invoked locally.
- No runtime, workers, providers, credentials, production configuration or tool permissions were enabled.
- No main, PR #66 or PR #68 branch was modified by this implementation branch.

## Known limitations

- Credential scanning is heuristic and not a complete secret detector.
- The caller must provide a trustworthy observed Git SHA and trusted allowlist.
- The API records evaluator evidence but does not execute an evaluation suite.
- Independent review and exact-SHA CI are still required; no VERIFIED claim is made.

## Next action

Review PR #69 independently. If accepted, prepare a separate host-adapter package for authenticated actor binding, trusted Git inspection and controlled context assembly. Keep prompt activation disabled until a separately reviewed Owner-session-bound approval path exists.


## Exact-HEAD static CI evidence

- Verified source HEAD: `6e046569f2ab892300829a95e62176ffb27d1e08`.
- Workflow [50314633423](https://github.com/Neopram/whetzy-intelligence/actions/runs/50314633423): **SUCCESS**.
- Static-only source/schema/governance audit: **SUCCESS**.
- Private control-plane Docker image build: **SUCCESS** (built only; not run or published).
- Python source/test-module compilation, repository inventories, config schemas and PromptOps policy validator: **SUCCESS**.
- Owner-authorized final execution gate: **SKIPPED**.
- Final behavioural suite: **SKIPPED**; the 23 focused tests remain AUTHORED / NOT_RUN.
- This is static and packaging evidence only. It is not behavioural correctness, independent acceptance or production readiness.


## Latest handoff HEAD verification

- Latest handoff/manifest HEAD at verification: `672b870313f303f1e35e4adc0ea474e4c7888fd5`.
- Workflow [50314923827](https://github.com/Neopram/whetzy-intelligence/actions/runs/50314923827): **SUCCESS** on that exact SHA.
- Static source/schema/governance audit: **SUCCESS**.
- Private Docker image build: **SUCCESS** (not run or published).
- Owner-authorized final execution gate: **SKIPPED**.
- Final behavioural suite: **SKIPPED**; 23 regression cases remain AUTHORED / NOT_RUN.
- The package remains Draft and requires independent review. This run does not establish runtime operation or production readiness.
