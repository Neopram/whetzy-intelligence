[CmdletBinding()]
param(
    [string]$DataDir = (Join-Path $env:LOCALAPPDATA "WI\data"),
    [string]$BackupDirectory = (Join-Path $env:USERPROFILE "Documents\WI-Backups"),
    [int]$Port = 8765,
    [string]$PrivateTunnelOrigin = "",
    [switch]$InstallCloudflared,
    [switch]$SkipBackupTask,
    [switch]$Start,
    [switch]$EnableWhetzyGitHubApp
)

$ErrorActionPreference = "Stop"

if ($env:OS -ne "Windows_NT") {
    throw "This bootstrap is intended for Windows 10/11."
}
if (-not [Environment]::Is64BitOperatingSystem) {
    throw "WI Windows bootstrap requires a 64-bit operating system."
}
if ($Port -lt 1 -or $Port -gt 65535) {
    throw "Port must be between 1 and 65535."
}
if ($EnableWhetzyGitHubApp -and -not $Start) {
    throw "-EnableWhetzyGitHubApp requires -Start; the provider is prepared only as part of an explicit Mission Control launch."
}
if ($EnableWhetzyGitHubApp -and -not $Start) {
    throw "-EnableWhetzyGitHubApp requires -Start; the provider is prepared only as part of an explicit Mission Control launch."
}
if (-not [string]::IsNullOrWhiteSpace($PrivateTunnelOrigin) -and
    $PrivateTunnelOrigin -notmatch '^https://[A-Za-z0-9.-]+(?::[0-9]{1,5})?$') {
    throw "PrivateTunnelOrigin must be one exact HTTPS origin without a path, query or fragment."
}

$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$DeployScript = Join-Path $PSScriptRoot "deploy_local.ps1"
$InstallerScript = Join-Path $PSScriptRoot "install_cloudflared.ps1"
$RegisterBackupScript = Join-Path $PSScriptRoot "register_backup_task.ps1"

foreach ($RequiredFile in @($DeployScript, $InstallerScript, $RegisterBackupScript)) {
    if (-not (Test-Path -LiteralPath $RequiredFile -PathType Leaf)) {
        throw "Required WI bootstrap file is missing: $RequiredFile"
    }
}

$PythonCommand = Get-Command "python" -CommandType Application -ErrorAction Stop
$Python = $PythonCommand.Source
$VersionOutput = (& $Python -B -c "import sys; print('%d.%d.%d' % sys.version_info[:3])").Trim()
if ($LASTEXITCODE -ne 0) {
    throw "Could not read the active Python version."
}
try {
    $PythonVersion = [version]$VersionOutput
} catch {
    throw "Python returned an invalid version string: $VersionOutput"
}
if ($PythonVersion -lt [version]"3.11") {
    throw "WI requires Python 3.11 or newer. Found $VersionOutput."
}

$PreviousPythonPath = $env:PYTHONPATH
try {
    $env:PYTHONPATH = Join-Path $RepoRoot "src"
    & $Python -B -c "import wi.mission_control; import wi.continuity; import wi.ledger"
    if ($LASTEXITCODE -ne 0) {
        throw "WI core modules could not be imported. Check the repository checkout and Python environment."
    }
} finally {
    if ($null -eq $PreviousPythonPath) {
        Remove-Item Env:\PYTHONPATH -ErrorAction SilentlyContinue
    } else {
        $env:PYTHONPATH = $PreviousPythonPath
    }
}

$DataDirFull = [System.IO.Path]::GetFullPath($DataDir)
$BackupDirectoryFull = [System.IO.Path]::GetFullPath($BackupDirectory)
$DataPrefix = $DataDirFull.TrimEnd([System.IO.Path]::DirectorySeparatorChar) + [System.IO.Path]::DirectorySeparatorChar
$BackupPrefix = $BackupDirectoryFull.TrimEnd([System.IO.Path]::DirectorySeparatorChar) + [System.IO.Path]::DirectorySeparatorChar
if ($BackupDirectoryFull.Equals($DataDirFull, [System.StringComparison]::OrdinalIgnoreCase) -or
    $BackupDirectoryFull.StartsWith($DataPrefix, [System.StringComparison]::OrdinalIgnoreCase) -or
    $DataDirFull.StartsWith($BackupPrefix, [System.StringComparison]::OrdinalIgnoreCase)) {
    throw "WI live data and backup directories must be separate and must not contain one another."
}

New-Item -ItemType Directory -Force -Path $DataDirFull | Out-Null
New-Item -ItemType Directory -Force -Path $BackupDirectoryFull | Out-Null

$Identity = "$env:USERDOMAIN\$env:USERNAME"
$Grant = $Identity + ":(OI)(CI)F"
foreach ($ProtectedDirectory in @($DataDirFull, $BackupDirectoryFull)) {
    & icacls.exe $ProtectedDirectory /inheritance:r /grant:r $Grant | Out-Null
    if ($LASTEXITCODE -ne 0) {
        throw "Could not restrict directory permissions for $ProtectedDirectory."
    }
}

$Listener = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback, $Port)
try {
    $Listener.Start()
} catch {
    throw "Port $Port is already in use or unavailable on 127.0.0.1."
} finally {
    if ($Listener) {
        $Listener.Stop()
    }
}

if ($InstallCloudflared) {
    Write-Host "Installing the pinned Cloudflare Tunnel client. Windows may request UAC approval."
    & $InstallerScript
    if ($LASTEXITCODE -ne 0) {
        throw "cloudflared installation did not complete successfully."
    }
}

if (-not [string]::IsNullOrWhiteSpace($PrivateTunnelOrigin)) {
    $Cloudflared = Get-Command "cloudflared.exe" -ErrorAction SilentlyContinue
    if (-not $Cloudflared) {
        $Cloudflared = Get-Command "cloudflared" -ErrorAction SilentlyContinue
    }
    if (-not $Cloudflared) {
        $Candidates = @(
            (Join-Path $env:ProgramFiles "cloudflared\cloudflared.exe"),
            (Join-Path ([Environment]::GetEnvironmentVariable("ProgramFiles(x86)")) "cloudflared\cloudflared.exe")
        )
        $CloudflaredPath = $Candidates | Where-Object { $_ -and (Test-Path -LiteralPath $_ -PathType Leaf) } | Select-Object -First 1
        if (-not $CloudflaredPath) {
            throw "A tunnel origin was supplied, but cloudflared is not installed. Re-run with -InstallCloudflared."
        }
    }
}

if (-not $SkipBackupTask) {
    Write-Host "Registering the current-user daily SQLite backup task (03:00 local time)."
    & $RegisterBackupScript -DataDir $DataDirFull -BackupDirectory $BackupDirectoryFull
}

Write-Host ""
Write-Host "WI Windows bootstrap preflight completed." -ForegroundColor Green
Write-Host "Repository: $RepoRoot"
Write-Host "Python: $VersionOutput"
Write-Host "Mission Control bind: 127.0.0.1:$Port"
Write-Host "Persistent data: $DataDirFull"
Write-Host "Backups: $BackupDirectoryFull"
Write-Host "RuntimeHost: disabled unless explicitly enabled at start"
Write-Host "Whetzy GitHub App: disabled unless -EnableWhetzyGitHubApp is explicitly supplied with -Start"
Write-Host "Workers, agents, providers, wallets, live financial operations and payments: disabled"
Write-Host "No Cloudflare Access application, Tunnel, DNS route or public endpoint was created."
Write-Host "Full exact-SHA and regression validation remains in the final release phase."

if ($Start) {
    $DeployArguments = @{
        DataDir = $DataDirFull
        Port = $Port
    }
    if (-not [string]::IsNullOrWhiteSpace($PrivateTunnelOrigin)) {
        $DeployArguments["PrivateTunnelOrigin"] = $PrivateTunnelOrigin
    }
    if ($EnableWhetzyGitHubApp) {
        $DeployArguments["EnableWhetzyGitHubApp"] = $true
    }
    if ($EnableWhetzyGitHubApp) {
        $DeployArguments["EnableWhetzyGitHubApp"] = $true
    }
    Write-Host ""
    Write-Host "Starting WI Mission Control. The initial Owner token is shown once by deploy_local.ps1."
    & $DeployScript @DeployArguments
} else {
    Write-Host ""
    Write-Host "Prepared only. Start WI with:"
    Write-Host "  .\scripts\setup_wi_windows.ps1 -Start"
    if ($InstallCloudflared) {
        Write-Host "cloudflared is installed; Cloudflare account login, Access policy and DNS routing remain separate manual steps."
    }
}
