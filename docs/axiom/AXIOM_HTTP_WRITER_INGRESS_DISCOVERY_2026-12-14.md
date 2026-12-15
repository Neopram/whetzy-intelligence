# AXIOM-145 — HTTP ingress and route-to-writer discovery (2026-12-14)

## Scope and provenance

Repository: `Neopram/whetzy-intelligence`  
PR: #66 — OPEN / DRAFT / unmerged  
Branch: `execution/wi-code-config-closure-2026-12-04`  
Reviewed source snapshot: `c579b2d241ab284a0f56ec2d6ae4d21fc741901e`  
Review mode: read-only Git-tree, source-blob and configuration inspection.

This is static repository evidence. No live server, host process list, database, filesystem root, deployed service, scheduled task, provider or external endpoint was inspected or operated.

## 1. HTTP server found

The active HTTP implementation is not a FastAPI/ASGI router. It is the custom `Handler(BaseHTTPRequestHandler)` in `src/wi/mission_control.py`, served by Python's `ThreadingHTTPServer`.

Exact source blob: `f579b396b27444e39fbbefb5c2d0d1740eeb2003`  
Relevant anchors:
- Handler and request guard helpers: lines 700–799.
- `do_GET`: line 800; route dispatch begins at line 831.
- `do_POST`: line 2775; route dispatch begins after the initial ingress checks.
- HTTP server construction and serving: lines 5484–5549.

Static route-condition scan of this exact blob found:
- 326 `if/elif` route-guard conditions.
- 135 GET guard conditions.
- 189 POST guard conditions.
- 323 unique literal method/path pairs extracted from those conditions.

The corrected machine-readable condition-level extract is `config/wi_http_route_guard_inventory_2026-12-14.json`. It records 324 anchored guard statements, 326 literal method/path pairs and 39 guards without a recovered path literal. AXIOM-146 adds `config/wi_http_route_to_service_candidates_2026-12-14.json` with lexical body spans and candidate service callsites; this is not runtime route-to-writer proof. These are source-condition counts, not a count of fully resolved runtime endpoints. Prefix guards, path suffix checks, set membership, dynamic identifiers, concatenated paths and fall-through handlers mean a literal-pair count cannot be treated as a complete endpoint count.

The Handler declares only `do_GET` and `do_POST`. No `do_PUT`, `do_PATCH`, `do_DELETE`, `do_OPTIONS` or `do_HEAD` override was found in the class.

## 2. HTTP ingress controls and the missing global fence

The Handler has route/request security controls, but no shared maintenance admission lease:
- `_host_allowed()` validates the Host header, with separate local/private deployment policy.
- `_origin_allowed()` validates Origin for POST requests.
- `_owner_token()` verifies a bearer token and applies a per-serving-instance failure throttle.
- `_owner_principal()` verifies the principal; GET route groups additionally require OWNER role.
- POST route families apply route-local Owner/Agent authorization and payload checks.
- Knowledge POST routes fail closed with HTTP 405.

These controls answer who may call a route; they do not stop all accepted mutations during a multi-store capture. The handlers invoke synchronous service methods directly. The route scan therefore adds an explicit HTTP ingress participant to the writer registry.

The server is created as `ThreadingHTTPServer` and sets `httpd.daemon_threads=True` (lines 5484–5485). No Handler-wide in-flight request counter or shared request-operation lease was found in the reviewed source. `RuntimeHostLifecycle.active_ticks` drains admitted runtime task ticks; it is not an HTTP request counter and does not prove that request handlers have completed. Server shutdown must not be treated as a durable HTTP-writer drain acknowledgement on this evidence.

No separate middleware stack or framework-level dependency injection layer was found in this server implementation. The guard methods are called from the request handlers themselves.

## 3. UI-to-HTTP relationship

The UI calls the server through `ui/app.js` and `ui/wealth-capital.js`.
- `ui/app.js` blob: `b9e12101fa9687238a8f488ce05f208426d96135`.
- `ui/wealth-capital.js` blob: `efbd1d0888b1e1bc21886a180633f07174cac8cb`.

The existing UI crosswalk records 160 call occurrences and 156 unique method/path pairs, and its two UI blob hashes still match this reviewed source snapshot. Its backend guard source was produced against an earlier Mission Control blob, however, so its old backend-match totals are not carried forward as current verification. Dynamic path prefixes and wrapper inference remain limitations.

The UI contains many Owner POST calls that reach business, financial, governance, schedule, mailbox, runtime and AQIL route families. The route-to-service-to-database/root mapping is not complete.

## 4. Startup and process entrypoints

The Python project declares:
- `wi = wi.cli:main`.
- `wi-mission-control = wi.mission_control:main`.

The container starts `python -m wi.mission_control` and defaults `WI_PREPARE_RUNTIME_HOST=false`. Mission Control creates the base EventLedger, KnowledgeStore, WhetzyStewardship, OperationsStore, ResearchIntelligence, CoordinationFabric, PublicWebResearch and LearningMemory services. It prepares the broader RuntimeHost only when `WI_PREPARE_RUNTIME_HOST=true`; preparation itself constructs many services and can initialize schemas.

The local CLI `wi init` creates the selected data directory and constructs EventLedger. The repository also contains backup, healthcheck, verification, schema-validation, deployment, Windows scheduled-task and tunnel scripts. Their names are identified in the tracked tree, but their complete process/side-effect contracts and any host-installed task instances have not yet been reconciled.

## 5. Runtime lifecycle evidence inspected

The following source blobs were checked for connection, transaction, schema, start and stop callsites:
- `runtime_host.py` — `257c562714372bc71b99c4758a08cc759bbb43ce`.
- `runtime_service_runner.py` — `b79ceb3260d5afa171a70ddab747b897d10de0b8`.
- `runtime_supervisor.py` — `366dc3e91813f1798e3a19eab761d4b2ea5c646b`.
- `runtime_watchdog.py` — `b1d72d2aa624156092974d0f6b82a788f82c666d`.
- `runtime_operations.py` — `17708d83c2d6d8a72cec35a4dc6e6995f9e7dd03`.
- `worker_supervisor.py` — `bd506560aba10b6e88a0900ade1de94a232a489b`.
- `aqil_authorization.py` — `ecf0cd7e1646e2873b596e704c2a692f1c39ab31`.

The existing supervisors have their own SQLite state writes and thread start paths. Their lifecycle does not account for arbitrary synchronous HTTP requests or independently constructed services. AQIL's attached WI-OPS connection remains a two-file drain concern.

## 6. New finding

**W01-F061 — HIGH — concurrent HTTP ingress is not part of a global mutation drain.**

Mission Control uses `ThreadingHTTPServer` with daemon request threads. The request Handler applies Host/Origin/authentication and route-local authorization, then invokes synchronous services, but the reviewed implementation has no shared mutation-admission lease or HTTP in-flight request counter. RuntimeHost's active-tick drain covers runtime task ticks, not HTTP handlers. A backup coordinator that only stops WorkerSupervisor/RuntimeOperationsSupervisor or waits for SQLite transactions could therefore miss an accepted request between service phases or a request still active while shutdown proceeds.

Required design response: fence new mutation requests before route dispatch; acquire an operation lease before any mutating service call; retain it across all database and artifact phases; count and drain every accepted handler; include process incarnation and lease epoch in durable acknowledgements. A timeout, lost process, unacknowledged handler or unknown caller must abort the capture.

## 7. Deferred regression tests

Added `tests/test_data_estate_http_ingress_contract.py` with six source/configuration regressions:
1. only GET and POST Handler verbs are explicitly implemented;
2. POST ingress checks Host and Origin before route dispatch;
3. the HTTP server uses daemon request threads;
4. runtime task-tick draining is not misclassified as HTTP request draining;
5. the writer registry remains incomplete until the HTTP server participant is attested;\n6. the route-guard inventory is bound to the exact Mission Control source blob.

All six tests are **NOT_RUN**. They were authored only; no test discovery, collection or execution occurred.

## 8. Remaining work and limits

AXIOM-145 advances the HTTP/process inventory, but does not close it:
- Map all 324 route conditions in `config/wi_http_route_guard_inventory_2026-12-14.json` to exact service methods, authorization checks, stores and artifact roots; resolve the 42 guards without recovered path literals and distinguish reads, mutations and mixed/fall-through handlers.
- Reconcile every UI call, dynamic path and non-UI caller against current backend source.
- Run a complete AST inventory across all 173 tracked Python files under `src/` and `scripts/` for SQLite connection creation, ATTACH, transaction begin/commit/rollback, DDL, database-path construction, filesystem writes/replacements/deletes, subprocesses and thread/process starts.
- Inspect every CLI/script/PowerShell entrypoint and scheduled-task definition; distinguish tracked definitions from host-installed instances.
- Reconcile environment variables, user-configured data paths, Docker volumes, deployment process topology and untracked artifact roots with Owner-attested host evidence.
- Inspect all direct constructors and imported service runners outside RuntimeHost and Mission Control.

The writer registry remains `PARTIAL_STATIC_DISCOVERY`, `complete=false`, `quiescence_implementation_present=false`, `activation_allowed=false`. No source-only scan can prove the absence of an out-of-repository writer or a live process.

## 9. Safety and gate state

No database was opened, no filesystem was walked, no backup/restore/migration was run, no process or worker was started/stopped, no provider or poller was activated, and no deployment or external operation occurred.

PR #66 remains OPEN/DRAFT/unmerged. All eight final readiness gates remain false; `automatic_test_execution=false`, `final_suite_authorized=false`, `candidate_sha=null`, and Owner approval remains absent. No behavioral tests were executed.
