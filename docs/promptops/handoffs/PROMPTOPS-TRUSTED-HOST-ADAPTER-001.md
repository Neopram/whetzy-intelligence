# Handoff — PromptOps Trusted Host Adapter 001

## Pinned baseline

- Repository: `Neopram/whetzy-intelligence`
- Parent PR: [#69](https://github.com/Neopram/whetzy-intelligence/pull/69)
- Parent branch: `promptops/engine-foundation-2026-12-18`
- Parent HEAD at branch creation: `347175aa99011dc5e507a411d1c0e24c2a68e243`
- Current branch: `promptops/trusted-host-adapter-2026-12-18`
- Current PR: pending creation; expected to remain Draft and target the parent branch.
- `main`, PR #66 and PR #68/#69 remain untouched by this package.

## Delivered surface

- `src/wi/promptops_host.py`: Owner-authenticated host facade.
- `src/wi/promptops_governance.py`: same-transaction Owner checks for context, bundle, proposal and evaluation writes.
- `tests/test_promptops_host.py`: focused regression tests authored, not run.
- `scripts/validate_promptops_host.py`: read-only AST policy gate.
- `docs/promptops/TRUSTED_HOST_ADAPTER.md`: host contract and limits.

## Next allowed work

1. Complete static CI and inspect the exact-head workflow result.
2. Run an independent code/security review of session fencing, checkout-lock contract, allowlist boundaries and registry access paths.
3. Build a concrete trusted Git inspector and authenticated host integration only after its execution environment and checkout-lock strategy are identified.
4. Implement a separate reviewer identity and evaluation runner before exposing proposal-evaluation writes.
5. Keep proposal activation, rollback, automatic refresh and tool/agent execution disabled until separate governance and acceptance work is completed.

Do not expose `PromptOpsRegistry` direct write methods to API or agent callers: calls without Owner-session arguments remain attribution-only internal library operations. Do not merge this PR or the parent PRs, run the final behavioral suite, deploy, publish an image, or change `main` without separate authorization.
