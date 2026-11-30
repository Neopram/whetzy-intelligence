# WI deployment and operations runbook — zero-cost-first decision (2026-11-30)

> **Current authority / supersession notice:** This addendum supersedes the earlier Railway and Render cloud-hosting proposal in the historical sections below. The selected deployment target is the Owner's Windows computer, with Mission Control bound only to `127.0.0.1:8765`, a named Cloudflare Tunnel, and Cloudflare Access. No Render service, Railway WI service, Oracle VM, cloud database or paid infrastructure is part of the current deployment. Do not execute historical Railway/Render instructions unless a new explicit Owner decision replaces this baseline.

## Current decision

- **Target:** Owner Windows 10/11 x64 computer; local Python runtime; one SQLite writer.
- **Public hostname:** `wi-console.whetzy.com`.
- **Origin:** `http://127.0.0.1:8765` only. Do not bind Mission Control to LAN or `0.0.0.0`.
- **Remote gateway:** Cloudflare Tunnel `wi-owner-windows`, UUID `2b9d3b79-ce02-4515-90a8-aed987c5fc99`.
- **Cloudflare Access team:** `crimson-grass-964b`.
- **Access application:** `WI Mission Control — Owner only`; app ID `e49dc2bc-9e31-4a1b-be11-d993a1321561`; audience `550c59b56a33f18c0287e2ffff3f17e3177a6d215d9347fa88f1c9cce244eadb`.
- **Access policy:** configured Allow identity is `fgalindezt@gmail.com` (inferred from the connected account, not explicitly confirmed by the Owner); confirm this is the intended login email, then test Owner login and denial of a non-Owner identity. Session duration: 8 hours.
- **Data:** local SQLite under `%LOCALAPPDATA%/WI/data`; daily local backup prepared at 03:00. Configure an independent encrypted/off-device backup separately.
- **Cost target:** €0/month infrastructure. Existing domain registration is outside this hosting cost. No paid fallback or automatic upgrade.
- **Availability:** the Owner PC must be powered on, signed in as needed for scheduled tasks, and connected to the Internet. This is not 24/7 cloud hosting.
- **Activation:** RuntimeHost, workers, agents, model providers, research providers, wallets, live financial actions, payments and external publication remain disabled.

## Actual external configuration checkpoint

Cloudflare account inspection confirmed the `whetzy.com` zone is active. The Access application and Owner-only Allow policy were created, and the named tunnel was created. The tunnel ingress config was set to the loopback origin with origin-side Access JWT validation. The tunnel currently reports **inactive** because no local cloudflared connector has been installed/configured and started. No DNS record has been published yet. Do not report the hostname as live.

The Render workspace was inspected and found empty. A Render Blueprint was drafted on a separate deployment branch but planning failed with `need_payment_info`; it created no services or charges. Render is not the selected target. The Blueprint is not approved and must not be applied. No Oracle Cloud resources were created.

## Owner-side activation sequence

1. Clone the approved WI repository revision to the Owner Windows PC and inspect the exact SHA. Do not use the unmerged PR/deployment branch as production code without passing the release gates.
2. Run the existing Windows bootstrap:
   ```powershell
   .\scripts\setup_wi_windows.ps1 -InstallCloudflared
   .\scripts\setup_wi_windows.ps1 -Start -PrivateTunnelOrigin "https://wi-console.whetzy.com"
   ```
   The first command installs the SHA-pinned cloudflared client; the second starts Mission Control in exact-origin local tunnel mode. Preserve the bootstrap Owner token in a password manager.
3. Authenticate cloudflared to the Owner Cloudflare account and create/import the named tunnel credentials. Keep credentials under the current Windows user's protected profile; never commit them or paste tokens into chat.
4. Generate the local tunnel config using `scripts/prepare_cloudflare_tunnel.ps1`, the tunnel UUID above, hostname, credential path, team name and exact Access AUD. The script enforces current-user ACLs, loopback origin, Host override and origin-side Access JWT validation.
5. In Cloudflare, verify the self-hosted Access app domain and policy. Test Owner login succeeds and a different identity is denied. Confirm the Access app is enabled and no broader policy grants access.
6. Only after local app and Access policy checks, create the DNS route for the tunnel. The DNS record must be a proxied CNAME to `<TUNNEL_UUID>.cfargotunnel.com`; do not create an A/AAAA record pointing at the Owner's residential IP.
7. Start the tunnel with `scripts/run_cloudflare_tunnel.ps1` and the exact team/AUD, including `-AccessAppAndOwnerPolicyVerified` only after completing the checks. Verify remote HTTPS access, Owner-only enforcement, origin-side JWT validation and that the local origin is not reachable from another LAN device.
8. Verify backup restore, SQLite integrity, event-ledger chain, startup/shutdown, restart recovery, exact-SHA tests and browser E2E before calling the system production-ready.

## Stop conditions

- If the Owner PC is offline, remote access is unavailable; do not describe the service as always-on.
- If Cloudflare Access cannot authenticate or the non-owner negative test fails, do not publish DNS or run the tunnel.
- If the local origin is not loopback-only, stop and correct it before exposing the hostname.
- Never put Cloudflare tunnel credentials, Access secrets, Owner bootstrap token or session secret in Git, PR comments, logs or chat.
- No Render/Oracle/Railway infrastructure provisioning without a new explicit decision and cost review.

---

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
- `WI_LOCAL_TUNNEL_MODE=false` (default);
- bind host `127.0.0.1`;
- browser Origin must match the loopback Host;
- non-loopback binding is rejected.

An opt-in Windows local-tunnel mode is also available. It keeps the server bound to `127.0.0.1`, requires the upstream Host to be exactly `127.0.0.1:<PORT>`, requires one exact HTTPS Origin and requires the same Owner secrets. It does not open a LAN listener; only a local `cloudflared` process can reach the app. Do not combine `WI_LOCAL_TUNNEL_MODE=true` with `WI_PRIVATE_DEPLOYMENT=true`.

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
| `WI_PRIVATE_DEPLOYMENT` | `true` | Cloud private-service gateway mode |
| `WI_LOCAL_TUNNEL_MODE` | `true` only for Windows tunnel | Loopback-bound trusted Cloudflare Tunnel mode |
| `WI_BIND_HOST` | `0.0.0.0` for cloud private mode; `127.0.0.1` for Windows | Bind interface |
| `WI_PRIVATE_ALLOWED_HOST` | Exact value | Upstream Host allowlist; loopback Host for local tunnel |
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

Cloudflare Tunnel + Access is now the recommended zero-cost-first remote-access option for the Windows pilot, provided the Owner's Cloudflare account has an active DNS zone and the Access application is configured. The proposed hostname is `wi-console.whetzy.com` only if `whetzy.com` is active in that account; otherwise replace it with a Founder-controlled hostname in an active zone. No Cloudflare zone, Access application, DNS route or credentials have been verified or configured by this repository work.

Before the gateway is configured, replace the reserved placeholder origin with the actual HTTPS origin and confirm the gateway preserves Origin while setting the upstream Host to the private service endpoint. Run negative tests for unauthenticated gateway access, wrong Host, wrong Origin, expired/revoked Owner sessions and direct backend reachability.

## 6. Zero-cost-first Windows remote access: Cloudflare Tunnel + Access

This is the recommended first remote-access pattern while Railway provisioning is blocked. WI remains hosted on the Founder Windows machine; Cloudflare provides an authenticated HTTPS entry point. This is **not** a cloud-hosted WI server: the PC must be powered on, connected and running both Mission Control and `cloudflared`.

Cloudflare currently advertises Zero Trust Free at **$0/month for teams under 50 users**. A Cloudflare Tunnel requires a Cloudflare account, a domain active in that account and a machine running `cloudflared`. Confirm the plan and zone state in the Owner account before setup. Official references: [Cloudflare Zero Trust pricing](https://www.cloudflare.com/sase/products/access/), [Tunnel prerequisites](https://developers.cloudflare.com/tunnel/get-started/).

### 6.1 Proposed hostname and access policy

Use `wi-console.whetzy.com` only if the `whetzy.com` DNS zone is active in the Founder Cloudflare account. Otherwise substitute another Founder-controlled hostname in an active Cloudflare zone.

1. In Cloudflare Zero Trust, create a **Self-hosted** Access application for the exact hostname.
2. Add an Allow policy for the Founder identity only. Access is deny-by-default: no matching Allow policy means no access.
3. Choose a verified identity provider or email one-time PIN and bind the allow rule to the Owner's real email address in the Cloudflare dashboard. Do not copy credentials or identity secrets into Git.
4. Create the Tunnel only after the Access application and policy exist. Cloudflare specifically warns that a published tunnel route without Access protection can make the application available to anyone on the Internet.
5. Require origin-side **Protect with Access** validation. The generated `originRequest.access` block sets `required: true`, the team name and the exact application AUD; `cloudflared` rejects L7 requests without a valid Access JWT before forwarding them to WI.
6. Do not create a public port-forward or expose TCP 8765 on the router/firewall.

Official references: [Publish a self-hosted application](https://developers.cloudflare.com/cloudflare-one/access-controls/applications/http-apps/self-hosted-public-app/), [Choose an Access application type](https://developers.cloudflare.com/cloudflare-one/access-controls/applications/choose-application-type/).

### 6.2 Install and prepare the Windows Tunnel client

Install the pinned 64-bit MSI using the repository helper (Cloudflare release `2026.11.2`):

```powershell
.\scripts\install_cloudflared.ps1
# Open a new PowerShell window after MSI setup to refresh PATH.
cloudflared.exe --version
```

The installer downloads the official Windows AMD64 MSI for Cloudflare release `2026.11.2` and verifies its published SHA-256 (`b74b40da283fdbb45122b32af4d00b4227c80fb222c3b5ec0634a82f712c5836`) before installation. If Authenticode is present, it must be valid and identify Cloudflare as publisher; if the upstream MSI is `NotSigned`, the exact pinned release hash is still mandatory. Any other signature status blocks installation. The version and checksum are intentionally pinned; update them together from a reviewed Cloudflare release. It does not authenticate, create a Tunnel, publish DNS or start WI. Cloudflare says Windows installations do not auto-update, so rerun the installer when updating. Official sources: [Cloudflare downloads](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/downloads/) and [locally-managed Tunnel guide](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/do-more-with-tunnels/local-management/create-local-tunnel/).

Authenticate and create the locally managed Tunnel:

```powershell
cloudflared tunnel login
cloudflared tunnel create wi-local
```

The login flow creates the account certificate `%USERPROFILE%\.cloudflared\cert.pem`. Tunnel creation returns a UUID and a JSON credential file under `%USERPROFILE%\.cloudflared\<TUNNEL_UUID>.json`. Treat both as secrets. Never commit or send them through chat.

After the Cloudflare Access application and Owner-only Allow policy are active, prepare the WI-local configuration and copy the tunnel credential into the protected WI directory:

```powershell
.\scripts\prepare_cloudflare_tunnel.ps1 -TunnelId "<TUNNEL_UUID>" -Hostname "wi-console.whetzy.com" -CredentialsPath "$env:USERPROFILE\.cloudflared\<TUNNEL_UUID>.json" -AccessTeamName "<CLOUDFLARE_TEAM_NAME>" -AccessApplicationAudienceTag "<ACCESS_APPLICATION_AUD>"
```

The script verifies the UUID inside the credential JSON, copies it to `%LOCALAPPDATA%\WI\cloudflared`, restricts the source and destination credentials, the account certificate and config file to the current Windows user, writes `config.yml` and runs `cloudflared tunnel ingress validate`. It also requires `originRequest.access.required: true`, the exact Access `teamName` and the application's AUD tag. It does not create DNS routes or start the Tunnel.

The team name is the Cloudflare Zero Trust organization slug (the prefix of the team's `cloudflareaccess.com` domain). The AUD tag is shown in the Access application's details. These values are not credentials, but must match the Access application exactly.

Keep these routing properties unchanged:

- origin service: `http://127.0.0.1:8765`;
- `httpHostHeader: 127.0.0.1:8765`;
- final catch-all rule: `http_status:404`.

The upstream Host override is intentional: it lets WI check one exact loopback Host while retaining the browser's exact HTTPS Origin. Cloudflare documents `httpHostHeader` as the setting that overrides the Host sent to the local service. See [Tunnel origin parameters](https://developers.cloudflare.com/tunnel/reference/origin-parameters/) and [configuration files](https://developers.cloudflare.com/tunnel/features/locally-managed-tunnels/configuration-file/).

Only after the Access application and Owner-only Allow policy are active, create the DNS route:

```powershell
cloudflared tunnel route dns <TUNNEL_UUID> wi-console.whetzy.com
```

Do not create the DNS route before Access is configured. The account certificate is required for tunnel management commands; the JSON credential is used by the running tunnel.

### 6.3 Start WI and the Tunnel

Terminal 1 — start Mission Control in loopback-bound tunnel mode:

```powershell
.\scripts\deploy_local.ps1 -PrivateTunnelOrigin "https://wi-console.whetzy.com"
```

This sets:
- `WI_LOCAL_TUNNEL_MODE=true`;
- `WI_BIND_HOST=127.0.0.1`;
- exact `WI_PRIVATE_ALLOWED_HOST=127.0.0.1:8765`;
- exact `WI_PRIVATE_ALLOWED_ORIGIN=https://wi-console.whetzy.com`;
- `WI_PREPARE_RUNTIME_HOST=false`.

Terminal 2 — validate and run the already-created Tunnel:

```powershell
.\scripts\run_cloudflare_tunnel.ps1 -TunnelId "<TUNNEL_UUID>" -Hostname "wi-console.whetzy.com" -AccessTeamName "<CLOUDFLARE_TEAM_NAME>" -AccessApplicationAudienceTag "<ACCESS_APPLICATION_AUD>" -AccessAppAndOwnerPolicyVerified
```

The script refuses to run unless the operator passes `-AccessAppAndOwnerPolicyVerified` after checking the exact Cloudflare Access application and Owner-only Allow policy in the dashboard. It also requires the exact team name and AUD, and rejects configuration without `originRequest.access.required: true`. `cloudflared` then validates the Access JWT before forwarding L7 requests to WI. The runner verifies the UUID, hostname, loopback origin and Host override; applies user-only ACLs to the Tunnel credential, account certificate and config; validates ingress; then starts `cloudflared`. The switch is an operator attestation, not an API-side verification. The script does not create DNS routes or modify Cloudflare account settings.

### 6.4 Security properties and limits

- Mission Control listens only on loopback; no LAN or public listener is opened by WI.
- `cloudflared` is the only local process forwarding traffic to the loopback origin.
- WI accepts only the configured `127.0.0.1:8765` Host and one exact HTTPS Origin.
- Cloudflare Access authenticates the Founder before forwarding requests; WI Owner authentication remains an independent second control.
- An Access application and a matching Allow policy must exist before publishing the hostname. Without that, the route can be public.
- The Tunnel only provides network ingress. It does not start WI workers or activate models, providers, agents, wallet connectivity, financial execution or payments.
- Cloudflare Tunnel is not a substitute for backups. The Windows backup task and restore drill remain separate.
- Remote availability depends on the Founder PC staying online. For always-on service hosting, a dedicated cloud host will still be needed later.

### 6.5 Optional Windows service mode

First prove the interactive Tunnel works and confirm Access policy behavior. Only then consider installing `cloudflared` as a Windows service, following [Cloudflare's Windows service guide](https://developers.cloudflare.com/tunnel/features/locally-managed-tunnels/as-a-service/windows/). Keep the service's certificate, tunnel JSON and config ACL-restricted; do not put Tunnel tokens in command history, scripts or Git.

## 7. Local Windows deployment

For a private local instance, use:

```powershell
.\scripts\deploy_local.ps1
```

The launcher:

- requires Python 3.11+;
- uses the repository source tree without downloading optional providers;
- binds only to `127.0.0.1`;
- uses `%LOCALAPPDATA%\WI\data` for the database by default;
- creates the Owner bootstrap token and Owner-session key once for a fresh database;
- stores them DPAPI-protected for the current Windows user;
- displays the bootstrap token once for the Founder to store in a password manager;
- refuses to generate replacement secrets if the database exists but the protected secret files are missing;
- does not prepare the runtime host, agents or workers.

The local launcher is the current usable private-first deployment path. It is not a cloud deployment and does not establish a cloud backup.

## 8. Backups and recovery

### 8.1 Windows local backup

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

## 9. Staged capability activation — later phases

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

## 10. Pre-deploy checklist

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

## 11. Post-deploy smoke checks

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


## 12. Live infrastructure checkpoint — 2026-11-29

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

## 13. Cloudflare integration checkpoint — 2026-11-29

PR #35 has been merged to canonical `main` as `d6b2e40f9e7b2926ce1765c9292865374e30be79`. The `LOCAL_TRUSTED_TUNNEL` support is now part of the integrated application.

Account state remains unchanged: no Cloudflare Access application, Owner-only Allow policy, Tunnel, credentials, DNS route or running `cloudflared` process has been configured. The connected app directory does not expose a Cloudflare account-management connector. The Owner must complete the dashboard setup before the local launcher and guarded Tunnel runner can be started.

The optional Windows remote-access path is not a cloud-hosted server. WI remains on the Founder PC and requires that PC, Mission Control and `cloudflared` to stay online. Railway remains a separate future cloud-hosting option blocked by the expired trial.

Validation state: local tunnel regression tests authored/not executed; PowerShell scripts and `cloudflared` configuration not executed in this session. No remote access is claimed.

## 14. Windows Cloudflare bootstrap hardening — 2026-11-29

> **Historical snapshot:** this section records the branch-stage hardening before PR #37 was merged. The canonical integration state is recorded in section 15 below.

At the time of this historical snapshot, the branch `ops/wi-cloudflared-windows-bootstrap-2026-11-29` contained the Windows MSI installer, secure Tunnel config preparation, and guarded Tunnel runner; PR #37 subsequently integrated those files into `main`. The generated ingress requires Cloudflare Access JWT validation at the origin (`originRequest.access.required: true`) with the exact team name and application AUD. The runner rejects configurations missing these controls and requires an Owner attestation that the Access app and Owner-only Allow policy have been configured.

The Mission Control health endpoint bypass is limited to the Railway `PRIVATE_GATEWAY` mode; the local loopback tunnel does not bypass Host validation. The Windows local launcher now matches the repository's Python 3.11+ package requirement.

At the time of the pre-merge snapshot, no MSI installation, Cloudflare login, Access application, DNS route, Tunnel process or WI server had been created or started. PR #37 later merged the software into `main`; the account/Windows actions remain unexecuted.

## 15. Windows Cloudflare bootstrap merged — 2026-11-29

PR #37 was merged into canonical `main` as `f19b28064a05f3f9bb31f534437b6cdd1bff3ff1`. The deployment profile and Windows bootstrap code are now part of the main release line.

The MSI is pinned to official release `2026.11.2` and checks the published SHA-256. If Authenticode is present, its signature and Cloudflare publisher must be valid; if the upstream asset is `NotSigned`, installation may continue only after the pinned SHA-256 matches. Any other signature state blocks installation.

The generated Tunnel configuration requires origin-side Access JWT validation using the application team name and AUD. The runner checks the exact ingress and requires Owner attestation that the Access application and Owner-only Allow policy are active.

**Still not performed as of this checkpoint:** MSI install on the Windows machine, `cloudflared tunnel login`, Tunnel creation, Access application/policy creation, DNS routing, Tunnel start, WI Mission Control start, PowerShell execution or exact-SHA tests. These account/host-side steps remain outstanding.

Railway is still a separate future always-on cloud-hosting path and remains blocked until its expired trial/plan issue is deliberately resolved. The Whetzy Railway project remains untouched.

**Current state:** software integrated, not deployed; all autonomous and financial capabilities remain disabled.


## 16. Windows first-run bootstrap merged — 2026-11-29

PR #41 was squash-merged into canonical main as `677ccb5444cc6ca193c83b9022b67d7cc7911716`. The new `scripts/setup_wi_windows.ps1` provides one local entry point for Windows preparation. It checks the Python runtime and WI imports, creates current-user-restricted data and backup directories, checks the loopback port, registers the daily SQLite backup task, and can optionally install the checksum-pinned Cloudflare Tunnel MSI. Mission Control starts only when the Owner supplies -Start.

The complete command reference and optional Tunnel + Access sequence are in [WI Windows first-run bootstrap](WI_WINDOWS_FIRST_RUN_BOOTSTRAP.md).

The bootstrap defaults to 127.0.0.1:8765. It does not create Cloudflare account resources or publish DNS. Remote access still requires the Owner to configure a Self-hosted Access application and Owner-only Allow rule first, authenticate Cloudflare locally, create the Tunnel, generate its protected config, add the DNS route, and explicitly attest the Access policy before the runner starts.

A daily 03:00 local-time backup task is registered by default and runs only while the current Windows user is signed in. Backups are outside the live database directory and are checked with SQLite integrity and the event-ledger hash-chain verifier.

**Status:** scripts and documentation are integrated in main at `677ccb5444cc6ca193c83b9022b67d7cc7911716`; not executed on the Windows host. No Mission Control process, Tunnel, Access app, DNS route or cloud project was created. All runtime and financial activation switches remain disabled.


## 17. Windows bootstrap merge and CI runner checkpoint — 2026-11-29

- PR #41 — `feat(deploy): one-command Windows bootstrap and automatic CI` — MERGED.
- Merge commit: `677ccb5444cc6ca193c83b9022b67d7cc7911716`.
- Canonical `main` now contains `scripts/setup_wi_windows.ps1`, the Windows first-run runbook, the synchronized deployment profile, and the automatic pull-request/push CI plus Docker build workflow.
- PR validation run `46312173071` was created for head `6891d2cc340a05688067a9be270867287e0fc7c3`. Both jobs ended with failure before any step ran: GitHub reported `runner_id=0`, blank runner name, and empty step arrays. The workflow logs were not available. This is recorded as **hosted runner unavailable / no steps executed**, not as a code-test failure and not as a pass.
- No Docker build result is claimed. The build job is configured to build the image only; it does not publish an image or trigger a deployment.
- No PowerShell execution on the Owner Windows host, Owner secret bootstrap, Mission Control process, cloudflared install/login, Access application, Tunnel, DNS route, or remote access has been performed by this integration.

**Current result:** Windows local bootstrap is merged and ready for an Owner-controlled first run; the hosting/Actions runner issue and exact-SHA validation remain for the final closure phase. The system remains private/local-first and all autonomous and financial capabilities remain disabled.
