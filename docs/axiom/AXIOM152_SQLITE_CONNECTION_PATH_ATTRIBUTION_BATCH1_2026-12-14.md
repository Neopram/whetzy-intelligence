# AXIOM-152 — SQLite connection attribution, batch 1

Date: 2026-12-14  
Repository: `Neopram/whetzy-intelligence`  
Branch: `execution/wi-code-config-closure-2026-12-04`  
Reviewed source HEAD: `d30503af7d190cc90c12b11210257db45353dc9d`  
Static scanner artifact source: `ce0aeaf65633ceaeb18d691d3b42646d0d3d480c`

## Result

Reviewed **24 SQLite connection callsites across 22 files**. All connection line locations were checked against source fetched at the exact PR head.

| Classification | Connections |
|---|---:|
| WI-OPS-bound, including read-only projection/verifier paths | 15 |
| AQIL-MARKET-DATA domain store | 5 |
| Operator tools: integrity audit, backup source and destination | 3 |
| Caller/store unresolved | 1 |
| **Total** | **24** |

Cumulative inventory: **436/483 (90.06%)** reviewed; **47** raw candidates remain. Caller/store-unresolved sites total **26**: InstitutionalPulse (5), ResearchSignalService (14), QuotaManager/InferenceUsageLedger (6), and legacy ContributionLedger (1).

## Per-file attribution

| File / component | Connections | Classification / binding |
|---|---:|---|
| `scripts/audit_sqlite_foreign_key_integrity.py` | 1 | Operator read-only URI, `mode=ro` |
| `scripts/backup_wi.py` | 2 | Read-only source plus caller-selected backup destination |
| `accounting.py — DoubleEntryBook` | 1 | WI-OPS; RuntimeHost:727 |
| `accounting_document_registry.py` | 1 | WI-OPS; RuntimeHost:737; Owner/Runtime DB identity checked |
| `agent_contribution_projection.py` | 1 | WI-OPS read path; RuntimeHost:593; canonical EventLedger/FGT Owner |
| `agent_economy.py — ContributionLedger` | 1 | **Unresolved**; no constructor in reviewed RuntimeHost/Mission Control roots |
| `aqil_authorization.py` | 1 | AQIL main DB plus attached WI-OPS authority |
| `aqil_experiment_registry.py` | 1 | AQIL-MARKET-DATA; RuntimeHost:785 |
| `aqil_paper_portfolio.py` | 1 | AQIL-MARKET-DATA; RuntimeHost:789 |
| `aqil_research_pipeline.py` | 1 | AQIL-MARKET-DATA; RuntimeHost:787 |
| `aqil_risk_governance.py` | 1 | AQIL-MARKET-DATA; RuntimeHost:791 |
| `asset_development.py` | 1 | WI-OPS; RuntimeHost:654 |
| `asset_lifecycle.py` | 1 | WI-OPS; RuntimeHost:664 |
| `asset_registry.py` | 1 | WI-OPS; RuntimeHost:635 |
| `asset_review.py` | 1 | WI-OPS; RuntimeHost:667 |
| `business_studio.py` | 1 | WI-OPS; RuntimeHost:694 |
| `cash_flow_forecast.py` | 1 | WI-OPS; RuntimeHost:756 |
| `channel_governance.py` | 1 | WI-OPS; RuntimeHost:739 |
| `commercial_catalog.py` | 1 | WI-OPS; RuntimeHost:724 |
| `commercial_event_ledger.py` | 2 | WI-OPS; canonical CommercialOrderService/EventLedger file |
| `commercial_evidence.py` | 1 | WI-OPS; RuntimeHost:636 |
| `commercial_orders.py` | 1 | WI-OPS; RuntimeHost:726; canonical EventLedger identity checked |

## Store boundaries

### WI-OPS

RuntimeHost passes its canonical database path to accounting, asset, business-studio, cash-flow, channel-governance and commercial services. Several constructors also compare their database path with Owner, Runtime, EventLedger or dependent-service authority paths.

`AgentContributionProjection.snapshot` is an evidence-linked read path. It must be included in connection accounting, but must not be labelled a domain writer merely because it opens SQLite.

The commercial EventLedger helper has two distinct connection sites:
- `ensure_commercial_projection_schema` creates the idempotency index and immutable triggers in the same file that CommercialOrderService checks against EventLedger.
- `verify_commercial_projection` reads EventLedger.database for an integrity report and does not repair or rewrite evidence.
- `append_commercial_event` uses the caller's active business transaction and opens no independent connection.

### AQIL and attached WI-OPS authority

RuntimeHost supplies the dedicated `aqil_market_data_database` to AQIL experiment, research-pipeline, paper-portfolio and risk-governance services.

`connect_aqil_authorized` opens AQIL as the main database and attaches canonical WI-OPS as `wi_operating_auth` when the stores differ. One AQIL connection can therefore hold both physical database files. A future quiescence and backup protocol must register and drain this as a coupled cross-store participant.

AQILRiskGovernance has a direct connection during constructor schema initialization. Its operational connection method delegates to `connect_aqil_authorized`; these are distinct paths.

### Operator tools

The integrity audit uses a read-only URI. The backup script opens the source read-only, creates a new caller-selected destination database through SQLite's backup API, verifies the destination, and writes a manifest through a temporary file followed by `os.replace`. This is an operator-invoked process, not a resident WI service or fixed artifact root. Any live invocation still needs to be accounted for during a real capture window.

### Unresolved legacy ContributionLedger

`ContributionLedger` opens an independently supplied path and has no constructor-level canonical EventLedger/Owner identity guard. No construction was found in the reviewed RuntimeHost or Mission Control roots. The prior AXIOM-123 bounded legacy finding is retained; this does not prove that no other caller or process exists. It remains unresolved rather than being assigned to WI-OPS by guess.

## Static candidate counts and limits

Across these 22 files, the source artifact reports 88 SQL domain-write tokens, 24 DDL tokens, 55 explicit transaction-boundary tokens, 33 filesystem mutation candidates and one ATTACH/DETACH candidate. These are lexical candidates, not unique transactions, atomicity proofs or confirmed runtime writes. Python connection context managers and caller-owned transactions require separate semantic review.

No live database, WAL/SHM sidecar, host filesystem, process list, installed scheduled task, provider, worker, poller, backup, restore, migration or deployment was inspected. RuntimeHost composition proves source-level wiring, not deployed activation.

## Deferred regressions and next work

Created `tests/test_data_estate_sqlite_connection_resolution_batch6_contract.py` with eight static source-contract regressions. All eight are **AUTHORED / NOT_RUN**. No behavioural test discovery, collection or execution occurred.

The writer registry remains `PARTIAL_STATIC_DISCOVERY`, `complete=false`, `quiescence_implementation_present=false`, `activation_allowed=false`, and `execution_performed=false`.

Next: review the remaining 47 candidates; resolve the 26 caller/store-unresolved sites; reconcile writes, DDL, context-manager transactions, EventLedger ownership, attached databases and filesystem roots; continue HTTP/process attribution; and obtain Owner-attested host/process/task evidence. Do not design global quiescence before inventory completeness and Owner review.
