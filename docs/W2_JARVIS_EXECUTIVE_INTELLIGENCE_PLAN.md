# W2 — JARVIS / Executive Intelligence implementation plan

**Status:** W2 active. W2.1 bounded JARVIS authority slice implemented in code; tests authored but NOT EXECUTED; independent review and integrated acceptance remain open.
**Repository:** `Neopram/whetzy-intelligence`
**Branch:** `feature/master-continuation-execution-program`
**Budget target:** €0 initial; local-first; no paid APIs or providers activated.
**Authority:** FGT remains final decision-maker. JARVIS is an executive intelligence and coordination layer, not a source of authority over reserved Owner actions.

## Mission

Build one trustworthy Founder-facing executive interface that converts canonical institutional records into current operational awareness, alerts, briefings and decision support. JARVIS should observe, explain, coordinate and prepare bounded actions; it must not execute reserved actions merely because it can formulate a recommendation.

## Work packages

### W2.0 — Baseline and contracts
- Reconcile existing executive, governance, alert, telemetry and Mission Control modules before adding new abstractions.
- Establish canonical source-of-truth contracts and identifiers for principal, session, department, agent, mission, event, alert, decision and approval.
- Add freshness, provenance, confidence and unavailable/stale states to every cross-system projection.
- Avoid duplicate registries; reuse the institutional governance engine and existing specialist services.

### W2.1 — Executive principal and authority matrix (G2-01)
- Define JARVIS as an authenticated executive principal with a bounded mandate and explicit delegation scopes.
- Encode FGT-reserved actions as non-delegable: spending, contracts, hiring, production deployment, legal/IP/ownership changes, sensitive data access outside approved scope, payments, withdrawals, custody, live trading, token issuance/allocation and authority changes.
- Make default-deny behavior explicit; XP, rank, academy status, council votes or agent seniority never grant permissions.
- Add deny-by-default tests and immutable audit records.

### W2.2 — Unified telemetry (G2-02)
- Build read-only projections from canonical events: runtime/worker/scheduler health, queues, missions, departments, model/provider readiness, resource budgets, security findings and business/finance status when available.
- Every value carries source, observed_at, freshness/expiry and status (verified, stale, missing, unavailable, estimated).
- Never fabricate agent presence, activity, completion, uptime or financial state.
- Provide bounded queries and aggregation; no hidden polling loops or external telemetry services by default.

### W2.3 — Founder Direct Line (G2-03)
- Authenticated bidirectional channel between FGT and JARVIS using existing Mission Control session/security primitives.
- Durable messages with correlation IDs, delivery/acknowledgement state, replay protection and audit trail.
- Start with in-app transport only. External notifications remain disabled.
- Distinguish message delivery from action authorization.

### W2.4 — Exact-action approvals (G2-04)
- Approval binds canonical action name, canonicalized arguments hash, target, scope, maximum amount/quantity where relevant, expiry, nonce, approver identity/session and one-time consumption.
- Any changed argument, expired approval, replay, scope mismatch or stale target invalidates approval.
- Approvals are not generic permission grants and cannot override non-delegable FGT reservations.
- No financial or production action is enabled in W2.

### W2.5 — Persistent alert queue (G2-05)
- Durable severity levels INFO / NOTICE / WARNING / HIGH / CRITICAL.
- Acknowledgement, ownership, deduplication, escalation policy, expiry and immutable lifecycle history.
- Escalation is internal/in-app only; no email, SMS, chat, push or third-party delivery without later explicit approval.
- Alerts must reference evidence and freshness, not speculative assertions.

### W2.6 — Daily executive briefing (G2-06)
- Deterministic briefing assembled from verified canonical records.
- Explicitly separate verified, stale, missing, blocked, estimated and owner-required items.
- Include material changes, open critical/high alerts, missions, budget consumption, approvals awaiting FGT, unresolved decisions and next recommended actions.
- Never label projected, forecast or uncollected revenue as collected income.

### W2.7 — Decision journal (G2-07)
- Append-only decision records: question, context, alternatives, evidence, assumptions, dissent, risks, recommendation, FGT decision, approval reference, implementation links and post-decision outcome.
- Preserve minority/dissenting views; no silent rewrite of past decisions.
- Link decisions to governance dockets and follow-through tasks.

### W2.8 — External notification safety (G2-08)
- Verify all external notification adapters are disabled by default.
- Add explicit capability boundaries, destination allowlists, content redaction and approval requirements as future prerequisites.
- No external message is sent in this wave.

### W2.9 — Deliberation and voting integrity (G2-09)
- Complete quorum/threshold policy, abstention, recusal, conflict handling, no self-review, immutable vote identity and concurrent duplicate-vote protection.
- Integrate with the existing institutional governance engine, seats, mandates and meeting/docket lifecycle.
- Votes produce recommendations/resolutions within their mandate; they do not override FGT-reserved authority.

### W2.10 — Mission Control executive workspace
- Expose real executive telemetry, alerts, Direct Line, approvals and decision journal through authenticated Mission Control views.
- UI state must reflect canonical persisted records and live session authorization; no simulated agent presence or fabricated events.
- Provide clear disabled/unavailable/stale indicators.

## Required delivery sequence

1. Audit existing code and map each G2/GOV requirement to existing files, contracts and gaps.
2. Implement shared schemas and migrations first.
3. Implement authority matrix and exact-action approval semantics.
4. Implement telemetry read models and freshness rules.
5. Implement persistent alerts and acknowledgement/escalation lifecycle.
6. Implement Direct Line in-app transport.
7. Implement daily briefing and append-only decision journal.
8. Complete voting integrity and governance integration.
9. Connect authenticated Mission Control projections.
10. Update acceptance registry, documentation and regression tests after each package.

## Acceptance gates

- All G2-01 through G2-09 have implementation evidence and regression tests authored.
- Relevant GOV-04 through GOV-07 contracts are integrated without duplicate registries or bypassing specialist services.
- Every sensitive operation is default-deny and exact-action approved; FGT reserved actions remain non-delegable.
- Telemetry labels freshness and provenance; missing/stale sources cannot appear verified.
- Direct Line is authenticated and durable; delivery is not mistaken for authorization.
- Alert lifecycle and decision history are persistent and auditable.
- External notifications remain disabled.
- Tests are authored but **NOT EXECUTED** until the final verification wave, per Owner instruction.
- No service activation, provider activation, paid API, deployment, external notification, financial action or merge.

## Out of scope for W2

Opportunity/revenue generation, commercial product launches, financial operations, exchange connections, trading, token issuance, custody, Whetzy control changes and production deployment. Those remain in their designated later waves and require separate acceptance gates.


## W2.1 implementation record — bounded JARVIS authority

Implemented:
- `src/wi/executive_authority.py` establishes JARVIS as a fixed executive principal bound to authenticated constitutional Owner FGT.
- Permitted mandate scopes: OBSERVE, ANALYZE, COORDINATE, PREPARE and RECOMMEND. Only ten canonical action identifiers map to those scopes; unknown actions and unknown scopes default-deny.
- FGT-reserved actions are denied even under an otherwise permitted scope: spending, contracts, hiring, production deployment, legal/IP/ownership changes, out-of-scope sensitive-data access, payments, withdrawals, custody, live trading, token issuance/allocation and authority changes.
- XP, rank, Academy credentials, council votes and seniority never confer authority.
- Checks are recorded in an append-only audit table and the existing EventLedger.
- Runtime host attachment requires a trusted OwnerSessionAuthority and canonical owner_id FGT.
- Owner-authenticated read-only projection: `GET /api/owner/jarvis/authority`.

Deliberate limits:
- No execution API, capability-grant API, delegation-administration API, external notification, financial action or production action is exposed.
- This slice does not complete G2-01: tests remain NOT EXECUTED; independent security review and final integrated verification are pending.
- Exact-action approval semantics remain W2.4 and cannot override the FGT-reserved action set.

Evidence: `src/wi/executive_authority.py`, `config/jarvis_authority.json`, `src/wi/runtime_host.py`, `src/wi/mission_control.py`, `tests/test_executive_authority.py`.


## W2.2 implementation record — evidence-labelled telemetry slice

Implemented a bounded, Owner-authenticated read-only projection in `src/wi/executive_telemetry.py` and attached it to the trusted FGT runtime host. It exposes ledger integrity/latest event/count, mission counts by persisted status, runtime lifecycle, worker supervisor, scheduler metrics, resource-budget summaries and model-adapter configuration.

Every source value carries a source identifier, observation time, expiry/freshness window and explicit status. Missing canonical tables and unattached services are reported as MISSING or UNAVAILABLE; no agent presence, uptime, finance state or provider health is inferred. Provider adapter data is labelled configuration/readiness only, not a live health probe. Security-findings and reconciled business/finance projections remain explicitly UNAVAILABLE until canonical adapters exist.

Owner-only endpoint: `GET /api/owner/executive/telemetry`. No background polling, external request or mutation is performed.

Regression tests are authored in `tests/test_executive_telemetry.py`, NOT EXECUTED. G2-02 remains IN_PROGRESS pending independent review, additional canonical source adapters and final integrated verification.


## W2.3 implementation record — durable Founder Direct Line hardening

The existing `CoordinationFabric`, Owner-authenticated Mission Control routes and explicit `OwnerCoordinationBridge` are reused; no second message store is introduced.

The coordination store now binds each message ID to a SHA-256 digest of sender, recipient, correlation ID, type, priority, subject, body and evidence references. An identical retry returns the original message; reusing an ID with changed content or destination is rejected. Message creation, delivery transitions and their metadata-only EventLedger records share the same SQLite transaction.

Delivery is now explicit: QUEUED on durable send, DELIVERED when the authenticated recipient retrieves the inbox, and ACKNOWLEDGED only after explicit acknowledgement. Repeated acknowledgement is idempotent. The in-app Owner routes remain the transport; no external notifications or background processing are enabled.

Regression cases were added to `tests/test_coordination.py`; tests are NOT EXECUTED. G2-03 remains IN_PROGRESS pending end-to-end authenticated Mission Control validation, UI delivery-state presentation and independent review.


## W2.4 implementation record — exact-action approval hardening

Extended the existing `PolicyEngine.action_approvals` registry in place; no second approval store was created. Authenticated approvals now bind the canonical action name, agent, mission, compartment, risk, full canonical arguments digest, target, scope, optional decimal amount/quantity ceilings, expiry, one-time random nonce, FGT approver identity and the authenticated Owner session nonce.

Authorization requires the exact approval reference and nonce, exact action digest/target/scope, a current non-revoked approver session, valid amount/quantity ceilings, an active capability grant and an unconsumed approval. Consumption and policy audit are serialized in one transaction; EventLedger records are appended in the same transaction when the runtime host supplies the ledger. Decimal parsing rejects non-finite and negative limits.

The legacy approval and capability grant/revocation APIs that trusted caller-supplied `owner_id` / `actor_id` strings are disabled. Capability grant and revocation administration also require a live authenticated FGT Owner session. FGT-reserved financial, production, custody, token, legal, ownership, payment and authority actions are denied even when an approval is presented. W2.4 does not enable financial or production actions.

Tests were updated/added in `tests/test_policy.py`, NOT EXECUTED. G2-04 remains IN_PROGRESS pending independent security review and final integrated verification.


## W2.5 implementation record — persistent internal alert queue

Added `src/wi/executive_alerts.py` as the single durable executive alert registry. It supports INFO/NOTICE/WARNING/HIGH/CRITICAL, source and evidence references, evidence observation/expiry, active deduplication, FGT/JARVIS assignment, acknowledgement, resolution, explicit escalation levels and alert expiry. The lifecycle history is append-only; alert state transitions and metadata-only EventLedger events share the same SQLite transaction.

The trusted runtime host attaches the queue only when the canonical FGT OwnerSessionAuthority is present. Mission Control exposes Owner-authenticated list/summary, acknowledge, assign, resolve and lifecycle-evaluation routes. Escalation and expiry are explicit Owner-invoked operations; no background polling or external notification occurs. Evidence that expires is surfaced as STALE and cannot be represented as currently verified.

Regression tests are authored in `tests/test_executive_alerts.py`, NOT EXECUTED. G2-05 remains IN_PROGRESS pending independent review and final integrated UI validation.


## W2.6 implementation record — deterministic daily executive briefing

Added `src/wi/executive_briefing.py`. The Owner can explicitly generate one immutable UTC-dated briefing per day or retrieve a persisted briefing. Generation reads the canonical telemetry projection, open/acknowledged executive alerts, mission reviews awaiting Owner and unconsumed exact-action approvals, plus recent EventLedger metadata.

Inputs are classified as verified, stale, missing, unavailable, blocked or estimated. Owner-required decisions are listed separately. Recommendations are deterministic rules, not generated assertions. Revenue is explicitly NOT_INCLUDED; projected or uncollected revenue is never presented as collected income. The daily record is immutable and carries a SHA-256 content digest.

Mission Control exposes Owner-authenticated GET retrieval and POST generation. No scheduled job, external provider, external notification or execution is enabled.

Regression tests are authored in `tests/test_executive_briefing.py`, NOT EXECUTED. G2-06 remains IN_PROGRESS pending independent review and integrated UI verification.


## W2.7 implementation record — append-only decision journal

Extended the existing `InstitutionalGovernanceEngine`; no competing docket, resolution or decision registry was introduced. The new `governance_decision_journal` stores append-only supplemental context and post-decision outcome events, each linked to the canonical docket ID and existing resolution digest.

A context entry is permitted only after an authenticated FGT decision is recorded in the canonical resolution. It preserves the docket question and evidence, alternatives and evidence refs, assumptions, dissent refs, risks, recommendation ref, implementation refs, FGT decision and rationale ref. A separate outcome entry records post-decision outcome and evidence refs. Both are immutable and linked to EventLedger records in the same transaction.

Mission Control exposes Owner-authenticated journal retrieval and context/outcome append routes. Corrections require a new linked docket; existing journal entries are never silently rewritten.

Regression tests are authored in `tests/test_institutional_governance.py`, NOT EXECUTED. G2-07 remains IN_PROGRESS pending independent review and integrated UI verification.


## W2.8 implementation record — external notification safety boundary

Audited the existing provider, channel-governance, mailbox and Owner-coordination modules for external notification adapters. The inspected paths expose no email/SMS/push/webhook send implementation. Added `config/external_notifications.json` to explicitly enumerate EMAIL, SMS, PUSH, THIRD_PARTY_CHAT and WEBHOOK as disabled with empty destination allowlists.

Added `src/wi/external_notifications.py`, which validates the default-deny configuration, exposes an Owner-authenticated policy snapshot and records denied delivery attempts using destination/content SHA-256 digests only. The module intentionally has no send method. Future activation prerequisites include explicit FGT approval, independent security/legal/privacy review, destination allowlists, content classification/redaction, approved templates, exact-action approval, rate limits, revocation/kill switch and delivery audit.

Mission Control exposes only the Owner-authenticated read-only policy route. Internal WI coordination remains in-app; no external message is sent.

Tests are authored in `tests/test_external_notifications.py`, NOT EXECUTED. G2-08 remains IN_PROGRESS pending a repository-wide independent adapter audit and security review.


## W2.9 implementation record — governance and voting integrity

Audited and strengthened the existing `InstitutionalGovernanceEngine`; no duplicate voting or council registry was created. Existing quorum calculation, ordinary/high-impact thresholds, FOR/AGAINST/ABSTAIN handling, conflict-evidence-backed recusal, attendance requirements, docket-author and motion-author self-vote prohibitions, and one-time FGT ratification remain canonical.

The primary key `(docket_id, motion_id, seat_id)` remains the duplicate-vote guard. Votes, motions and recusals now have append-only update/delete protections. Vote, motion, recusal, docket-resolution and FGT-ratification writes are serialized with `BEGIN IMMEDIATE` and their EventLedger records are appended in the same SQLite transaction.

Institutional votes remain deliberative records only; they do not create PolicyEngine capabilities, delegate FGT-reserved authority or authorize financial/production actions.

Regression tests are authored in `tests/test_institutional_governance.py`, NOT EXECUTED. G2-09 remains IN_PROGRESS pending independent governance/security review and final integrated verification.


## W2.10 implementation record — Mission Control executive workspace

Extended the existing Virtual Headquarters Owner console rather than creating a second dashboard. The new JARVIS Executive Intelligence workspace surfaces the authenticated authority mandate, telemetry sources and freshness, persistent alert lifecycle, immutable daily briefing, Owner-required exact-action approvals, canonical decision journal and external-notification policy. Founder Direct Line remains in the existing Owner console.

All executive data loads only after explicit Owner authentication and an explicit refresh/briefing/journal action; no new background polling loop or browser token storage was added. API-derived values are HTML-escaped. Missing/unavailable services are displayed as unavailable, not simulated. Alert acknowledgement and assignment use explicit Owner-authenticated actions. External delivery remains disabled.

Tests are authored in `tests/test_executive_workspace_ui.py`, NOT EXECUTED. G2-10 remains IN_PROGRESS pending browser/E2E verification, accessibility review and independent security review.


## W2 implementation-scope closure

W2 is closed for implementation sequencing on 2026-11-25. This is not acceptance or operational readiness. G2-01..G2-10 and GOV-04..GOV-07 remain IN_PROGRESS; tests are authored but NOT EXECUTED; residual gates are carried into final integrated verification. See docs/W2_IMPLEMENTATION_SCOPE_CLOSURE.md. W3 may begin.
