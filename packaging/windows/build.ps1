[CmdletBinding()]
param(
    [switch]$SkipInstaller,
    [switch]$RequireInstaller,
    [switch]$UseCurrentPython
)
$ErrorActionPreference = "Stop"
$Root = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$BuildDir = Join-Path $Root ".wi-build"
$Venv = Join-Path $BuildDir "venv"
$Python = $null

if ($UseCurrentPython) {
    $PythonCommand = Get-Command python -ErrorAction Stop
    $Python = $PythonCommand.Source
} else {
    $PyLauncher = Get-Command py -ErrorAction SilentlyContinue
    if (-not $PyLauncher) {
        throw "Install Python 3.12 x64 with the Windows py launcher, or rerun with -UseCurrentPython."
    }
    if (-not (Test-Path $Venv)) {
        New-Item -ItemType Directory -Force -Path $BuildDir | Out-Null
        & py -3.12 -m venv $Venv
        if ($LASTEXITCODE -ne 0) { throw "Could not create isolated Windows build environment." }
    }
    $Python = Join-Path $Venv "Scripts\python.exe"
}
if (-not (Test-Path $Python)) { throw "Build Python not found: $Python" }

Push-Location $Root
try {
    & $Python -m pip install --upgrade pip
    if ($LASTEXITCODE -ne 0) { throw "pip bootstrap failed." }
    & $Python -m pip install "pyinstaller>=6.15,<7"
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller installation failed." }

    & $Python -m PyInstaller --clean --noconfirm (Join-Path $PSScriptRoot "WI.spec")
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller could not build WI.exe." }

    $Exe = Join-Path $Root "dist\WI\WI.exe"
    if (-not (Test-Path $Exe)) { throw "Expected executable was not generated: $Exe" }
    & $Exe --version
    if ($LASTEXITCODE -ne 0) { throw "Generated WI.exe did not start." }

    $ImportHelper = Join-Path $Root "dist\WI-ImportSecrets\WI-ImportSecrets.exe"
    if (-not (Test-Path $ImportHelper)) { throw "Expected WI-ImportSecrets.exe was not generated: $ImportHelper" }
    & $ImportHelper --version
    if ($LASTEXITCODE -ne 0) { throw "WI-ImportSecrets.exe did not start." }

    $SmokeReport = Join-Path $Root "dist\wi-build-diagnostic.json"
    $ErrorReport = [System.IO.Path]::ChangeExtension($SmokeReport, ".error.txt")
    Remove-Item -LiteralPath $SmokeReport,$ErrorReport -Force -ErrorAction SilentlyContinue
    $SmokeArguments = '--diagnose --report "{0}"' -f $SmokeReport
    # WI.exe is a windowed GUI-subsystem binary. Start-Process -Wait is required;
    # invoking it with '&' can return before the child finishes writing the report.
    $SmokeProcess = Start-Process -FilePath $Exe -ArgumentList $SmokeArguments -WindowStyle Hidden -Wait -PassThru
    $SmokeExitCode = $SmokeProcess.ExitCode
    if ($SmokeExitCode -ne 0 -or -not (Test-Path -LiteralPath $SmokeReport -PathType Leaf)) {
        if (Test-Path -LiteralPath $ErrorReport -PathType Leaf) {
            Write-Host "Packaged diagnostic error details:"
            Get-Content -LiteralPath $ErrorReport
        }
        throw "Packaged diagnostic smoke test failed (exit $SmokeExitCode)."
    }
    try {
        $SmokeEvidence = Get-Content -LiteralPath $SmokeReport -Raw | ConvertFrom-Json
        if ($SmokeEvidence.schema_version -ne "1.0.0" -or $SmokeEvidence.product -ne "Whetzy Intelligence Desktop") {
            throw "Unexpected diagnostic report schema or product."
        }
    } catch {
        throw "Packaged diagnostic report is not valid WI JSON: $($_.Exception.Message)"
    }

    $SourceCommit = $env:WI_SOURCE_COMMIT
    if (-not $SourceCommit) {
        $Git = Get-Command git -ErrorAction SilentlyContinue
        if ($Git) {
            $DetectedCommit = & $Git.Source rev-parse HEAD 2>$null
            if ($LASTEXITCODE -eq 0 -and $DetectedCommit) {
                $SourceCommit = $DetectedCommit.Trim()
            }
        }
    }
    if (-not $SourceCommit) { $SourceCommit = "UNAVAILABLE_SOURCE_ARCHIVE" }

    $Manifest = [ordered]@{
        product = "Whetzy Intelligence Desktop"
        version = "0.1.0-alpha.1"
        target = "Windows x64"
        packaging = "PyInstaller one-folder"
        executable = "WI/WI.exe"
        source_commit = $SourceCommit
        executable_sha256 = (Get-FileHash $Exe -Algorithm SHA256).Hash.ToLowerInvariant()
        import_helper_sha256 = (Get-FileHash $ImportHelper -Algorithm SHA256).Hash.ToLowerInvariant()
        built_at_utc = (Get-Date).ToUniversalTime().ToString("o")
        windows_installer = "PENDING_UNLESS_ISCC_AVAILABLE"
        tests = "Only packaged --version and --diagnose smoke checks are performed by this script."
    }
    $ManifestPath = Join-Path $Root "dist\wi-build-manifest.json"
    $Manifest | ConvertTo-Json -Depth 6 | Set-Content -Encoding UTF8 $ManifestPath

    $PortableZip = Join-Path $Root "dist\WI-Desktop-Portable.zip"
    $PortableRoot = Join-Path $Root "dist\WI-Desktop-Portable"
    if (Test-Path $PortableZip) { Remove-Item $PortableZip -Force }
    if (Test-Path $PortableRoot) { Remove-Item $PortableRoot -Recurse -Force }
    New-Item -ItemType Directory -Force -Path $PortableRoot | Out-Null
    Copy-Item -Path (Join-Path $Root "dist\WI") -Destination $PortableRoot -Recurse
    Copy-Item -Path (Join-Path $Root "dist\WI-ImportSecrets") -Destination $PortableRoot -Recurse
    Compress-Archive -Path (Join-Path $PortableRoot "*") -DestinationPath $PortableZip -CompressionLevel Optimal

    if (-not $SkipInstaller) {
        $ISCC = Get-Command ISCC.exe -ErrorAction SilentlyContinue
        if (-not $ISCC) {
            $ISCCCandidates = @(
                (Join-Path $env:ProgramFiles "Inno Setup 6\ISCC.exe"),
                (Join-Path ([Environment]::GetEnvironmentVariable("ProgramFiles(x86)")) "Inno Setup 6\ISCC.exe")
            )
            $ISCCPath = $ISCCCandidates | Where-Object { $_ -and (Test-Path -LiteralPath $_ -PathType Leaf) } | Select-Object -First 1
        } else {
            $ISCCPath = $ISCC.Source
        }
        if ($ISCCPath) {
            & $ISCCPath (Join-Path $PSScriptRoot "installer\WI.iss")
            if ($LASTEXITCODE -ne 0) { throw "Inno Setup could not generate WI-Setup.exe." }
        } elseif ($RequireInstaller) {
            throw "Inno Setup Compiler (ISCC.exe) is required but was not found."
        } else {
            Write-Warning "Inno Setup is not installed. WI.exe and portable ZIP were built; installer .exe was skipped."
        }
    }
    Write-Host "WI Windows distribution build completed."
    Write-Host "Executable: $Exe"
    Write-Host "Portable ZIP: $PortableZip"
    Write-Host "Manifest: $ManifestPath"
} finally {
    Pop-Location
}
