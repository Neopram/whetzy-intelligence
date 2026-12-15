# AXIOM-157 — W01-F067 final provider-session boundary — 2026-12-15

Repository: `Neopram/whetzy-intelligence`  
Branch: `execution/wi-code-config-closure-2026-12-04`  
PR: #66 (open, draft, unmerged)  
Starting source HEAD: `b7f950d66bb9125be4ec69388b9115f3eda824d9`  
Mode: targeted source remediation; no provider/runtime activation.

## 1. Finding

AXIOM-156 batch 4 recorded W01-F067: `AgentRuntime.execute_one` verified the runtime session after model selection, then built/revalidated context and the reproducibility manifest before calling `adapter.generate`. A session revoked during that later preparation could therefore pass the earlier check and still reach the provider adapter.

The provider/catalog configuration at the reviewed source remains disabled/unavailable. This was a conditional source finding, not a confirmed exploit or observed provider call.

## 2. Source change

Changed `src/wi/runtime.py`:

- Retained the post-model-selection session verification as an early fail-fast check, but corrected its comment so it no longer claims to be the final provider-boundary check.
- Moved construction of `provider_kwargs` into the existing pre-invocation validation/compensation block.
- After `_revalidate_context_records` and `_make_context_manifest`, the code now checks cancellation again and performs a final `self.sessions.verify(session_token)`.
- This final check is inside the existing failure handler that decrements `provider_daily_usage` and releases both provider and compute ResourceBudgetLedger reservations if pre-invocation validation fails.
- The provider-invocation block then sets `provider_invoked` and calls `adapter.generate`. Existing post-call session verification, artifact withholding and uncertain-outcome handling remain intact.

Source identity:
- Before: `src/wi/runtime.py` blob `01aa17fa42e1f194774e0f8f2402471682195e7d`.
- After: `src/wi/runtime.py` blob `18699778017979ebd838ba60484cc98fb92d8f15`.
- Runtime source change commit: `48a8782ab2c91a5a93a9d3c328673e7c2d97913d`.

## 3. Regression coverage authored

1. Updated `tests/test_runtime.py` with `test_session_revoked_during_context_manifest_is_blocked_before_provider`. It revokes the runtime session after the context manifest is built and asserts that the model adapter is not called, the local provider-request count is rolled back, budget reservations are released, and the task is left for the existing non-retryable lease reaper.
2. Added `tests/test_w01_f067_provider_boundary_contract.py` with three static source-order checks: final verification follows manifest and kwargs construction; pre-call failure still has quota/budget compensation; and post-call uncertainty handling remains present.

Identities:
- `tests/test_runtime.py` new blob `d68f4e80e512ce45ff221a36468f5ab2e114979c`; test change commit `ed9d26a04de2e89db3e5bd778cda55da1e06c39f`.
- `tests/test_w01_f067_provider_boundary_contract.py` blob `a938a426c469affe7172d4e9d8aff0d867175da9`; file creation commit `73822f761c98e43b4e4b4796bb384b530456b4cb`.

All four new/updated regression checks are **AUTHORED / NOT_RUN**. This follows the Owner's deferred-test order; no test discovery, collection or execution was performed.

## 4. Security disposition and limitation

W01-F067 is **MITIGATED AT THE FINAL SOURCE DISPATCH CHECK; NOT OPERATIONALLY CERTIFIED**.

The final session verification now occurs after the potentially blocking context/manifest work, and a failed check follows the existing compensation path before any adapter call. This closes the longer stale-session interval identified in AXIOM-156.

It is not a cross-process revocation lease: a revocation that commits after the final verification and while the provider request is starting/in flight is treated as an already-authorized/in-flight external action. Existing post-call verification prevents publication of the result and leaves an uncertain/non-replayable outcome. A stronger invariant that revocation must cancel every not-yet-started network send would require an explicit revocation-aware dispatch lease/handshake; holding a SQLite write transaction across network I/O is not proposed.

No provider is enabled by this change. No catalog, credential, network, model, research, GitHub App or external-service operation was touched.

## 5. CI and final verification boundary

Starting HEAD `b7f950d66bb9125be4ec69388b9115f3eda824d9` had successful Push and PR CI runs `49340641015` and `49340655809` (static audit/private build success; final gate and behavioural suite skipped). The new commits still require exact-HEAD static CI confirmation.

The final execution gate was not changed: automatic behavioral testing false, final suite authorization false, candidate SHA null, and all eight readiness gates false.

## 6. Next steps

- Confirm static-only CI on the final AXIOM-157 HEAD; do not run the authored regressions.
- Preserve the existing conservative uncertain-outcome handling for revocation after provider dispatch.
- Before any provider activation, obtain fresh Owner approval, provider terms/quota/data-rights evidence and independent security review.
- If stronger instant-revocation semantics are required, design and review a cross-process dispatch lease/handshake separately; do not infer that a final point check is an atomic revocation barrier.

No provider, worker, polling loop, database, backup, restore, migration, production runtime or deployment was activated or operated.


## 7. Follow-up — stale static contract alignment

A post-remediation review found that the older batch-4 source-contract file still asserted the former negative condition (that no final session verification existed). That assertion contradicted the AXIOM-157 implementation and would fail once the deferred suite is eventually authorized.

The stale assertion was replaced with a positive ordering and compensation contract: context manifest, provider arguments, cancellation check, final session verification, pre-dispatch failure boundary, then provider call. The dedicated AXIOM-157 static contracts remain as additional coverage. The updated legacy regression remains **AUTHORED / NOT_RUN**. No behavioral test discovery, collection or execution was performed.

Follow-up commit: `76dd44bac4084164b0b49f0a63a90a4b0fd958df`  
Updated test blob: `251caac277f9ca71e489c89043d0b0f29d5c8c22`
