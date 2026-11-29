[CmdletBinding()]
param(
    [string]$DataDir = (Join-Path $env:LOCALAPPDATA "WI\data"),
    [int]$Port = 8765,
    [string]$PrivateTunnelOrigin = "",
    [switch]$EnableWhetzyGitHubApp
)

$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$Python = (Get-Command python -ErrorAction Stop).Source
$Version = & $Python -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
$VersionParts = $Version.Split(".")
if ([int]$VersionParts[0] -lt 3 -or ([int]$VersionParts[0] -eq 3 -and [int]$VersionParts[1] -lt 11)) {
    throw "WI requires Python 3.11 or newer; found $Version"
}
if ($Port -lt 1 -or $Port -gt 65535) { throw "Port must be between 1 and 65535" }

New-Item -ItemType Directory -Force -Path $DataDir | Out-Null
$SecretDir = Join-Path $env:LOCALAPPDATA "WI\secrets"
New-Item -ItemType Directory -Force -Path $SecretDir | Out-Null
$OwnerFile = Join-Path $SecretDir "owner-bootstrap.dpapi"
$SessionFile = Join-Path $SecretDir "owner-session.dpapi"
$Database = Join-Path $DataDir "wi.sqlite3"

function New-RandomSecret {
    return (& $Python -c "import secrets; print(secrets.token_urlsafe(48))").Trim()
}
function Read-DpapiSecret([string]$Path) {
    $Protected = Get-Content -Raw -Path $Path
    $Secure = ConvertTo-SecureString $Protected
    $Pointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($Secure)
    try { return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($Pointer) }
    finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($Pointer) }
}
function Save-DpapiSecret([string]$Path, [string]$Value) {
    $Secure = ConvertTo-SecureString $Value -AsPlainText -Force
    $Protected = ConvertFrom-SecureString $Secure
    Set-Content -Path $Path -Value $Protected -NoNewline
}

$OwnerExists = Test-Path $OwnerFile
$SessionExists = Test-Path $SessionFile
if ((Test-Path $Database) -and (-not $OwnerExists -or -not $SessionExists)) {
    throw "WI data already exists but its DPAPI secrets are missing. Stop and recover the original secrets; do not generate replacements."
}
$NewBootstrap = $false
if (-not $OwnerExists -and -not $SessionExists) {
    $OwnerSecret = New-RandomSecret
    $SessionSecret = New-RandomSecret
    Save-DpapiSecret -Path $OwnerFile -Value $OwnerSecret
    Save-DpapiSecret -Path $SessionFile -Value $SessionSecret
    $NewBootstrap = $true
} else {
    $OwnerSecret = Read-DpapiSecret -Path $OwnerFile
    $SessionSecret = Read-DpapiSecret -Path $SessionFile
}
if ($OwnerSecret.Length -lt 32 -or $SessionSecret.Length -lt 32) {
    throw "Stored WI secrets are invalid. Do not start Mission Control."
}

$env:WI_OWNER_ID = "FGT"
$env:WI_OWNER_ACCESS_TOKEN = $OwnerSecret
$env:WI_OWNER_SESSION_SECRET = $SessionSecret
$env:WI_DATA_DIR = $DataDir
$env:WI_BIND_HOST = "127.0.0.1"
$env:WI_PRIVATE_DEPLOYMENT = "false"
$env:WI_LOCAL_TUNNEL_MODE = "false"
$env:WI_PRIVATE_ALLOWED_HOST = ""
$env:WI_PRIVATE_ALLOWED_ORIGIN = ""
if (-not [string]::IsNullOrWhiteSpace($PrivateTunnelOrigin)) {
    $env:WI_LOCAL_TUNNEL_MODE = "true"
    $env:WI_PRIVATE_ALLOWED_HOST = "127.0.0.1:$Port"
    $env:WI_PRIVATE_ALLOWED_ORIGIN = $PrivateTunnelOrigin
}
$env:WI_PREPARE_RUNTIME_HOST = if ($EnableWhetzyGitHubApp) { "true" } else { "false" }
$env:WI_ENABLE_WHETZY_GITHUB_APP = if ($EnableWhetzyGitHubApp) { "true" } else { "false" }
$env:PYTHONPATH = Join-Path $RepoRoot "src"
$env:PORT = "$Port"

if ($NewBootstrap) {
    Write-Host ""
    Write-Host "WI owner bootstrap token (shown once; store it in your password manager):" -ForegroundColor Yellow
    Write-Host $OwnerSecret
    Write-Host "The token is also stored DPAPI-protected for this Windows user at $SecretDir"
    Write-Host ""
}

Push-Location $RepoRoot
try {
    Write-Host "Starting WI Mission Control at http://127.0.0.1:$Port"
    if (-not [string]::IsNullOrWhiteSpace($PrivateTunnelOrigin)) {
        Write-Host "Trusted tunnel mode enabled; origin allowlisted: $PrivateTunnelOrigin"
        Write-Host "Mission Control remains bound to 127.0.0.1. Start the configured cloudflared tunnel in a second terminal only after Cloudflare Access is active."
    }
    Write-Host "Persistent data: $DataDir"
    if ($EnableWhetzyGitHubApp) {
        Write-Host "Preparing dormant RuntimeHost and explicit Whetzy GitHub App reader. No token is issued until an FGT source-read request." -ForegroundColor Yellow
    }
    if ($EnableWhetzyGitHubApp) {
        Write-Host "Whetzy GitHub App provider opt-in: enabled; Mission Control remains dormant and no token is issued until an FGT source-read request." -ForegroundColor Yellow
    }
    & $Python -m wi.mission_control --data-dir $DataDir --host 127.0.0.1 --port $Port
    if ($LASTEXITCODE -ne 0) { throw "WI Mission Control exited with code $LASTEXITCODE" }
}
finally {
    Pop-Location
    Remove-Item Env:\WI_OWNER_ACCESS_TOKEN -ErrorAction SilentlyContinue
    Remove-Item Env:\WI_OWNER_SESSION_SECRET -ErrorAction SilentlyContinue
    Remove-Item Env:\WI_LOCAL_TUNNEL_MODE -ErrorAction SilentlyContinue
    Remove-Item Env:\WI_PRIVATE_ALLOWED_HOST -ErrorAction SilentlyContinue
    Remove-Item Env:\WI_PRIVATE_ALLOWED_ORIGIN -ErrorAction SilentlyContinue
    Remove-Item Env:\WI_ENABLE_WHETZY_GITHUB_APP -ErrorAction SilentlyContinue
    Remove-Item Env:\WI_PREPARE_RUNTIME_HOST -ErrorAction SilentlyContinue
    Remove-Item Env:\WI_ENABLE_WHETZY_GITHUB_APP -ErrorAction SilentlyContinue
    Remove-Item Env:\WI_PREPARE_RUNTIME_HOST -ErrorAction SilentlyContinue
}
