# WI Code Reality Deep Audit — Batch 01

**Audit date:** 2026-11-26  
**Repository:** `Neopram/whetzy-intelligence`  
**Inspected implementation baseline:** PR #14 branch `feature/master-continuation-execution-program`, SHA `04554478208b1ef76ea1ebb338fae092082c4ae6`  
**Audit branch:** `audit/wi-code-reality-and-closure-plan`  
**Method:** read-only GitHub source inspection; no repository code executed or modified.

## 1. Scope and evidence standard

The repository tree contains 135 Python source modules under `src/wi/`, 142 test files under `tests/`, 125 Markdown documents under `docs/` and 51 configuration/schema files under `config/` on the inspected PR #14 tree.

This batch adds:
- structural inspection of source module declarations and explicit disabled/blocked markers across the source tree;
- detailed source reading of runtime/session/policy/scheduler, host lifecycle, Mission Control, Whetzy gateway, Founder Wealth/AQIL, accounting/commercial and resource-control modules;
- test-method inventory for 12 high-value test files;
- inspection of the CI workflow and the ten most recent Actions runs for the implementation branch.

**This is not yet a line-by-line semantic sign-off of all 135 source files or all 142 test files.** Filename/signature inspection is not equivalent to behavioral verification. No test result is marked PASS by this document.

## 2. Executive findings

### FND-01 — Runtime host is constructible, but not automatically operational
**Evidence**
- `src/wi/mission_control.py`: startup only calls `build_runtime_host` when `WI_PREPARE_RUNTIME_HOST=true`; the status endpoint reports runtime `not_started`.
- `attach_runtime_host` returns `PREPARED_NOT_STARTED` and `workers_started=false`.
- `src/wi/runtime_service_runner.py` explicitly says it is not invoked by RuntimeHost construction and requires a deployment-specific Windows/systemd service entrypoint.
- `RuntimeServiceRunner.start_workers` defaults to false.
**Reality:** runtime components, supervisor, schedule poller and worker supervisor are implemented as classes and assembled into a host; the default Mission Control path does not start them. Host preparation is not production operation.
**Closure:** supply explicit Owner-controlled startup/service entrypoint, service installation/runbook, readiness and shutdown behavior, then prove process lifecycle in integration tests. Keep worker execution opt-in.

### FND-02 — Runtime principal manifest is empty
**Evidence:** `config/runtime_principals.json` contains `"principals":[]` and `default_enabled:false`.
**Reality:** no agent identity is enabled by this configuration. `build_runtime_host` derives principals from this list, validates profile/version and independently assessed skills, then creates sessions and worker pool only if prerequisites exist.
**Closure:** register only specifically approved agents; prove profile match, assigned runtime version, independent skill evidence, scoped capabilities, encrypted artifact/context readiness and resource budgets. Do not populate agents by inference.

### FND-03 — Environment identity defaults conflict with canonical FGT runtime identity
**Evidence:** Mission Control's standalone `main()` constructs `OwnerSessionAuthority` with `WI_OWNER_ID` defaulting to `owner`; `build_runtime_host` defaults `WI_OWNER_ID` to `FGT` and `validate_runtime_owner_identity` rejects any other configured identity.
**Reality:** unless environment configuration aligns `WI_OWNER_ID=FGT` and the owner session authority uses the same identity, runtime host preparation fails closed. Runtime session secret also must be provisioned as a 64-character hexadecimal value or via an injected secret manager.
**Closure:** centralize one validated environment/config source; add startup preflight and tests for missing, mismatched and malformed secrets. Never silently rewrite Owner identity.

### FND-04 — Whetzy is read-only at the gateway, but the complete integration is not wired
**Evidence**
- `WhetzyGovernanceGateway.ALLOWED_RESOURCES` only allows `github.repository.metadata` and `github.repository.source`; only public/internal data classes and `github_read_only` environment are grantable.
- `WhetzyGitHubReadAdapter` is assembled conditionally in `build_runtime_host` only when both gateway and client exist.
- Mission Control exposes Whetzy status, summary and stewardship proposals, but no route invoking `whetzy_github_reader.read_source_file`, nor an implemented Whetzy API connector in the inspected handler.
- `config/whetzy_integration_manifest.json` includes `improvement_proposals:draft_write`, while the gateway's actual allowlist is read-only and contains no proposal-write resource.
- `config/whetzy_integration_manifest.json` is disabled and says exact API contract/staging verification are prerequisites.
**Reality:** an exact-commit read authorization gateway and GitHub reader adapter exist; the end-to-end Mission Control/API integration and advertised draft-write capability do not. This preserves the first-phase read-only boundary.
**Closure:** reconcile manifest and code contract; add explicit route/service integration only after approval; use synthetic tenant and redacted/minimized data; verify read-only credential; add API-level negative tests for every forbidden Whetzy scope. Do not enable draft-write merely to match the manifest.

### FND-05 — Whetzy grant evidence reference is not independently resolved as an approval
**Evidence:** `create_read_grant` requires a non-empty `reason_ref` and stores it in the `approval_ref` column; the inspected method does not query or verify a separate Owner approval record before issuing the grant.
**Reality:** Owner authentication and exact-scope constraints are enforced, but the evidence/approval reference is an opaque string at this layer. A reference's presence is not proof that the referenced approval exists, belongs to FGT or authorizes this exact grant.
**Closure:** bind grant creation to a verifiable, single-use FGT approval artifact whose digest covers agent, repository, commit, resource, purpose, data class, expiry and quota. Add tampering, foreign-reference, expired-approval and replay tests.

### FND-06 — AQIL research pipeline is a planning registry, not a backtesting engine
**Evidence:** `src/wi/aqil_research_pipeline.py` records immutable run plans, checks preregistered manifests and chronology, but `execute_run` always returns `executed:false`; execution and holdout access are explicitly disabled. Dataset payload ingestion and independently verified rights are not provided by this module.
**Reality:** research governance and run-plan validation exist; actual historical data loading, point-in-time dataset reconstruction, backtest execution, clean-room reproduction and holdout evaluation are not operational.
**Closure:** complete data-rights provenance, point-in-time ingestion, reproducible execution engine, statistical tests, independent model-risk review and separate holdout access control before marking any backtest capability operational.

### FND-07 — Founder personal wealth compartment has a real boundary, but no operational portfolio data services
**Evidence:** `FounderWealthBoundary.authorize` permits policy-read only; all data operations deny. Snapshot explicitly reports personal data absent, portfolio services not operational and tests not executed. Runtime host assembles a separate personal database and encrypted artifact vault conditionally.
**Reality:** separation policy and some infrastructure assembly exist; intake/reconciliation/risk services are provider/encryption gated and not proven operational.
**Closure:** validate approved Windows DPAPI/secret provider, encrypted intake, export/deletion/retention, reconciliation and Decimal risk analytics with synthetic data first. Never import personal assets without an explicit Owner action.

### FND-08 — Financial/accounting modules are internal control foundations, not certified finance operations
**Evidence:** double-entry ledger and reconciliation/control modules exist; accounting policy/document/period-close modules explicitly report statutory accounting `NOT_CERTIFIED`, tax treatment `UNASSESSED`, filing/payment/cash movement disabled. External payment integrations require verifier adapters.
**Reality:** internal bookkeeping primitives and workflow controls exist; statutory accounting, tax advice/filing, bank reconciliation against authenticated statements, settlement and movement of money are not production-ready.
**Closure:** independent accounting review, jurisdiction-specific professional validation, authenticated source evidence, provider signature verification, reconciliation controls, immutable posting/reversal tests, recovery drills and external assurance. No real money movement in the technical closure phase.

### FND-09 — Token work is readiness/specification and paper simulation only
**Evidence:** token readiness, contract specs, tokenomics scenarios, disclosures, paper market and participation modules exist; overview kill switches mark issuance, compilation, signing, wallet/custody, RPC, minting, transfers, live orders, publication, fundraising and distribution disabled. Contract specs report not compiled/not deployed/not security reviewed.
**Reality:** design records, scenarios, paper market and governance controls exist; no deployable/security-audited contract or live token/custody/market operation is established.
**Closure:** keep disabled. Require legal classification, independent smart-contract security audit, formal verification, deployment rehearsal, key custody design, jurisdiction and Owner approvals before any future live path.

### FND-10 — Evolution engine has no sandbox adapter in runtime assembly
**Evidence:** `build_runtime_host` constructs `EvolutionEvaluator(..., sandbox_adapter=None)`.
**Reality:** candidate registry and evaluation workflow are present, but no execution sandbox is injected in the assembled host. A registered candidate must not be interpreted as executed or validated.
**Closure:** implement an isolated reproducible sandbox with network disabled, resource/time limits, artifact provenance, deterministic test harness, independent review and rollback. Until then report evaluator unavailable/blocked.

### FND-11 — Hosted CI has not supplied valid execution evidence
**Evidence**
- `.github/workflows/ci.yml` intends Python compileall, JSON parsing, Node syntax check for `ui/app.js` and `unittest discover -s tests`.
- Ten most recent runs on the inspected branch all have conclusion `failure`.
- Latest run #3040 / Actions run `45690399409`: job `unit-tests`, `runner_id=0`, empty runner name and `steps=[]`.
**Reality:** these runs failed before any CI step executed. They do not prove tests fail, and do not prove they pass.
**Closure:** provision an approved runner or use the documented zero-cost local verification environment; capture full logs and exact commit SHA. Expand CI to syntax-check every UI JavaScript file, package/install test, lint/type checks as applicable, security/dependency scan and integration contracts.

### FND-12 — Mission Control UI routes have static path overlap, but no end-to-end contract proof
**Evidence:** static comparison found 154 distinct literal API endpoint strings in `ui/app.js`; every literal appeared somewhere in `mission_control.py`.
**Reality:** this only proves path-string overlap, not that each method, payload schema, authorization, error state or returned response matches the UI. Mission Control is a 3,462-line single handler and needs systematic route-to-service contract testing.
**Closure:** generate an endpoint inventory (method/path/auth/body/schema/service/UI consumer), then contract-test every route and UI action. Add browser smoke tests for the critical flows.

## 3. Focused test inventory

The following test files were fetched and their test methods inventoried. Counts are test methods present in source, not executed results.

| Test file | Methods | Coverage focus |
|---|---:|---|
| `tests/test_policy.py` | 13 | default deny, exact grants, quota, R3/R4 approval, reserved actions |
| `tests/test_runtime.py` | 23 | sessions, cancellation, provider budgets, artifacts, tool idempotency |
| `tests/test_scheduler.py` | 26 | leases, concurrency, retries, audit rollback, uncertain effects |
| `tests/test_whetzy_gateway.py` | 17 | exact repo/ref, read allowlist, expiry, quota, revocation |
| `tests/test_founder_wealth_boundary.py` | 6 | owner-only, compartment isolation, data operations denied |
| `tests/test_aqil_research_pipeline.py` | 3 | blocked run plan, chronological folds, owner authentication |
| `tests/test_runtime_supervisor.py` | 20 | bounded tick, durable progress, interruption, no replay |
| `tests/test_operations.py` | 3 | department catalog, plans, venture evidence gates |
| `tests/test_whetzy_stewardship.py` | 4 | isolated lifecycle, owner release gate, review conflict |
| `tests/test_resource_budgets.py` | 22 | explicit limits, idempotency, settlement, alerts |
| `tests/test_mailbox.py` | 17 | authentication, encryption, retry, retention, append-only events |
| `tests/test_model_gateway.py` | 11 | free verified models, data-class/region constraints, evidence freshness |

## 4. CI coverage gap

Current CI runs:
1. `python -m compileall -q src tests`
2. parse every `config/**/*.json`
3. `node --check ui/app.js`
4. `PYTHONPATH=src python -m unittest discover -s tests -v`

Gaps to close:
- no observed successful runner execution on this branch;
- no Node syntax check for `ui/quant-lab.js` or any other shipped JS;
- no browser-level smoke/E2E test;
- no route-by-route API contract coverage report;
- no explicit package build/install test for `pyproject.toml`;
- no static type/lint/security/dependency audit step;
- no Windows-native verification for DPAPI/service management;
- no database migration compatibility/restore drill in the CI workflow.

## 5. Next deep-audit batches

The source inventory remains 135 modules. This batch's structural scan and targeted deep reading should be followed by these semantic passes:

- **Batch 02 — Governance, institutional democracy, decision journal, memory/continuity:** inspect all transition invariants, authenticated actor boundaries, append-only semantics, memory ACLs, source provenance and lifecycle.
- **Batch 03 — Agent Academy, profiles, career, merit, succession:** trace prerequisites, assessor independence, evidence authenticity, certificate issuance/revocation, promotion and succession authority.
- **Batch 04 — Opportunity, commercial, marketplace, product studio:** trace every stage gate from opportunity to artifact, release, offer, order, payment event, fulfillment and revenue assurance.
- **Batch 05 — Accounting, treasury, tax, recovery:** trace ledger posting/reversal, reconciliation, reviewer qualifications, period lock, backup/restore and external evidence.
- **Batch 06 — AQIL, market data, portfolio, quant and token:** inspect formulas, numeric stability, time-series bias, Decimal boundaries, paper fills, review independence and disabled live paths.
- **Batch 07 — UI, HTTP, connectors, provider/model, PDF/web ingestion:** route contracts, SSRF, prompt injection, model/provider evidence, credential isolation and external data handling.
- **Batch 08 — every test method, fixtures, mocks, skips, coverage gaps and mutation/adversarial tests:** map each test to a requirement and source symbol; execute only in a controlled environment once authorized.
- **Batch 09 — docs/config reconciliation and canonical backlog:** reconcile all 125 docs, 51 config/schema files, 142 tests, 18 CAPs, 12 waves and 205 legacy controls without deleting history.

## 6. Status vocabulary

- `IMPLEMENTED_FOUNDATION`: source implementation exists; no claim of end-to-end operation.
- `BLOCKED_BY_DESIGN`: code deliberately refuses execution pending approvals, data or external assurance.
- `ASSEMBLED_NOT_STARTED`: object is constructed but no service/worker/poller is started.
- `CONFIGURED_EMPTY`: manifest or registry exists but contains no enabled principals/credentials.
- `INTEGRATION_GAP`: module exists but no verified end-to-end call path.
- `TESTS_PRESENT_NOT_EXECUTED`: tests exist but no valid run evidence.
- `VERIFIED`: only after successful tests on a pinned SHA, independent review and evidence reference.

No item in this report is promoted to `VERIFIED` merely because its test file exists or its implementation branch is mergeable.
