[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$previousPythonPath = $env:PYTHONPATH
Push-Location $repoRoot
try {
    Write-Host "WI verification | $repoRoot" -ForegroundColor Cyan

    $pythonVersion = (& py -3.12 --version 2>&1 | Out-String).Trim()
    if ($LASTEXITCODE -ne 0) { throw "Python 3.12 is required. Install Python 3.12 and the py launcher." }
    Write-Host "Python: $pythonVersion"

    $nodeVersion = (& node --version 2>&1 | Out-String).Trim()
    if ($LASTEXITCODE -ne 0) { throw "Node.js 20 is required for the Headquarters syntax check." }
    if ($nodeVersion -notmatch '^v(\d+)\.') { throw "Could not parse Node.js version: $nodeVersion" }
    if ([int]$Matches[1] -lt 20) { throw "Node.js 20 or newer is required; found $nodeVersion" }
    Write-Host "Node: $nodeVersion"

    Write-Host "`n[1/4] Compile Python source and tests"
    & py -3.12 -m compileall -q src tests
    if ($LASTEXITCODE -ne 0) { throw "Python compileall failed." }

    Write-Host "`n[2/4] Validate versioned JSON configuration"
    & py -3.12 -c 'import json; from pathlib import Path; files=list(Path("config").rglob("*.json")); [json.loads(p.read_text(encoding="utf-8")) for p in files]; print(f"Validated {len(files)} JSON files")'
    if ($LASTEXITCODE -ne 0) { throw "JSON validation failed." }

    Write-Host "`n[3/4] Check Headquarters JavaScript syntax"
    & node --check ui/app.js
    if ($LASTEXITCODE -ne 0) { throw "Headquarters JavaScript syntax check failed." }

    Write-Host "`n[4/4] Run unit and HTTP contract tests"
    $env:PYTHONPATH = Join-Path $repoRoot "src"
    & py -3.12 -m unittest discover -s tests -v
    if ($LASTEXITCODE -ne 0) { throw "Python unit/HTTP contract tests failed." }

    Write-Host "`nWI verification PASSED." -ForegroundColor Green
}
catch {
    Write-Error $_
    exit 1
}
finally {
    if ($null -eq $previousPythonPath) { Remove-Item Env:PYTHONPATH -ErrorAction SilentlyContinue }
    else { $env:PYTHONPATH = $previousPythonPath }
    Pop-Location
}
