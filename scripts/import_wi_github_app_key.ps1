[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$PrivateKeyPath,
    [string]$SecretId = "whetzy-github-app-private-key",
    [switch]$ReplaceExisting
)

$ErrorActionPreference = "Stop"
if ($env:OS -ne "Windows_NT") {
    throw "The WI GitHub App key import is Windows-only and uses current-user DPAPI."
}
if (-not (Test-Path -LiteralPath $PrivateKeyPath -PathType Leaf)) {
    throw "PrivateKeyPath must refer to an existing PEM file."
}

$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$Python = (Get-Command "python" -CommandType Application -ErrorAction Stop).Source
$VaultDirectory = Join-Path $env:LOCALAPPDATA "WI\credentials"
$VaultPath = Join-Path $VaultDirectory "whetzy-github-app-vault.json"
New-Item -ItemType Directory -Force -Path $VaultDirectory | Out-Null

$Identity = "$env:USERDOMAIN\$env:USERNAME"
$FileGrant = "${Identity}:F"
$DirectoryGrant = "${Identity}:(OI)(CI)F"

# Restrict the source PEM before Python reads it; do not rely on Downloads-folder ACLs.
& icacls.exe $PrivateKeyPath /inheritance:r /grant:r $FileGrant | Out-Null
if ($LASTEXITCODE -ne 0) {
    throw "Could not restrict the source PEM to the current Windows user."
}

& icacls.exe $VaultDirectory /inheritance:r /grant:r $DirectoryGrant | Out-Null
if ($LASTEXITCODE -ne 0) {
    throw "Could not restrict the WI credential vault directory to the current Windows user."
}

$PreviousPythonPath = $env:PYTHONPATH
try {
    $env:PYTHONPATH = Join-Path $RepoRoot "src"
    $Arguments = @(
        (Join-Path $PSScriptRoot "store_wi_github_app_private_key.py"),
        "--key-file", (Resolve-Path -LiteralPath $PrivateKeyPath).Path,
        "--vault-path", $VaultPath,
        "--secret-id", $SecretId
    )
    if ($ReplaceExisting) {
        $Arguments += "--replace-existing"
    }
    & $Python -B @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "The DPAPI credential import did not complete successfully."
    }
} finally {
    if ($null -eq $PreviousPythonPath) {
        Remove-Item Env:\PYTHONPATH -ErrorAction SilentlyContinue
    } else {
        $env:PYTHONPATH = $PreviousPythonPath
    }
}

& icacls.exe $VaultPath /inheritance:r /grant:r $FileGrant | Out-Null
if ($LASTEXITCODE -ne 0) {
    throw "The key was imported, but the vault file ACL could not be restricted. Do not use the vault until its ACL is corrected."
}

Write-Host ""
Write-Host "WI GitHub App private key is stored in the current-user DPAPI credential vault." -ForegroundColor Green
Write-Host "Vault: $VaultPath"
Write-Host "Secret reference: $SecretId"
Write-Host "No key material was printed. The source PEM was not deleted."
Write-Host "Securely remove the original PEM from its temporary location after confirming your protected backup policy."
