# WI Executive Intelligence read-authorization audit — 2026-11-29

**Scope:** ExecutiveBriefing, ExecutiveTelemetry and EventLedger read APIs.  
**Branch:** `integration/wi-single-release-2026-11-28`  
**Source baseline before this tranche:** `88415e72a9aa4b17d4007f07ff1c4fd535a2fe17`  
**Current source changes:** commits `528e38806ccf2ba39d7599190e5b0fd6226e288d`, `66ba26bc04e170219835c9209aa6a3286bf297e1`, `a5f1eb377e50adb829d7931e8f5832e29fba2387`, `6872bf0cd4b17c0fff31cb97404b758db09a8288`, `1ed291e61718519e960a0712a222adbab75f12bf`, `45d067d8b484928dd6abfa82c85c7725dcab069e`, `110a862f94930a52d880d6a8080cd45bb6725fd3`.  
**Verification:** source re-fetched; tests authored; NOT EXECUTED.

## 1. Findings

### ExecutiveBriefing — read-side check/use gaps
Before the change, `generate()` called `_owner()` before opening its database reads; `_stored()` and `get()` read briefing records without verifying the Owner session on the same connection. Mission/approval projections were also read in a separate connection after the initial authorization. The final insert already used a transaction for briefing+EventLedger, but it did not revalidate the session in that transaction.

### ExecutiveTelemetry — snapshot check/use gap
Before the change, `snapshot()` verified the Owner session before opening independent connections for EventLedger verification, latest-event retrieval and mission projections. A concurrent revocation could occur between authorization and these protected database reads.

### Database identity contract
The constructors did not explicitly require the briefing/telemetry database, EventLedger and OwnerSessionAuthority to resolve to the same SQLite file. The new constructors fail closed on split-database wiring.

## 2. Source changes

1. `ExecutiveBriefing._owner` accepts a caller-owned SQLite connection and passes it to OwnerSessionAuthority.verify.
2. Stored-briefing reads, mission/approval reads and `get()` now authenticate within the same read transaction as their database query.
3. The final briefing insert transaction revalidates the live Owner session before checking the daily unique row, inserting the immutable briefing and appending the EventLedger event.
4. The preliminary non-transactional Owner check in `generate()` was removed; each protected read/write boundary now verifies at its point of use.
5. ExecutiveBriefing constructor enforces shared resolved database identity across briefing, ledger and OwnerSessionAuthority.
6. ExecutiveTelemetry verifies the Owner session inside the read transaction that obtains ledger-chain state, latest event, event count and mission counts.
7. EventLedger gained `verify_chain_in_transaction(db)` and `list_events_in_transaction(db,...)`; existing public helpers delegate to these, preserving the existing API while enabling a consistent authorized snapshot.
8. ExecutiveTelemetry constructor enforces shared resolved database identity across telemetry, ledger and OwnerSessionAuthority.

## 3. Regression coverage authored

- ExecutiveTelemetry Owner verification receives the active connection and observes `in_transaction=True`.
- ExecutiveTelemetry rejects split ledger and Owner-session databases.
- ExecutiveBriefing verifies Owner within read and write transactions for generation and retrieval.
- ExecutiveBriefing rejects split ledger and Owner-session databases.
- Existing revoked-session, immutable briefing, deterministic digest and unavailable-source tests remain in place.

All test cases are authored only. No Python test, script, static scanner, migration, workflow, runtime or provider was executed.

## 4. Deliberate boundaries

- This tranche does not hold a SQLite transaction open across calls to runtime supervisors or other service adapters.
- Those adapters must expose their own authenticated, transaction-bound read contracts where they read protected persistent state.
- A single dashboard response may contain individually consistent service snapshots observed at slightly different instants; it is not represented as one global serializable snapshot.
- EventLedger hash chaining remains tamper-evident, not immutable against an administrator with database/file access.
- No new runtime agent, provider, worker, polling loop or external operation was activated.

## 5. Next review targets

1. Audit remaining executive telemetry adapters (lifecycle, worker supervisor, scheduler metrics and resource-budget summary) for service-specific authenticated read contracts and stale identity arguments.
2. Review `InstitutionalGovernanceEngine.list_decision_journal`, `list_dockets`, `get_docket`, `list_bodies` and `list_seats` for connection-bound Owner checks; verify all HTTP and in-process callers.
3. Map legacy `CouncilGovernance` consumers before deciding whether to deprecate, quarantine or harden it; its current module documentation says it does not authenticate the human Owner and its direct write paths use separate EventLedger connections.
4. Continue ContextRegistry and AgentMemory direct in-process consumer review without breaking compatibility until the caller graph is known.

No finding is promoted to TESTED or OPERATIONAL before exact-SHA execution and review.


## 6. Related Institutional Governance read tranche
The subsequent wave also moved five Owner read surfaces in InstitutionalGovernanceEngine to same-connection authorization: decision journal, docket inventory/detail, body inventory and seat inventory. Body/seat methods now require the explicit Owner token and Mission Control forwards it. See `WI_INSTITUTIONAL_GOVERNANCE_READ_AUTHORIZATION_AUDIT_2026-11-29.md`. Regression tests are authored, not executed.


## 7. Downstream telemetry adapter hardening — 2026-11-29
- ResourceBudgetLedger now exposes `summary_authenticated`, verifying the live Owner session on the same SQLite read transaction as aggregate budget queries. The wrapper rejects a split Owner-session database.
- ScheduleRegistry now exposes `metrics_authenticated`, verifying the live Owner session on the same SQLite read transaction as schedule/occurrence metrics. The wrapper rejects a split Owner-session database.
- ExecutiveTelemetry now calls these authenticated service methods rather than passing only an Owner ID or invoking an unauthenticated metrics projection.
- Added regression tests for transaction-bound verification and revoked-session denial in both services. AUTHORED / NOT EXECUTED.
- In-memory lifecycle/worker status methods remain non-persistent projections. The executive snapshot is a set of independently sampled, read-only service observations, not one globally serializable snapshot. Security findings and business-finance projections remain explicitly UNAVAILABLE until canonical adapters exist.
