# WI deployment and operations runbook — 2026-11-29

**Purpose:** prepare a reproducible, private-first deployment for WI without activating autonomous workers, external providers, wallets, live financial execution or payment services.  
**Canonical application:** `Neopram/whetzy-intelligence`  
**Application:** WI Mission Control and local-first institutional core  
**Deployment profile:** one private control-plane service, one persistent SQLite volume, one replica  
**Current mode:** DEPLOYMENT PREPARED / NOT RELEASED / NOT RUNNING

## 1. Executive deployment decision

WI must be deployed in infrastructure separate from the Whetzy product runtime.

The first cloud deployment target is a dedicated Railway project named **Whetzy Intelligence (WI)**. Its application service is called `wi-control-plane`. It is designed to have:

- one container running WI Mission Control;
- one persistent volume mounted at `/data` for `wi.sqlite3`;
- one replica only (SQLite is not treated as a multi-writer distributed database);
- Railway private networking endpoint `wi-core`;
- no Railway public domain and no direct public ingress;
- a private access gateway, configured separately, as the only browser access path;
- Owner authentication at the WI application layer in addition to the gateway identity boundary.

Railway documents private networking as service-to-service communication within the same project/environment. Browser clients cannot directly reach a `railway.internal` hostname; they need a gateway. See [Railway private networking](https://docs.railway.com/networking/private-networking) and [private domains](https://docs.railway.com/networking/domains/working-with-domains).

**Do not generate a public domain for `wi-control-plane`.** It is an internal backend, not an internet-facing web application.

## 2. Current application network policy

Mission Control retains loopback-only as its default behavior:

- `WI_PRIVATE_DEPLOYMENT=false` (default);
- bind host `127.0.0.1`;
- browser origin must match the loopback Host;
- non-loopback binding is rejected.

An explicit private-deployment mode is available for a service that is reachable only over a private service network and an authenticated gateway:

- `WI_PRIVATE_DEPLOYMENT=true`;
- bind host must be exactly `0.0.0.0` inside the private container;
- `WI_PRIVATE_ALLOWED_HOST` must be one exact upstream Host value, e.g. `wi-core.railway.internal:8765`;
- `WI_PRIVATE_ALLOWED_ORIGIN` must be one exact HTTPS browser origin, without a path, query or fragment;
- `WI_OWNER_ACCESS_TOKEN` and `WI_OWNER_SESSION_SECRET` must each be at least 32 characters;
- any Host mismatch is rejected;
- any POST Origin mismatch is rejected;
- a valid Owner bearer/session is still required for protected actions.

The private gateway must authenticate the Founder and pass requests to the private service with:

1. upstream Host set to the exact `WI_PRIVATE_ALLOWED_HOST`;
2. the browser's original HTTPS Origin preserved unchanged;
3. TLS terminated only at the trusted gateway;
4. no public route to the backend service itself.

The application does not trust arbitrary `X-Forwarded-For`, `X-Forwarded-Host` or similar headers. Do not solve a gateway configuration error by widening the Host/Origin allowlists.

The container health endpoint `/api/health` is read-only and contains no credentials. It is the only private-mode GET route allowed to answer a platform probe that does not use the application Host.

## 3. Railway deployment manifest

### 3.1 Project and environment

| Setting | Value |
|---|---|
| Project | `Whetzy Intelligence (WI)` |
| Environment | `production` |
| Service | `wi-control-plane` |
| Repository | `Neopram/whetzy-intelligence` |
| Deployment source | canonical `main` after this deployment branch is integrated |
| Builder | Dockerfile |
| Dockerfile | `Dockerfile` |
| Container port | `8765` |
| Private network endpoint | `wi-core` |
| Data directory | `/data` |
| Persistent volume | `wi-control-plane-data` mounted at `/data` |
| Replicas | 1 |
| Restart | `ALWAYS` |
| Public domain | NONE |
| Public TCP proxy | NONE |
| Sleep/serverless | disabled |
| Runtime workers | disabled |
| Model providers | disabled |
| Research provider | disabled |
| Wallets/live execution | disabled |

The project is intentionally separate from Railway project `whetzy` and repository `Neopram/whetzy`. Do not reuse the product's database, environment variables, credentials, volume or service.

### 3.2 Container build

The repository Dockerfile uses Python 3.12 slim, installs the package, copies only code/config/UI required by Mission Control, runs as a non-root user and expects the persistent directory at `/data`.

The image command reads:

- `WI_DATA_DIR` (default `/data`);
- `WI_BIND_HOST` (default `127.0.0.1`);
- `PORT` (default `8765`).

The Railway service must set `WI_BIND_HOST=0.0.0.0` only together with the private deployment policy and exact Host/Origin settings. The Docker default remains loopback.

### 3.3 Persistent state and scaling

`wi.sqlite3` must live on the mounted persistent volume. Keep exactly one application replica. Do not add a second writer, background worker service or horizontally scaled Mission Control until the storage architecture has moved from SQLite to an explicitly designed multi-process/shared database topology and the migration, locking and recovery tests support that change.

The initial volume size is a starting capacity, not a long-term storage guarantee. Monitor database, WAL and backup growth. Do not store raw provider payloads or large binary artifacts in SQLite without a separate storage design.

### 3.4 Pending configuration

Railway staging is used before provisioning:

- staged service/source/config/volume changes are reviewable in the production environment;
- staged changes do not create a running instance until the environment patch is committed;
- do not call Railway's accept-deploy until the gateway, credentials, budget and final deployment decision are ready;
- inspect the staged diff immediately before accepting it.

A staged Railway service is not a running deployment, and it is not evidence that the container has booted.

## 4. Secrets and environment variables

Never commit these values or put them in GitHub files, PR descriptions, chat messages, issue comments or task payloads.

| Variable | Required for first private deployment | Purpose |
|---|---|---|
| `WI_OWNER_ID` | `FGT` | Canonical Founder identity |
| `WI_OWNER_ACCESS_TOKEN` | Yes; 32+ chars | Bootstrap Founder Direct Line session |
| `WI_OWNER_SESSION_SECRET` | Yes; 32+ chars | HMAC signing and revocable Owner sessions |
| `WI_PRIVATE_DEPLOYMENT` | `true` | Explicit private gateway mode |
| `WI_BIND_HOST` | `0.0.0.0` | Container interface, not public exposure |
| `WI_PRIVATE_ALLOWED_HOST` | Exact value | Gateway-to-app Host allowlist |
| `WI_PRIVATE_ALLOWED_ORIGIN` | Exact HTTPS origin | Browser Origin allowlist |
| `WI_DATA_DIR` | `/data` | Persistent SQLite location |
| `WI_PREPARE_RUNTIME_HOST` | `false` | Keep RuntimeHost detached initially |
| `PORT` | `8765` | HTTP container port |
| `WI_RUNTIME_SESSION_SECRET` | No; later phase | Separate agent runtime session signing secret |
| provider API keys | No; later phase | Empty until separate provider activation |

The first private release should not prepare RuntimeHost. It should run the Owner control plane, health endpoint and read-only projections only. The runtime principal manifest remains empty. No worker supervisor is started.

The local Windows launcher stores its initial Owner bootstrap token and session secret DPAPI-protected under the current Windows user. For cloud deployment, generate separate secrets directly in Railway's secret variable interface or an approved secret manager. Never reuse the local secrets in the cloud.

## 5. Private gateway — required before cloud go-live

Railway private networking is not a browser ingress method. Select and configure one of the following gateway patterns before releasing WI to an owner browser:

- a private tailnet gateway, such as a Tailscale service that exposes WI only to devices in the Founder tailnet; or
- a Cloudflare Tunnel protected by Cloudflare Access with a Founder-only identity policy.

Do not deploy the gateway as a public unauthenticated reverse proxy. Do not expose the backend's Railway service domain.

Gateway selection remains an explicit infrastructure decision because WI's available account inventory did not establish a configured Tailscale tailnet, Cloudflare Access application, DNS zone connection or approved WI console hostname. The project is therefore prepared without guessing a public hostname or borrowing `whetzy.com`.

Before the gateway is configured, replace the reserved placeholder origin with the actual HTTPS origin and confirm the gateway preserves Origin while setting the upstream Host to the private service endpoint. Run negative tests for unauthenticated gateway access, wrong Host, wrong Origin, expired/revoked Owner sessions and direct backend reachability.

## 6. Local Windows deployment

For a private local instance, use:

```powershell
.\scripts\deploy_local.ps1
```

The launcher:

- requires Python 3.12+;
- uses the repository source tree without downloading optional providers;
- binds only to `127.0.0.1`;
- uses `%LOCALAPPDATA%\WI\data` for the database by default;
- creates the Owner bootstrap token and Owner-session key once for a fresh database;
- stores them DPAPI-protected for the current Windows user;
- displays the bootstrap token once for the Founder to store in a password manager;
- refuses to generate replacement secrets if the database exists but the protected secret files are missing;
- does not prepare the runtime host, agents or workers.

The local launcher is the current usable private-first deployment path. It is not a cloud deployment and does not establish a cloud backup.

## 7. Backups and recovery

### 7.1 Windows local backup

From the repository root, create a private backup outside the live data directory:

```powershell
.\scripts\backup_local.ps1
```

By default, the backup is written under `%USERPROFILE%\Documents\WI-Backups`, and the directory ACL is restricted to the current Windows user. The script refuses a destination that is the live data directory or a child of it.

To register an optional daily task at 03:00 local time (runs only while the current user is logged on):

```powershell
.\scripts\register_backup_task.ps1
Get-ScheduledTask -TaskName "WI Daily SQLite Backup"
```

The task is not registered automatically by the WI launcher. No backup schedule is enabled until the Owner runs the registration command. Backups are not automatically deleted; choose and review a retention policy separately.


Create an online-consistent SQLite backup using SQLite's backup API:

```powershell
python scripts/backup_wi.py --data-dir .wi-data
```

For the Railway volume:

```bash
python scripts/backup_wi.py --data-dir /data --destination /data/backups/wi-pre-release.sqlite3
```

The backup script verifies `PRAGMA integrity_check` and emits the backup path, size and basic ledger count when that table is present.

A backup on the same volume is not disaster recovery. Before production, copy an encrypted backup to a separate access-controlled location, verify that it can be restored into a separate test directory, inspect the ledger hash chain and record the recovery point. Do not overwrite the live database during a restore. Stop the application first and use a reviewed restore procedure.

## 8. Staged capability activation — later phases

The architecture is prepared to evolve, but each subsystem remains separately gated. No subsystem below is turned on by deploying the control plane.

| Phase | Capability | Future prerequisites | Default now |
|---|---|---|---|
| 0 | Owner Mission Control and institutional read surfaces | Private gateway, Owner secrets, persistent storage, exact release evidence | Prepared |
| 1 | Local/free model provider | Ollama/local model installed or a reviewed free provider, terms/quota/privacy evidence and WI benchmarks | Disabled |
| 2 | Agent principals / Academy | Registered profile, assigned runtime version, independently assessed skills, C0–C4 clearance, compartment grants and FGT approval | Empty manifest |
| 3 | Bounded workers and schedulers | Runtime signing secret, qualified principals, per-task resource limits, kill switch, restart/recovery and bounded pilot | Dormant |
| 4 | Public research adapters | Provider account, current terms/quota, secret in host vault, public-only data policy and rate limits | Disabled |
| 5 | Financial intelligence | Accounting/reconciliation evidence, licensed/reliable data when needed, risk limits and paper simulations | Research/paper only |
| 6 | Read-only wallet observation | Independent security review, chain/account/asset allowlists and explicit Owner consent | Disconnected |
| 7 | Payments and commercial providers | Separate product/business scope, jurisdiction/tax/legal review, vendor contracts, budget and per-action authority | Not configured |
| 8 | Any live financial action | Separate live-program approval, independent risk veto, limits, expiry, simulation and Owner approval per consequential action | Disabled |

### Non-delegable boundaries

- Agents never receive seed phrases, private keys or unrestricted signing authority.
- Wallet connectivity is not custody or permission to transact.
- Live trading, token issuance, transfers, withdrawals and movement of funds remain disabled unless a separate program is approved.
- A provider API key does not create financial authority or approval to disclose private data.
- Payment credentials are not mixed with model-provider credentials or Whetzy production secrets.
- Paid model fallback and unbounded spend remain prohibited.
- External publication, customer contact, payment collection, production Whetzy writes and irreversible actions require separate exact-scope Owner approval.

## 9. Pre-deploy checklist

Before committing staged Railway changes:

- [ ] This is the dedicated WI project, not the Whetzy project.
- [ ] Source is the exact reviewed WI release SHA on `main`.
- [ ] Dockerfile build config points to repository root.
- [ ] Persistent volume is attached at `/data`.
- [ ] Replica count is one.
- [ ] Private endpoint `wi-core` exists; no public domain or TCP proxy exists.
- [ ] `WI_PRIVATE_DEPLOYMENT=true` and `WI_BIND_HOST=0.0.0.0` are paired.
- [ ] Exact allowed Host and HTTPS Origin are configured for the chosen gateway.
- [ ] Owner bootstrap and signing secrets are present in the service secret manager.
- [ ] `WI_PREPARE_RUNTIME_HOST=false`.
- [ ] Runtime principal manifest remains empty.
- [ ] Model/research provider catalogs remain disabled.
- [ ] Wallet manifest and live execution remain disabled.
- [ ] No payment provider or financial execution credential is present.
- [ ] Backup and restore have been tested against a separate copy.
- [ ] Exact-SHA verifier, security review and smoke tests are recorded.
- [ ] FGT has approved the environment patch and one controlled deployment.

## 10. Post-deploy smoke checks

After a separately approved deployment:

1. Confirm the deployed SHA is exactly the approved `main` SHA.
2. Confirm `GET /api/health` returns 200 and `history_chain_valid=true`.
3. Confirm Mission Control is reachable only through the approved private gateway.
4. Confirm direct public backend access fails because no public backend domain exists.
5. Confirm wrong Host and Origin requests are denied.
6. Confirm Owner bootstrap, login, expiry and revocation work.
7. Confirm provider readiness routes report disabled/not configured without returning secret values.
8. Confirm runtime status is not started; agent principal count is zero; no workers or scheduled pollers are running.
9. Confirm wallet readiness reports disconnected and live execution false.
10. Confirm financial and payment capabilities remain non-operational.
11. Confirm persistence survives one controlled restart and ledger continuity is intact.
12. Confirm a fresh backup can be restored into an isolated copy.

Record the deployed SHA, image digest, environment, gateway, volume, backup references, smoke-test result and approver. Do not report production readiness from a successful container boot alone.


## 11. Live infrastructure checkpoint — 2026-11-29

### Railway account result

A dedicated project was requested in the connected Railway workspace, but Railway rejected project creation with:

`Your trial has expired. Please select a plan to continue using Railway.`

No project, application service, volume, environment patch or deployment was created. No paid plan was selected. No resource in the existing `whetzy` project was changed.

Current state:

| Resource | Status |
|---|---|
| WI source/deployment branch | `deploy/wi-private-readiness-2026-11-29` |
| WI code integration | Current baseline is `main@7512dce862b25f55249bdf4774022f6a8d71291e`; deployment changes are proposed separately |
| Railway WI project ID | NOT CREATED — account trial expired |
| Railway production environment ID | NOT CREATED |
| Railway service ID | NOT CREATED |
| Railway volume ID | NOT CREATED |
| Railway staged patch | NONE |
| Railway public domain | NONE |
| Cloud private gateway | NOT CONFIGURED |
| Owner cloud secrets | NOT CONFIGURED |
| Deployment | NOT STARTED |

The machine-readable intent is recorded in `config/deployment_profile.json`. Its status is deliberately `PREPARED_NOT_PROVISIONED`; it is not evidence that Railway resources exist.

### Next infrastructure step when Railway access is available

1. Owner selects a Railway plan or restores account access. Confirm the plan's cost, included compute, volume, egress and usage limits before provisioning.
2. Create the separate private project and production environment; never reuse Whetzy's project or Postgres.
3. Create `wi-control-plane`, attach `wi-control-plane-data` at `/data`, use one replica and set `wi-core` as its private network endpoint.
4. Connect this WI repository to the reviewed deployment branch or the later approved `main` SHA; configure Dockerfile build and the exact port.
5. Stage, inspect and only then separately approve any environment patch. Do not commit the staged patch until the private gateway, Owner secrets, volume and cost limits are ready.
6. Select a private gateway and a real Founder-only HTTPS origin. Replace the reserved origin in `WI_PRIVATE_ALLOWED_ORIGIN`; do not deploy the example placeholder.
7. Enter `WI_OWNER_ACCESS_TOKEN` and `WI_OWNER_SESSION_SECRET` directly into Railway's secret manager. Never place their values in Git, a PR, a chat or a task payload.
8. Keep `WI_PREPARE_RUNTIME_HOST=false`, provider catalogs disabled and the agent manifest empty for the initial control-plane launch.

No project creation retry should be made until the Owner has deliberately resolved the expired-trial/plan decision.
