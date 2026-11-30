# PHOENIX Batch 01 — Runtime guard and exact-SHA CI triage

**Cut-off:** 2026-11-30  
**Repository:** `Neopram/whetzy-intelligence`  
**PR:** [#62](https://github.com/Neopram/whetzy-intelligence/pull/62) — OPEN / DRAFT / unmerged  
**Branch:** `release/wi-single-release-2026-11-30`  
**Code HEAD inspected before this documentation commit:** `39014517668540a86343691013601d62a0e93213`  
**Base:** `main` = `d9b7c076606086d26bfb819629fb058b9ece387a`  
**PR snapshot:** 253 commits; 113 changed paths.

This checkpoint documents the bounded remediation batch committed after the first real unified-verification failure. It does not declare the batch tested. The report/index commits themselves advance the branch; re-read the live PR head and Actions runs before drawing a later conclusion.

## 1. Exact-SHA verification history

### Earlier exact-SHA failure

Run [46474813659](https://github.com/Neopram/whetzy-intelligence/actions/runs/46474813659), SHA `138e8a643079661bca1fce8db369f59bb9e5c65b`:

| Signal | Observed |
|---|---:|
| Unified verification | FAIL |
| Unit/integration tests reported | 1,669 |
| Failures | 59 |
| Errors | 37 |
| Skipped | 2 |
| Playwright browser E2E | NOT_CONFIGURED |
| Private control-plane image build | PASS |

This was a real runner execution. It was not a queued/no-runner event. The 96 failing/erroring test outcomes must not be interpreted as 96 newly introduced product defects: the run includes stale fixtures/expectations, integration/authority errors and possible runtime defects that require separate attribution.

### First post-remediation run

Run [46482107297](https://github.com/Neopram/whetzy-intelligence/actions/runs/46482107297), SHA `39014517668540a86343691013601d62a0e93213`, was QUEUED when queried. Both jobs were queued:
- Unified WI verification;
- Build private control-plane image.

No test result is available for that post-remediation SHA. Therefore none of the changes below may be labelled PASS or verified yet.

## 2. Security correction — live session revalidation at provider boundary

File: `src/wi/runtime.py`

The execution path already reserved provider/compute budget and had a final pre-provider validation block. The block's comment said the live session was revalidated, but the code did not call `self.sessions.verify(session_token)` at that final boundary after model selection and budget reservation.

A session could be revoked during model selection. The regression test `test_session_revoked_during_model_selection_is_blocked_before_provider` exposed that the provider request counter was not rolled back and the adapter could be reached.

**Change committed:** immediately after the final cancellation check and before skill/context revalidation and provider invocation, call `self.sessions.verify(session_token)`. The existing failure path releases provider and compute reservations and rolls back the local provider-request count before an adapter is invoked.

This is a source-level security fix. It still requires a passing exact-SHA CI run and adversarial concurrent-revocation test. It does not authorize or enable a production provider.

## 3. Runtime budget test isolation

File: `tests/test_runtime.py`

The shared test setup installs high limits (100,000 units) for provider `fake`, task `t1`, agent `researcher`, department `research`, tool `echo` and compute `fake`. Three tests then created a new `ResourceBudgetLedger` on the same database while claiming to test a missing budget. The old limit rows were still present, so the setup did not represent the condition named by the tests.

**Change committed:** added a narrow test helper to remove only the relevant `resource_budget_limits` row for the active UTC period before:
- `test_missing_budget_fails_closed_before_provider_invocation`;
- `test_tool_budget_denial_prevents_adapter_invocation_and_clears_pending_action`;
- `test_tool_budget_is_reserved_before_policy_can_consume_one_time_approval`.

This corrects test isolation. It does not relax budget enforcement. The tests must still prove zero provider/tool adapter calls and no unauthorized pending action.

## 4. Contract/test corrections with verified source rationale

| File | Correction | Why it is not a security relaxation |
|---|---|---|
| `src/wi/scheduler.py` | Owner release response explicitly returns `automatic_replay: false` and `automatic_execution: false` | The transition only changes queue state; the ledger already records both flags false. |
| `tests/test_signals.py` | Chamber-conflict fixture now uses the exact reviewer identity `reviewer-market_intelligence` | The prior fixture registered `reviewer-market`, which was not the reviewer identity stored by specialist review. The production guard remains intact. |
| `tests/test_schedule_registry.py` | Test clock moved from 07:00 to 07:30 UTC for a 09:30 Europe/Athens occurrence on 2026-11-24 | Athens is UTC+02:00 on that date; 07:00 UTC is too early. |
| `tests/test_runtime_key_rotation.py` | Parse audit payload JSON and inspect prohibited key names; explicitly permit `secret_material_logged: false` | The prior substring assertion rejected the harmless metadata key, not exposed key bytes. |
| `tests/test_whetzy_github_app_provider.py` | Cache test expects no vault read because `_create_app_jwt` is stubbed by the fixture | The one-network-request assertion remains; a separate test is needed to exercise actual JWT secret retrieval. |
| `tests/test_whetzy_github_reader.py` | Expected file content uses a real newline | The previous test expected a literal backslash followed by `n`. |
| `tests/test_wi_release_contract_audit.py` | Acceptance registry count updated from 213 to 214 | The current JSON registry contains 214 records and 214 unique IDs, with no duplicate IDs. |

No test has been labelled passing based on these edits alone.

## 5. Remaining verification and triage

The following are still open:

1. **The 96 outcomes from run 46474813659:** each failure/error needs a test-by-test disposition: source defect, stale fixture/contract, environmental/configuration issue, or unresolved. Do not mass-edit assertions.
2. **Runtime outcome semantics:** some older tests expect `FAILED` or `QUEUED` where the runtime now reports `BLOCKED_RECONCILIATION` after a provider may have been invoked or an external side effect is uncertain. Review the invariant before updating those expectations; never requeue/replay an unknown side effect automatically.
3. **SQLite migration inventory:** `test_all_known_executescripts_start_explicit_schema_transactions` observed 47 modules against a threshold of 48. The test scans each module it finds, but the threshold change is not approved. Inventory the module/script set and compare with the base before changing the threshold.
4. **Mission Control and transaction-bound authority errors:** several HTTP tests and services report fixture/API mismatches (including owner/session authority attachment). Verify that all write paths reject authority substitution inside the same transaction. Do not weaken the canonical Owner boundary.
5. **Playwright:** browser E2E remains NOT_CONFIGURED in the failed run. Configure and execute real browser tests before claiming the headquarters UI or JARVIS lifecycle is verified.
6. **Cross-domain failures:** AQIL paper portfolio, artifact vault, decision envelope, event-ledger actor inventory, forecast validation, institutional graph/journal, JARVIS contracts, knowledge/mailbox, venture intake, resource telemetry, token disclosure and tokenomics tests remain in the failure inventory. Each requires focused source/test reconciliation.

## 6. Commit ledger for this batch

| Commit | Scope |
|---|---|
| `98db7870f3dcad7c71c2d7f95917c719d1203385` | Final pre-provider session revalidation |
| `16d7fba6fac3a5fee7d875b9d45c17c6bd317fbf` | Isolate missing-budget runtime test fixtures |
| `019e16ab2c6970cdba8e4ba9bb67291f510e91b6` | Explicit no-replay/no-execution return contract |
| `65287eaee5fcc4e15784c6f02c15987484a53efb` | Correct reviewer identity in chamber test |
| `7cc64f96f656ef198a8dce1532228a868ac60f43` | Correct Athens test instant |
| `992bf91e94361b735d275792ed8ccaec608dc17c` | Correct key-rotation audit assertion |
| `b815903b6528c3f7b5091c93ee5fdda07aa42949` | Correct token-cache test expectation |
| `c0aaaf899edd452fd44c0c0a25e7c919ec79a0e6` | Correct source-read newline expectation |
| `39014517668540a86343691013601d62a0e93213` | Align acceptance count with 214 unique records |

## 7. Guardrails retained

- PR #62 remains OPEN / DRAFT / unmerged.
- No merge to `main`.
- No production deployment or runtime activation.
- No provider invocation, tool execution, external communication or paid fallback was performed by this batch.
- No live financial order, trading action, wallet signing, payout or money movement was performed or authorized.
- WI–Whetzy source access remains read-only and grant-bound.
- The separate zero-cost deployment documentation PR #64 is not a release approval and does not change this PR's release gates.
