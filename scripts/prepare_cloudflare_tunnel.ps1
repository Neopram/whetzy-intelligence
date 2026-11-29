[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [guid]$TunnelId,
    [Parameter(Mandatory = $true)]
    [ValidatePattern('^(?=.{1,253}$)(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,63}$')]
    [string]$Hostname,
    [Parameter(Mandatory = $true)]
    [string]$CredentialsPath,
    [Parameter(Mandatory = $true)]
    [ValidatePattern('^[A-Za-z0-9-]{1,63})

$ErrorActionPreference = "Stop"
if ($Port -lt 1 -or $Port -gt 65535) { throw "Port must be between 1 and 65535." }

$Cloudflared = (Get-Command cloudflared.exe -ErrorAction SilentlyContinue)
if (-not $Cloudflared) { $Cloudflared = Get-Command cloudflared -ErrorAction Stop }
$CredentialSource = (Resolve-Path -LiteralPath $CredentialsPath).Path
$CredentialJson = Get-Content -Raw -LiteralPath $CredentialSource | ConvertFrom-Json
if ([guid]$CredentialJson.TunnelID -ne $TunnelId) {
    throw "Tunnel credentials JSON does not contain the requested TunnelId."
}

$Root = Join-Path $env:LOCALAPPDATA "WI\cloudflared"
New-Item -ItemType Directory -Force -Path $Root | Out-Null
$Identity = "$env:USERDOMAIN\$env:USERNAME"
& icacls $Root /inheritance:r /grant:r "$($Identity):(OI)(CI)F" | Out-Null
if ($LASTEXITCODE -ne 0) { throw "Could not restrict the WI cloudflared directory ACL." }

$CredentialDestination = Join-Path $Root "$TunnelId.json"
if ([System.IO.Path]::GetFullPath($CredentialSource) -ne [System.IO.Path]::GetFullPath($CredentialDestination)) {
    if (Test-Path -LiteralPath $CredentialDestination) {
        throw "The destination tunnel credential file already exists. Stop and inspect it; the script will not overwrite it."
    }
    Copy-Item -LiteralPath $CredentialSource -Destination $CredentialDestination
    & icacls $CredentialSource /inheritance:r /grant:r "$($Identity):F" | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "Could not restrict the original tunnel credential file ACL." }
}
& icacls $CredentialDestination /inheritance:r /grant:r "$($Identity):F" | Out-Null
if ($LASTEXITCODE -ne 0) { throw "Could not restrict the WI tunnel credential ACL." }

$AccountCertificate = Join-Path $env:USERPROFILE ".cloudflared\cert.pem"
if (Test-Path -LiteralPath $AccountCertificate -PathType Leaf) {
    & icacls $AccountCertificate /inheritance:r /grant:r "$($Identity):F" | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "Could not restrict the Cloudflare account certificate ACL." }
} else {
    Write-Warning "Account certificate not found at $AccountCertificate. If you have not run 'cloudflared tunnel login', complete that step before tunnel management/DNS routing."
}

$EscapedCredentialPath = $CredentialDestination.Replace("'", "''")
$Yaml = @"
tunnel: $TunnelId
credentials-file: '$EscapedCredentialPath'

ingress:
  - hostname: $Hostname
    service: http://127.0.0.1:$Port
    originRequest:
      httpHostHeader: 127.0.0.1:$Port
      access:
        required: true
        teamName: $AccessTeamName
        audTag:
          - $AccessApplicationAudienceTag
  - service: http_status:404
"@
$ConfigPath = Join-Path $Root "config.yml"
$Utf8NoBom = New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllText($ConfigPath, $Yaml, $Utf8NoBom)
& icacls $ConfigPath /inheritance:r /grant:r "$($Identity):F" | Out-Null
if ($LASTEXITCODE -ne 0) { throw "Could not restrict the Tunnel config ACL." }

& $Cloudflared.Source --config $ConfigPath tunnel ingress validate
if ($LASTEXITCODE -ne 0) { throw "cloudflared rejected the generated ingress configuration." }

Write-Host "WI Cloudflare Tunnel config prepared."
Write-Host "Tunnel UUID: $TunnelId"
Write-Host "Hostname: $Hostname"
Write-Host "Local origin: http://127.0.0.1:$Port"
Write-Host "Config: $ConfigPath"
Write-Host "Credentials copied to a user-restricted folder: $CredentialDestination"
Write-Host "No DNS route, Access application, public route or Tunnel process has been created or started."
)]
    [string]$AccessTeamName,
    [Parameter(Mandatory = $true)]
    [ValidatePattern('^[A-Za-z0-9._-]{1,256})

$ErrorActionPreference = "Stop"
if ($Port -lt 1 -or $Port -gt 65535) { throw "Port must be between 1 and 65535." }

$Cloudflared = (Get-Command cloudflared.exe -ErrorAction SilentlyContinue)
if (-not $Cloudflared) { $Cloudflared = Get-Command cloudflared -ErrorAction Stop }
$CredentialSource = (Resolve-Path -LiteralPath $CredentialsPath).Path
$CredentialJson = Get-Content -Raw -LiteralPath $CredentialSource | ConvertFrom-Json
if ([guid]$CredentialJson.TunnelID -ne $TunnelId) {
    throw "Tunnel credentials JSON does not contain the requested TunnelId."
}

$Root = Join-Path $env:LOCALAPPDATA "WI\cloudflared"
New-Item -ItemType Directory -Force -Path $Root | Out-Null
$Identity = "$env:USERDOMAIN\$env:USERNAME"
& icacls $Root /inheritance:r /grant:r "$($Identity):(OI)(CI)F" | Out-Null
if ($LASTEXITCODE -ne 0) { throw "Could not restrict the WI cloudflared directory ACL." }

$CredentialDestination = Join-Path $Root "$TunnelId.json"
if ([System.IO.Path]::GetFullPath($CredentialSource) -ne [System.IO.Path]::GetFullPath($CredentialDestination)) {
    if (Test-Path -LiteralPath $CredentialDestination) {
        throw "The destination tunnel credential file already exists. Stop and inspect it; the script will not overwrite it."
    }
    Copy-Item -LiteralPath $CredentialSource -Destination $CredentialDestination
    & icacls $CredentialSource /inheritance:r /grant:r "$($Identity):F" | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "Could not restrict the original tunnel credential file ACL." }
}
& icacls $CredentialDestination /inheritance:r /grant:r "$($Identity):F" | Out-Null
if ($LASTEXITCODE -ne 0) { throw "Could not restrict the WI tunnel credential ACL." }

$AccountCertificate = Join-Path $env:USERPROFILE ".cloudflared\cert.pem"
if (Test-Path -LiteralPath $AccountCertificate -PathType Leaf) {
    & icacls $AccountCertificate /inheritance:r /grant:r "$($Identity):F" | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "Could not restrict the Cloudflare account certificate ACL." }
} else {
    Write-Warning "Account certificate not found at $AccountCertificate. If you have not run 'cloudflared tunnel login', complete that step before tunnel management/DNS routing."
}

$EscapedCredentialPath = $CredentialDestination.Replace("'", "''")
$Yaml = @"
tunnel: $TunnelId
credentials-file: '$EscapedCredentialPath'

ingress:
  - hostname: $Hostname
    service: http://127.0.0.1:$Port
    originRequest:
      httpHostHeader: 127.0.0.1:$Port
  - service: http_status:404
"@
$ConfigPath = Join-Path $Root "config.yml"
$Utf8NoBom = New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllText($ConfigPath, $Yaml, $Utf8NoBom)
& icacls $ConfigPath /inheritance:r /grant:r "$($Identity):F" | Out-Null
if ($LASTEXITCODE -ne 0) { throw "Could not restrict the Tunnel config ACL." }

& $Cloudflared.Source --config $ConfigPath tunnel ingress validate
if ($LASTEXITCODE -ne 0) { throw "cloudflared rejected the generated ingress configuration." }

Write-Host "WI Cloudflare Tunnel config prepared."
Write-Host "Tunnel UUID: $TunnelId"
Write-Host "Hostname: $Hostname"
Write-Host "Local origin: http://127.0.0.1:$Port"
Write-Host "Config: $ConfigPath"
Write-Host "Credentials copied to a user-restricted folder: $CredentialDestination"
Write-Host "No DNS route, Access application, public route or Tunnel process has been created or started."
)]
    [string]$AccessApplicationAudienceTag,
    [int]$Port = 8765
)

$ErrorActionPreference = "Stop"
if ($Port -lt 1 -or $Port -gt 65535) { throw "Port must be between 1 and 65535." }

$Cloudflared = (Get-Command cloudflared.exe -ErrorAction SilentlyContinue)
if (-not $Cloudflared) { $Cloudflared = Get-Command cloudflared -ErrorAction Stop }
$CredentialSource = (Resolve-Path -LiteralPath $CredentialsPath).Path
$CredentialJson = Get-Content -Raw -LiteralPath $CredentialSource | ConvertFrom-Json
if ([guid]$CredentialJson.TunnelID -ne $TunnelId) {
    throw "Tunnel credentials JSON does not contain the requested TunnelId."
}

$Root = Join-Path $env:LOCALAPPDATA "WI\cloudflared"
New-Item -ItemType Directory -Force -Path $Root | Out-Null
$Identity = "$env:USERDOMAIN\$env:USERNAME"
& icacls $Root /inheritance:r /grant:r "$($Identity):(OI)(CI)F" | Out-Null
if ($LASTEXITCODE -ne 0) { throw "Could not restrict the WI cloudflared directory ACL." }

$CredentialDestination = Join-Path $Root "$TunnelId.json"
if ([System.IO.Path]::GetFullPath($CredentialSource) -ne [System.IO.Path]::GetFullPath($CredentialDestination)) {
    if (Test-Path -LiteralPath $CredentialDestination) {
        throw "The destination tunnel credential file already exists. Stop and inspect it; the script will not overwrite it."
    }
    Copy-Item -LiteralPath $CredentialSource -Destination $CredentialDestination
    & icacls $CredentialSource /inheritance:r /grant:r "$($Identity):F" | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "Could not restrict the original tunnel credential file ACL." }
}
& icacls $CredentialDestination /inheritance:r /grant:r "$($Identity):F" | Out-Null
if ($LASTEXITCODE -ne 0) { throw "Could not restrict the WI tunnel credential ACL." }

$AccountCertificate = Join-Path $env:USERPROFILE ".cloudflared\cert.pem"
if (Test-Path -LiteralPath $AccountCertificate -PathType Leaf) {
    & icacls $AccountCertificate /inheritance:r /grant:r "$($Identity):F" | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "Could not restrict the Cloudflare account certificate ACL." }
} else {
    Write-Warning "Account certificate not found at $AccountCertificate. If you have not run 'cloudflared tunnel login', complete that step before tunnel management/DNS routing."
}

$EscapedCredentialPath = $CredentialDestination.Replace("'", "''")
$Yaml = @"
tunnel: $TunnelId
credentials-file: '$EscapedCredentialPath'

ingress:
  - hostname: $Hostname
    service: http://127.0.0.1:$Port
    originRequest:
      httpHostHeader: 127.0.0.1:$Port
  - service: http_status:404
"@
$ConfigPath = Join-Path $Root "config.yml"
$Utf8NoBom = New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllText($ConfigPath, $Yaml, $Utf8NoBom)
& icacls $ConfigPath /inheritance:r /grant:r "$($Identity):F" | Out-Null
if ($LASTEXITCODE -ne 0) { throw "Could not restrict the Tunnel config ACL." }

& $Cloudflared.Source --config $ConfigPath tunnel ingress validate
if ($LASTEXITCODE -ne 0) { throw "cloudflared rejected the generated ingress configuration." }

Write-Host "WI Cloudflare Tunnel config prepared."
Write-Host "Tunnel UUID: $TunnelId"
Write-Host "Hostname: $Hostname"
Write-Host "Local origin: http://127.0.0.1:$Port"
Write-Host "Config: $ConfigPath"
Write-Host "Credentials copied to a user-restricted folder: $CredentialDestination"
Write-Host "No DNS route, Access application, public route or Tunnel process has been created or started."
