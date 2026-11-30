[CmdletBinding()]
param(
    [string]$Executable = (Join-Path $env:LOCALAPPDATA "Programs\WI\WI-ImportSecrets\WI-ImportSecrets.exe"),
    [string]$LegacyDirectory = (Join-Path $env:LOCALAPPDATA "WI\secrets"),
    [ValidateRange(5, 300)]
    [int]$TimeoutSeconds = 60
)

$ErrorActionPreference = "Stop"
$OwnerFile = Join-Path $LegacyDirectory "owner-bootstrap.dpapi"
$SessionFile = Join-Path $LegacyDirectory "owner-session.dpapi"
foreach ($path in @($OwnerFile, $SessionFile)) {
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) {
        throw "Legacy DPAPI file is missing: $path"
    }
}
if (-not (Test-Path -LiteralPath $Executable -PathType Leaf)) {
    throw "WI-ImportSecrets.exe was not found at $Executable. Install WI or pass -Executable with its full path."
}

function Convert-LegacyDpapiFile([string]$Path) {
    $ciphertext = Get-Content -Raw -LiteralPath $Path
    $secure = ConvertTo-SecureString -String $ciphertext
    $pointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
    try {
        return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($pointer)
    } finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($pointer)
        $secure.Dispose()
        $ciphertext = $null
    }
}

$ownerSecret = $null
$sessionSecret = $null
$json = $null
$process = $null
try {
    $ownerSecret = Convert-LegacyDpapiFile $OwnerFile
    $sessionSecret = Convert-LegacyDpapiFile $SessionFile
    if ($ownerSecret.Length -lt 32 -or $sessionSecret.Length -lt 32) {
        throw "Legacy WI secrets are not valid. No files were modified."
    }
    $json = @{
        owner_access_token = $ownerSecret
        owner_session_secret = $sessionSecret
    } | ConvertTo-Json -Compress

    $start = New-Object System.Diagnostics.ProcessStartInfo
    $start.FileName = (Resolve-Path -LiteralPath $Executable).Path
    $start.Arguments = "--import-legacy-secrets"
    $start.UseShellExecute = $false
    $start.CreateNoWindow = $true
    $start.RedirectStandardInput = $true
    # Do not redirect output streams: synchronous ReadToEnd on one stream can
    # deadlock if the child fills the other. The helper emits no secrets.
    $start.RedirectStandardOutput = $false
    $start.RedirectStandardError = $false

    $process = New-Object System.Diagnostics.Process
    $process.StartInfo = $start
    if (-not $process.Start()) {
        throw "Could not start WI secret migration helper."
    }
    $process.StandardInput.Write($json)
    $process.StandardInput.Close()

    if (-not $process.WaitForExit($TimeoutSeconds * 1000)) {
        try { $process.Kill() } catch { }
        throw "WI secret import timed out after $TimeoutSeconds seconds. No legacy file was deleted; inspect the native store before retrying."
    }
    if ($process.ExitCode -ne 0) {
        throw "WI secret import failed (exit $($process.ExitCode)). No legacy file was deleted."
    }
    Write-Host "LEGACY_OWNER_SECRETS_IMPORTED; source files were not changed or deleted."
    Write-Host "Run WI.exe and confirm the Owner login before archiving anything."
} finally {
    $ownerSecret = $null
    $sessionSecret = $null
    $json = $null
    if ($process) { $process.Dispose() }
}
