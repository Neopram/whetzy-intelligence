# AXIOM-149 — SQLite connection path attribution, batch 1

Date: 2026-12-14  
Repository: `Neopram/whetzy-intelligence`  
Branch: `execution/wi-code-config-closure-2026-12-04`  
Source snapshot: `cd8fb3a68729ce310c06c60e6a034de4774bde6c`  
Candidate artifact: workflow run `49294597707`, artifact `16754232633`  
Mode: read-only source / constructor tracing

## Scope and result

This batch reviews ten additional modules and 60 SQLite connection candidates selected from the remaining static inventory.

| Classification | Candidates | Result |
|---|---:|---|
| Direct WI-OPS composition | 54 | RuntimeHost or Mission Control binds the constructor to the canonical WI-OPS database |
| Caller/path unresolved in reviewed roots | 6 | `QuotaManager` and `InferenceUsageLedger` in `model_orchestration.py` |
| Remaining repository candidates | 175 | Still require review |

Cumulative manual review is 308 of 483 candidates (63.77%). This is source-level attribution, not proof of deployed activity.

## Module map

| Module | Connect candidates | Store | Composition |
|---|---:|---|---|
| `accounting_period_close.py` | 6 | WI-OPS | RuntimeHost:760; verifies Owner, Runtime, accounting and accounting-control database identity |
| `accounting_policy_registry.py` | 6 | WI-OPS | RuntimeHost:597; verifies Owner and Runtime DB identity |
| `agent_economy_policies.py` | 6 | WI-OPS | RuntimeHost:595; verifies Owner DB and identity |
| `coordination.py` | 6 | WI-OPS | Mission Control:5518; direct server composition with database and EventLedger |
| `marketplace_deliverable_assurance.py` | 6 | WI-OPS | RuntimeHost:749; verifies Owner and Runtime DB identity |
| `model_orchestration.py` | 6 | Unresolved | Three QuotaManager and three InferenceUsageLedger connections; no caller found in reviewed primary roots |
| `owner_auth.py` | 6 | WI-OPS | Mission Control:5510; exact authority instance reused/checked by RuntimeHost |
| `read_only_pilot.py` | 6 | WI-OPS | RuntimeHost:712; validates ledger, Owner and Runtime database identity |
| `reconciliation.py` | 6 | WI-OPS | RuntimeHost:718; receives same database and EventLedger |
| `reflections.py` | 6 | WI-OPS + protected-artifact root | RuntimeHost:681; verifies database identity with missions, vault and EventLedger |

## Important distinctions

### Model orchestration remains unresolved

The six callsites are split between two separately constructed classes: `QuotaManager` (three) and `InferenceUsageLedger` (three). Each accepts its own database path. `UniversalModelOrchestrator` receives both objects, but the reviewed constructors do not enforce that their databases are identical or that either shares the canonical EventLedger database. No construction was found in RuntimeHost, Mission Control or the adjacent WhetzyGateway source reviewed in this batch. This is a bounded negative finding, not proof that no other caller exists.

### ReflectionJournal is a cross-resource writer

ReflectionJournal is constructed on WI-OPS and checks that its missions store, artifact vault and EventLedger share that database identity. Its reflection-creation path reads a prior artifact, calls `artifact_vault.put_runtime(...)` to write a new protected artifact, then opens a later WI-OPS transaction to insert reflection rows and append the EventLedger event. A capture between those phases can leave an artifact without its corresponding reflection metadata/event. This extends the general artifact-file-then-metadata risk with a concrete ReflectionJournal caller.

### Owner and coordination ingress

Mission Control constructs OwnerSessionAuthority and CoordinationFabric directly from the same `database` variable used for its HTTP server. RuntimeHost checks/reuses the exact Owner authority object rather than constructing a second OwnerSessionAuthority. CoordinationFabric receives the same database and EventLedger at its composition site; its constructor does not independently assert path identity.

## Static SQL candidate totals in this slice

| Candidate type | Count |
|---|---:|
| SQL domain-write tokens | 59 |
| Schema DDL tokens | 30 |
| Explicit SQL BEGIN/COMMIT/ROLLBACK tokens | 48 |

These are lexical candidates, not unique transactions or proof of atomicity.

## Finding W01-F066

**W01-F066 — HIGH — model orchestration persistence caller and database identity remain unresolved.**

Six SQLite connection candidates across QuotaManager and InferenceUsageLedger have independent database arguments and no caller in the reviewed primary composition roots. Their mutual database identity and relationship to EventLedger are not established. Separately, ReflectionJournal confirms another artifact-first, DB-second write phase under the WI-OPS protected-artifact root. The writer registry remains partial; global quiescence is not ready for design.

## Next batch

1. Resolve model orchestration constructor callers and DB path identity beyond the primary roots.
2. Continue through the remaining 175 SQLite connection candidates.
3. Reconcile connection identities with write/DDL/transaction and artifact file effects.
4. Continue route-to-service and artifact-root mapping.
5. Keep live host/process/task claims gated on Owner-attested evidence.

## Safety

No tests were discovered, collected or executed. No database or live data root was opened. No runtime, HTTP server, worker, process, task, backup, restore, migration, provider or deployment action occurred.
