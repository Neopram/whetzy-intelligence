# AXIOM-150 — SQLite connection attribution, batch 1

Date: 2026-12-14  
Repository: `Neopram/whetzy-intelligence`  
Branch: `execution/wi-code-config-closure-2026-12-04`  
Reviewed source snapshot: `ce0aeaf65633ceaeb18d691d3b42646d0d3d480c`  
Candidate artifact: workflow run `49298011162`, artifact `16754634237`  
Mode: static source / constructor-binding review

## 1. Result

This batch manually reviews ten additional source modules and attributes **61 of 61 SQLite connection candidates** to the canonical WI-OPS database. Each discovered connection call passes `self.database`; the corresponding service constructor is bound to the `database` argument that RuntimeHost has resolved as the WI-OPS path, or to Mission Control's `root/wi.sqlite3`.

| Measure | Result |
|---|---:|
| Repository-wide SQLite connection candidates | 483 |
| Previously manually reviewed | 308 |
| Reviewed in AXIOM-150 batch 1 | 61 |
| Cumulative reviewed | 369 / 483 (76.40%) |
| Direct WI-OPS bindings in this batch | 61 |
| New unresolved callers in this batch | 0 |
| Raw connection candidates still unreviewed | 114 |
| Previously unresolved connection sites retained | 20 |

The 20 prior unresolved sites are separate from the 114 not-yet-reviewed sites: 14 in `ResearchSignalService` (`signals.py`) and six in `QuotaManager` / `InferenceUsageLedger` (`model_orchestration.py`). They remain unresolved.

## 2. Reviewed modules

The connection line arrays below are extracted from the exact-SHA static CI candidate artifact. The source blob SHA is recorded per module.

| Module / component | Connections | Source connection lines | Composition evidence | Store |
|---|---:|---|---|---|
| `profiles.py` — `ProfileStore` | 7 | 48, 96, 119, 135, 160, 189, 234 | RuntimeHost:538 | WI-OPS |
| `public_web_research.py` — `PublicWebResearch` | 7 | 18, 29, 58, 76, 84, 91, 98 | Mission Control:5519; database = `root/wi.sqlite3` | WI-OPS |
| `runtime_supervisor.py` — `RuntimeSupervisor` | 7 | 43, 59, 100, 117, 188, 225, 280 | RuntimeHost:802 | WI-OPS |
| `skill_candidates.py` — `SkillCandidateRegistry` | 7 | 60, 151, 162, 203, 238, 262, 276 | RuntimeHost:678; FGT/Owner-session conditional | WI-OPS + separate artifact root |
| `training.py` — `KnowledgeRegistry` | 6 | 57, 176, 204, 233, 283, 331 | RuntimeHost:539 | WI-OPS |
| `treasury_compartments.py` — `TreasuryCompartmentRegistry` | 6 | 40, 102, 127, 142, 169, 190 | RuntimeHost:754; FGT/Owner-session conditional | WI-OPS |
| `worker_supervisor.py` — heartbeat variants | 6 | 25, 35, 50, 84, 97, 118 | RuntimeHost:816-820 selects heartbeat; WorkerSupervisor at :821 | WI-OPS |
| `accounting_chart_templates.py` — `AccountingChartTemplateRegistry` | 5 | 30, 82, 102, 117, 131 | RuntimeHost:731; FGT/Owner-session conditional | WI-OPS |
| `executive_briefing.py` — `ExecutiveBriefing` | 5 | 28, 50, 86, 152, 172 | RuntimeHost:626; FGT/telemetry/alerts conditional | WI-OPS |
| `policy.py` — `PolicyEngine` | 5 | 81, 132, 188, 219, 235 | RuntimeHost:578 | WI-OPS |
| **Total** | **61** | | | |

For all ten modules, the discovered callsites use `sqlite3.connect(self.database)` (some with an explicit timeout). The per-method scopes are preserved in `config/wi_sqlite_connection_resolution_batch4_2026-12-14.json`.

## 3. Composition and lifecycle observations

- RuntimeHost resolves the supplied database with `Path(database).resolve()`. It constructs ProfileStore, KnowledgeRegistry, PolicyEngine, RuntimeSupervisor and the listed conditional services with that canonical database.
- Mission Control derives `database = root / "wi.sqlite3"` and constructs PublicWebResearch with the same database and the Mission Control EventLedger.
- SkillCandidateRegistry also receives ArtifactStore rooted at `database.parent / "skill-candidate-artifacts"`. This is a separate logical artifact root already covered by the AXIOM-144 root inventory; the registry DB references remain in WI-OPS.
- Treasury, accounting chart-template, executive briefing and skill-candidate services are conditional on Owner FGT/session and/or dependency readiness. Source composition must not be interpreted as proof that they are instantiated or active on a live host.
- WorkerSupervisor contains a thread construction/start path and a ThreadPoolExecutor path. RuntimeHost's worker-pool composition is conditional on `worker_execution_ready and principals`. This batch did not start or inspect any thread, worker, process or host.
- The scanner reported 15 filesystem-mutation candidates in these ten modules. Manual triage identifies 11 `Path.parent.mkdir` directory-creation sites and four `.replace` string-normalization false positives. No file-content write or temporary-file candidate was identified in this slice. Directory creation remains a side effect to account for when fencing constructors.

## 4. Static candidate counts in this slice

| Candidate type | Count |
|---|---:|
| SQLite connections | 61 |
| SQL domain-write tokens | 52 |
| SQL DDL tokens | 32 |
| Explicit transaction-boundary tokens | 43 |
| Filesystem mutation candidates | 15 |
| Thread/process construction candidates | 2 |
| Thread/process/loop start candidates | 2 |

These are AST/token candidate totals. The 52 write tokens, 32 DDL tokens and 43 transaction tokens are not proof of distinct transactions, complete semantic write coverage or atomicity. Several SQLite connection callsites are read/query methods; connection attribution is not equivalent to writer confirmation.

## 5. Evidence and limits

- Exact static scanner run: [PR workflow 49298011162](https://github.com/Neopram/whetzy-intelligence/actions/runs/49298011162), source SHA `ce0aeaf65633ceaeb18d691d3b42646d0d3d480c`, artifact `16754634237`.
- Scanner scope: 183 source/script files; 174 Python files parsed; zero parse errors; 2,254 candidate records.
- Relevant source blob SHAs:

  - `src/wi/profiles.py`: `20a4191d1e1c1d8f2a47d1be07abd3b6b05436a5`
  - `src/wi/public_web_research.py`: `96cf1b581ca4c46548651225a96b9a3e2f041195`
  - `src/wi/runtime_supervisor.py`: `366dc3e91813f1798e3a19eab761d4b2ea5c646b`
  - `src/wi/skill_candidates.py`: `aaf294c845810acaa9fd634ca20b30066a215f7e`
  - `src/wi/training.py`: `4ec7323cf805f4196bc4547699fa125d01c298a3`
  - `src/wi/treasury_compartments.py`: `5facabcf289615b3f10012b144d1ee4bfaeac391`
  - `src/wi/worker_supervisor.py`: `bd506560aba10b6e88a0900ade1de94a232a489b`
  - `src/wi/accounting_chart_templates.py`: `cc4bb0554568ad2581509728bc9197ab8473cd2f`
  - `src/wi/executive_briefing.py`: `cd03ad9d3dc42d06c62b3948759e09b0793bfb51`
  - `src/wi/policy.py`: `638d7dcf24b44326059866f3408c39d0d20344a4`
  - `src/wi/runtime_host.py`: `257c562714372bc71b99c4758a08cc759bbb43ce`
  - `src/wi/mission_control.py`: `f579b396b27444e39fbbefb5c2d0d1740eeb2003`

This is source evidence, not live-host evidence. It does not enumerate untracked scripts, user-configured roots, external processes, installed scheduled tasks or out-of-repository database writers. It does not establish that RuntimeHost, supervisors or workers are running. No database or live data root was opened.

## 6. Deferred regressions and execution boundary

Created `tests/test_data_estate_sqlite_connection_resolution_batch4_contract.py` with eight static source-contract tests covering exact callsite lines/counts, `self.database` binding, RuntimeHost and Mission Control composition, conditional heartbeat/worker lifecycle wiring, the SkillCandidate artifact root, and the partial-registry invariants.

All eight are **AUTHORED / NOT_RUN**. This audit did not discover, collect or execute tests. The portfolio will record 202 test files (200 Python, one JavaScript, one TypeScript) after the new contract file is registered.

## 7. Status and next work

The writer register remains `PARTIAL_STATIC_DISCOVERY`, `complete=false`, `quiescence_implementation_present=false`, `activation_allowed=false`, `execution_performed=false`. The global mutation fence/quiescence protocol is not implemented and must not be designed from this partial inventory.

Next:
1. Review the remaining 114 raw SQLite connection candidates.
2. Resolve the 20 previously unresolved ResearchSignalService and model-orchestration connection sites.
3. Join all connection identities to SQL writes, DDL and transaction/context-manager boundaries.
4. Continue filesystem-root, HTTP route-to-service and service lifecycle attribution.
5. Obtain Owner-attested evidence for deployed data paths, processes and installed tasks before claiming runtime-topology completeness.

No live service, worker, poller, provider, database, backup, restore, migration or deployment action was performed.
