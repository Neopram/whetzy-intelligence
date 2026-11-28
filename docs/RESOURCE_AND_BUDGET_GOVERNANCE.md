# Resource and Budget Governance

## Budget invariant
Initial authorized spend: EUR 0. No paid APIs, plans, runners, storage, models, subscriptions, domains or promotions without exact owner approval. No automatic paid fallback.

## Resource accounting
Track per mission/agent/provider: tokens when available, requests, compute time, CPU/RAM, storage, network bytes, retries, latency, quota consumed, estimated cost and verified invoice cost. Mark unknown when unavailable; never invent precision.

## Admission control
Before scheduling, estimate resource needs, check free quota and hardware headroom, reserve bounded capacity, enforce concurrency/time limits, and reject/defer if limits are unknown or exceeded. Critical security, backup and Whetzy reliability work outrank recreation.

## Financial accounting
Separate realized cash, accrued obligations, refunds, fees, taxes, credits, tokens, speculative rewards and gross revenue. Revenue experiments must include opportunity cost and net realized proceeds. Trading PnL is not operating revenue until realized and reconciled.

## Reinvestment
Capital Allocation proposes, never executes, budgets. Reserve taxes, refunds, chargebacks, operating runway and contingency before discretionary reinvestment. Owner approves every paid commitment and allocation.

## Free tier register
For every provider store verification date, account plan, included limits, overage behavior, data retention, commercial rights, rate limits, and terms URL. Free-tier assumptions expire and must be revalidated.

## Runtime provider admission-control boundary

The runtime validates prompt shape and output-token bounds before reserving provider and compute capacity. AgentRuntime.execute_one and mailbox model replies require an attached ResourceBudgetLedger; absence fails closed before task claim or provider invocation. Tool execution reserves its auxiliary budget before policy authorization can consume a one-time approval. Policy denial or a confirmed pre-adapter failure releases the reservation. Once an adapter is invoked, an exception is treated as a potentially consumed operation and is accounted at an explicitly marked estimate unless measured usage is returned.

Provider token usage is recorded when the adapter returns non-negative integer prompt_tokens and completion_tokens. If usage is missing or malformed, the reserved estimate is stored with actual_is_estimate=1; Owner summaries separate measured and estimated settled units. This is not euro-cost or invoice metering. The model catalog's free_quota_remaining remains an owner-maintained eligibility snapshot; it is not decremented automatically by the runtime. No provider may be treated as unlimited or cost-metered, and the EUR 0 policy remains authoritative.

## Interrupted reservation recovery

Owner-only Mission Control routes expose the recovery queue:

- GET /api/owner/resource-budgets/outstanding lists individual RESERVED entries and estimated SETTLED entries from both primary and auxiliary ledgers.
- POST /api/owner/resource-budgets/reconcile resolves one reservation using reservation_type, request_id, disposition and a durable evidence_ref.
- GET /api/owner/runtime/actions/unresolved lists IN_PROGRESS and UNCERTAIN external actions.
- POST /api/owner/runtime/actions/reconcile records an Owner decision for one action. It never retries or replays that action.

Supported budget dispositions:
- RELEASE_CONFIRMED_UNUSED: release only when evidence confirms the provider/tool was not invoked or did not execute.
- SETTLE_AT_RESERVED_ESTIMATE: retain the reservation amount as an explicitly labelled estimate.
- SETTLE_EVIDENCED_USAGE: replace a prior estimate or unresolved reservation with measured usage supported by evidence.

An Owner may correct a previously settled estimate when evidence proves non-execution or supplies measured usage. A measured settlement is not silently released. Tool-action reconciliation and its matching auxiliary tool reservation share one SQLite transaction and the same append-only event ledger. IN_PROGRESS actions are first moved to UNCERTAIN when the Owner records an unresolved decision; subsequent evidence may resolve them to a terminal state. No decision triggers automatic replay.


Reconciliation integrity: the budget service records the disposition, evidence pointer and accounted units in the same SQLite transaction as the reservation state and append-only EventLedger event. An idempotent retry verifies that the current reservation status, units, estimate flag and overrun still match the stored reconciliation; drift fails closed. Action reconciliation requires the shared EventLedger and rolls back action and matching tool-budget changes together if the ledger append fails.

A crash can still leave a reservation in RESERVED between two separate budget/policy operations. It remains visible in the Owner inventory and requires evidence-backed reconciliation; no automatic cleanup or approval restoration occurs. These controls are source-implemented but remain unverified until the complete local test suite runs on the exact final SHA.
