[CmdletBinding()]
param(
    [string]$DataDir = (Join-Path $env:LOCALAPPDATA "WI\data"),
    [string]$BackupDirectory = (Join-Path $env:USERPROFILE "Documents\WI-Backups")
)

$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$Python = (Get-Command python -ErrorAction Stop).Source
$SourceDatabase = [System.IO.Path]::GetFullPath((Join-Path $DataDir "wi.sqlite3"))
$BackupRoot = [System.IO.Path]::GetFullPath($BackupDirectory)

if (-not (Test-Path -LiteralPath $SourceDatabase -PathType Leaf)) {
    throw "WI database was not found at $SourceDatabase. Start WI once before taking its first backup."
}
New-Item -ItemType Directory -Force -Path $BackupRoot | Out-Null

$SourceDataRootPath = [System.IO.Path]::GetFullPath($DataDir).TrimEnd([System.IO.Path]::DirectorySeparatorChar)
$SourceDataRootPrefix = $SourceDataRootPath + [System.IO.Path]::DirectorySeparatorChar
if ($BackupRoot.Equals($SourceDataRootPath, [System.StringComparison]::OrdinalIgnoreCase) -or
    $BackupRoot.StartsWith($SourceDataRootPrefix, [System.StringComparison]::OrdinalIgnoreCase)) {
    throw "BackupDirectory must be outside the live WI data directory."
}

# Restrict backup files to the current Windows user; no backup is written into the live database volume.
$Identity = "$env:USERDOMAIN\$env:USERNAME"
& icacls $BackupRoot /inheritance:r /grant:r "$($Identity):(OI)(CI)F" | Out-Null
if ($LASTEXITCODE -ne 0) { throw "Could not apply private ACLs to the backup directory." }

$Stamp = (Get-Date).ToUniversalTime().ToString("yyyyMMddTHHmmssZ")
$Destination = Join-Path $BackupRoot "wi-$Stamp.sqlite3"
$env:PYTHONPATH = Join-Path $RepoRoot "src"
try {
    & $Python (Join-Path $PSScriptRoot "backup_wi.py") --data-dir $DataDir --destination $Destination
    if ($LASTEXITCODE -ne 0) { throw "WI backup failed with exit code $LASTEXITCODE" }
}
finally {
    Remove-Item Env:\PYTHONPATH -ErrorAction SilentlyContinue
}
