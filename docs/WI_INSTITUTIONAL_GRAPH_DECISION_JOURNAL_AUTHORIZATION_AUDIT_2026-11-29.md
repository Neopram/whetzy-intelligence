# WI InstitutionalGraph and DecisionJournal authorization audit — 2026-11-29

## Findings
The institutional graph is a temporal/provenance-aware SQLite projection with EventLedger atomic writes. Its Owner façade originally verified the session before invoking raw graph methods, which opened a separate connection. This left a revocation race between authorization and node/edge writes or neighbor reads.

DecisionJournal already records proposed decisions, evidence references, assumptions, pre-outcome forecasts and sourced binary outcomes for later Brier scoring. Its outcome-resolution method previously treated a matching `actor_id` as Owner authorization.

## Remediation
- InstitutionalGraph raw primitives accept a private OwnerSessionAuthority/token pair for Owner-scoped operations and verify it after opening the exact read/write transaction.
- InstitutionalGraphOwnerAccess verifies FGT inside the graph transaction for add_node, add_edge and neighbors; its constructor rejects a split Owner-session database.
- DecisionJournal.resolve now requires a real OwnerSessionAuthority and token, rejects split database wiring and verifies the live session inside the same `BEGIN IMMEDIATE` transaction as the outcome update and EventLedger append.
- Raw graph methods remain internal primitives for trusted internal ingestion. They are not exposed as protocol tools or external routes.
- DecisionJournal and InstitutionalGraph are not wired into RuntimeHost in this candidate; they are implemented foundations, not an already operational global world model.

## Regression coverage authored
- Graph Owner verifier receives active transaction for node write and neighbor read.
- Revoked graph Owner session cannot write/read through the façade and creates no graph row.
- Graph façade rejects a split Owner-session database.
- Decision outcome resolution verifies Owner inside write transaction.
- Revoked Owner session cannot resolve a decision.
- Existing provenance, ledger rollback, forecast immutability and Brier score tests updated to use a real Owner session.

Tests are AUTHORED / NOT EXECUTED. No graph migration, database initialization, test, provider or runtime was executed.

## Architecture reconciliation
WI already contains a temporal graph projection and a decision journal. WI-CIF should extend and connect these existing components through governed adapters, not build duplicate graph or decision databases. The graph remains a rebuildable projection; EventLedger is the audit authority. DecisionJournal outcome evidence is distinct from agent inference and simulated scenarios.


## Authenticated decision/opportunity read projections — 2026-11-29
- DecisionJournal adds `get_authenticated` and `brier_scores_authenticated`; the Owner session is verified on the same read transaction as the decision and forecast rows.
- OpportunityRegistry adds `get_authenticated`; the Owner session is verified on the same read transaction as the opportunity details.
- These are Owner read façades; existing raw `get` methods remain internal projections for trusted in-process workflows and are not authorized for external protocol/API exposure.
- Regression tests cover transaction-bound reads and revoked-session denial. AUTHORED / NOT EXECUTED.
