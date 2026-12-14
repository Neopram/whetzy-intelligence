# WI Windows desktop build kit

This folder produces the WI x64 desktop distribution without changing the engine.

## Quick build

Open PowerShell at the repository root:

    $env:PYTHONPATH = "src"
    .\packaging\windows\build.ps1

Use -RequireInstaller to require Inno Setup 6. The build creates dist/WI/WI.exe, dist/WI-ImportSecrets/WI-ImportSecrets.exe, a portable ZIP, a SHA-256 manifest and a diagnostic smoke report. It creates dist/WI-Setup.exe when ISCC.exe is installed.

## Run tests

    $env:PYTHONPATH = "src"
    python -m unittest discover -s tests -p test_windows_desktop.py -v

The DPAPI integration test runs only on Windows; it is skipped on other platforms. The packaged diagnostic smoke uses Start-Process -Wait because WI.exe is a windowed GUI-subsystem executable; the build validates the child exit code and the written JSON before packaging. The GitHub Actions workflow runs the build on a Windows runner and uploads the artifacts.

## Legacy installation migration

The previous PowerShell bootstrap stored DPAPI strings under %LOCALAPPDATA%/WI/secrets. The native package includes a separate console-only WI-ImportSecrets.exe because the graphical WI.exe intentionally has no stdin/stdout. The desktop app uses a new versioned subdirectory so it cannot overwrite or misinterpret those files. When an existing WI database is present without desktop secrets, startup fails closed. From the repository root, run scripts/migrate_wi_desktop_secrets.ps1 with the original Windows user profile. This imports both secrets into the new purpose-bound DPAPI format and leaves the original files untouched.

## Data and safety

- App files: per-user Programs folder.
- Data: %LOCALAPPDATA%/WI/data.
- Desktop secrets: %LOCALAPPDATA%/WI/desktop-secrets-v1.
- Legacy PowerShell secrets: %LOCALAPPDATA%/WI/secrets (migration source only).
- Backups: %USERPROFILE%/Documents/WI-Backups.
- The support ZIP never includes the database, backups, secret files or Cloudflare config.
- The desktop manager does not activate workers, providers, wallets, payments or live financial operations.
- Cloudflare Tunnel is optional and is never started automatically by the desktop manager.

A successful PyInstaller build is not proof of a production-ready WI runtime. Run clean install, Owner login, backup/restore, upgrade and uninstall-preservation checks before release.
