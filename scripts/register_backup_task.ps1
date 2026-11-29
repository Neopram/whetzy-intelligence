[CmdletBinding()]
param(
    [string]$TaskName = "WI Daily SQLite Backup",
    [string]$DataDir = (Join-Path $env:LOCALAPPDATA "WI\data"),
    [string]$BackupDirectory = (Join-Path $env:USERPROFILE "Documents\WI-Backups"),
    [datetime]$At = [datetime]::Today.AddHours(3)
)

$ErrorActionPreference = "Stop"
$BackupScript = Join-Path $PSScriptRoot "backup_local.ps1"
if (-not (Test-Path -LiteralPath $BackupScript -PathType Leaf)) {
    throw "WI backup script was not found: $BackupScript"
}

$PowerShellExe = (Get-Process -Id $PID).Path
$Quote = [char]34
$Arguments = "-NoProfile -NonInteractive -ExecutionPolicy Bypass -File $Quote$BackupScript$Quote -DataDir $Quote$DataDir$Quote -BackupDirectory $Quote$BackupDirectory$Quote"

$Action = New-ScheduledTaskAction -Execute $PowerShellExe -Argument $Arguments
$Trigger = New-ScheduledTaskTrigger -Daily -At $At
$Principal = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType Interactive -RunLevel Limited
$Settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes 30) -MultipleInstances IgnoreNew

Register-ScheduledTask -TaskName $TaskName -Description "Create a consistent SQLite online backup of WI outside its live data directory. Runs only while the current Windows user is logged on." -Action $Action -Trigger $Trigger -Principal $Principal -Settings $Settings -Force | Out-Null

Write-Host "Registered '$TaskName' at $($At.ToString('HH:mm')) local time."
Write-Host "It runs only while $env:USERNAME is logged on; it does not start WI or activate any agent/provider."
Write-Host "Backup directory: $BackupDirectory"
