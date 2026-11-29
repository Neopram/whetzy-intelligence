[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [guid]$TunnelId,
    [string]$ConfigPath = (Join-Path $env:LOCALAPPDATA "WI\cloudflared\config.yml"),
    [string]$Hostname = "wi-console.whetzy.com",
    [int]$Port = 8765
)

$ErrorActionPreference = "Stop"
$Cloudflared = (Get-Command cloudflared -ErrorAction Stop).Source
$Config = (Resolve-Path -LiteralPath $ConfigPath).Path
$Yaml = Get-Content -Raw -LiteralPath $Config

if ($Yaml -match "<TUNNEL_UUID>|<WINDOWS_USER>") {
    throw "Cloudflare config still contains template placeholders."
}
if ($Yaml -notmatch "(?m)^\s*tunnel:\s*([0-9a-fA-F-]{36})\s*$") {
    throw "Cloudflare config must contain one tunnel UUID."
}
$ConfiguredTunnelId = [guid]$Matches[1]
if ($ConfiguredTunnelId -ne $TunnelId) {
    throw "TunnelId does not match the UUID in config.yml."
}
if ($Yaml -notmatch "(?m)^\s*hostname:\s*$([regex]::Escape($Hostname))\s*$") {
    throw "Tunnel config hostname does not match the approved WI hostname $Hostname."
}
if ($Yaml -notmatch "(?m)^\s*httpHostHeader:\s*127\.0\.0\.1:$Port\s*$") {
    throw "Tunnel config must override the upstream Host to 127.0.0.1:$Port."
}
if ($Yaml -notmatch "(?m)^\s*service:\s*http://127\.0\.0\.1:$Port\s*$") {
    throw "Tunnel origin must point to the loopback-only WI service on port $Port."
}

$CredentialMatch = [regex]::Match($Yaml, '(?m)^\s*credentials-file:\s*["'']?([^\r\n"'']+)["'']?\s*$')
if (-not $CredentialMatch.Success) {
    throw "Cloudflare config must contain a credentials-file path."
}
$CredentialPath = $CredentialMatch.Groups[1].Value.Trim()
if (-not (Test-Path -LiteralPath $CredentialPath -PathType Leaf)) {
    throw "Tunnel credential file not found. Keep the Cloudflare credentials in the protected WI cloudflared directory."
}

# Restrict the configuration, tunnel credential and account certificate to the current Windows user.
$Identity = "$env:USERDOMAIN\$env:USERNAME"
& icacls $Config /inheritance:r /grant:r "$($Identity):F" | Out-Null
if ($LASTEXITCODE -ne 0) { throw "Could not apply private ACLs to the Tunnel configuration." }
$AccountCertificate = Join-Path $env:USERPROFILE ".cloudflared\cert.pem"
if (Test-Path -LiteralPath $AccountCertificate -PathType Leaf) {
    & icacls $AccountCertificate /inheritance:r /grant:r "$($Identity):F" | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "Could not apply private ACLs to the Cloudflare account certificate." }
}
& icacls $CredentialPath /inheritance:r /grant:r "$($Identity):F" | Out-Null
if ($LASTEXITCODE -ne 0) { throw "Could not apply private ACLs to the Cloudflare tunnel credentials." }

# Validate ingress first. This command does not create DNS routes or modify Cloudflare settings.
& $Cloudflared --config $Config tunnel ingress validate
if ($LASTEXITCODE -ne 0) { throw "cloudflared rejected the ingress configuration." }

Write-Warning "Run only after the Cloudflare Access application and Owner-only Allow policy are active for $Hostname. Enable Protect with Access if supported by this Tunnel type; keep the WI origin loopback-only in all cases."
Write-Host "Starting Cloudflare Tunnel $TunnelId for $Hostname."
Write-Host "WI origin: http://127.0.0.1:$Port (loopback only)"
Write-Host "Press Ctrl+C to stop the tunnel."
& $Cloudflared --config $Config tunnel run $TunnelId
if ($LASTEXITCODE -ne 0) { throw "cloudflared exited with code $LASTEXITCODE" }
