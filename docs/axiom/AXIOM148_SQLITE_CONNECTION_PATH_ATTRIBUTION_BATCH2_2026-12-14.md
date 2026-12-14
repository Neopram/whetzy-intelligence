# AXIOM-148 — SQLite connection path attribution, batch 2

Date: 2026-12-14  
Repository: `Neopram/whetzy-intelligence`  
Branch: `execution/wi-code-config-closure-2026-12-04`  
Reviewed branch HEAD: `cd8fb3a68729ce310c06c60e6a034de4774bde6c`  
Static candidate artifact: workflow run `49294597707`, artifact `16754232633`  
Mode: read-only source / constructor tracing

## 1. Scope and continuity

This second batch continues the 483-callsite repository inventory. It reviews ten additional modules selected by highest remaining connection density. The exact-SHA candidate artifact was downloaded from the workflow run associated with the reviewed branch head. The module blob SHAs and every connection line are recorded in `config/wi_sqlite_connection_resolution_batch2_2026-12-14.json`.

## 2. Result

<badge>76 additional candidates reviewed</badge>

| Classification | Candidates | Attribution |
|---|---:|---|
| File-backed WI-OPS connections | 75 | Direct RuntimeHost or Mission Control composition |
| Ephemeral in-memory connection | 1 | Financial recovery restore preview; not a persistent store |
| Caller unresolved in reviewed composition roots | 0 | All ten modules now have a resolved primary composition binding |
| Remaining repository candidates | 228 | Require further review |

Cumulative manual attribution is now 255 of 483 candidates (52.80%). This is a source-callsite classification, not proof that components are active or deployed.

## 3. Module map

| Module | Connect candidates | Store / classification | Composition evidence |
|---|---:|---|---|
| `accounting_controls.py` | 8 | WI-OPS | RuntimeHost:734; constructor validates Owner, Runtime, accounting, chart and policy services all share canonical DB |
| `executive_alerts.py` | 8 | WI-OPS | RuntimeHost:624-626; conditional on Owner FGT |
| `financial_recovery.py` | 8 | 7 WI-OPS + 1 in-memory | RuntimeHost:762; receives WI-OPS EncryptedArtifactVault |
| `governance.py` | 8 | WI-OPS | RuntimeHost:590; shares EventLedger database identity |
| `model_probes.py` | 8 | WI-OPS | RuntimeHost:634; ModelEvidenceArchive shares EventLedger database identity |
| `operations.py` | 8 | WI-OPS | Mission Control:5487-5489; OperationsStore receives the server database |
| `institutional.py` | 7 | WI-OPS | RuntimeHost:658-663 and 640-642; three classes use the same supplied database |
| `learning_memory.py` | 7 | WI-OPS | Mission Control:5519 constructs `LearningMemory(database,httpd.ledger,...)` |
| `mission_control.py` | 7 | WI-OPS | Six Handler.do_GET reads use self.server.database; startup agent_directory uses database |
| `owner_channel.py` | 7 | WI-OPS | RuntimeHost:589; shares EventLedger database identity |

### Important distinctions

- **Financial recovery:** connection line 203 is `sqlite3.connect(":memory:")` for restore-preview validation. It is not a fourth persistent database. The other seven connections use the service's canonical WI-OPS database. The control plane also receives the WI-OPS artifact vault, so metadata and protected-artifact writes belong to one coordinated recovery/drain boundary.
- **Institutional module:** the seven callsites span `InstitutionalGraph`, `DecisionJournal` and `OpportunityRegistry`; they are not seven independent stores. All three are constructed with the WI-OPS database in RuntimeHost, with Owner-session conditions on their composition.
- **Mission Control:** six direct connections are in `Handler.do_GET` and execute SELECT queries; one is the startup agent-directory SELECT. These are source-classified reads, not connections opened with SQLite's `mode=ro` URI.
- **LearningMemory:** follow-up inspection found `httpd.learning_memory=LearningMemory(database,httpd.ledger,owner_id=owner_id)` in Mission Control at line 5519. Its seven connection sites use `self.database`; its constructor checks identity against the same EventLedger. All seven therefore map to WI-OPS. The initial batch draft incorrectly marked the caller unresolved; that classification was corrected before any behavioural test execution.

## 4. Static SQL candidate totals in this slice

| Candidate type | Count |
|---|---:|
| SQL domain-write tokens | 61 |
| Schema DDL tokens | 40 |
| Explicit SQL BEGIN/COMMIT/ROLLBACK tokens | 65 |

These categories overlap and are not counts of unique transactions. The scanner does not model Python's SQLite context-manager semantics or prove that a domain write and EventLedger append share one connection/transaction.

## 5. Finding W01-F065

**W01-F065 — HIGH — SQLite connection inventory remains only partially attributed.**

AXIOM-148 batch 2 attributes 68 file-backed connection candidates to WI-OPS across RuntimeHost/Mission Control, identifies one ephemeral in-memory restore-preview connection, and leaves seven LearningMemory callsites without a caller in the reviewed composition roots. Cumulative attribution is 248/483; 228 candidates remain unreviewed. Financial recovery also couples WI-OPS metadata to the protected-artifact vault. The registry must remain partial; no quiescence design is justified yet.

## 6. Next batch

1. Continue with the remaining high-density modules and then the long tail.
2. Resolve LearningMemory and other constructor callers beyond the primary composition roots.
3. Join each connection to transaction ownership, EventLedger relationship, DDL and file effects.
4. Continue route-to-service and artifact-root mapping.
5. Reconcile host processes/tasks only with Owner-attested host evidence.

## 7. Safety

No tests were discovered, collected or executed. No database or live data root was opened. No runtime, HTTP server, worker, process, task, backup, restore, migration, provider or deployment action occurred. The final execution gate remains closed.


## Correction note

The first draft of this batch marked LearningMemory's seven connection sites unresolved because the initial RuntimeHost scan did not include the direct Mission Control construction. Follow-up inspection of `src/wi/mission_control.py:5519` found `httpd.learning_memory=LearningMemory(database,httpd.ledger,owner_id=owner_id)`. The JSON batch, writer registry, traceability finding and deferred source-contract test were corrected accordingly. No behavioural test had been run, and the static compile does not execute test assertions.
