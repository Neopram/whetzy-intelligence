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

The runtime validates prompt shape and output-token bounds before reserving a provider request slot. Request reservations are serialized in SQLite and are not refunded after an outbound adapter attempt, including timeouts or uncertain failures, because the provider may have processed the request. This is a conservative request-count ceiling, not token or euro-cost metering. The model catalog's `free_quota_remaining` remains an owner-maintained eligibility snapshot; it is not decremented automatically by the runtime. Until provider usage reconciliation and token/cost accounting are implemented and verified, no provider may be treated as an unlimited or cost-metered service, and the EUR 0 policy remains authoritative.
