# W0 — Whetzy Read-Only Integration Inventory

**Audit date:** 2026-11-24  
**Target repository:** `Neopram/whetzy` (private)  
**Target branch:** `master`  
**Observed target commit:** `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`  
**WI branch:** `feature/master-continuation-execution-program`  
**Scope:** GitHub source/configuration inspection only. No Whetzy writes, credentials, production API calls, database access, provider dashboards, deployment actions or tests.

## 1. Repository identity and observed structure

GitHub metadata identifies `Neopram/whetzy` as a private repository, default branch `master`, with the observed head above. The repository contains:

- `backend/`: FastAPI application, services, models, schemas, tests and migrations.
- `frontend/`: React/TypeScript/Vite PWA and Capacitor application.
- `content/`: educational content.
- `infra/`: Terraform for hosting/DNS resources.
- `marketing/`, `design/`, `docs/`, `scripts/`, `tests/`.
- Deployment/configuration files: `Dockerfile`, `docker-compose.yml`, `railway.toml`, `codemagic.yaml`, `.env.example`.

This is a repository-level inventory, not a legal entity or ownership verification.

## 2. Architecture and hosting observed in source

The current README and architecture documentation describe:
- Frontend: React 19, Vite, TypeScript, Zustand, i18next, PWA and Capacitor; Cloudflare Pages is the documented hosting target for `whetzy.com`.
- Backend: FastAPI, SQLAlchemy 2 async, PostgreSQL, Alembic; Railway is the documented hosting target for `api.whetzy.com`.
- Database: PostgreSQL; the architecture document reports 76 Alembic migrations and one head at its snapshot.
- AI: swappable `LLMProvider`, Groq as documented provider, with a grounded fallback.
- Application topology: monolithic backend/API with frontend client; documentation reports in-process asyncio background loops rather than an external durable queue.
- Mobile build: Codemagic configuration exists.

These are source/documentation facts. Current service configuration, runtime health, provider credentials, actual database state, deployed commit and live infrastructure settings were not queried.

## 3. External integrations and evidence status

| Integration | Repository evidence | W0 conclusion |
|---|---|---|
| GitHub | Private repository and source available to this audit connection | Repository read access observed; no WI runtime connector or service principal proven |
| Cloudflare Pages | Architecture and Terraform describe Pages/DNS | Deployment configuration exists; current account binding and live state not verified |
| Railway | Architecture, `railway.toml`, Terraform and deployment docs describe service | Deployment configuration exists; variables, service state and database access not verified |
| PostgreSQL | SQLAlchemy/Alembic and PostgreSQL deployment docs | Application database dependency; no WI DB access authorized or configured |
| Paddle Billing | Integration docs describe live web subscription/certification flow and signed webhooks | Source integration documented; live credentials, account state and settlements not inspected |
| Groq | LLM provider code/configuration | Provider supported; current key, usage, terms and spend not inspected |
| Resend / SMTP | Email provider fallback code/configuration | Supported; actual configured provider not verified |
| Google / GitHub / Apple OAuth | OAuth implementation; docs report Google provider observed in an earlier production probe | Code exists; current provider configuration not independently re-probed |
| RevenueCat | Backend skeleton documented as 503 without authorization setting | Not considered operational |
| Stripe | Residual backend route/service; docs report no frontend caller | Not treated as active commercial rail |
| Sentry | Code/configuration exists; documentation reports empty DSN at its audit snapshot | Current DSN/runtime state not verified |
| PostHog | Documentation describes owner analytics connector; application stores first-party analytics events | Current event export and provider state not verified |
| Web Push | VAPID subscription/send implementation documented | Service-worker notification handling gap noted in source docs |
| Redis | Optional setting documented | Actual use/configuration not verified |

The integration documentation snapshot is dated 2026-11-02 and references source commit `7b145b8f`; it is useful evidence but may not describe every change through the currently observed `master` head. Relevant current source files were separately sampled at the observed head.

## 4. Authentication and control-plane implications

Current backend source shows:
- Administrative routes use the application user's authenticated session, require role `owner`, and require 2FA.
- Several content/analytics script routes use signed HMAC requests through `verify_signed_admin_request`; the content guard no longer accepts a cleartext `X-Admin-Key`.
- The documented owner/admin endpoints include both read and mutation routes: GDPR deletion cancellation, moderation resolution, referral clawback, instructor payout status, promo batch, user actions and email test, among others.
- The frontend API client sends user bearer tokens.

**Decision:** WI must not reuse FGT's interactive owner credentials, 2FA session, browser token, `CONTENT_ADMIN_KEY`, Paddle credentials, database URL, or any provider secret as a general integration credential. The existing owner/admin surface is too privileged for a general WI connector. The HMAC script interface is not assumed to be read-only or a stable scoped service-account contract.

A dedicated Whetzy machine principal/API contract is required before connecting runtime access. It must support explicit read scopes, tenant/purpose restrictions, short-lived credentials, revocation, audit events, rate limits, schema versioning and no mutation scopes by default. Sensitive datasets should be excluded or aggregated/pseudonymized before leaving Whetzy.

## 5. Data classification for integration design

| Class | Examples | Default WI treatment |
|---|---|---|
| Public | Published course/catalog metadata, public landing pages, public docs | May be researched from public sources; preserve provenance |
| Internal business | Roadmap, release notes, non-public product plans, operational runbooks | No transfer until scope and purpose are approved |
| Confidential commercial | Prices under consideration, conversion, churn, sales pipeline, supplier terms | Aggregated/minimized read-only access after explicit approval |
| Restricted personal data | User email, identity, learning history, progress, support tickets, IP/device identifiers | Deny by default; no model prompts; legal basis, purpose, minimization, retention and deletion controls required |
| Restricted financial | Paddle events, settlements, refunds, chargebacks, tax and payout records | Read-only evidence after separate finance/legal approval; no money movement |
| Secrets / credentials | JWT keys, admin HMAC material, OAuth secrets, provider API keys, database credentials, VAPID private key | Never ingest into WI memory, agents, artifacts or prompts; use secret manager/host injection only |

## 6. Candidate integration phases

1. **GitHub metadata read-only:** repository/branch/PR/commit metadata and allowlisted source files; no default branch writes. Code changes remain on explicitly authorized branches and PRs.
2. **Public product intelligence:** public catalog and published documentation only.
3. **Operational telemetry:** aggregate health/error/performance metrics, after a separate machine identity and data contract exist. Exclude user-level identifiers.
4. **Business intelligence:** aggregated subscription/revenue/cost evidence, after explicit owner and privacy/finance approval; no user-level billing records by default.
5. **Bounded operational workflows:** issue creation and PR preparation first; production actions remain separately gated.

Each phase has its own connector, principal scopes, policy, audit and revocation. No broad shared credential.

## 7. Unresolved W0 items

- Legal ownership, legal entity, IP chain of title, data-controller/processor roles and beneficial ownership were not verified from repository contents. FGT's stated ownership is an instruction/context, not independent legal evidence.
- Current production deployments, secrets, database contents, backups, provider account settings and actual revenue/settlement state were not queried.
- No dedicated WI service account, read-only API, OAuth client, service token, webhook feed or event export for Whetzy was found/verified in the inspected repository files.
- The repository contains potentially sensitive administrative routes; a route-by-route machine-readable scope inventory and security review remain required.
- No Whetzy API probe was performed, to avoid touching production or personal data without an approved connector contract.

## 8. W0 disposition

- WH-02 (canonical integration inventory): **IN_PROGRESS** — repository, architecture, hosting and provider inventory captured from source; production state and legal/data contracts remain unverified.
- WH-01 (ownership/legal/asset boundary): **NOT_STARTED** — repository access does not establish legal ownership or chain of title.
- No connector is marked connected. No Whetzy agent is active. No user/customer count, revenue, conversion, uptime or operational KPI is asserted.
- This report does not authorize WI to access Whetzy production, customer data, financial accounts or provider dashboards.

## 9. Source evidence inspected

Target repository `Neopram/whetzy`, branch `master`, observed commit `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`:

- `README.md` — stack and repository layout.
- `WHETZY_ARCHITECTURE.md` — frontend/backend/database/hosting topology.
- `WHETZY_API_AND_INTEGRATIONS.md` — provider inventory, webhook contracts and route inventory (document snapshot 2026-11-02).
- `WHETZY_BACKEND_MAP.md` — backend route/service inventory.
- `WHETZY_DATABASE_AND_MIGRATIONS.md` — schema/migration snapshot.
- `WHETZY_BUSINESS_LOGIC.md` — Paddle, subscriptions, pricing and revenue workflows.
- `WHETZY_DEPLOYMENT_AND_RECOVERY.md` — Railway/Cloudflare/Codemagic deployment and recovery model.
- `WHETZY_SECURITY_AUDIT.md` — authentication, authorization, privacy and known security findings.
- `backend/app/api/v1/endpoints/admin.py` — owner/2FA administrative guard and privileged route examples.
- `backend/app/api/v1/endpoints/content.py` — signed HMAC script guard.
- `backend/app/api/v1/endpoints/analytics.py` — signed HMAC analytics guard.
- `backend/app/core/security.py` — user JWT/session/security implementation.
- `backend/app/core/config.py` and `.env.example` — names of integration settings only; no secret values read.
- `railway.toml`, `Dockerfile`, `infra/` — deployment configuration.

All inspection was read-only. No tests or live service checks were run.
