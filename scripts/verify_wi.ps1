[CmdletBinding()]
param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$VerifierArgs
)

$ErrorActionPreference = "Stop"
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$exitCode = 0

Push-Location $repoRoot
try {
    $pythonVersion = (& py -3.12 --version 2>&1 | Out-String).Trim()
    if ($LASTEXITCODE -ne 0) {
        throw "Python 3.12 is required. Install Python 3.12 and the Windows py launcher."
    }

    Write-Host "WI verification | $repoRoot"
    Write-Host "Python launcher: $pythonVersion"
    & py -3.12 (Join-Path $PSScriptRoot "verify_wi.py") @VerifierArgs
    $exitCode = $LASTEXITCODE
}
catch {
    Write-Error $_
    $exitCode = 1
}
finally {
    Pop-Location
}

exit $exitCode
