# WI — Automated Completion and Final Test Programme

**Date:** 2026-12-09 · **Repository:** `Neopram/whetzy-intelligence`
**Snapshot:** `21a06908cb0f72b3223bee1441b985b418a9a691` · **PR:** #66 · **Status:** Draft
**Owner order:** author the complete test system now; do not execute behavioral tests until documentation, implementation, integration and operational reality are complete.

## 1. Verified state at this snapshot
The Git tree contains 991 files: 356 Python files, 188 files under `tests/`, 94 configuration JSON files and 450 documentation Markdown files.
The test tree contains 186 Python test files and two JavaScript/TypeScript test files; the browser suite contains only `tests/e2e/headquarters.spec.ts`.
The exact-source push workflow on this SHA historically reported 1,915 Python tests and one Chromium Headquarters navigation smoke test passing.
That historical run predates this deferral order; it is baseline evidence, not permission to run tests on later commits.
The canonical technical-closure manifest contains 18 workstreams: eight `IN_PROGRESS` and ten `NOT_STARTED`.
The requirement ledger contains 70 requirements: 61 `DISCOVERED` and nine `IMPLEMENTATION_IN_PROGRESS`; none are recorded `VERIFIED` in its summary.
The README says the host is `PREPARED_NOT_STARTED`; workers, operations polling and providers are dormant by default.
The README also states that full operational round trips, external evidence verification, provider invoice metering and deployment verification remain open.
The sole browser E2E test checks Headquarters loading and division navigation; it does not exercise a complete mission, agent, provider or recovery journey.
The Docker build creates a private image only; it is not a deployment or proof of a running production service.

## 2. Keep the denominators separate
`docs/ROADMAP.md` defines canonical institutional phases 00–20; these are product/institution capability scope, not the technical closure workstreams.
`config/wi_code_closure_workstreams.json` defines W00–W17; these are engineering assurance work packages and dependencies, not a second product roadmap.
Legacy 12-wave / capability plans, the 120-probe assurance atlas and the 70-requirement registry are crosswalks, not interchangeable completion denominators.
Do not average phases, waves, capabilities, files, tests or workstreams into a vanity percentage.
Every future progress figure must state its scope, denominator, excluded items, evidence SHA and whether its state is documented, implemented, integrated, tested or operational.

## 3. Why WI is not complete
W00/W01 still need a reconciled baseline, branch provenance, full artifact classification, material entrypoint map and requirement-to-test traceability.
W02 needs reviewed module ownership, dependency cycles, state boundaries and architecture fitness functions.
W03/W04/W05/W06 need complete config-consumer mapping, privileged-surface coverage, database ownership, migration guarantees and writer-level authorization evidence.
W07/W08/W09 need budget concurrency, idempotency, lease fencing, shutdown, mailbox, agent and mission lifecycle proof.
W10/W11 need evidence-grounded retrieval, provider controls, route authorization, UI/API contracts, accessibility and full user journeys.
W12 is in progress, but test deferral, release packaging, evidence retention and supply-chain gates must be made coherent.
W13–W17 still require recovery, independent adversarial review, cross-component workflows, live operational runbooks and independent closure acceptance.
Product reality is also incomplete: prepared services and dormant workers are intentionally not described as an active autonomous institution.
Three additional Draft PRs (#62, #64 and #65) cover release consolidation, Cloudflare deployment documentation and the Windows desktop kit; they need a no-loss integration crosswalk.
PR #66 is based on `audit/axiom-wi-2026-12-01`; its head is 1,048 commits ahead of that base, while the branch is two commits behind `main`.
`main` is two commits ahead with AXIOM session documentation; the PR diff is large and must not be merged or retargeted by assumption.

## 4. Enforced test-execution policy
Automatic `push` and `pull_request` workflows must perform static inventory, schema/contract validation and image build only; they must never invoke unit, browser or behavioral suites.
`scripts/verify_wi.py` must default to static-only and refuse test execution unless the final gate is satisfied.
Final execution requires every readiness gate true, a recorded Owner approval reference, explicit Owner confirmation at dispatch and the `FINAL_FULL_SUITE` workflow mode.
The gate remains false by default; an unavailable runtime, missing evidence or unknown requirement blocks execution rather than being treated as success.
CI must not install Playwright or launch browsers in static-only mode; the renderer JavaScript test is also deferred with the behavioral suite.
Static AST, schema and configuration inventories are allowed during implementation because they inspect structure without executing behavioral test cases.
Never use skipped tests, blanket `xfail`, permissive mocks or vacuous assertions to make a suite appear green.

## 5. Complete test portfolio to author
**Unit and invariant:** pure domain rules, state transitions, serialization, decimal arithmetic, identity separation, idempotency and append-only guarantees.
**Property-based and generative:** randomized payloads, state-machine sequences, schema boundary values, event ordering and budget arithmetic.
**Fuzz and parser:** malformed JSON, PDF/document ingestion, URL handling, headers, Unicode, oversized payloads and hostile imported content.
**Contract and schema:** every config schema, API request/response, CLI contract, event type, migration version and UI/API payload pair.
**Integration:** service-to-store, runtime-to-policy, scheduler-to-worker, mailbox-to-agent, model gateway-to-adapter and accounting-to-reconciliation paths.
**Authorization and security:** forged/expired/revoked sessions, scope escalation, IDOR, cross-compartment access, SSRF, secret leakage and prompt injection.
**Concurrency and race:** duplicate dispatch, lease expiry, simultaneous reservations, revoke-during-write, approval races and duplicate external outcomes.
**Persistence and migration:** fresh install, upgrade from every supported schema, rollback boundaries, foreign keys, transaction atomicity and corruption detection.
**Backup and recovery:** snapshot consistency, encrypted backup, restore to a clean database, ledger-chain validation, crash points, RPO/RTO evidence and rollback.
**API/HTTP:** authentication, authorization, error envelopes, status codes, rate limits, retries, pagination, stale data and mutation-free denied paths.
**Browser E2E:** Owner journeys, Mission Control, agent lifecycle, approvals, mission dispatch, task review, artifact inspection, budget and shutdown flows.
**Accessibility and visual:** keyboard-only navigation, focus order, semantics, contrast, screen-reader labels, responsive layouts and screenshot regressions.
**Model/RAG evaluation:** source attribution, retrieval recall, unsupported-claim handling, prompt-injection resistance, tool selection and output-schema adherence.
**Model reliability:** deterministic offline mode, provider outage, timeout uncertainty, retry safety, budget ceilings, quota exhaustion and model substitution controls.
**Performance and soak:** bounded CPU/RAM, queue throughput, database contention, response latency, long-running supervisors and resource leak detection.
**Fault injection and chaos:** process death, disk full, network loss, provider timeout, audit-store failure, partial writes and restart reconciliation.
**Supply chain and packaging:** dependency/license audit, SBOM, reproducible wheel/image, pinned actions, signature/provenance, Windows install/update/uninstall.
**Operational acceptance:** clean-environment installation, local runtime readiness, health/telemetry, backup restore, incident drill, disable/kill-switch and rollback.
**Financial safety:** paper-only order paths, deterministic limits, reconciliation, decimal precision, no withdrawal keys and proof that live trading stays disabled.

## 6. Automation design using the model and repository
Use the model as planner, code analyst, test author, reviewer, documentation synchronizer and evidence summarizer; never treat model confidence as proof.
Generate a requirement-to-symbol-to-contract-to-test graph from the canonical manifest, AST inventory, schemas, API routes, imports and database writers.
Use one bounded work package per dependency-ready workstream; each package contains scope, acceptance IDs, owners, change plan, test plan and rollback.
Have separate review passes for implementation correctness, hostile-input security, privacy/data boundaries, operational failure and documentation drift.
Use deterministic scripts for counts, schema refs, branch ancestry, changed-file coverage and evidence SHA binding; let the model explain findings, not invent them.
Generate missing tests from the acceptance contract, then statically inspect test assertions for meaningful setup, positive path, negative path and mutation evidence.
Build test fixtures from synthetic data factories; use fake providers and isolated databases, and label all fakes so they cannot be mistaken for real integrations.
Keep a machine-readable final gate and a test catalog linked to W00–W17 and phases 00–20; never infer coverage from test filenames alone.
At final freeze, run the complete suite once on an immutable SHA, then rerun only after a defect fix creates a new candidate SHA.
Preserve JSON reports, browser traces, screenshots, logs, SBOM, migration/restore receipts and independent-review decisions as immutable evidence artifacts.

## 7. Completion order and final gate
First reconcile all authoritative documents, duplicate plans, acceptance IDs, open PRs and branch ancestry; then finish the artifact and consumer inventory.
Next close architecture, configuration, identity, persistence, ledger, budgets, scheduler, agent lifecycle, providers, API/UI and operational contracts in dependency order.
Author tests alongside each implementation change, map every test to requirement IDs and mark them `AUTHORED_NOT_EXECUTED` until final authorization.
Before execution, require documentation complete, all mandatory code implemented, all interfaces integrated, actual local runtime operational, recovery available, security reviewed and independent acceptance recorded.
Require no unresolved P0/P1, no unknown in-scope acceptance item, no undocumented external effect and no unapproved cost or production dependency.
Then obtain explicit Owner authorization, freeze the exact SHA, preserve the clean tree and run the complete final matrix in Python 3.12/3.13 plus browser and operational profiles.
A final pass means only the tested scope passed; production certification still requires its own authorized deployment, monitoring and restore evidence.

## 8. Immediate implementation in this change
Add a fail-closed final-verification gate, a schema, a gate-checker and regression tests; author these tests but do not execute them.
Replace automatic full-test CI with static-only CI and an explicitly gated manual final-suite path.
Protect the local unified verifier so its default invocation cannot execute unit, renderer or browser tests.
Update the local verification runbook, this plan and the documentation index; leave all test-execution gates false.
Keep PR #66 Draft and unmerged; reconcile the two `main`-ahead AXIOM sessions and sibling release/desktop/deployment PRs before any integration decision.
At no point may a model estimate, passing image build or static inventory silently set a final-readiness gate to true.
Every authored test must identify its requirement IDs, test type, positive/negative case, expected persisted evidence and reason it remains unexecuted.
Keep test authoring, test execution, test pass, independent review and operational proof as separate states in every report.

**Current decision:** implementation and test authoring continue; behavioral test execution is deferred until the documented, coded and operational project is complete and the Owner explicitly authorizes the frozen final run.
