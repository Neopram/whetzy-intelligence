# WI Institutional Governance read-authorization audit — 2026-11-29

**Scope:** direct Owner read APIs in InstitutionalGovernanceEngine and Mission Control governance-body projection.  
**Status:** source changes and regressions authored; NOT EXECUTED.

## 1. Finding
Several Owner read methods authenticated before opening the SQLite connection, leaving a revocation/check-use interval:
- `list_decision_journal`
- `list_dockets`
- `get_docket`

The body/seat inventory methods `list_bodies` and `list_seats` exposed internal governance projections without accepting an Owner session. Mission Control had an HTTP Owner precheck, but that was not a service-level authorization contract for in-process callers.

## 2. Changes
- All five methods now verify the live Owner session using the same connection and read transaction that obtains the protected rows.
- `list_bodies` and `list_seats` require an explicit Owner bearer token; Mission Control passes the authenticated token into both service calls.
- Existing agent-seat/docket methods remain agent-session scoped and are not changed by this Owner-read tranche.
- No governance authority, quorum, vote, ratification or policy semantics were changed.

## 3. Regression coverage
Added tests that:
- assert the Owner verifier receives an active SQLite transaction for all five read surfaces;
- revoke an Owner session and assert all five read surfaces deny access.

Tests are AUTHORED / NOT EXECUTED. No suite, script, static scanner, HTTP server or workflow was run.

## 4. Legacy CouncilGovernance module
`src/wi/governance.py` is a separate legacy service exercised by `tests/test_governance.py`. It documents that it does not authenticate the human Owner; its write methods accept caller-supplied actor/owner identifiers and append EventLedger records through separate connections. A direct scan of RuntimeHost and Mission Control found no import/instantiation of `CouncilGovernance`; the active runtime uses `InstitutionalGovernanceEngine`. This is a bounded caller check, not proof that no external/private consumer imports the module.

Disposition: LEGACY_NOT_WIRED_IN_CURRENT_RUNTIME / SECURITY_REVIEW_REQUIRED_BEFORE_REUSE. Do not treat it as the active governance authority. Do not silently delete it or rewrite historical tests; decide a deprecation/migration path after full caller inventory.

## 5. Remaining
- Verify downstream executive telemetry adapters have their own authenticated service read contracts.
- Inspect all direct imports/callers of legacy CouncilGovernance before deprecation.
- Reconcile API route matrix and run exact-SHA tests during the final local verification phase.
