[CmdletBinding()]
param(
    [string]$DownloadDirectory = (Join-Path $env:TEMP "WI-cloudflared-install")
)

$ErrorActionPreference = "Stop"
if (-not [Environment]::Is64BitOperatingSystem) {
    throw "This installer expects a 64-bit Windows host."
}

$MsiUrl = "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.msi"
New-Item -ItemType Directory -Force -Path $DownloadDirectory | Out-Null
$MsiPath = Join-Path $DownloadDirectory "cloudflared-windows-amd64.msi"

try {
    Write-Host "Downloading the latest 64-bit cloudflared MSI from Cloudflare's official GitHub release."
    Invoke-WebRequest -Uri $MsiUrl -OutFile $MsiPath -UseBasicParsing

    $Signature = Get-AuthenticodeSignature -FilePath $MsiPath
    if ($Signature.Status -ne "Valid") {
        throw "The downloaded MSI does not have a valid Authenticode signature (status: $($Signature.Status))."
    }
    $SignerSubject = [string]$Signature.SignerCertificate.Subject
    if ($SignerSubject -notmatch "(?i)Cloudflare") {
        throw "The MSI signer is not identified as Cloudflare: $SignerSubject"
    }

    $Identity = "$env:USERDOMAIN\$env:USERNAME"
    $WICloudflaredDir = Join-Path $env:LOCALAPPDATA "WI\cloudflared"
    New-Item -ItemType Directory -Force -Path $WICloudflaredDir | Out-Null
    & icacls $WICloudflaredDir /inheritance:r /grant:r "$($Identity):(OI)(CI)F" | Out-Null
    if ($LASTEXITCODE -ne 0) {
        throw "Could not restrict the WI cloudflared directory to the current Windows user."
    }

    Write-Host "Installing cloudflared MSI. Windows may request administrator approval."
    $Process = Start-Process -FilePath "msiexec.exe" -Verb RunAs -ArgumentList @("/i", "`"$MsiPath`"", "/qn", "/norestart") -Wait -PassThru
    if ($Process.ExitCode -notin @(0, 3010)) {
        throw "cloudflared MSI installation failed with exit code $($Process.ExitCode)."
    }

    $PF86 = [Environment]::GetEnvironmentVariable("ProgramFiles(x86)")
    $Candidates = @(
        (Join-Path $env:ProgramFiles "cloudflared\cloudflared.exe"),
        (Join-Path $PF86 "cloudflared\cloudflared.exe")
    )
    $Installed = Get-Command "cloudflared.exe" -ErrorAction SilentlyContinue
    $Executable = if ($Installed) { $Installed.Source } else { $Candidates | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } | Select-Object -First 1 }
    if (-not $Executable) {
        Write-Warning "MSI installation completed, but cloudflared.exe is not yet on PATH. Open a new PowerShell window and run: cloudflared.exe --version"
    } else {
        & $Executable --version
        if ($LASTEXITCODE -ne 0) {
            throw "cloudflared was installed but its version check failed."
        }
    }

    if ($Process.ExitCode -eq 3010) {
        Write-Warning "Windows reports that a restart is required to complete MSI installation."
    }
    Write-Host "Private WI cloudflared workspace: $WICloudflaredDir"
    Write-Host "This script does not authenticate to Cloudflare, create a Tunnel, publish DNS or start WI."
}
finally {
    if (Test-Path -LiteralPath $MsiPath -PathType Leaf) {
        Remove-Item -LiteralPath $MsiPath -Force
    }
}
