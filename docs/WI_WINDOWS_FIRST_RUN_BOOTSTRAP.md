# WI Windows first-run bootstrap

**Status:** bootstrap code prepared; not executed on the Owner's computer.  
**Default security posture:** Mission Control listens only on 127.0.0.1; RuntimeHost, workers, agent principals, external providers, wallets, live financial operations and payment services remain disabled.

## Requirements

- Windows 10/11 x64.
- A local clone of Neopram/whetzy-intelligence.
- Python 3.11 or newer available as python.
- PowerShell 5.1 or newer.
- Administrator approval is requested only if the optional Cloudflare MSI installation is selected.

## One-command local setup

Open PowerShell in the repository root:

```powershell
.\scripts\setup_wi_windows.ps1
```

This performs a local preflight, checks Python and WI imports, creates persistent data and backup directories, restricts those directories to the current Windows user, checks that port 8765 is free, and registers the daily backup task. It does not start Mission Control unless -Start is supplied.

To prepare and start the local control plane in one command:

```powershell
.\scripts\setup_wi_windows.ps1 -Start
```

At the first launch, deploy_local.ps1 creates separate random Owner and session secrets, protects them with Windows DPAPI for the current user, and displays the Owner bootstrap token once. Save that token in a password manager. It is not written to the repository.

Optional parameters:

| Parameter | Effect |
|---|---|
| -InstallCloudflared | Downloads the pinned Cloudflare 2026.11.2 MSI, checks the published SHA-256, applies the signature policy and installs it after Windows UAC approval |
| -Start | Starts Mission Control after local preflight |
| -PrivateTunnelOrigin "https://host.example" | Enables exact-origin loopback Tunnel mode; requires cloudflared to be installed |
| -SkipBackupTask | Skips registration of the daily current-user backup task |
| -DataDir "D:\WI\data" | Overrides the default LocalAppData WI data directory |
| -BackupDirectory "D:\WI\backups" | Overrides the default Documents WI-Backups directory |
| -Port 8765 | Overrides the local loopback port |

The scheduled backup task runs at 03:00 local time while the current Windows user is signed in. It creates a consistent SQLite online backup outside the live data directory, checks SQLite integrity and verifies the event-ledger hash chain. It does not start WI. Backups are retained in the chosen directory; configure an independent encrypted/off-device copy as a separate Owner operation.

## Optional private remote access: Cloudflare Tunnel + Access

This is a Windows-hosted service with an authenticated remote entry point, not a cloud-hosted or always-on WI deployment. The Owner PC must remain powered on and connected.

Use wi-console.whetzy.com. The active whetzy.com zone and the Owner-only Cloudflare Access application have already been verified and created. The named tunnel exists but is currently inactive; DNS is intentionally pending local bootstrap.

1. Install the client:

   ```powershell
   .\scripts\setup_wi_windows.ps1 -InstallCloudflared
   ```

2. Verify the existing Cloudflare Zero Trust self-hosted application `WI Mission Control — Owner only` for `wi-console.whetzy.com`. Its Allow policy is currently set to `fgalindezt@gmail.com`; confirm that this is the correct Owner sign-in identity, then test that a non-Owner identity is denied before publishing DNS. Do not create a duplicate application.

3. Authenticate the local machine and create a named Tunnel:

   ```powershell
   cloudflared tunnel login
   cloudflared tunnel create wi-owner-windows
   ```

   Record the returned Tunnel UUID. The credentials JSON is normally created under %USERPROFILE%\.cloudflared\<UUID>.json.

4. Copy the exact Access team name and the application's AUD from the Cloudflare dashboard. Generate the protected local Tunnel configuration:

   ```powershell
   .\scripts\prepare_cloudflare_tunnel.ps1 -TunnelId "<TUNNEL_UUID>" -Hostname "wi-console.whetzy.com" -CredentialsPath "$env:USERPROFILE\.cloudflared\<TUNNEL_UUID>.json" -AccessTeamName "<ACCESS_TEAM_NAME>" -AccessApplicationAudienceTag "<ACCESS_APPLICATION_AUD>"
   ```

   The script checks the credentials UUID, protects credentials/configuration with current-user ACLs, writes a loopback-only origin, requires origin-side Access JWT validation, and runs cloudflared tunnel ingress validate.

5. Only after the Access application and Owner-only Allow policy are active, publish the DNS route:

   ```powershell
   cloudflared tunnel route dns "<TUNNEL_UUID>" "wi-console.whetzy.com"
   ```

6. In a first PowerShell window, start Mission Control with the exact HTTPS origin:

   ```powershell
   .\scripts\setup_wi_windows.ps1 -Start -PrivateTunnelOrigin "https://wi-console.whetzy.com"
   ```

7. In a second PowerShell window, start the Tunnel. Supply the exact team name and AUD copied from the Access application:

   ```powershell
   .\scripts\run_cloudflare_tunnel.ps1 -TunnelId "<TUNNEL_UUID>" -Hostname "wi-console.whetzy.com" -AccessTeamName "<ACCESS_TEAM_NAME>" -AccessApplicationAudienceTag "<ACCESS_APPLICATION_AUD>" -AccessAppAndOwnerPolicyVerified
   ```

The final switch is an explicit Owner attestation; do not supply it until the application and Owner-only policy have been checked in Cloudflare. The runner revalidates the generated YAML, tunnel UUID, loopback origin, Host override, single hostname, catch-all 404, credential path and Access JWT settings before starting the process.

## Still owner-side actions

The repository cannot perform these actions on the Owner's computer or Cloudflare account: run PowerShell, approve UAC, reveal/store the bootstrap token, authenticate the Cloudflare account, create the Access application/policy, create a Tunnel, publish DNS, or start the local processes. This script prepares those steps; it does not claim they have happened.

No Railway project, Whetzy service, external provider account, wallet, payment service, worker or agent is configured or activated by this bootstrap.
