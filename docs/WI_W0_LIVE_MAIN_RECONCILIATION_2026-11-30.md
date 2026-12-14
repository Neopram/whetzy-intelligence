# WI W0 — Live main reconciliation and next-wave execution baseline

**Snapshot date:** 2026-11-30  
**Timezone:** Europe/Athens  
**Repository:** `Neopram/whetzy-intelligence`  
**Branch:** `main`  
**Exact HEAD:** `d9b7c076606086d26bfb819629fb058b9ece387a`  
**Mode:** repository audit; no deployment, Whetzy credential access, customer-data access or autonomous activation.

## 1. Executive conclusion

WI is an extensively implemented institutional software base, but it is not yet a certified operational institution. The exact current `main` contains the governance/runtime services, JARVIS mission-contract and dispatcher foundations, Academy and evidence services, memory/context/artifact stores, financial/research workspaces, Mission Control/Headquarters, private deployment code and Whetzy read-boundary primitives.

The largest remaining gap is not another architecture layer. It is **end-to-end composition and operational proof**: a request must pass through authenticated intent, contract, plan, approval, dispatch, qualified execution, independent review, durable artifact/evidence, recovery and an honest Founder report.

This snapshot does not recalculate the historical functional scorecard or promote any acceptance control.

## 2. Exact repository snapshot

The GitHub recursive tree for the recorded HEAD returned 810 paths:
- 334 `.py` files.
- 174 Python test files.
- 5 JavaScript/TypeScript/TSX files (one JavaScript test).
- 79 JSON files.
- 347 Markdown files.

These are tracked-file inventory counts, not counts of capabilities, tests passed, live services or operational agents.

## 3. PR and CI state

| Item | Exact observed state |
|---|---|
| PRs #41–#46 | Merged; latest merge PR #46 at `d9b7c076606086d26bfb819629fb058b9ece387a` |
| PR #47 | Open, Draft, based on current main; mission proposal idempotency; head `d7d12d5360e4b0d97d316895c5292d8d2a6784ab` |
| PR #10 | Open, Draft; 62 commits; stale base `bb51d49097b9f0c00734f32b4b05570a9b5349ec`; separate ancestry/content review required |
| Exact-HEAD Actions run | `46322649688`; push event for `d9b7c07`; failure before steps |
| PR #47 Actions run | `46323188359`; exact PR head `d7d12d5`; failure before steps |
| Runner evidence | Both jobs have `runner_id=0`, blank runner name and empty step arrays |
| Exact-SHA tests | Not executed |
| Docker build | Not executed |
| Deployment | Not performed |

The Actions result is an infrastructure/runner failure, not a test assertion failure. It is also not a passing result. PR #10 is not a safe replacement release path: its historical base is not the current `main` and it must receive a separate ancestry/content review.

## 4. Acceptance baselines and denominator discipline

### 4.1 Legacy master controls

The current checked-in `config/master_continuation_acceptance.json` has 214 items:
- 4 PASS (1.87% of the historical registry).
- 141 IN_PROGRESS (65.89%).
- 67 NOT_STARTED (31.31%).
- 2 BLOCKED (0.93%).

Its baseline date is 2026-11-24 and baseline commit is `3390553a993cfed5b0e81482a9c477b0021bdc23`. Those labels have not been revalidated at current HEAD and must remain historical until evidence is refreshed.

### 4.2 WI 2.0 capabilities and waves

The checked-in WI 2.0 registry declares 0/18 accepted capabilities; CAP-07 is NOT_STARTED and CAP-14 is BLOCKED. Its baseline also points to the older 2026-11-24 snapshot. Legacy W0–W11 have no closed wave: W0–W10 IN_PROGRESS and W11 BLOCKED.

### 4.3 Crosswalk

The 205-record legacy-to-CAP mapping contains 204 unique IDs, one duplicate-ID collision and review state `ALL_PROPOSED`. It is not accepted.

Do not add or average:
- 214 legacy controls;
- 18 capabilities;
- 12 W0–W11 waves;
- 12 AOS waves;
- 13 WI OS programmes;
- canonical phases 00–20;
- WI 3.0 stages A–F;
- ten implementation leaps.

These are separate taxonomies and acceptance scopes.

## 5. Roadmap crosswalk — where each current activity belongs

| Work | Correct programme placement | What the latest repository state means |
|---|---|---|
| Live inventory, PR ancestry, acceptance reconciliation | W0 / WI-OS-00 / WI 3.0 Stage A / AOS-0 | Material progress; current snapshot exists here, but source-to-test mapping and registry refresh remain |
| Founder identity, policy, storage, lifecycle and recovery | W1 / WI-OS-01, 02, 04, 09 / Stage B | Foundations implemented; host/recovery assurance incomplete |
| JARVIS request, MissionContract, plan and dispatch | W2 / WI-OS-02, 05, 06 / AOS-3, 4, 6, 7 / Stage C | Contract-to-plan bridge exists; natural-language assumptions, approval UX and full round-trip still open |
| Academy, skill evidence and qualified roster | W4 / WI-OS-05, 06 / AOS-2, 8 / Stage C | Academy foundations exist; runtime principal manifest remains empty |
| Whetzy read-only integration | Canonical phases 07–08; legacy W0/W10; WI-OS-05/06; AOS-0/11 | Read gateway/reader code exists; no real connection or end-to-end route |
| Virtual Headquarters and desktop | W2/W10/W11; WI-OS-07; AOS-11 / Stage D | UI and projection exist; runtime-backed E2E and accessibility proof remain |
| Private deployment and certification | W11 / WI-OS-09, 10, 12 / Stage B then Stage F | Windows bootstrap merged; Owner-host setup, restore proof, private access and release evidence are pending |

**Read-only is a connector trust boundary, not a restriction on WI's internal operation.** WI may maintain its own memory, plans, records and proposals under its own authority. Access to Whetzy remains observer-only until the exact external grant and evidence chain exist.

## 6. AOS and WI OS status from their latest programme records

### AOS-0 through AOS-11

| AOS | Latest documented source status | Remaining proof/work |
|---|---|---|
| AOS-0 Forensic inventory | PARTIAL | Exact-HEAD non-Python/dynamic and full caller audit |
| AOS-1 Identity alignment | Foundations implemented | Cross-registry consistency and profile lineage |
| AOS-2 Skill evidence | PARTIAL | Canonical IDs, dispatch joins and evidence expiry/generation |
| AOS-3 Mission contract | PARTIAL | Full safety/resource/acceptance contract and natural-language assumption capture |
| AOS-4 Assignment | First proposal primitive implemented | Team integration and dispatch revalidation |
| AOS-5 Collaboration/review | PARTIAL | Team lifecycle, conflict graph, reservations and reviewer effectiveness |
| AOS-6 Context Composer | First ContextManifest primitive implemented | Retrieval/ranking, persistence, runtime binding and ACL race proof |
| AOS-7 Runtime/model | Foundations implemented, dormant | Evidence, model eligibility, budgets and controlled operational integration |
| AOS-8 Academy/Foundry | Foundations implemented; inactive | Qualify a cohort and connect career evidence to assignment |
| AOS-9 Institutional cognition | PARTIAL | CIF evidence envelope must be fully runtime-bound |
| AOS-10 Reliability/continuity | PARTIAL | Unified outcome scorecard, recovery and reviewer/resource metrics |
| AOS-11 Mission Control/HQ | PARTIAL | Runtime-backed projections and browser E2E |

### WI-OS-00 through WI-OS-12

The 13 programme definitions are a work breakdown structure, not 13 deployed services. Current overall placement:
- WI-OS-00: architecture/inventory documented; exact evidence audit continues.
- WI-OS-01/02/04: core authority, kernel and isolation foundations exist; integrated assurance incomplete.
- WI-OS-03: partial adapters; no cluster/VM operation claimed.
- WI-OS-05/06: cognitive and executive capabilities partial; request-to-reviewed-outcome loop incomplete.
- WI-OS-07/08: Mission Control/UI and API contracts exist; desktop-grade UX, universal search and compatibility are incomplete.
- WI-OS-09: ledger/telemetry/supervisor foundations exist; restore and incident drills open.
- WI-OS-10: release/migration foundations; signed servicing and rollback not proven.
- WI-OS-11: design/proposal foundation only; no self-deploying authority.
- WI-OS-12: not certified.

## 7. Whetzy read-only integration — source reality

### Implemented foundations

- `src/wi/whetzy_gateway.py`: fail-closed grants restricted to repository `Neopram/whetzy`, immutable commit SHA, metadata/source resources, `github_read_only`, public/internal data class, exact principal and scope binding, expiry, quota, replay rejection, transaction-bound ledger events and audit outbox for failed revocation audit.
- `src/wi/whetzy_github_reader.py`: injected token-provider contract, exact repository and read permissions, redirect denial, immutable ref, path/extension allowlists, content-size limits, blob digest check and secret/PII quarantine.
- `src/wi/whetzy_integration_status.py`: honest status projection; live connectivity and business metrics are not inferred.
- `src/wi/whetzy_stewardship.py`: local WI proposal lifecycle, not a remote Whetzy write path.
- Fake-client tests exist for grant, quota, revocation, source filtering, secret/PII denial, integrity and status behavior.

### Not implemented/connected yet

1. No concrete secret-manager-backed GitHub token provider; only a protocol and injected credential envelope exist.
2. No dedicated Mission Control route calls the source reader. Current `/api/whetzy/*` exposes owner-gated status and local stewardship projections only.
3. No synthetic Whetzy staging principal, live handshake, actual source read or staging contract test exists.
4. **Closed in source by merged PR #44:** grant creation now requires a live FGT Owner session in the grant/ledger transaction and binds the exact grant scope to the Owner-authenticated `whetzy.read_grant_created` EventLedger event ID plus SHA-256 digest. Each authorization revalidates the event, exact payload, digest, event hash and immediate predecessor link before quota use. `reason_ref` is supporting rationale, not approval proof. Residual limitation: this verifies the referenced event and immediate predecessor, not a full historical EventLedger scan or tamper-proof storage against a database administrator; exact-SHA tests and independent security review remain unexecuted.
5. Product analytics, aggregate learning metrics, content quality, release telemetry and finance sources are not connected.
6. No writes to Whetzy are implemented or authorized.

### Manifest correction in this tranche

The previous manifest placed `improvement_proposals:draft_write` in `allowed_scopes`, although the gateway supports only metadata/source reads and no remote proposal endpoint exists. The updated 1.1 manifest now:
- lists only `github.repository.metadata:read` and `github.repository.source:read` as allowed;
- moves product/curriculum/aggregate/quality/release/admin-redacted reads into `future_scopes`;
- places `improvement_proposals:draft_write` in `deferred_mutation_scopes`;
- preserves `enabled=false` and all forbidden scopes.

This is a contract correction, not a live connection.

### Autonomy discrepancy corrected

The current mandate config sets starting/effective autonomy to level 1 and initial target to level 2. The prior test expected starting level 2. The test now asserts the intended observer-only start (1) and the separate initial target (2). No grant or autonomy level was changed.

## 8. Local/private operations

The following are in `main`: Dockerfile, local launcher, Windows bootstrap, Cloudflare pinned installer/configuration/runner, SQLite online backup and daily backup-task registration.

Still absent in the live environment:
- Owner Windows first-run execution and DPAPI bootstrap token storage.
- Actual local Mission Control start/stop and recovery drill.
- Backup/restore run executed on real WI data.
- Cloudflare Access application and Owner-only policy.
- Cloudflare Tunnel credentials and DNS route.
- Independent WI cloud project/host and deployed instance.
- Exact-SHA verifier, security review, Browser E2E and release smoke evidence.

No Railway project belonging to Whetzy was modified. Do not use it as WI's deployment environment.

## 9. Ordered next backlog

### P0 — W0 evidence closure
- Refresh exact repository/source/test inventory against the current main SHA.
- Reconcile each canonical control to one requirement, owner, source symbol, tests and evidence.
- Resolve the duplicate crosswalk ID explicitly; do not silently deduplicate.
- Refresh the live capability/phase crosswalk without inheriting historical PASS labels.
- Reconcile stale current handoff and Hours scorecard references.

### P0 — Whetzy read-only completion
- Replace opaque `reason_ref` with an approval artifact/digest and single-use binding.
- Add a concrete least-privilege credential source with independently attested repository permissions, expiry, rotation and revocation.
- Add a dedicated Owner-invoked read route with server-bound scope/purpose and untrusted-content quarantine.
- Add a synthetic staging repository/tenant and record real read, audit, revocation and no-write evidence.
- Keep product/business/financial sources disabled until separate privacy/rights/owner approval.

### P0 — WI OS Stage B local core
- Execute the Windows bootstrap on the Owner host.
- Verify Owner secret ACL/DPAPI storage, startup/shutdown, loopback-only binding and process lifecycle.
- Execute SQLite backup, restore, integrity and ledger-chain verification.
- Prove offline operation and safe holding of every external side effect.

### P0 — Stage C mission round-trip
- Finish Founder intent → MissionContract with assumptions/questions → plan preview → exact FGT ratification → dispatcher → bounded run → independent review → outcome report.
- Finish reviewer reservation, capacity, conflict graph, expiry and reassignment.
- Complete mission-wide provider/compute/time/context/artifact budget reservations.

### P1 — Operations/UI
- Bind Mission Control and Headquarters exclusively to persisted events/real telemetry.
- Finish browser E2E, keyboard/accessibility, error-state and responsive coverage.
- Complete observability, incident and resource dashboards.

### P2 — Later expansion
- Qualified 3–5 principal pilot only after Stage B/C proof.
- Local/fake VM adapter and isolation tests before any node provisioning.
- Optional providers only after terms, privacy, quota, cost and benchmark review.
- W8/W9/W10/W20 expansion only on their own research, legal, accounting and Owner-approval evidence.

## 10. Decision and status vocabulary

For every capability, report separate states:
- `DOCUMENTED`
- `IMPLEMENTED`
- `INTEGRATED`
- `TEST_AUTHORED`
- `TEST_EXECUTED`
- `TEST_PASSED`
- `SECURITY_REVIEWED`
- `CONFIGURED`
- `CONNECTED`
- `PROVISIONED`
- `ACTIVE`
- `PRODUCTION_VERIFIED`

A code merge does not promote a capability to connected, active or production-verified. A runner that never starts a job does not produce test evidence. A profile is not a runtime principal. A gateway is not a connected source. A backup utility is not a restore drill.

**Snapshot disposition:** W0 materially advanced but not closed; WI OS Stage B prepared but not operationally proven; Stage C partially implemented; Whetzy read-only foundations exist but connector is not connected; W11 remains blocked. No tests were executed or acceptance controls promoted by this assessment.


## Security follow-up — Whetzy read-grant Owner evidence — 2026-11-30

A subsequent security branch based on the snapshot above adds an exact-scope Owner approval binding to the Whetzy read gateway. The source now records the FGT-authenticated grant-creation EventLedger event ID and a SHA-256 digest of the immutable grant scope, and revalidates the event before quota use. It also advances the gateway policy to v2 so older/unbound grants fail closed.

This supersedes the earlier snapshot's statement that WHT-01's approval reference remained only an opaque string, once this branch is merged. The token-provider, Mission Control read-route, synthetic staging connection and live Whetzy data gaps remain. Tests are authored, not executed.


## Whetzy GitHub App credential provider — follow-up to 2026-11-30 snapshot

A subsequent implementation branch now provides a dedicated GitHub App installation-token provider and current-user Windows DPAPI credential vault. The provider requests one-repository, read-only tokens, validates repository/permissions/expiry, caches them in memory only and is exposed through explicit RuntimeHost opt-in. The config remains disabled and NOT_CONFIGURED. No App/installation/PEM/token was created or connected, no Whetzy source read occurred, and no Mission Control read route or staging test was added.


## Credential-vault and token-provider hardening addendum — 2026-11-30

The GitHub App provider implementation adds explicit in-memory token-cache invalidation, strict profile/scope validation, Windows-only DPAPI enforcement, vault-path isolation outside the repository, and source PEM ACL restriction before local import. The default profile remains disabled/not configured. This is a prepared capability and not a Whetzy connection.


## 11. Post-PR #46 exact-main refresh — 2026-11-30

**Current main:** `fb911f835606c5fb243af73c59e73a2acfe83dab`.  
**PR #46:** MERGED at this SHA.  
**Tracked tree:** 810 paths — 334 Python files (174 test files), 5 JavaScript/TypeScript/TSX files (one JavaScript test), 79 JSON files and 347 Markdown files. Counts are inventory only, not passing tests or accepted capabilities.

The Whetzy credential provider has advanced from contract-only to source-implemented:
- `GitHubAppInstallationTokenProvider` requests one-repository, read-only installation tokens and validates the GitHub response.
- The private key is held by a separate current-user DPAPI vault; local scripts import it without printing or committing the key.
- RuntimeHost requires explicit opt-in and a validated local `READY_TO_CONNECT` profile; the default profile remains `enabled=false / NOT_CONFIGURED`.

The connector is still **NOT_CONNECTED**: no GitHub App/installation, App private key, Client ID, installation ID or token exists in the account configuration; no Whetzy source-read route or synthetic staging test was added. Effective autonomy remains level 1 / observer-only.

Exact-HEAD Actions run `46322649688` for this main SHA ended before steps on both jobs (`runner_id=0`, no runner name, zero steps). PR #47 run `46323188359` also failed before any step at head `d7d12d5`. Tests remain NOT EXECUTED; no acceptance controls or score percentages are promoted.

The historical 214-control and 18-CAP acceptance baselines remain dated 2026-11-24 and are not recalculated by this refresh.

## 12. Exact-main reconciliation after PR #46 — 2026-11-30

**Reconciled HEAD:** `d9b7c076606086d26bfb819629fb058b9ece387a` (four commits ahead of the earlier `fd4426f` snapshot).  
**PR #46:** merged; this is the current main merge SHA.  
**Tracked tree:** 810 paths — 334 Python files, 174 Python test files, 5 JavaScript/TypeScript/TSX files (one JS test), 79 JSON files and 347 Markdown files. The machine-readable counterpart is `config/wi_current_main_snapshot_2026-11-30.json`.

### Pull requests and exact CI
- Merged PRs #41–#46 are recorded in the machine snapshot.
- Open PR #47 is a Draft based on this exact main SHA. Its current head is `d7d12d5360e4b0d97d316895c5292d8d2a6784ab`; its mission-proposal retry work is authored but unexecuted.
- PR #10 remains a separate 62-commit Draft stack with stale base `bb51d49097b9f0c00734f32b4b05570a9b5349ec`; it is not a current release candidate and needs ancestry/content reconciliation.
- Main Actions run `46322649688` and PR #47 run `46323188359` both failed before workflow steps: jobs report `runner_id=0`, blank runner names and empty step arrays. Neither the unified verifier nor Docker build ran. No test assertion result can be inferred.

### CI policy correction
The current `.github/workflows/ci.yml` declares `pull_request` targeting `main`, `push` to `main`, and `workflow_dispatch`. The older statement in `docs/LOCAL_VERIFICATION.md` that the workflow is dispatch-only is stale and is corrected in this reconciliation branch. The workflow does not itself execute tests unless a runner is actually allocated.

### Status interpretation
This refresh corrects the source snapshot and its machine-readable inventory only. It does not recalculate legacy acceptance percentages, close W0, promote tests to EXECUTED/PASSED, connect Whetzy, activate WI workers/providers, or certify deployment. The historical scorecards retain their original baseline dates and denominators.


## FGT Owner source-read route follow-up — 2026-11-30

The FGT-only one-file Owner source-read route is now implemented in this consolidated release candidate: `POST /api/whetzy/source-read`. It requires the FGT Owner session, exact RuntimeHost reader/gateway binding, one file, immutable commit SHA, a path-bound one-use FGT grant (five-minute expiry), the v2 exact approval event, existing path/blob/secret/PII checks and append-only read outcome audit. The grant is revoked after use. The content is returned only to FGT and marked non-ingestable by models.

Tests are authored across gateway, source reader and Mission Control HTTP; NOT EXECUTED. The route has not been exercised against a real Whetzy account. The default App profile remains disabled. No App, credential, token or real Whetzy source read exists; if the reader is unavailable, the route returns 503 before a grant is created.
