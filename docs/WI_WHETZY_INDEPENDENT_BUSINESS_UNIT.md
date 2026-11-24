# WI–Whetzy Independent Business Unit & Executive Delegation Boundary

**Architecture:** WI 2.0 — Autonomous Institutional Intelligence & Venture Ecosystem  
**Status:** approved architectural target; implementation NOT VERIFIED  
**Owner:** FGT  
**Scope:** W0–W11, integrated into existing waves; no additional wave and no second institution.

## 1. Constitutional relationship

FGT remains the ultimate owner and retains all reserved decisions. WI is the institutional intelligence and delegated executive operator. Whetzy remains an independent business unit and business asset, not a WI-owned venture, token treasury, agent asset, or subsidiary by assumption.

WI's mandate is to help Whetzy become more capable, reliable, useful and economically sustainable. It does not transfer legal title, equity, intellectual property, brand ownership, customer relationships, bank accounts, contracts or beneficial ownership to WI or its agents.

The existing `whetzy` department in `config/departments.json` is extended rather than duplicated. Its existing Whetzy Council and independent audit concepts remain subject to the common institutional governance engine. The proposed Whetzy Executive Director is a role, not a new institution, agent seed, or proof of an appointed/live executive.

## 2. Executive delegation model

The long-term target is level 5 delegated executive operations. **The effective and starting authority is level 1 (observer-only).** Level 2 (advisor and approved executor) is the first conditional target, not an active grant. It may be reached only after a separately approved, scoped delegation and evidence that its identity, adapter, audit and revocation controls work.

| Level | Mode | Permitted capability |
|---|---|---|
| 1 | Observer | Authorized read-only audits, monitoring and reporting |
| 2 | Advisor / approved executor | Recommendations, drafts, PRs and explicitly approved tasks |
| 3 | Technical executor | Allowlisted branch changes, PRs, non-production tests and release candidates |
| 4 | Bounded operator | Preapproved low-risk workflows with quantitative limits, monitoring and rollback |
| 5 | Delegated executive operator | Daily coordination and optimization inside a signed, revocable mandate |

Levels are not automatic promotions. Each grant is specific to principal, action, business unit, data class, scope, environment, budget, duration and policy version. Role, rank, reputation, XP, merit, Academy credentials or council votes never grant runtime permissions.

Level 4/5 requires tested kill switch, rollback, incident escalation, independent audit, operating limits and a signed FGT delegation mandate. No blanket repository, production, finance or customer-data access is implied.

## 3. Whetzy Executive Director

Create the institutional role `whetzy-executive-director`, reporting to WI and accountable to FGT. It coordinates Product & Engineering, Education & Research, Growth & Marketing, Sales & Monetization, Customer Intelligence, Finance & Revenue Operations, Security & Compliance liaison and Independent Division Audit.

Its status remains `proposed_not_assigned` until a real principal is appointed, trained, authenticated and granted scoped permissions. JARVIS remains the global coordinator; this role is not a second JARVIS or a parallel governance engine.

## 4. Whetzy Institutional Control Plane

One integration boundary with five adapters:

1. **GitHub Integration:** repository metadata, issues, branches, commits, PRs and authorized branch changes. Default read-only; branch-scoped writes; PR-first; no main writes by default.
2. **Product Intelligence:** authorized, minimized product analytics, performance, errors and learning outcomes. Read-only initially; data purpose, legal basis and retention must be documented.
3. **Business Intelligence:** orders, subscriptions, payment events, refunds, fees, revenue and costs. Evidence/read-only first; no payment, refund or payout authority.
4. **Operational Control:** tasks, incidents, support, maintenance and release workflows. Allowlisted actions, idempotency, bounded execution, rollback and escalation.
5. **Governance Gateway:** principal identity, mandate, policy, approvals, budget, audit and revocation. Default deny.

Every action carries principal ID, Whetzy business-unit ID, action, scope, environment, purpose, policy version, approval reference, idempotency key, evidence references and result reference. Every action is append-only audited. Whetzy remains canonical for Whetzy-owned business records; WI holds scoped projections and references, not competing master records.

No connector, credential, API, deployment, payment provider or external service is considered connected merely because its adapter or configuration exists.

## 5. Department mapping

Use existing WI departments and capabilities; do not instantiate a duplicate company inside Whetzy.

- Global Executive Office / JARVIS: strategy, coordination and Founder reporting.
- Product & Engineering: architecture, UX, software, QA and release candidates.
- Education & Research: curriculum, learning science, tracks, lessons, questions and pedagogical QA.
- Growth & Distribution: SEO, acquisition, positioning and campaign preparation.
- Sales & Monetization: offer design, conversion, subscriptions and pricing research.
- Customer Intelligence / Support: feedback, incidents, retention and customer needs.
- Financial Intelligence: costs, revenue evidence, margin, reconciliation and forecasts.
- Audit & Risk / Compliance: independent review, privacy, licensing, security and release assurance.

The independent Whetzy auditor cannot approve its own work or be selected solely by the proposal author.

## 6. Founder-reserved actions

Unless FGT separately grants a narrow, revocable delegation with legal review and explicit limits, WI must not:
- spend or commit funds, procure services or hire;
- sign contracts, accept terms or make legal commitments;
- change production prices, publish campaigns or deploy production releases;
- transfer IP, equity, brand, assets, company control or customer relationships;
- access/process personal data beyond verified purpose, legal basis and scope;
- execute refunds, payouts, bank transfers, withdrawals, custody, signing or live trading;
- issue or allocate tokens;
- alter constitutional authority, access grants or the separation between WI and Whetzy.

Even where a bounded low-risk operation is later delegated, the policy must specify limits, evidence, monitoring, rollback and escalation. Financial and legal decisions remain reserved unless a separate lawful mandate is expressly approved.

## 7. Data, security and finance boundaries

- Least privilege, purpose limitation, tenant isolation, minimization and retention/deletion rules.
- No customer personal data in model prompts by default; aggregate or pseudonymize first.
- No model training on customer data without explicit legal basis and authorization.
- Separate Whetzy and WI books, accounts, beneficial ownership and cost allocation.
- Reconciliation must distinguish gross/net, VAT/tax, provider fees, refunds, chargebacks and settlement timing.
- WI cannot claim Whetzy revenue as WI revenue or treat Whetzy funds as its operating budget.
- EU/Greece legal, tax, privacy and consumer obligations require qualified review; this document is not legal advice.

## 8. Virtual Headquarters representation

Whetzy appears as an independent business-unit building/floor in the existing Virtual Headquarters. Its views are projections from canonical records: real agent availability, departments, work queues, reports, incidents, metrics and pending decisions. No simulated presence, invented staffing, fabricated customer count or unverified revenue.

Interactions may include department workspaces, agent inspectors, reports, task queues, governance dockets, metrics and FGT approval queue. The interface is read-only until a corresponding authenticated backend action and permission exist.

## 9. Integration into the 12 master waves

- **W0:** audit Whetzy boundary, ownership, repositories, data classes, legal context and integration inventory.
- **W1:** identity, runtime, GitHub adapter and scoped Governance Gateway.
- **W2:** JARVIS coordination and Whetzy Executive Director function.
- **W3:** Whetzy decision memory, provenance and business learning.
- **W4:** role-specific Academy and independently evidenced competencies.
- **W5:** market, customer, competitor and opportunity intelligence.
- **W6:** product/content lifecycle, commercial workflows and bounded operations.
- **W7:** internal WI agent incentives only; no Whetzy equity or asset rights.
- **W8:** separate Whetzy financial evidence, accounting integration and reconciled reporting.
- **W9:** optional token readiness; Whetzy explicitly excluded from WI token ownership/economy.
- **W10:** Founder Wealth Intelligence receives only authorized, legally separated reporting.
- **W11:** production operation only after independent security, legal, privacy, recovery, operational and Founder approval.

## 10. Acceptance gates

Whetzy level 5 is not achieved by configuration, documents, agent seeds or a dashboard. It requires:
1. Verified Whetzy legal/ownership and data-controller boundary.
2. Connected, least-privilege adapters with real authentication and revocation.
3. Scoped and tested action policies for each environment.
4. End-to-end audit evidence and idempotent workflows.
5. Independent security, privacy, legal and financial reviews.
6. Tested rollback, kill switch, backup/recovery and incident escalation.
7. Measured real operations and business outcomes, not synthetic metrics.
8. Explicit FGT signature of the delegation mandate.

Until then, WI is at the highest level actually proven, not the target level. Current verified posture: level 1 observer-only; level 2 is not yet granted; level 5 remains a long-term target. Whetzy repository changes remain separately authorized and are not part of this WI-only architectural commit.


## 11. W1 implementation slice — read-only authorization gateway

The trusted runtime host conditionally provisions `WhetzyGovernanceGateway` when an authenticated Owner session authority is supplied. It is an authorization decision point, not a connector: it does not call GitHub or retrieve Whetzy data.

The initial allowlist is limited to read-only GitHub repository metadata/source and PR/issue metadata in the `github_read_only` environment, with `public` or `internal` data class, exact declared purpose, one authenticated runtime principal, an Owner-issued grant, expiry within 24 hours, bounded call quota and unique request IDs. Personal, financial, secret, unknown and mutating resources are denied. Grant and authorization events are appended to the institutional ledger.

No Whetzy API credentials or external connector are provisioned. No route exposes this service. No production, customer or financial data can be fetched through this class. The service returns an authorization decision only; a separate connector must still be implemented. Tests are authored but not executed.


### W1.1 — Exact GitHub source boundary

The gateway grant and authorization request are now bound to the exact repository `Neopram/whetzy` and only an exact 40-character lowercase commit SHA. Repository/ref are compared on every authorization decision; a grant cannot be reused for another repository or ref. The configured initial scope is recorded in `config/whetzy_integration.json`. This is still authorization-only and does not establish an external GitHub connector or token.


### W1.2 — Initial source scope narrowed

The initial authorization allowlist is restricted to repository metadata and source files for `Neopram/whetzy`. Pull-request and issue metadata are excluded for now because titles, descriptions, comments and attachments may contain personal or confidential information. Before source content is ever passed to a model, a separate connector must implement file allowlisting, secret scanning, personal-data exclusion, license/provenance review and prompt-injection isolation. The current gateway does not perform those scans or fetch source; it only authorizes the exact read scope.


## 12. W1.3 — GitHub source reader (injected client, immutable snapshot)

Added `src/wi/whetzy_github_reader.py`. It consumes a previously authorized grant and requires an explicitly supplied GitHub contents client; it creates no network client and assumes no credentials. Source reads are pinned to the observed immutable commit `ea3e11b59f472bb0e8842dd56ab1f740af5a4855` (or another exact full commit SHA after a new Owner grant). Mutable branch names are rejected for source reads.

The adapter applies a strict extension/path allowlist, excludes environment/secret/credential/key/certificate/backup/dump/upload paths and dependency lockfiles, enforces a 256 KiB limit, rejects binary/invalid text, verifies the Git blob SHA-1 against the returned content, and scans for common secret patterns, email addresses and phone-like personal data. A rejected read returns no content and attempts an append-only rejection event. Successful reads also receive an append-only event with repository/ref/path, hashes and byte count; source content itself is not copied into the event ledger.

The adapter does not feed content to a model. Model ingestion still requires a separate provenance/licensing review and prompt-injection isolation. The scanner is conservative pattern-based defense-in-depth, not a guarantee that every secret or personal datum is detected. No live GitHub client or credential is configured.


### W1.4 — Runtime injection and untrusted-content contract

The runtime host accepts an optional, explicitly supplied `whetzy_github_client` and only constructs the reader when both the trusted Owner session and client are supplied. With the default `None`, no client is created and the reader remains unavailable. Successful source results are explicitly marked `untrusted_external_data_never_instructions` with `model_ingestion_allowed=False`; this reader is not registered as an AgentRuntime model tool. The consumer must preserve this boundary and perform a separately approved provenance/licensing and prompt-injection review before any model use.


### W1.5 — Concrete GitHub REST client (still dormant)

Added `GitHubRESTContentsClient`, implemented with Python's standard-library HTTPS client. It accepts an explicit token-provider dependency and makes a request only when `fetch_file` is invoked. It is hard-bound to `Neopram/whetzy`, immutable full commit SHA, validated source path, 10-second timeout and bounded response/file sizes. It requests only the GitHub Contents endpoint with GET, requires a single file response encoded as base64, and returns decoded UTF-8 plus the Git blob SHA for the adapter's independent integrity check.

The required credential is a fine-grained, repository-scoped token with exactly Contents: read and Metadata: read permissions; extra permissions are rejected. No token provider, token, service principal or live client is configured in WI. The runtime remains dormant unless FGT explicitly injects a client and an Owner session. The implementation and tests do not perform network access.


### W1.6 — Narrow path prefixes and honest scan status

The reader's file allowlist is now restricted to `backend/app/**` and `frontend/src/**`, plus the existing extension allowlist. Tests, infrastructure, CI workflows, content datasets, docs, migrations and root configuration are excluded from the first source ingestion scope. The result no longer says generic `safety_status=passed`: it reports `content_scans_passed`, while license and prompt-injection status remain explicitly `not_assessed`. Model ingestion remains disabled.


### W1.7 — Credential least-privilege contract

The REST client now requires a structured `GitHubReadOnlyCredential` from an explicitly injected provider, not a bare token. The envelope must identify the exact repository, a credential ID, expiry within 30 days, and exactly `contents:read` plus `metadata:read`; extra permissions, expired credentials, missing identity or invalid expiry are rejected before any network call. The token is never written to the ledger or returned to the agent. The provider's metadata must be independently verified against GitHub's fine-grained token settings; the envelope alone is not cryptographic proof of remote scope.


### W1.8 — Policy-version-bound grants and legacy fail-closed migration

Every grant now persists its approval evidence reference and exact gateway policy version. Authorization rejects grants created under a different policy version. The gateway migrates an existing database schema by adding missing columns with `legacy-unbound` defaults, which intentionally invalidates any pre-migration grant instead of silently upgrading its authority. Fresh grants bind `approval_ref` and `whetzy-read-v1`. A regression test covers policy drift; tests remain unexecuted.


### W1.9 — Legacy grant migration regression

A migration regression now constructs the previous grant-table schema, upgrades it through the gateway, and verifies existing rows receive `legacy-unbound` approval/policy markers and cannot authorize source reads. This verifies the intended fail-closed upgrade path in a test fixture; the test has not been executed.


### W1.10 — Consolidated regression inventory

The Whetzy authorization gateway has 15 authored regression tests and the GitHub source reader/REST client has 15 authored regression tests (30 total). They cover exact scope, authenticated sessions, quotas, revocation, policy drift, legacy schema invalidation, immutable refs, path allowlists, content scanning, blob integrity, audit failure, credential permissions/expiry and redirect isolation. All 30 remain NOT EXECUTED.


### W1.11 — Mission Control/JARVIS-facing integration status

Added a read-only `GET /api/whetzy/integration-status` endpoint backed by `whetzy_integration_status`. It reports only the actual runtime-host attachment, gateway availability and whether an explicit reader object was injected. It never infers live connectivity, Whetzy users, revenue, active agents or business metrics. Until a real read and a separately approved delegation are evidenced, effective autonomy remains level 1 (observer-only), even though level 2 is the initial target and level 5 the long-term target. Writes, production, financial access and model ingestion remain disabled.


### W1.12 — Mission Control status endpoint dependency isolation

The integration-status route is evaluated before accessing the Whetzy stewardship store, so it can report a missing runtime host without depending on proposal storage initialization. The route remains GET-only and read-only.


### W1.13 — Consolidated regression inventory

Authored regression coverage now totals 15 gateway tests, 15 reader/REST client tests and 5 Mission Control status tests (36 total). None has been executed.


### W1.14 — Evidence-backed read observations

The Mission Control status projection now accepts the institutional ledger and reports a successful source read only when it finds a corresponding `whetzy.source_read_completed` event in the latest 10,000 events. It exposes the event timestamp and path, but explicitly does not claim current connectivity: a past successful read is historical evidence, not a live health probe. Ledger lookup failures are reported as unavailable rather than guessed.


### W1.15 — Updated regression inventory

The current authored suite contains 15 gateway, 15 reader/REST-client and 6 integration-status tests (36 total). All remain NOT EXECUTED.


### W1.16 — HTTP contract coverage for Mission Control integration status

Added two HTTP-level regression cases to `tests/test_mission_control.py`: the real GET route returns an explicit disconnected/observer-only projection with all write, production, financial and model-ingestion surfaces disabled; and the route remains available when the optional Whetzy stewardship store is absent. These complement the six pure projection tests and exercise the actual Handler dispatch over the loopback HTTP server. The tests are authored only and remain NOT EXECUTED. The endpoint does not establish a GitHub connection or raise effective autonomy above level 1.


### W1.17 — Credential redirect isolation

The default GitHub REST transport now uses a redirect handler that refuses all redirects before a second request can be issued. This prevents a credential-bearing request from following a server redirect to another origin; the response-origin check remains defense in depth for injected transports. A regression test covers the default handler. The GitHub reader now has 16 authored tests; all remain NOT EXECUTED. No live credential or network request was used.


### W2 integration slice — JARVIS Executive Summary projection

The Owner-authenticated Mission Control/JARVIS `/api/executive/summary` now includes the same evidence-based `whetzy_integration` projection as the dedicated read-only endpoint. This makes the actual gateway/reader attachment, bounded historical read evidence, observer-only autonomy level and disabled reserved surfaces visible in the executive summary without adding a second JARVIS, exposing customer/business metrics or enabling actions. The existing HTTP contract test now asserts these fields. The route remains Owner-authenticated; no active Whetzy agent or live connection is implied. Tests remain NOT EXECUTED.


### W1.18 — Canonical Founder identity binding

The runtime host now constructs the Whetzy Governance Gateway with the canonical Owner identifier `FGT`, rather than inheriting an arbitrary identity label from the supplied Owner session authority. A valid Owner session whose identity is not exactly FGT cannot create or revoke Whetzy grants. A dedicated regression test covers a non-FGT session authority; it is authored and NOT EXECUTED. This does not change the separate WI runtime Owner identity or grant any new access.


### W2.1 — Founder Console presentation

The authenticated Founder Console now renders the Whetzy status projection returned by JARVIS Executive Summary. It distinguishes disconnected, authorization-only, injected-but-unverified and historical-read-observed states; displays the effective autonomy label; and explicitly states when business metrics are unavailable and current connectivity is unverified. The UI is presentation-only and exposes no new action, data connector or permission. Static UI assertions are authored in the existing Mission Control HTTP test module and remain NOT EXECUTED.


### W1.19 — Runtime provisioning requires canonical FGT identity

A final integration review found that the Mission Control Owner session may be configured with a non-canonical default identity (for example, `owner`). In that case, the Whetzy gateway would be instantiated but every grant-administration attempt would be denied, while a status projection could misleadingly imply that the authorization gateway was available. The runtime host now exposes the Whetzy gateway only when the injected OwnerSessionAuthority identifies exactly `FGT`; otherwise the gateway and dependent reader remain unavailable. Mission Control deployments intending to administer Whetzy must explicitly configure `WI_OWNER_ID=FGT` before preparing the runtime host. A regression test covers absent, non-FGT and FGT authorities. Test is authored, NOT EXECUTED. This change does not alter the broader WI Owner identity or automatically change environment configuration.


### W1.20 — Revocation survives audit-ledger outage

Added a regression proving that an Owner-requested grant revocation disables the grant in durable storage before the audit append is attempted. If the ledger append fails, the operation reports the audit failure but the grant remains disabled and cannot authorize a subsequent read. This preserves fail-closed access semantics during audit outages; it does not claim a complete audit trail when the ledger is unavailable. Test authored, NOT EXECUTED.
