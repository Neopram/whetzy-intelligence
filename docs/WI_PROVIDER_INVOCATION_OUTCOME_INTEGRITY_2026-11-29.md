# Provider Invocation Outcome Integrity — Design Record

Date: 2026-11-29  
Work item: WI-OS-02 / WI-OS-09 / AOS-7, P0  
Baseline source: PR27 head ff9f8d3c08fbc68ac3b1f8893022169d2f3e0aa8  
Status: design completed before source change; source implementation added on WI OS child branch; verification pending.  
Scope: model-provider inference calls made by AgentRuntime.execute_one.

## 1. Problem and evidence

At the inspected PR27 source:
- AgentRuntime reserves provider/token/compute budget before model invocation.
- It performs a final session, skill-evidence and context provenance check immediately before calling the adapter.
- The provider call is synchronous and may raise after the request has reached the provider.
- The runtime settles an estimated budget on adapter exceptions.
- The outer exception mapper classifies TimeoutError as provider_timeout and ConnectionError as provider_unavailable.
- TaskScheduler currently treats provider_timeout and provider_unavailable as retryable, returning the task to QUEUED after bounded backoff.
- Therefore WI can retry a request even though the provider may already have processed and billed the original inference. A transport timeout is not proof that the remote provider did not process the request.
- Provider adapters wrap transport failures in ProviderUnavailable, so a failure raised during adapter.generate does not reliably reveal whether the request crossed the network boundary.
- The mailbox reply path already follows a safer pattern: once its adapter is invoked, an error is persisted as UNCERTAIN and is not automatically replayed.

This is a cost/integrity issue even when model generation has no direct business side effect.

## 2. Required invariant

**After a model adapter has been invoked, an exception without a trustworthy response must not automatically requeue the same task attempt.**

Also:

**If a trustworthy model response was received but WI failed before persisting the artifact and runtime result, the work must not be blindly repeated.**

The system cannot promise exactly-once provider execution or billing unless the provider offers an idempotency/receipt contract that WI has verified and implemented. This change only makes the local system honest and conservative about ambiguous outcomes.

## 3. Outcome state model

| Point of failure | Outcome | Task disposition |
|---|---|---|
| Before adapter invocation | Provider not invoked by this runtime attempt | Existing deterministic failure/retry policy applies |
| Adapter invoked, no trusted response returned | PROVIDER_OUTCOME_UNKNOWN | BLOCKED_RECONCILIATION; no automatic retry |
| Adapter returned a response, but validation/artifact/ledger persistence failed before accepted result | PROVIDER_RESULT_UNCOMMITTED | BLOCKED_RECONCILIATION; no automatic retry |
| Adapter response, artifact and runtime submission committed | AWAITING_REVIEW | Existing independent review process |
| Cooperative cancellation before adapter invocation | EXECUTION_CANCELLED | Existing terminal cancellation behavior |
| Cancellation/transport abort after adapter invocation | PROVIDER_OUTCOME_UNKNOWN unless a durable provider receipt proves otherwise | BLOCKED_RECONCILIATION |

The task and mission IDs plus attempt_count provide durable correlation when no provider request ID was received. If a valid provider request ID was returned, include it as bounded non-secret metadata.

## 4. Implementation design

- Track provider_invoked and provider_response_received within the one execution attempt.
- Set provider_invoked immediately before adapter.generate.
- Set provider_response_received only after adapter.generate returns a structured response.
- In the outer failure mapping, classify provider-invoked/no-response as provider_outcome_unknown.
- Classify provider-response-received/result-not-committed as provider_result_uncommitted.
- Both codes must be explicitly non-retryable and transition to BLOCKED_RECONCILIATION using the existing TaskScheduler fail path.
- Add correlated runtime.execution.failed ledger metadata with task attempt, provider/model, response-received boolean and outcome code. Never include API keys, prompts, raw response bodies or secret headers.
- Keep estimated budget settlement on exceptions because usage may have been consumed. Do not silently release a consumed/uncertain reservation.
- Preserve the existing owner reconciliation mechanism. An Owner may inspect evidence and explicitly decide whether to cancel or requeue after reconciling; an automatic retry is not allowed.
- Do not add a second queue, outbox, provider ledger or reconciliation store.

## 5. Tests required

1. Adapter raises TimeoutError after invocation → task becomes BLOCKED_RECONCILIATION with provider_outcome_unknown.
2. Adapter raises ProviderUnavailable after invocation → same no-retry disposition.
3. Cancellation event is set while adapter is invoked and raises → uncertain outcome, not ordinary safe cancellation.
4. Provider returns a valid response but artifact persistence raises → provider_result_uncommitted and task blocked.
5. Pre-provider qualification/session/context failure → adapter invocation count remains zero and existing safe failure behavior remains.
6. Existing provider timeout retry tests are reviewed and updated only for the runtime execution boundary; unrelated deterministic scheduler retry semantics remain unchanged.
7. Reconciliation remains Owner-only, idempotent and evidence-bound; explicit requeue creates a new bounded attempt and is never triggered by the failed worker itself.

## 6. Security, cost and compatibility

- No new privileges or external side effects.
- No provider idempotency is presumed.
- Existing provider adapter interface remains compatible.
- Existing task queue schema does not need new columns for this status; existing last_error and event ledger carry the state.
- A task can remain blocked until an Owner makes a reasoned decision. This is intentional fail-closed behavior.
- This change does not prevent duplicate provider requests caused by a caller that submits a new unrelated mission; mission-level idempotency remains a separate contract.
- The runtime must preserve same-database transaction semantics and not swallow a failed audit append.

## 7. Rollback

This is additive behavior and does not change schema. Rollback reverts the runtime classification and regression tests in the feature branch only; no data migration is needed. If any earlier task was already requeued under the old behavior, it cannot be retroactively identified as a duplicate unless provider receipts/logs exist. Historical ambiguity must remain explicit.

## 8. Acceptance

Accept only if exact-SHA tests prove:
- no automatic requeue after provider invocation with unknown outcome;
- provider result not persisted also blocks;
- pre-provider failures remain safely classified;
- budget remains settled as estimated after ambiguous invocation;
- ledger includes sufficient correlation without secrets;
- Owner reconciliation still works and worker cannot self-release.

Test status at design time: not executed. No operational provider is active.


## 9. Current implementation state — 2026-11-29

The design has now been implemented in the child evolution branch:
- AgentRuntime tracks whether the adapter was invoked and whether a structured response returned.
- Any exception after invocation but before a response is classified as provider_outcome_unknown.
- A returned response that cannot be durably committed is provider_result_uncommitted.
- The existing TaskScheduler maps both machine codes to BLOCKED_RECONCILIATION.
- Runtime event metadata records provider/model, attempt, outcome classification and optional bounded provider request ID; no prompt, API key, headers or output body is recorded.
- Existing estimated budget settlement on post-invocation exceptions remains in place.
- The tests cover timeout/unknown outcome and successful provider response followed by artifact persistence failure. The former timeout test was updated to expect reconciliation rather than an unsafe retry.

Source commits in this child branch:
- runtime classification: 04f1746012a6138ec7fcc2c2c1fde5913192fb21
- scheduler disposition: 2946257883ba803894581314ae2714a634680908
- runtime regressions: 7eb9a9c4e5dd799fb781648e400aa86eaaa948c5; ProviderUnavailable regression: 5104eae2539a4906336a47003a36865f0448ebaf; cancellation and budget-settlement assertions: b33db6849530330c753ade99911bed5cebdea327; timeout/ProviderUnavailable budget checks: 3d8eb6d7d318e46b1a61552ba6f13f0e5cc3b7ba
- timeout expectation and event payload test corrections: 51969ef0fcfb3dffd96c618c398a6505784ec7b0

**Verification status:** IMPLEMENTED IN SOURCE / TESTS AUTHORED / NOT EXECUTED / NOT ACCEPTED. No external provider was called and no production behavior was observed.

### Follow-up acceptance work
- Execute test_runtime.py and focused provider/scheduler suites on an exact SHA.
- Add ProviderUnavailable and cancellation-after-invocation negative cases if not already covered by transport adapter tests.
- Verify the task remains blocked after process restart and Owner reconciliation is still required.
- Verify estimated provider and compute budgets remain settled, not released, after ambiguous invocation.
- Verify EventLedger payload remains redacted and chain-valid.
- Preserve the provider's idempotency semantics only if a documented provider-specific idempotency contract exists; do not assume one.


### Additional regression hardening
The latest test update also covers:
- provider cancellation after adapter invocation → uncertain outcome, no retry;
- provider budget settlement remains SETTLED with actual_is_estimate=1 after timeout/ambiguous completion;
- auxiliary compute budget is also SETTLED as an estimate rather than released or stranded;
- ProviderUnavailable after invocation → no automatic claim/retry;
- direct TaskScheduler regression for both provider_outcome_unknown and provider_result_uncommitted: BLOCKED_RECONCILIATION, no next_attempt_at and no further claim. Test commit: ea46d67c0398dd02d7655502f2a93a07e34e34c7.

These are authored assertions only. The repository test runner has not been executed.

