# WI Durable Task Scheduler — contract

Module: src/wi/scheduler.py. This is a durable queue and lease manager, not an agent executor.

## Current behavior
- A task can enter the queue only if its parent mission is already QUEUED in MissionStore. The mission store enforces the exact-action owner approval record when required.
- Tasks are assigned to a specific agent identity and required skill.
- A worker claims its oldest queued task with an atomic SQLite write transaction and receives a bounded lease.
- Only the lease owner can heartbeat, checkpoint, fail or complete the task.
- Heartbeats, checkpoints, failures and acceptance outcomes are written to the event ledger with the runtime generation supplied by the caller.
- Checkpoints store an artifact reference and checksum, not raw model context.
- Completion requires an independent evaluator, evidence references and a passing acceptance result.
- Failures are retried only up to max_attempts (1–10); expired leases are requeued or failed at the attempt limit.
- Only the configured owner can cancel a queued or running task.
- Task payloads reject secret-bearing keys and are capped at 32 KiB. Error and cancellation metadata must be short machine codes.

## Reconciliation release contract

- Expired leases with mission-scoped `IN_PROGRESS` or `UNCERTAIN` external actions enter `BLOCKED_RECONCILIATION`; they are never blindly requeued.
- The configured owner can explicitly cancel a blocked task with evidence, or explicitly requeue it after all mission-scoped actions are terminal, evidence is supplied, and the bounded attempt budget remains.
- Owner requeue changes queue eligibility only. It does not call a model, invoke a tool, or replay an external action; a later worker claim is a separate operation under the normal runtime and policy gates.
- Legacy action rows without mission scope are handled conservatively and prevent requeue while unresolved.


**Authentication boundary:** these service methods enforce equality against the configured `owner_id`; they do not authenticate a human. Any production/API integration must derive the owner identity from a verified owner session or equivalent trusted authentication context and must never accept a client-supplied `owner_id` as proof. The owner channel and scheduler are storage/service primitives, not standalone authentication endpoints.

## Required integration before production
- Authenticate runtime sessions and bind agent identity, model/runtime generation and session to a trusted principal before claim or any task action.
- Run deterministic policy checks before a worker receives task data or invokes a tool.
- Add data-class authorization, resource quotas, cancellation propagation and process supervision.
- Encrypt sensitive task artifacts at rest and enforce artifact access controls.
- Add idempotency and crash recovery tests across process restarts and concurrent workers.
- Implement actual model/tool adapters separately; the scheduler never executes a model or tool itself.

## Safety boundary
A lease is not permission to use a tool. Skill fit, rank, office position and mission assignment do not grant capabilities. The scheduler is not an authentication or authorization system.


## Per-attempt lease fencing — 24 November 2026

Task claims now receive a fresh unguessable lease capability. Heartbeat, checkpoint, submit-for-review, completion and failure require that exact token and bind their SQL state transition to the current task status, agent, token and unexpired lease. A worker from an expired attempt cannot mutate a later attempt even when the same agent ID reclaims the task. Reaper, cancellation and Owner reconciliation clear the token. Ordinary task reads redact it; only the claim response returns the capability to the worker.

The schema migrates existing SQLite task queues by adding the nullable lease-token column. Tests now cover stale-worker rejection after the same agent reclaims an expired task. Twelve scheduler tests are authored; NOT EXECUTED. This does not yet cancel in-flight provider calls or prove process-restart recovery under fault injection.


The runtime execution path now forwards the exact claim capability returned by `claim_next` into `submit_for_review` and failure transitions. This keeps the AgentRuntime adapter compatible with the fenced scheduler contract. The lease token is not written to artifacts or ledger payloads. This integration is source-verified only; local tests remain deferred.
