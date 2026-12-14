# AXIOM-153 — SQLite connection attribution, batch 1

Date: 2026-12-14  
Repository: `Neopram/whetzy-intelligence`  
Branch: `execution/wi-code-config-closure-2026-12-04`  
Reviewed source HEAD: `7e49db2635304775adad47d71ae565d57f0e6a26`  
Static scanner artifact source: `ce0aeaf65633ceaeb18d691d3b42646d0d3d480c`

## Result

Reviewed **23 SQLite connection candidates across 21 source modules**. Every connection line was checked against source fetched at the exact PR head.

| Classification | Candidates |
|---|---:|
| WI-OPS-only | 18 |
| Founder-Personal-only | 2 |
| EventLedger dual runtime instances (WI-OPS + Founder-Personal) | 1 |
| AQIL-MARKET-DATA | 1 |
| **Total** | **23** |

Cumulative inventory: **459/483 (95.03%)** reviewed; **24** raw candidates remain. The 26 previously unresolved store/caller sites remain unchanged: InstitutionalPulse (5), ResearchSignalService (14), QuotaManager/InferenceUsageLedger (6), and legacy ContributionLedger (1).

One additional service, JarvisMissionContractService, was not found constructed in the reviewed RuntimeHost or Mission Control roots. Its constructor derives its database from Coordination and ExecutiveAuthority and rejects a mismatch, so its conditional store is WI-OPS; caller/deployment topology remains an open discovery item, not an unknown store assignment.

## Per-file attribution

| File / component | Connections | Store / binding |
|---|---:|---|
| `commercial_reconciliation.py` | 1 | WI-OPS; RuntimeHost:728 |
| `commercial_workspace.py` | 1 | WI-OPS; RuntimeHost:693 |
| `contribution_integrity.py` | 1 | WI-OPS read path; RuntimeHost:601 |
| `customer_success.py` | 1 | WI-OPS; RuntimeHost:743 |
| `executive_telemetry.py` | 1 | WI-OPS read path; RuntimeHost:621 |
| `external_provider_registry.py` | 1 | WI-OPS; RuntimeHost:745 |
| `financial_operations_workspace.py` | 1 | WI-OPS; RuntimeHost:752 |
| `founder_portfolio_reconciliation.py` | 1 | Founder-Personal; operational reads reuse attached-authority connection |
| `founder_portfolio_snapshots.py` | 1 | Founder-Personal main DB + WI-OPS attached authority |
| `institutional_governance.py` | 1 | WI-OPS; RuntimeHost:615 |
| `institutional_market_data.py` | 1 | AQIL-MARKET-DATA + attached WI-OPS authority |
| `jarvis_mission_contracts.py` | 1 | WI-OPS by Coordination/ExecutiveAuthority identity; caller not found in primary roots |
| `knowledge.py — KnowledgeStore` | 1 | WI-OPS; Mission Control:5491 |
| `ledger.py — EventLedger` | 1 | Two runtime instances: WI-OPS and Founder-Personal |
| `mailbox.py — AgentMailbox` | 1 | WI-OPS; RuntimeHost:632 |
| `marketplace_job_contracts.py` | 1 | WI-OPS; RuntimeHost:747 |
| `missions.py — MissionStore` | 1 | WI-OPS; RuntimeHost:573 |
| `opportunity_registry.py` | 1 | WI-OPS; RuntimeHost:640 |
| `prototype_dossier.py` | 1 | WI-OPS; RuntimeHost:645 |
| `release_readiness.py` | 2 | WI-OPS; RuntimeHost:719 |
| `revenue_assurance.py` | 2 | WI-OPS; RuntimeHost:751 |

## Cross-store and lifecycle findings

### Founder-Personal and WI-OPS

RuntimeHost creates FounderPortfolioSnapshotRegistry and FounderPortfolioReconciliationRegistry against the Founder-Personal database. The snapshot registry attaches canonical WI-OPS as `wi_owner_auth` for Owner verification. Reconciliation operations reuse the snapshot registry's authorized connection, so both stores participate in the same operational transaction.

The EventLedger class has one source connection callsite but RuntimeHost constructs it twice: once for WI-OPS and once for Founder-Personal. A class-level callsite inventory therefore understates runtime instances. Both must be registered separately in any future drain protocol.

### AQIL

InstitutionalMarketDataCatalog is constructed on the dedicated AQIL database. Its operational connection method delegates to `connect_aqil_authorized`, which attaches WI-OPS authority when distinct. AQIL and WI-OPS remain a coupled cross-store participant.

### Read-only consumers

ContributionIntegrityAnalyzer and ExecutiveTelemetry use the canonical EventLedger database for evidence/telemetry reads. They must be included in connection accounting without being misclassified as independent domain writers.

### Jarvis mission contract service

The service's constructor requires Coordination and ExecutiveAuthority to share one database and binds its own database to those dependencies. No construction was found in the reviewed RuntimeHost or Mission Control roots. The store is therefore dependency-bound to WI-OPS if instantiated, but its caller and activation remain unverified.

## Static candidate counts and limits

Across these 21 files, the source artifact reports 115 SQL domain-write tokens, 41 DDL tokens, 105 explicit transaction-boundary tokens, 36 filesystem mutation candidates and one ATTACH/DETACH candidate. These are lexical candidates, not unique transactions, atomicity proofs or confirmed runtime writes. Founder and EventLedger dual-store instance counts are separate from scanner callsite counts.

No live database, WAL/SHM sidecar, host filesystem, process list, installed task, provider, worker, poller, backup, restore, migration or deployment was inspected. RuntimeHost/MissionControl construction proves source-level wiring, not deployed activation.

## Deferred regressions and next work

Created `tests/test_data_estate_sqlite_connection_resolution_batch7_contract.py` with eight static source-contract regressions. All eight are **AUTHORED / NOT_RUN**. No behavioural test discovery, collection or execution occurred.

The writer registry remains `PARTIAL_STATIC_DISCOVERY`, `complete=false`, `quiescence_implementation_present=false`, `activation_allowed=false`, and `execution_performed=false`.

Next: review the remaining 24 candidates; keep the 26 prior unresolved sites explicit; reconcile EventLedger's two runtime instances, Founder attached-authority transactions, AQIL attached-authority transactions and artifact-vault phases; continue filesystem, HTTP and process/task attribution; obtain Owner-attested host/process evidence. Do not design global quiescence before inventory completeness and Owner review.
