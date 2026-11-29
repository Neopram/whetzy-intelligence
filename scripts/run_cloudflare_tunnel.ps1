[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [guid]$TunnelId,

    [Parameter(Mandatory = $true)]
    [switch]$AccessAppAndOwnerPolicyVerified,

    [Parameter(Mandatory = $true)]
    [ValidatePattern('^[A-Za-z0-9-]{1,63}$')]
    [string]$AccessTeamName,

    [Parameter(Mandatory = $true)]
    [ValidatePattern('^[A-Za-z0-9._-]{1,256}$')]
    [string]$AccessApplicationAudienceTag,

    [string]$ConfigPath = (Join-Path $env:LOCALAPPDATA "WI\cloudflared\config.yml"),
    [string]$Hostname = "wi-console.whetzy.com",
    [int]$Port = 8765
)

$ErrorActionPreference = "Stop"
if (-not $AccessAppAndOwnerPolicyVerified) {
    throw "Do not start a published tunnel until the exact Cloudflare Access application and Owner-only Allow policy are active. Pass -AccessAppAndOwnerPolicyVerified only after verifying them in the dashboard."
}
if ($Port -lt 1 -or $Port -gt 65535) {
    throw "Port must be between 1 and 65535."
}

$Cloudflared = Get-Command "cloudflared.exe" -ErrorAction SilentlyContinue
if (-not $Cloudflared) {
    $Cloudflared = Get-Command "cloudflared" -ErrorAction SilentlyContinue
}
if ($Cloudflared) {
    $CloudflaredPath = if ($Cloudflared.Path) { $Cloudflared.Path } else { $Cloudflared.Source }
} else {
    $PF86 = [Environment]::GetEnvironmentVariable("ProgramFiles(x86)")
    $Candidates = @(
        (Join-Path $env:ProgramFiles "cloudflared\cloudflared.exe"),
        (Join-Path $PF86 "cloudflared\cloudflared.exe")
    )
    $CloudflaredPath = $Candidates | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } | Select-Object -First 1
}
if (-not $CloudflaredPath) {
    throw "cloudflared.exe was not found. Run scripts/install_cloudflared.ps1 or add its installation directory to PATH."
}
$Config = (Resolve-Path -LiteralPath $ConfigPath).Path
$Yaml = Get-Content -Raw -LiteralPath $Config

if ($Yaml -match "<TUNNEL_UUID>|<WINDOWS_USER>|<CLOUDFLARE_TEAM_NAME>|<ACCESS_APPLICATION_AUD>") {
    throw "Cloudflare config still contains template placeholders."
}
if ($Yaml -notmatch "(?m)^tunnel:\s*([0-9a-fA-F-]{36})\s*$") {
    throw "Tunnel config must contain exactly one Tunnel UUID."
}
$ConfiguredTunnelId = [guid]$Matches[1]
if ($ConfiguredTunnelId -ne $TunnelId) {
    throw "TunnelId does not match the UUID in config.yml."
}

$HostnamePattern = "(?m)^[ \t]{2}-[ \t]+hostname:[ \t]*$([regex]::Escape($Hostname))[ \t]*$"
if ([regex]::Matches($Yaml, $HostnamePattern).Count -ne 1) {
    throw "Tunnel config must contain exactly one ingress for hostname $Hostname."
}
$ServicePattern = "(?m)^[ \t]+service:[ \t]*http://127\.0\.0\.1:$Port[ \t]*$"
if ([regex]::Matches($Yaml, $ServicePattern).Count -ne 1) {
    throw "Tunnel origin must point only to http://127.0.0.1:$Port."
}
$HostHeaderPattern = "(?m)^[ \t]+httpHostHeader:[ \t]*127\.0\.0\.1:$Port[ \t]*$"
if ([regex]::Matches($Yaml, $HostHeaderPattern).Count -ne 1) {
    throw "Tunnel config must override the upstream Host to 127.0.0.1:$Port."
}
if ([regex]::Matches($Yaml, '(?m)^[ \t]{2}-[ \t]+hostname:').Count -ne 1) {
    throw "Tunnel config must not expose any additional hostname."
}
if ([regex]::Matches($Yaml, '(?m)^[ \t]{2}-[ \t]+service:[ \t]*http_status:404[ \t]*$').Count -ne 1) {
    throw "Tunnel config must end with exactly one catch-all 404 ingress."
}

$AccessRequiredPattern = '(?m)^[ \t]+required:[ \t]*true[ \t]*$'
if ([regex]::Matches($Yaml, $AccessRequiredPattern).Count -ne 1) {
    throw "Tunnel config must require Cloudflare Access JWT validation at the origin."
}
$TeamPattern = "(?m)^[ \t]+teamName:[ \t]*$([regex]::Escape($AccessTeamName))[ \t]*$"
if ([regex]::Matches($Yaml, $TeamPattern).Count -ne 1) {
    throw "Tunnel config teamName does not match the Access team supplied to this runner."
}
$AudiencePattern = "(?m)^[ \t]+-[ \t]+$([regex]::Escape($AccessApplicationAudienceTag))[ \t]*$"
if ([regex]::Matches($Yaml, $AudiencePattern).Count -ne 1) {
    throw "Tunnel config audTag does not match the Access application audience supplied to this runner."
}

$CredentialMatch = [regex]::Match($Yaml, '(?m)^credentials-file:[ \t]*''([^\r\n'']+)''[ \t]*$')
if (-not $CredentialMatch.Success) {
    throw "Tunnel config must contain one single-quoted credentials-file path."
}
$CredentialPath = [System.IO.Path]::GetFullPath($CredentialMatch.Groups[1].Value.Trim())
$ExpectedCredentialPath = [System.IO.Path]::GetFullPath(
    (Join-Path $env:LOCALAPPDATA "WI\cloudflared\$TunnelId.json")
)
if (-not $CredentialPath.Equals($ExpectedCredentialPath, [System.StringComparison]::OrdinalIgnoreCase)) {
    throw "Tunnel credentials must be stored in the protected WI cloudflared directory."
}
if (-not (Test-Path -LiteralPath $CredentialPath -PathType Leaf)) {
    throw "Tunnel credential file not found: $CredentialPath"
}
$CredentialJson = Get-Content -Raw -LiteralPath $CredentialPath | ConvertFrom-Json
if ([guid]$CredentialJson.TunnelID -ne $TunnelId) {
    throw "Tunnel credential JSON does not match the TunnelId."
}

$Identity = "$env:USERDOMAIN\$env:USERNAME"
$AccountCertificate = Join-Path $env:USERPROFILE ".cloudflared\cert.pem"
if (-not (Test-Path -LiteralPath $AccountCertificate -PathType Leaf)) {
    throw "Cloudflare account certificate not found. Run 'cloudflared tunnel login' before starting the locally-managed Tunnel."
}
foreach ($ProtectedFile in @($Config, $CredentialPath, $AccountCertificate)) {
    & icacls $ProtectedFile /inheritance:r /grant:r "$($Identity):F" | Out-Null
    if ($LASTEXITCODE -ne 0) {
        throw "Could not apply private ACLs to $ProtectedFile"
    }
}

# Validate the same protected config that will be used to start the Tunnel.
& $CloudflaredPath tunnel --config $Config ingress validate
if ($LASTEXITCODE -ne 0) {
    throw "cloudflared rejected the ingress configuration."
}

Write-Host "Owner attested that Cloudflare Access and the Owner-only Allow policy are configured for $Hostname."
Write-Host "cloudflared will validate Access JWTs for team '$AccessTeamName' and the supplied application AUD."
Write-Host "Starting Cloudflare Tunnel $TunnelId for $Hostname."
Write-Host "WI origin: http://127.0.0.1:$Port (loopback only)"
Write-Host "Press Ctrl+C to stop the tunnel."
& $CloudflaredPath tunnel --config $Config run $TunnelId
if ($LASTEXITCODE -ne 0) {
    throw "cloudflared exited with code $LASTEXITCODE."
}
