# AXIOM-154 — SQLite connection attribution, batch 1

Date: 2026-12-14  
Repository: `Neopram/whetzy-intelligence`  
Branch: `execution/wi-code-config-closure-2026-12-04`  
Reviewed source HEAD: `6e0bea7631d8ee5dc8e05e51236072b8db3e3321`  
Static scanner artifact source: `ce0aeaf65633ceaeb18d691d3b42646d0d3d480c`

## Result

Reviewed **24 SQLite connection candidates across 16 modules**. Every connection line was checked against source fetched at the exact PR head.

| Classification | Candidates |
|---|---:|
| WI-OPS-bound | 23 |
| Caller/store unresolved | 1 |
| **Total** | **24** |

This closes the raw scanner-reported connection-callsite queue: **483/483 (100%) reviewed; zero raw connection candidates remain unreviewed**. This does **not** mean every writer is known or that the data-estate register is complete.

Caller/store-unresolved sites now total **27**: InstitutionalPulse (5), ResearchSignalService (14), QuotaManager/InferenceUsageLedger (6), legacy ContributionLedger (1), and TokenLaunchAgent (1).

## Per-file attribution

| File / component | Connections | Store / binding |
|---|---:|---|
| `review_authorities.py` | 2 | WI-OPS; RuntimeHost:656 and :663 |
| `schedule_registry.py` | 1 | WI-OPS; RuntimeHost:824 |
| `subscription_operations.py` | 1 | WI-OPS; RuntimeHost:741 |
| `succession.py` | 1 | WI-OPS; RuntimeHost:572 |
| `token_contract_specs.py` | 3 | WI-OPS; RuntimeHost:700 |
| `token_disclosures.py` | 1 | WI-OPS; RuntimeHost:708 |
| `token_launch_agent.py` | 1 | **Unresolved**; no primary-root construction or canonical identity binding |
| `token_paper_market.py` | 1 | WI-OPS; RuntimeHost:706 |
| `token_participation.py` | 3 | WI-OPS; RuntimeHost:704 |
| `token_readiness.py` | 1 | WI-OPS; RuntimeHost:696 |
| `token_readiness_overview.py` | 1 | WI-OPS; RuntimeHost:710 |
| `token_readiness_reviews.py` | 3 | WI-OPS; RuntimeHost:702 |
| `tokenomics_scenarios.py` | 1 | WI-OPS; RuntimeHost:698 |
| `venture.py` | 1 | WI-OPS; RuntimeHost:643 |
| `venture_asset_intake.py` | 1 | WI-OPS; RuntimeHost:648 |
| `whetzy_stewardship.py` | 2 | WI-OPS; Mission Control:5492 |

## Important findings

### Review and authorship authorities

RuntimeHost constructs OwnerGrantedReviewerAuthority and RuntimeArtifactAuthorshipAuthority on the canonical WI-OPS database. The former binds Owner and Runtime authorities to that database; the latter records runtime artifact authorship on the same path.

### Scheduling lifecycle

ScheduleRegistry is a WI-OPS component. Its SchedulePoller includes a thread-construction and thread-start path. RuntimeOperationsSupervisor calls the poller only after the runtime lifecycle is READY and the supervisor is registered as a managed service. Stop and wait paths exist. No thread, poller or supervisor was started during this audit.

### Token governance and paper-market services

Token contract specifications, disclosures, paper-market operations, participation, readiness, readiness reviews, readiness overview and tokenomics scenarios are constructed by RuntimeHost on WI-OPS. The Owner/Runtime-aware constructors use `require_canonical_authority_database` where applicable. TokenPaperMarketEngine is a paper-market service, not proof of live market execution.

### Venture and asset intake

VentureFoundry shares its database with EventLedger, Owner, Runtime and InstitutionalGovernance authorities. VentureAssetIntake derives its connection path from VentureFoundry and checks the AssetRegistry and Owner authority database identities.

### Mission Control stewardship

Mission Control constructs WhetzyStewardship on its canonical database and EventLedger with `owner_id=None`. The constructor's schema connection is WI-OPS. Owner decision/approval methods explicitly fail closed when no Owner identity is configured; this is not evidence that the stewardship service is an active autonomous writer.

### Unresolved TokenLaunchAgent

TokenLaunchAgent accepts an independently supplied file-backed database path and has no constructor-level canonical Owner/EventLedger identity guard. No construction was found in the reviewed RuntimeHost or Mission Control roots. Keep its one connection candidate unresolved; do not infer that it belongs to WI-OPS or is active.

## Static candidate counts and limits

Across these 16 modules, the scanner reports 65 SQL domain-write tokens, 23 DDL tokens, 62 transaction-boundary tokens, 21 filesystem mutation candidates, one thread-construction candidate and one thread-start candidate. These are lexical candidates, not unique transactions, atomicity proofs or confirmed runtime activity.

The SQLite connection callsite inventory is now 483/483 reviewed across AXIOM-148 through AXIOM-154. Twenty-seven sites remain caller/store unresolved. The registry remains partial because connection callsites are only one discovery category; filesystem roots, HTTP routes, external providers, scripts, processes, installed scheduled tasks and out-of-repository writers remain to be reconciled.

No live database, WAL/SHM sidecar, host filesystem, process list, installed task, provider, worker, poller, backup, restore, migration or deployment was inspected. No tests were discovered, collected or executed.

## Deferred regressions and next work

Created `tests/test_data_estate_sqlite_connection_resolution_batch8_contract.py` with eight static source-contract regressions. All eight are **AUTHORED / NOT_RUN**.

Next: resolve the 27 caller/store-unresolved sites; reconcile all 483 connection sites with SQL writes, DDL, transactions, EventLedger, attached databases and filesystem roots; continue HTTP route-to-service/store and process/task attribution; obtain Owner-attested host/process evidence. Do not design global quiescence before these gaps close and the Owner reviews the evidence.
