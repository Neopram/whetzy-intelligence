# AXIOM-148 — SQLite connection path attribution, batch 1

Date: 2026-12-14  
Repository: \`Neopram/whetzy-intelligence\`  
Branch: \`execution/wi-code-config-closure-2026-12-04\`  
PR #66: OPEN / DRAFT / unmerged  
Reviewed branch HEAD: \`8bd9a6af803336bd28d3e4c2dd966b318ec9e11c\`  
Candidate artifact source: \`9fc5a40546afe6ebbd0bfb4f409269a5f572bd97\`

## 1. Scope

This is the first manual constructor-attribution batch for the repository-wide SQLite connection inventory. It reviews ten high-density modules and joins every connection candidate to its owning class attribute and the inspected RuntimeHost/Mission Control composition root.

The candidate artifact came from static CI run 49278480961. A GitHub compare from its source commit to current branch HEAD 8bd9a6af shows only configuration/documentation changes; no application source file changed in that interval. The reviewed source blob SHA is recorded per module in \`config/wi_sqlite_connection_resolution_batch1_2026-12-14.json\`.

## 2. Result

<badge>172 of 483 connection candidates reviewed</badge>

| Classification | Source callsites | Result |
|---|---:|---|
| WI-OPS-only direct composition | 136 | Bound to RuntimeHost or Mission Control constructor arguments |
| EncryptedArtifactVault dual-instance class | 22 | Same class is composed once on WI-OPS and once on Founder-personal |
| Caller not found in reviewed composition roots | 14 | ResearchSignalService; ledger identity guard exists, but no construction was found in RuntimeHost or Mission Control |
| Remaining unreviewed | 311 | Still need constructor/caller/path review |

The reviewed slice covers 35.61% of the 483 static connection candidates. It does not claim that 172 calls are active or that the remaining 311 share a common path.

## 3. Module attribution

| Module | Connect candidates | Store attribution | Composition evidence |
|---|---:|---|---|
| \`academy.py\` | 30 | WI-OPS | \`AcademyService(database, ...)\`, RuntimeHost line 687 |
| \`runtime.py\` | 23 | WI-OPS | \`SessionAuthority(database=...)\`, line 587; \`AgentRuntime(database=...)\`, line 713 |
| \`artifact_vault.py\` | 22 | WI-OPS + FOUNDER-PERSONAL | Two \`EncryptedArtifactVault\` instances, RuntimeHost lines 673 and 769 |
| \`research_intelligence.py\` | 16 | WI-OPS | Mission Control \`ResearchIntelligence(database, ...)\`, line 5495 |
| \`resource_budgets.py\` | 15 | WI-OPS | RuntimeHost \`ResourceBudgetLedger(database=database)\`, line 671 |
| \`runtime_key_rotation.py\` | 14 | WI-OPS | RuntimeHost \`RuntimeKeyRotationCoordinator(database=database)\`, line 604 |
| \`signals.py\` | 14 | Unresolved caller | \`ResearchSignalService\` enforces equality with \`EventLedger.database\`; no instantiation found in the two reviewed composition roots |
| \`agent_memory.py\` | 13 | WI-OPS | RuntimeHost \`AgentMemoryIndex(database, ...)\`, line 674 |
| \`context_registry.py\` | 13 | WI-OPS | RuntimeHost \`ContextRegistry(database=database)\`, line 672 |
| \`scheduler.py\` | 12 | WI-OPS | RuntimeHost \`TaskScheduler(database, ...)\`, line 574 |

All 172 matched connection calls use \`self.database\` as the first argument. The class constructors assign that attribute from their database parameter. The RuntimeHost normalizes the canonical WI-OPS database before constructing its services. Mission Control's ResearchIntelligence constructor resolves its supplied path. No \`uri=\` or \`mode=\` override was found in these matched connection calls.

### EncryptedArtifactVault is a dual-store class

The 22 source callsites in \`EncryptedArtifactVault\` are not 22 independent databases. RuntimeHost constructs two instances:
- WI-OPS database with the \`protected-artifacts\` root;
- Founder-personal database with the Founder \`artifacts\` root.

The same class callsites therefore have two possible store bindings depending on the object instance. A future global drain must register both instances and their separate artifact roots. Do not count this as 44 distinct source callsites.

### ResearchSignalService remains caller-unresolved

\`ResearchSignalService.__init__\` requires the supplied database and EventLedger to resolve to the same canonical path. Its 14 connection sites all use \`self.database\`. The class was not found instantiated in the inspected RuntimeHost or Mission Control composition roots. This is a bounded negative finding, not proof that no other repository or external caller exists.

The scanner recorded zero explicit SQL transaction-boundary tokens in \`signals.py\`. That does not mean it has no transactions: its connection callsites use the Python SQLite connection context manager (\`with closing(... ) as db, db\`). The static token scanner does not model that semantic boundary.

## 4. Static candidate counts inside this batch

| Candidate type | Count |
|---|---:|
| SQLite connections | 172 |
| SQL domain-write tokens | 125 |
| Schema DDL tokens | 83 |
| Explicit SQL BEGIN/COMMIT/ROLLBACK tokens | 131 |

These categories overlap and are not counts of unique transactions. Write and DDL matches may include initialization, helper operations or false positives. A same-function transaction token does not prove that the EventLedger and domain write use the same connection.

## 5. Finding W01-F064

**W01-F064 — HIGH — SQLite connection-to-store attribution remains incomplete.**

This batch resolves 136 candidates to WI-OPS, identifies 22 EncryptedArtifactVault source callsites whose class has two distinct RuntimeHost store instances, and leaves 14 ResearchSignalService candidates without a caller in the two reviewed composition roots. Another 311 of the repository-wide 483 connection candidates have not been manually reconciled.

Required response: continue per-module constructor and caller tracing; preserve dual-instance and unresolved-caller distinctions; do not mark the writer registry complete or design global quiescence from this partial sample.

## 6. Next batch

Priorities:
1. resolve the next highest-density modules and any service classes with multiple constructor instances or derived paths;
2. inspect the remaining SQLite connection arguments for dynamic paths, URI/read-only modes and attached databases;
3. map each connection to its transaction owner and EventLedger relationship, including caller-owned helper transactions;
4. reconcile connection sites with the 612 SQL write candidates and 305 DDL candidates without assuming one connection per write;
5. continue the 250 filesystem mutation and three temporary-artifact candidates;
6. keep host process/task evidence separate and Owner-attested.

## 7. Safety and execution state

Seven static source-contract tests are authored and remain NOT_RUN. No test discovery, collection or execution occurred. No database, WAL/SHM file, filesystem data root, live process, scheduled task, backup, restore, migration, provider, worker, poller or deployment was accessed. PR #66 remains open, draft and unmerged. The writer registry remains PARTIAL_STATIC_DISCOVERY and activation remains disabled.


## 8. Exact-SHA static CI evidence

Implementation commit: \`cd8fb3a68729ce310c06c60e6a034de4774bde6c\`.

- Static verification workflow run 49294585744: SUCCESS.
- Static-only source/schema/governance job: SUCCESS.
- Private control-plane image build (not run or published): SUCCESS.
- Python source and test-module compileall: SUCCESS; test modules were compiled, not executed.
- Configuration schema validation: SUCCESS.
- Final verification gate policy validation: SUCCESS.
- Final execution gate: SKIPPED.
- Final behavioural suite: SKIPPED.
- No test discovery, collection or execution occurred.

The exact-SHA artifact is \`wi-static-ledger-audit-cd8fb3a68729ce310c06c60e6a034de4774bde6c\` (artifact ID \`16753873229\`). Its writer candidate inventory confirms 183 files discovered, 174 Python files parsed, 9 PowerShell files scanned, zero parse errors and 2,254 candidate records, including 483 SQLite connections. The ten-module connection line arrays and counts match the original candidate artifact used for this batch.

The artifact confirms static source inventory only. It does not prove that the candidate writers are active, that all external callers are known, or that the deployed host is quiescent.
