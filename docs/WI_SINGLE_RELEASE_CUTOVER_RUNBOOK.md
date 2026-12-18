# WI single-release cutover runbook

**Status:** PREPARED / NOT EXECUTED; no cutover is currently authorized.  
**Current release vehicle:** none approved or frozen.  
**Historical release vehicle:** PR #25 (merged on 2026-11-29; not an open candidate).  
**Current single-release lane:** PR #62 — OPEN / DRAFT / unmerged; ancestry and imported changes still require reconciliation.  
**Technical-closure lane:** PR #66 — OPEN / DRAFT / unmerged; this is not the single-release PR.  
**Authority:** explicit FGT approval required for merge and deployment. Verify all PR/branch/SHA states again at cutover.

## 1. Release principle

All accepted work must be reconciled into one explicitly designated current release PR, then deployed as one approved release from its exact merged SHA. PR #25 is historical and already merged. PR #62 is the current Draft single-release consolidation lane but is not approved or frozen; PR #66 is technical closure only. Do not treat either Draft PR as deployable. Do not deploy individual source PRs or intermediate feature branches.

One PR and one deployment do not mean enabling every subsystem. The release includes dormant foundations and configuration; runtime workers, model providers, wallet connections, external research, customer outreach, Whetzy writes and live financial actions remain disabled unless separately authorized.

Do not select a merge strategy while the current release lane is still Draft or its ancestry/import set is unresolved. After FGT names the canonical release PR and all hard gates pass, inspect the repository's then-current merge settings and choose the strategy that preserves the approved provenance. Do not squash, rebase or merge PR #62 or #66 by assumption.

## 2. Hard preconditions

Do not start cutover until all are true:

- The designated current release PR is no longer Draft and all required reviews are accepted.
- The exact candidate SHA is frozen and recorded in the release manifest.
- The unified verifier has passed on that exact SHA with Python 3.12 and Node 20; retain full stdout/stderr, exit code and report.
- Python unit/HTTP/integration tests, Node renderer contract, browser E2E and required negative security tests pass.
- SQLite migration, multi-process concurrency, interruption/recovery, backup/restore and rollback tests pass.
- Independent security, privacy, financial-control and research-methodology reviews are signed off.
- Whetzy separation, no-live-trading/custody and Owner-only external action boundaries pass negative tests.
- A deployment target and network topology are explicitly selected and documented.
- FGT approves the merge and the single deployment.

## 3. Deployment topology blocker

Loopback remains the default. The current source also supports guarded `WI_LOCAL_TUNNEL_MODE` (Mission Control remains on `127.0.0.1` behind a trusted tunnel) and `WI_PRIVATE_DEPLOYMENT` (service binds to `0.0.0.0` only inside a private network). The two modes are mutually exclusive and require exact Host and HTTPS Origin settings. No direct public ingress is authorized by this runbook.

- A private/local single-owner deployment can preserve loopback binding.
- A remote/cloud deployment requires a separately reviewed private network topology (for example, authenticated VPN or a hardened reverse proxy), TLS, trusted-origin/CSRF controls, session-secret management, rate limits, secure headers, logging and an explicit threat model.
- Do not expose the current loopback prototype directly to the public internet.
- Do not weaken the loopback guard merely to make a deployment succeed.

The release remains blocked for public production until the topology decision and security controls are implemented and reviewed.

## 4. One-deployment sequence

1. **Freeze:** stop source-branch edits; record all source PR dispositions and final accepted commit provenance.
2. **Prepare:** take a verified database backup; record schema versions, environment, feature flags, provider state and rollback artifact.
3. **Stage:** deploy the exact candidate build to the approved private staging target; do not connect paid providers or production credentials.
4. **Migrate:** run only reviewed, idempotent migrations; verify schema and data invariants; stop on any unexpected state.
5. **Smoke test:** verify authentication, Owner session, Mission Control read APIs, Knowledge Observatory, Headquarters 2D/3D, audit ledger, kill switches and no-write boundaries.
6. **Approve:** FGT reviews the staged evidence and signs the production promotion decision.
7. **Promote once:** perform one production deployment from the approved merged SHA. Do not deploy each PR or each department separately.
8. **Verify:** compare deployed SHA to the approved release SHA; run post-deployment smoke/E2E and verify no unapproved workers/providers/actions started.
9. **Close source PRs:** only after the designated final release PR is merged and traceability is confirmed, close superseded source PRs with a link to that final PR and their disposition. Preserve history.
10. **Record:** publish one release manifest and one deployment record with timestamps, SHA, schema, environment, checks, approver and rollback reference.

## 5. Runtime activation boundary

The single release must not automatically:
- start RuntimeHost, schedulers, worker/mailbox/operations loops;
- enable agent principals or headquarters presence assignments;
- activate paid models or external provider credentials;
- enable web source ingestion (allowlist currently empty);
- connect wallets, enable signing, custody, live trading, token minting or money movement;
- enable customer outreach, external publication, contracts, payments or production Whetzy writes.

If any of these are later required, they need their own exact-scope mandate, budget, risk review, test evidence and Owner approval.

## 6. Rollback

Rollback triggers include authentication failure, unexpected network exposure, data/schema mismatch, ledger integrity failure, unapproved runtime activation, compartment leakage, unexpected provider calls, resource-budget breach or failed smoke/E2E.

Rollback procedure:
1. Stop promotion and invoke the relevant kill switch.
2. Disable external adapters and worker activation.
3. Revert to the previously recorded deployment artifact/SHA.
4. Restore the verified backup only under the approved recovery plan; do not replay uncertain external actions.
5. Reconcile pending budget reservations and ambiguous actions with Owner evidence; never auto-replay.
6. Preserve logs, hashes and incident evidence; open a postmortem and require independent review before retry.

## 7. Release record template

- Final approved release PR: [record the PR designated at the exact-SHA freeze]
- Merged SHA: pending
- Approved release SHA: pending
- Deployment target/topology: pending
- Schema version: pending
- Backup reference and restore verification: pending
- Unified verifier result / exit code: pending
- Python and Node test counts: pending
- Browser E2E result: pending
- Security/privacy/finance/research approvals: pending
- FGT merge approval: pending
- FGT deployment approval: pending
- Deployed SHA: pending
- Post-deployment smoke result: pending
- Rollback artifact/reference: pending

No field may be marked complete without source evidence.


## 8. Historical record — FGT executive activation authorization — 2026-11-29

The following Owner authorization and PR #25 state are retained as a historical snapshot. They do not designate a current release PR or waive any present-day gates.

FGT has now explicitly authorized the WI integration/release program to proceed with canonical PR #25, controlled worker/runtime startup, eligible provider activation, financial-intelligence service activation and the single deployment. This satisfies the Owner-approval prerequisite itself; it does not waive exact-SHA tests, independent review, provider terms/quota, host secrets, agent qualification, durable storage, private network topology or rollback evidence.

The detailed scope, non-delegable financial controls, current configuration blockers and execution ledger are maintained in [WI Executive Activation Order — 2026-11-29](WI_EXECUTIVE_ACTIVATION_ORDER_2026-11-29.md).

Historical facts at issuance (2026-11-29, superseded by the merge recorded below):
- Main divergence was resolved with merge commit `843265b650a007be5cfaeb44578bb365d2a76cc1`; PR #25 then reported clean/mergeable but remained Draft and unmerged.
- No exact-HEAD workflow run or locally executed test result is available.
- Runtime principal manifest and Headquarters assignments are empty; model catalog and Tavily are disabled; wallet/live execution remains disabled.
- Mission Control is loopback-only. A Vercel project is not connected; Railway account/project connection is required before a persistent private deployment can be provisioned.

The Owner's order is recorded as **RECEIVED**. Runtime, workers, providers, external financial connectivity and deployment remain **NOT STARTED** until their concrete prerequisites are met. Demonstrations are deferred to the final stage per FGT direction.


## 9. Provider preflight before enablement — 2026-11-29

Before changing any model or research-provider catalog status, the Owner should inspect the Owner-only Mission Control status endpoints:
- GET /api/providers/status
- GET /api/research/providers/status

These endpoints report catalog state, credential presence, evidence references/hashes, positive quota and freshness blockers. They do not expose secret values, issue network requests, validate account billing or prove provider connectivity. A row eligible for Owner activation review is not an active connection and does not authorize non-public data disclosure or spending. Current logic and limitations are documented in WI_PROVIDER_ACTIVATION_PREFLIGHT_2026-11-29.md.


## 10. Post-consolidation and private deployment continuation — 2026-11-29

The prior PR #25 release vehicle is historical. The canonical WI code consolidation has been merged to `main` through PR #25, its AOS successor #30, WI OS successor #31 and work-record successor #32. Current main at the start of this deployment-preparation tranche was:

`7512dce862b25f55249bdf4774022f6a8d71291e`

The next incremental deployment-preparation changes are isolated on:

`deploy/wi-private-readiness-2026-11-29`

They add an exact private-gateway Host/HTTPS-Origin mode (loopback remains default), Docker packaging, a container health check, SQLite online backup + ledger-chain verification, a Windows DPAPI-protected local launcher, a machine-readable deployment profile, and the operations runbook. These changes are not yet merged into main and must not be presented as a deployed release.

The live deployment runbook is [WI Deployment and Operations](WI_DEPLOYMENT_AND_OPERATIONS_RUNBOOK_2026-11-29.md). The machine-readable profile is `config/deployment_profile.json`.

### Railway provisioning attempt

The connected Railway account currently lists only the separate `whetzy` project, which is connected to `Neopram/whetzy`. A separate private project for WI was requested, but Railway rejected project creation because the trial has expired and the account must select a plan. No plan was selected. Consequently, no WI Railway project/service/volume/staged patch was created. Whetzy infrastructure was not modified.

### Deployment decision

- Do not use the Whetzy Railway project for WI.
- Do not expose `wi-control-plane` through a public Railway domain or TCP proxy.
- Keep the WI backend on Railway private networking only; a Founder-authenticated gateway with a real HTTPS origin is required for browser access.
- Do not accept a staged Railway deployment patch until the Owner has deliberately resolved account plan/cost, gateway, DNS and secret-management decisions.
- The initial cloud control plane must start with `WI_PREPARE_RUNTIME_HOST=false`, an empty runtime principal manifest, disabled providers, disconnected wallets and no live financial/payment execution.
- Workers, agents, external providers, wallets, finance execution and payment services are future separately gated activation phases, not prerequisites to building the dormant control plane.

**Current result:** GitHub code base is integrated; deployment packaging and operational preparation are in a review branch; Railway provisioning is blocked by account-plan state; no cloud deployment exists.

## 11. Deployment preparation integrated — 2026-11-29

PR #33 is merged into canonical `main`.

- Merge commit: `33ac0112fe2bdeb7c967b24b2818657d7309883a`.
- Main now contains the private-gateway Host/Origin policy, Docker packaging, Windows local launcher, health check, SQLite online backup and optional daily Windows backup task.
- The machine-readable deployment profile now targets `main` rather than the temporary preparation branch.
- Railway project provisioning remains uncompleted because the connected Railway trial expired. No paid plan was selected and no project/service/volume/domain was provisioned.
- No Docker build, exact-SHA tests, backup/restore drill or cloud deployment is claimed.
- All autonomous workers, agent principals, external providers, wallet connections, live financial execution and payment services remain disabled.

**Current release state:** deployment preparation integrated; local launcher available; no running WI instance; no cloud deployment.

## 12. Cloudflare Access local-tunnel option — 2026-11-29

The WI deployment branch `feat/wi-cloudflare-private-access-2026-11-29` adds an optional Windows-hosted remote access path using Cloudflare Tunnel + Access. The application remains bound to `127.0.0.1`; `cloudflared` is the only process that forwards requests to it. WI enforces the exact loopback upstream Host and exact HTTPS browser Origin.

Recommended hostname: `wi-console.whetzy.com`, only if the `whetzy.com` zone is active in the Owner Cloudflare account. The Access Free plan currently advertises $0/month for teams under 50 users. The Owner must confirm plan and account state; neither Access nor DNS has been configured by this repository work.

Create the Access application and Owner-only Allow policy before publishing the Tunnel DNS route. Cloudflare warns that a published application route without Access protection is available to anyone on the Internet. Enable Protect with Access when supported by the selected tunnel type. See Cloudflare's [self-hosted application guidance](https://developers.cloudflare.com/cloudflare-one/access-controls/applications/http-apps/self-hosted-public-app/) and [pricing](https://www.cloudflare.com/sase/products/access/).

Local startup commands after the account setup and configuration-file substitutions:

```powershell
.\scripts\deploy_local.ps1 -PrivateTunnelOrigin "https://wi-console.whetzy.com"
.\scripts\run_cloudflare_tunnel.ps1 -TunnelId "<TUNNEL_UUID>"
```

This is a local Windows host with remote authenticated ingress, not a cloud-hosted always-on WI service. The PC must remain online. It does not activate workers, agent principals, external providers, wallets, live finance or payment services.

Current Cloudflare state: Access application NOT CONFIGURED; DNS route NOT CREATED; tunnel credentials NOT PRESENT; no tunnel process or WI server running from this automation.

## 13. Cloudflare Access local-tunnel support integrated — 2026-11-29

PR #35 is merged into canonical `main` as `d6b2e40f9e7b2926ce1765c9292865374e30be79`. The release now includes the `LOCAL_TRUSTED_TUNNEL` option, which leaves Mission Control bound to `127.0.0.1`, validates the exact upstream Host/HTTPS Origin, and supports a loopback-bound Cloudflare Tunnel on the Owner Windows host.

This code integration does not create a Cloudflare Access application, DNS route, Tunnel or credentials. The account connection is not exposed through the available app connectors. `wi-console.whetzy.com` is conditional on the Owner's Cloudflare DNS zone being active. No Tunnel or WI server has been started. Tests remain authored/not executed.

Before public DNS routing, create the Access application and Owner-only Allow policy. Keep the loopback origin inaccessible on LAN/WAN. Use the commands in the deployment and operations runbook after the account setup.

**Current state:** software prepared and integrated; account-side gateway configuration and first Windows launch remain pending.

## 14. Windows Cloudflare Tunnel bootstrap and origin JWT enforcement — 2026-11-29

> **Historical snapshot:** this section documents the pre-merge preparation branch. PR #37 is now integrated in `main`; section 15 below records the canonical merged state.

At the time of this historical snapshot, the follow-up branch `ops/wi-cloudflared-windows-bootstrap-2026-11-29` extended the already-integrated `LOCAL_TRUSTED_TUNNEL` path with those capabilities. PR #37 later merged the code into `main`; section 15 below is the current integration record.


- Signed Windows AMD64 MSI installer helper that checks Authenticode status and Cloudflare publisher identity before requesting UAC installation.
- Config generation from the locally managed Tunnel UUID and credentials JSON, with Windows user-only ACLs for the credential, account certificate and config.
- Required `originRequest.access` JWT validation with `required: true`, the exact Cloudflare Zero Trust `teamName` and the Access application's AUD.
- A Tunnel runner that requires an explicit Owner attestation for the Access application/policy, checks exactly one hostname, loopback origin, exact Host override, 404 catch-all, credentials and Access JWT settings before starting.
- Health endpoint Host-bypass restricted to `PRIVATE_GATEWAY`; the local Cloudflare tunnel retains exact Host validation.

The Cloudflare team name and AUD are not secrets, but they must be copied from the exact Access application. The setup scripts do not create an Access app/policy, Tunnel, DNS route or credentials. The account-side setup and Windows execution remain pending.

Validation state at the time of this snapshot: PowerShell syntax/execution, MSI integrity/signature, Cloudflare account policy, DNS, and `cloudflared tunnel ingress validate` were NOT EXECUTED. The branch-stage work was subsequently merged by PR #37; see section 15.

## 15. Windows Cloudflare bootstrap integrated — 2026-11-29

PR #37 is merged into canonical `main` as `f19b28064a05f3f9bb31f534437b6cdd1bff3ff1`.

The integrated Windows setup now includes a SHA-256-pinned Cloudflare `2026.11.2` MSI installer, conditional Authenticode checks, a Tunnel config generator that protects local credentials/config and requires the exact Access team and application AUD, origin-side `originRequest.access.required: true`, and a runner that refuses to start without explicit attestation of the Owner-only Access policy and validation of the exact tunnel configuration.

No Windows host installation, Cloudflare account login, Access application, DNS route, Tunnel or WI server was created or started. The scripts are integrated but unexecuted. Tests and `cloudflared` ingress validation remain pending.

**Result:** Windows Tunnel bootstrap is part of `main`; cloud account configuration and first local deployment are outstanding.
