# WI native Windows desktop distribution — 2026-11-30

**Purpose:** make WI straightforward to install and operate on the Owner's Windows computer without rewriting the existing Python engine or confusing a desktop application with a Windows kernel.

**Candidate status:** implementation and packaging lane authored on a branch; Windows build and integration verification pending. This change does not merge to main, deploy the app, publish DNS or activate dormant runtime capabilities.

## Architectural decision

WI is an application platform that runs above Windows, not a replacement kernel or a separate operating system. The first distribution is a PyInstaller one-folder build: WI.exe plus its private runtime and the existing UI/config assets. A one-file executable is deliberately deferred because unpacking, native modules and supportability are better controlled in a one-folder distribution.

- Desktop manager: start/stop, health display, dashboard shortcut and optional current-user logon startup.
- Legacy key migration: separate console-only WI-ImportSecrets.exe; the windowed GUI executable does not depend on stdin/stdout.
- Engine: existing src/wi package and wi.mission_control.main(); no engine rewrite.
- Persistent state: %LOCALAPPDATA%/WI/data/wi.sqlite3; backup directory under Documents.
- New desktop secrets: %LOCALAPPDATA%/WI/desktop-secrets-v1, encrypted with Windows DPAPI current-user scope and a WI-specific entropy domain.
- Network: local Mission Control remains bound to 127.0.0.1:8765; Cloudflare remains a separate optional gateway and is not started automatically.
- Installer: current-user Inno Setup package under %LOCALAPPDATA%/Programs/WI; data is outside the install directory and is preserved on upgrade/uninstall.
- Existing PowerShell secrets: remain in %LOCALAPPDATA%/WI/secrets. They are a different DPAPI serialization format; an explicit migration helper imports them without deleting or overwriting the originals.

## Ten implementation tandas

### Tanda 1 — Desktop distribution contract
**Authored:** machine-readable profile and release boundaries. Windows x64 is the first target; Python remains the engine; UI/config are bundled as resources. No Windows kernel, service account, admin install or one-file packaging claim.

### Tanda 2 — WI.exe desktop entrypoint
**Authored:** Tk desktop manager with start/stop, dashboard launch, current health, optional Windows logon startup and explicit Owner credential display. The app does not silently start workers, providers, wallets, finance or payments. The server process inherits secrets through its environment, never command-line arguments.

### Tanda 3 — Current-user secret bootstrap and legacy migration
**Authored:** two independent Owner bootstrap/session secrets are created only when the database and desktop secret store are both new. They are encrypted with Windows DPAPI current-user scope and a dedicated WI desktop entropy domain. Missing/incomplete desktop secrets alongside an existing database stop startup; secrets are never regenerated over existing identity. A dedicated PowerShell migration script imports the older ConvertFrom-SecureString DPAPI files through standard input into the new store, leaving the old encrypted files unchanged.

### Tanda 4 — Diagnostics and support evidence
**Authored:** health endpoint, SQLite quick_check, DPAPI availability, bundle-resource and cloudflared presence projections. JSON reports omit absolute user paths and secret content. Support ZIP includes a redacted launcher log and report only; it excludes SQLite, backups, DPAPI files, cloudflared credentials and tunnel config.

### Tanda 5 — Persistent local operation
**Authored:** per-user application data layout, persistent DB, logs, backups path and optional HKCU Run startup. Startup is opt-in. The manager owns the child process and attempts Ctrl+Break before termination fallback. No Windows service or administrator privilege is required.

### Tanda 6 — Reproducible PyInstaller build
**Authored:** packaging/windows/WI.spec and build.ps1. The build targets a one-folder distribution, includes the existing UI/config data and collects WI modules. It generates a portable ZIP and SHA-256 manifest, then performs packaged --version and --diagnose smoke checks. Because WI.exe is a windowed GUI-subsystem executable, the smoke test uses Start-Process -Wait and validates the process exit code and completed JSON file rather than checking immediately after launching the GUI process. It requires a real Windows build host.

### Tanda 7 — Per-user setup/upgrade installer
**Authored:** Inno Setup recipe. It installs under the current user's profile, creates Start Menu shortcut, optionally desktop shortcut, and preserves owner data on both upgrade and uninstall. No administrator installation is required; no autorun is added by the installer.

### Tanda 8 — Repeatable diagnostics and support package
**Authored:** WI.exe --diagnose, WI.exe --support-bundle, GUI diagnostics and support-export actions. Evidence includes a timestamped report and next actions, without user secrets or business records.

### Tanda 9 — Windows CI and focused tests
**Authored, execution pending:** cross-platform tests cover path separation, redaction, no-database-creation, SQLite quick_check, privacy minimization, support ZIP exclusions and fail-closed handling when a database has no desktop secrets. A Windows-only DPAPI round-trip is included. Windows CI adds PyInstaller build, Inno Setup installer build and uploadable artifact. These tests are not reported as passing until the workflow has a real Windows runner and non-empty steps.

### Tanda 10 — Upgrade, rollback and release gates
**Documented; runtime drills pending:** versioned installer upgrade is in-place; %LOCALAPPDATA%/WI remains outside the application uninstall directory. Rollback is uninstall/reinstall of the previous package while preserving the database and both secret stores. Never restore only one DPAPI secret or migrate encrypted secret files to a different Windows user profile. The release gate requires clean install, upgrade, uninstall data-preservation, Owner login, Cloudflare non-owner denial, backup/restore and exact-SHA verification on Windows.

## Build on Windows

Requirements:
- Windows 10/11 x64.
- Python 3.12 x64 and the Windows py launcher.
- Inno Setup 6 for the installer; the portable bundle can be built without it.

From a local clone at the target candidate SHA:

    $env:PYTHONPATH = "src"
    .\packaging\windows\build.ps1

To require an installer and fail if Inno Setup is missing:

    .\packaging\windows\build.ps1 -RequireInstaller

Expected output:
- dist/WI/WI.exe — desktop manager (requires the sibling runtime and bundled resources in the folder).
- dist/WI-ImportSecrets/WI-ImportSecrets.exe — console-only legacy DPAPI migration helper.
- dist/WI-Desktop-Portable.zip — portable folder distribution containing both executables.
- dist/WI-Setup.exe — per-user installer, when Inno Setup is installed.
- dist/wi-build-manifest.json — source SHA and executable SHA-256.
- dist/wi-build-diagnostic.json — packaged diagnostic smoke report.

Do not copy WI.exe out of its distribution folder by itself. Use the installer or portable ZIP.

## First launch

1. Install as the current Windows user; no administrator approval is expected.
2. Launch WI Mission Control from Start Menu.
3. Press Start. On first bootstrap, save the Owner credential in a password manager.
4. Open Mission Control at http://127.0.0.1:8765/ and paste the Owner bootstrap credential into its existing login form.
5. Run diagnostics and save the JSON report.
6. Create a backup and test restoration before using WI with valuable records.

The Owner credential can be revealed later through an explicit Windows-user action in the desktop manager. It is DPAPI-protected and should not be shared. The current credential is a bootstrap credential used to exchange for short-lived Owner sessions; the desktop manager never stores it in browser storage.

## Existing Windows bootstrap migration

The pre-existing PowerShell bootstrap uses ConvertFrom-SecureString, stored under %LOCALAPPDATA%/WI/secrets. This is not the same serialized format as the new native desktop DPAPI format. The desktop app therefore uses a distinct directory, %LOCALAPPDATA%/WI/desktop-secrets-v1, to avoid collisions.

When WI/data/wi.sqlite3 already exists but the desktop secret store does not, the desktop manager refuses to start and does not create replacement credentials. With the original Windows user profile, run:

    .\scripts\migrate_wi_desktop_secrets.ps1

The helper decrypts the two legacy DPAPI strings in memory and transfers them to WI-ImportSecrets.exe over standard input. The migration helper is a separate console executable, while WI.exe remains a windowed application without console streams. It never places secrets in command-line arguments, does not delete the old files, and does not log the secret values. Confirm Owner login before archiving anything. DPAPI material is tied to the same Windows identity/profile.

## Diagnostics and support ZIP

The report records platform/build metadata, Mission Control health, SQLite quick_check, DPAPI readiness, port state, and optional cloudflared presence. It contains no database rows, bootstrap token, session secret, Cloudflare tunnel credentials or config.yml.

The support bundle intentionally contains only:
- diagnostic JSON;
- a redacted tail of the launcher log;
- a short README explaining exclusions.

Inspect the ZIP before sharing it. It is designed to give the next engineering pass concrete evidence about which layer is failing without sending WI's operational database or credentials.

## Rollback and recovery

- Stop WI before an upgrade.
- Keep a verified database backup and both DPAPI secret files in the original Windows profile.
- Install the previous installer over the same application directory; do not delete %LOCALAPPDATA%/WI.
- Uninstall removes program files only. It must not remove data, backups, secrets or diagnostics.
- DPAPI secrets are tied to the original Windows user profile. A copied database without its matching DPAPI secrets cannot authenticate as the prior Owner.
- Never solve a missing key by generating a new bootstrap token over the existing DB. Recover the original profile/secret set or perform a separately approved data migration.

## Evidence and limitations

- Repository changes are source/config/packaging/test definitions only.
- The current ChatGPT environment is not a Windows desktop and cannot run Inno Setup or produce a genuine Windows PE executable.
- Until a Windows runner completes the workflow with non-empty steps, the .exe and installer are build recipes, not release binaries.
- PyInstaller and Inno Setup packaging can introduce platform-specific issues; exact Windows execution is mandatory.
- The manager's stop operation attempts Ctrl+Break and falls back to termination. Windows testing must validate process shutdown and database recovery before production use.
- No production readiness, installer signature, cloud-hosted availability, browser E2E or Cloudflare Access enforcement is claimed.
