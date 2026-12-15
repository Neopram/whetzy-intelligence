# AXIOM-151 — SQLite connection attribution, batch 1

Date: 2026-12-14  
Repository: `Neopram/whetzy-intelligence`  
Branch: `execution/wi-code-config-closure-2026-12-04`  
Reviewed source snapshot: `ce0aeaf65633ceaeb18d691d3b42646d0d3d480c`  
Candidate artifact: workflow run `49298011162`, artifact `16754634237`  
Mode: static source / constructor and authority identity review

## 1. Result

This batch reviews **43 additional SQLite connection callsites across eleven modules**. Thirty-eight are attributable to WI-OPS through RuntimeHost composition or constructor-enforced database identity. Five in `InstitutionalPulse` remain caller/store unresolved because no construction was found in the reviewed RuntimeHost or Mission Control roots.

| Measure | Result |
|---|---:|
| Repository-wide connection candidates | 483 |
| Previously manually reviewed | 369 |
| Reviewed in this batch | 43 |
| Cumulative reviewed | 412 / 483 (85.30%) |
| Direct WI-OPS bindings in this batch | 38 |
| Caller/store unresolved in this batch | 5 |
| Previously unresolved sites retained | 20 |
| Total unresolved after this batch | 25 |
| Raw connection candidates still unreviewed | 71 |

The 25 unresolved connection candidates comprise five `InstitutionalPulse`, 14 `ResearchSignalService`, and six `QuotaManager` / `InferenceUsageLedger` callsites. These are reviewed/dispositioned candidates, separate from the 71 not-yet-reviewed sites.

## 2. Reviewed modules

| Module / component | Connections | Source lines | Composition / attribution | Result |
|---|---:|---|---|---|
| `pulse.py` — `InstitutionalPulse` | 5 | 34, 65, 94, 118, 137 | No constructor found in reviewed RuntimeHost or Mission Control roots | Caller/store unresolved |
| `runtime_operations.py` — `RuntimeOperationsSupervisor` | 5 | 68, 90, 119, 166, 186 | RuntimeHost:826 | WI-OPS |
| `tax_obligations.py` — `TaxObligationRegistry` | 5 | 50, 113, 140, 155, 169 | RuntimeHost:758; FGT + Owner/Runtime/policy identities | WI-OPS |
| `whetzy_gateway.py` — `WhetzyGovernanceGateway` | 5 | 43, 199, 255, 286, 320 | RuntimeHost:610-612; Owner authority readiness | WI-OPS |
| `runtime_administration.py` — `RuntimeAdministration` | 4 | 33, 82, 100, 116 | RuntimeHost:607-609; DB derived from EventLedger | WI-OPS |
| `runtime_host.py` — lifecycle/build | 4 | 181, 231, 248, 541 | RuntimeHostLifecycle + build_runtime_host | WI-OPS |
| `evolution_evaluator.py` — `EvolutionEvaluator` | 3 | 48, 156, 181 | RuntimeHost:684; FGT, candidate registry; sandbox_adapter=None | WI-OPS |
| `executive_authority.py` — `ExecutiveAuthority` | 3 | 57, 91, 140 | RuntimeHost:619; FGT/Owner-session conditional | WI-OPS |
| `external_notifications.py` — `ExternalNotificationPolicy` | 3 | 36, 55, 80 | RuntimeHost:629-631; all delivery channels disabled | WI-OPS |
| `mission_plan_dispatcher.py` — `MissionPlanDispatcher` | 3 | 47, 240, 288 | RuntimeHost:575; DB/EventLedger/KnowledgeRegistry identity | WI-OPS |
| `runtime_watchdog.py` — `RuntimeWatchdog` | 3 | 25, 51, 75 | RuntimeHost:801; explicit polling | WI-OPS |
| **Total** | **43** | | **38 attributed / 5 unresolved** | |

The machine-readable batch records source blob SHAs, line arrays, method scopes, connection argument expressions, conditions and lexical candidate counts for every module.

## 3. Lifecycle and authority findings

### RuntimeHost lifecycle

`RuntimeHostLifecycle` has three direct connection callsites: process-session open, process-session close, and the startup readiness probe. The build-time fourth connection at `build_runtime_host` reads `agent_profiles`; it is not itself a domain writer. `RuntimeHostLifecycle` begins in `PREPARED_NOT_STARTED`, and its explicit `start()` transitions state only when requested. Its source documentation says it does not start workers or provider calls.

### Runtime operations supervisor

RuntimeHost composes `RuntimeOperationsSupervisor` against WI-OPS. Its `start()` path requires a READY lifecycle and membership in the lifecycle's managed-service registry; then it starts the SchedulePoller and a thread. It exposes `stop()` and `wait_stopped()`. This makes it a distinct start/stop/drain participant for future quiescence work. No supervisor or poller was started during this audit.

### Authority and external-effect boundaries

- `RuntimeAdministration` derives its database from `EventLedger.database` and rejects Owner or Runtime session authorities bound to another DB.
- `TaxObligationRegistry` validates that Owner, Runtime and accounting-policy authorities share the same database.
- `WhetzyGovernanceGateway` validates Owner, Runtime and EventLedger database identity. It creates local read grants/audit records; its docstring states it does not fetch Whetzy data.
- `MissionPlanDispatcher` checks its own DB against EventLedger and optional KnowledgeRegistry; plan dispatch requires approval of the exact digest-bound proposal.
- `ExternalNotificationPolicy` requires all channels disabled and all destination allowlists empty; it has no send adapter. It records denied attempts, not successful delivery.
- `EvolutionEvaluator` is constructed with `sandbox_adapter=None`. Its module contract disallows candidate-code execution without trusted sandbox isolation evidence.
- `RuntimeWatchdog` is explicitly polled and returns recommendations; the source persists `automatic_restart=false` and `process_termination=false`.

These source constraints do not establish live deployment state or activation.

## 4. Static candidate counts in this slice

| Candidate type | Count |
|---|---:|
| SQLite connections | 43 |
| SQL domain-write tokens | 40 |
| SQL DDL tokens | 31 |
| Explicit transaction-boundary tokens | 31 |
| Filesystem mutation candidates | 13 |
| Thread/process construction candidates | 1 |
| Thread/process/loop start candidates | 2 |

Filesystem triage: five `Path.parent.mkdir` directory-creation sites and eight lexical `.replace` matches that normalize strings/dates. The latter are not filesystem mutations. RuntimeOperationsSupervisor has one thread construction and two start candidates (`SchedulePoller.start` and thread start).

The SQL/DDL/transaction totals are lexical candidate counts, not proven unique transactions or atomicity. Several connections are reads or probes.

## 5. Evidence and limits

- Exact static scanner run: [PR workflow 49298011162](https://github.com/Neopram/whetzy-intelligence/actions/runs/49298011162), source SHA `ce0aeaf65633ceaeb18d691d3b42646d0d3d480c`, artifact `16754634237`.
- Scanner scope: 183 source/script files, 174 Python files parsed, zero parse errors, 2,254 candidate records.
- Source blob SHAs:

  - `src/wi/pulse.py`: `166efd81a27cd378057fbb976e2f63f9ecce7c3e`
  - `src/wi/runtime_operations.py`: `17708d83c2d6d8a72cec35a4dc6e6995f9e7dd03`
  - `src/wi/tax_obligations.py`: `910e86cb5d7e88be90f5ecc746a5e1b460a4d17f`
  - `src/wi/whetzy_gateway.py`: `c857e43e784f596cf632521ea617414e0e540569`
  - `src/wi/runtime_administration.py`: `e8585e813109e9417569db73460a0b39930dcbbf`
  - `src/wi/runtime_host.py`: `257c562714372bc71b99c4758a08cc759bbb43ce`
  - `src/wi/evolution_evaluator.py`: `f6a15369b2b3af5007cb864383d3927fdae9669e`
  - `src/wi/executive_authority.py`: `24f217e66932eb8b1b52b98eedae67013e36126a`
  - `src/wi/external_notifications.py`: `cef4b4d345607151238ff91e5f1d3617d57d9fab`
  - `src/wi/mission_plan_dispatcher.py`: `a42149b9e7ddb4b83fe372c5a7083aeed9f9e33b`
  - `src/wi/runtime_watchdog.py`: `b1d72d2aa624156092974d0f6b82a788f82c666d`

No live database, host process, task, worker, poller, provider, data root, backup, restore, migration or deployment was inspected. Absence of a constructor in the two reviewed roots is a bounded negative finding, not proof a class is unused.

## 6. Deferred regressions and status

Created `tests/test_data_estate_sqlite_connection_resolution_batch5_contract.py` with eight static source-contract tests. All eight are **AUTHORED / NOT_RUN**. This audit did not discover, collect or execute tests.

The writer registry remains `PARTIAL_STATIC_DISCOVERY`, `complete=false`, `quiescence_implementation_present=false`, `activation_allowed=false`, `execution_performed=false`. The current branch's final behavioral-test gate remains closed.

Next: review 71 raw SQLite connection candidates; resolve 25 caller/store-unresolved sites; join all connections to SQL writes, DDL, transaction ownership and filesystem roots; and continue supervisor/route attribution. Do not design global quiescence from a partial inventory.
