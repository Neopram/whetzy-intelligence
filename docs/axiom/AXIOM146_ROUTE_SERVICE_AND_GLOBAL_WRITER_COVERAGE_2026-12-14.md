# AXIOM-146 — Route-to-Service and Global Writer Coverage

Date: 2026-12-14  
Repository: `Neopram/whetzy-intelligence`  
Branch: `execution/wi-code-config-closure-2026-12-04`  
PR: #66 — OPEN / DRAFT / unmerged  
Reviewed application source blob: `src/wi/mission_control.py` — `f579b396b27444e39fbbefb5c2d0d1740eeb2003`

## 1. Scope and safety

AXIOM-146 continues AXIOM-145 without implementing the global quiescence coordinator. The work is limited to repository source/configuration review, reading a completed static CI artifact, authoring a read-only candidate scanner, and wiring that scanner into the static-only CI job.

No WI database was opened, no live filesystem data root was walked, no host process or scheduled task was inspected, no backup/restore/migration was run, no worker/provider/poller was activated, and no behavioral test was executed.

## 2. Corrected HTTP route inventory

A second review found that the first AXIOM-145 lexical scan counted continuation-line conditional expressions as route guards and missed parenthesized/not-in route guards. The corrected anchored statement extraction supersedes the earlier numbers:

- 324 anchored route guard statements.
- 135 GET guard statements.
- 189 POST guard statements.
- 326 unique literal method/path pairs.
- 39 guard statements without a recovered path literal.

The records are bound to Mission Control blob `f579b396b27444e39fbbefb5c2d0d1740eeb2003`. These counts describe source guard statements and literals, not fully resolved runtime endpoints.

## 3. Route-to-service candidate mapping

Added `config/wi_http_route_to_service_candidates_2026-12-14.json`. It records the exact condition and lexical body ranges, direct host/prepared service keys, `self.server` attributes, candidate call expressions, authentication indicators and direct SQLite/file-operation tokens.

Candidate summary:
- 188 guard blocks contain direct host/prepared service-key references.
- 113 nested guard blocks inherit a lexical service-key candidate from an enclosing guard.
- 255 guard blocks contain candidate domain-service call expressions.
- 227 distinct domain-service call expressions were extracted.
- 30 guard blocks contain method-name hints associated with possible mutations.
- 7 guard blocks contain direct SQLite/file-operation token candidates.
- 39 guards have no recovered path literal.

These are deliberately candidate signals. The map does not prove that a route is reachable, that a method mutates state, which connection is used, or which database/artifact root is affected. Nested body ranges overlap. The remaining work is to follow each call through its service implementation and constructor wiring, and resolve dynamic paths and fall-through behavior.

The previous authorization matrix `AXIOM_ROUTE_AUTH_SERVICE_MATRIX_2026-12-01.json` remains useful historical context but was generated against an older Mission Control source blob. Its old route totals are not treated as current evidence.

## 4. Existing exact-SHA CI evidence: SQLite and EventLedger

Read-only review of the completed static CI artifact from workflow run [49274032902](https://github.com/Neopram/whetzy-intelligence/actions/runs/49274032902), source commit `612aa1f215ab284a0f56ec2d6ae4d21fc741901e`, yielded:

### EventLedger actor inventory

- 173 Python files discovered recursively: 152 under `src/`, 21 under `scripts/`.
- 173 parsed; 0 parse errors.
- 247 EventLedger append candidates.

### SQLite transaction / ledger coverage

The scanner `scripts/audit_sqlite_transaction_ledger_coverage.py` uses `src/wi/*.py` (top-level glob, not recursive), so its scope is 152 modules, not the full 173-file set.

- 152 modules; 0 parse errors.
- 388 functions with detected SQLite writes or EventLedger calls.
- 539 SQLite write sites.
- 243 ledger call sites.

Static classification counts:
- 194 `TRANSACTIONAL_LEDGER_CANDIDATE`.
- 152 `DOMAIN_WRITE_WITHOUT_SAME_FUNCTION_LEDGER_CALL`.
- 26 `DOMAIN_WRITE_WITH_TRANSACTIONAL_HELPER_CANDIDATE`.
- 1 `DOMAIN_WRITE_WITH_TRANSACTIONAL_COORDINATOR_CANDIDATE`.
- 15 `LEDGER_CALL_WITHOUT_DETECTED_DOMAIN_WRITE`.

These categories are triage classifications, not proven defects. A missing same-function ledger call may be intentional, delegated to an outbox/helper or recorded by a caller. Conversely, an append-in-transaction call does not prove that the domain write and ledger append use the same SQLite connection. Each candidate requires connection-identity, call-graph and failure-path review.

Machine-readable baseline: `config/wi_sqlite_transaction_writer_audit_summary_2026-12-14.json`.

## 5. New repository-wide candidate scanner

Added `scripts/wi_data_estate_writer_candidate_inventory.py`, a read-only AST/PowerShell token scanner. It is designed to inspect `src/` and `scripts/` for:
- SQLite connection constructors.
- SQL write statements, schema DDL, ATTACH/DETACH and transaction boundaries.
- Filesystem writes, replacements, renames, deletes and temporary-artifact creation.
- Subprocess/command execution.
- Thread/process construction, start/submit and server/loop starts.
- PowerShell scheduled-task and process-launch command tokens.

It does not import WI modules, open databases, touch data roots, launch processes or infer whether a task is installed. Every result remains a candidate.

The scanner has been wired into the static-only CI workflow, with its JSON report uploaded as a CI artifact. The first updated-HEAD run completed successfully; its artifact is being reconciled into the registry. Its output remains candidate discovery, not proof of writer completeness.

## 6. Entrypoints and host topology

The project declares:
- `wi = wi.cli:main`.
- `wi-mission-control = wi.mission_control:main`.

Nine tracked PowerShell scripts were reviewed at source level. They include local deployment, backup, Windows setup, Cloudflared installation/configuration/run, verification and backup-task registration. `register_backup_task.ps1` contains a daily scheduled-task registration definition; this does not prove that the task is installed or running on the Owner host. `deploy_local.ps1` can start Mission Control; `run_cloudflare_tunnel.ps1` can start the tunnel process.

The host-installed task list, current process tree, actual data directory, backup destination, user-specific environment and untracked files remain unknown. No host inspection was performed.

## 7. Additional cross-store discovery — Founder authority attachment

The new scanner identified two `ATTACH DATABASE` callsites. In addition to AQIL's canonical WI-OPS authority attachment, `FounderPortfolioSnapshotRegistry._authorized_connection` opens the Founder personal database as main and attaches the operational WI-OPS database as `wi_owner_auth`, then starts the Owner-authorized transaction on that connection. This dependency was not explicitly listed in the earlier Founder cross-store risk entry. It is now recorded as `FOUNDER-PERSONAL-ATTACHED-WI-OPS-AUTHORITY` in the writer registry and W01-F063.

The global barrier must drain this attached transaction and coordinate the Founder personal and WI-OPS database files, while separately accounting for the Founder encrypted artifact/vault phases.

## 8. Finding W01-F062

**W01-F062 — HIGH — global writer coverage is not yet complete.**

Evidence: current route-to-service mapping remains lexical; the existing SQLite audit classifies 152 functions as domain writes without a same-function ledger call and 26 as helper candidates; the actor inventory identifies append candidates but does not map every SQLite connection, DDL operation or file writer. The new all-source scanner is not yet run. External processes and installed scheduled tasks are not visible from tracked source alone.

Required response: run and review the new static candidate scanner, manually reconcile every route/service/store/root candidate, inspect all CLI/script entrypoints, and obtain Owner-attested host/process/task topology before any quiescence claim.

## 9. Registry and next work

The writer register remains `PARTIAL_STATIC_DISCOVERY`, `complete=false`, `quiescence_implementation_present=false`, `activation_allowed=false`. W01-F063 records the Founder personal-to-WI-OPS attached authority connection.

Next:
1. Run the new scanner through static CI and review its exact-SHA artifact.
2. Resolve all 39 route guards without literal paths and the 326 literal method/path pairs.
3. Trace the 255 candidate service-call blocks through implementations to exact stores, attached databases and artifact roots.
4. Manually reconcile the 388 transaction/ledger candidate functions, especially the 152 no-same-function-ledger classifications and 26 helper candidates.
5. Inspect RuntimeSupervisor, all service runners, schema constructors and startup/shutdown paths.
6. Reconcile tracked CLI/PowerShell entrypoints with Owner-attested live process and scheduled-task evidence.
7. Only then design the durable, cross-process admission lease and drain protocol.

## 10. Deferred execution state

The seven AXIOM-145/146 static regression cases remain `NOT_RUN`. The new scanner is a static inventory command, not a behavioral test. The final suite remains Owner-gated. No test discovery, collection or execution occurred in this session.


## Final PR-head verification

The subsequent documentation/traceability reconciliation was validated on HEAD `5ae83d6c340da419e9750d8fa40bc1dd36d375d0`: push workflow [49278958596](https://github.com/Neopram/whetzy-intelligence/actions/runs/49278958596) and PR workflow [49278966307](https://github.com/Neopram/whetzy-intelligence/actions/runs/49278966307) both completed SUCCESS. The private image build succeeded and was not run/published. Owner gate and final behavioural suite were SKIPPED. The route/source candidate scan artifact itself is from 9fc5a40546afe6ebbd0bfb4f409269a5f572bd97; application source was unchanged by the later documentation-only reconciliation.


## Latest branch-head verification

Final branch HEAD `9f36f98bdf1fe175dbf9d60a9d756eb281ff0372` passed push workflow [49279299307](https://github.com/Neopram/whetzy-intelligence/actions/runs/49279299307) and PR workflow [49279304008](https://github.com/Neopram/whetzy-intelligence/actions/runs/49279304008), both SUCCESS. The static audit and private image build succeeded; Owner gate and final behavioural suite were SKIPPED.
