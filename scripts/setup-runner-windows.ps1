#Requires -Version 5.1
<#
.SYNOPSIS
    Hardened GitHub Actions self-hosted runner setup helper for Windows (x64).

.DESCRIPTION
    SECURITY WARNING:
    Register self-hosted runners ONLY on a PRIVATE repository under your control.
    Run under a dedicated minimal-privilege local account (not Administrator).
    Pass the registration token via $env:RUNNER_TOKEN or the secure prompt.
#>

[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$RepoUrl,

    [string]$Name = "$($env:COMPUTERNAME)-runner",
    [string]$Labels = "experiment",
    [string]$Version = "2.323.0",
    [string]$Sha256 = "",
    [string]$InstallDir = (Join-Path $HOME "actions-runner"),
    [switch]$Ephemeral
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

if ($RepoUrl -notmatch '^https://github\.com/') {
    throw "RepoUrl must start with https://github.com/"
}

$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = New-Object Security.Principal.WindowsPrincipal($identity)
if ($principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Write-Warning "Running as Administrator is discouraged. Use a minimal-privilege local user account instead."
}

Write-Host "[!] SECURITY CHECK: Confirm '$RepoUrl' is a PRIVATE repository." -ForegroundColor Yellow

New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null
Set-Location -Path $InstallDir

$archive = "actions-runner-win-x64-$Version.zip"
$downloadUrl = "https://github.com/actions/runner/releases/download/v$Version/$archive"

if (-not (Test-Path -Path $archive)) {
    Write-Host "Downloading $archive..."
    Invoke-WebRequest -Uri $downloadUrl -OutFile $archive -UseBasicParsing
}

$actualHash = (Get-FileHash -Path $archive -Algorithm SHA256).Hash.ToLowerInvariant()
if ($Sha256) {
    if ($actualHash -ne $Sha256.ToLowerInvariant()) {
        throw "SHA-256 verification failed! Expected: $Sha256, Actual: $actualHash"
    }
    Write-Host "SHA-256 checksum verified." -ForegroundColor Green
} else {
    Write-Warning "No -Sha256 provided. Verify against https://github.com/actions/runner/releases/tag/v$Version"
    Write-Host "Local SHA-256: $actualHash"
}

if (-not (Test-Path -Path ".\config.cmd")) {
    Expand-Archive -Path $archive -DestinationPath $InstallDir -Force
}

$token = $env:RUNNER_TOKEN
if (-not $token) {
    $secureToken = Read-Host -Prompt "Enter GitHub runner registration token (hidden)" -AsSecureString
    $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secureToken)
    try {
        $token = [Runtime.InteropServices.Marshal]::PtrToStringAuto($ptr)
    } finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr)
    }
}

$configArgs = @(
    "--url", $RepoUrl,
    "--token", $token,
    "--name", $Name,
    "--labels", $Labels,
    "--work", "_work",
    "--unattended",
    "--replace"
)
if ($Ephemeral) {
    $configArgs += "--ephemeral"
}

& ".\config.cmd" @configArgs
$token = $null
Remove-Item Env:RUNNER_TOKEN -ErrorAction SilentlyContinue

Write-Host ""
Write-Host "Runner configured in: $InstallDir" -ForegroundColor Green
Write-Host "Labels: $Labels | Ephemeral: $Ephemeral"
Write-Host "Next steps:"
Write-Host "  1. Run interactively for testing: .\run.cmd"
Write-Host "  2. For persistent execution, configure a dedicated minimal-privilege Windows service or scheduled task."
Write-Host "  3. For ephemeral runners, restart .\run.cmd inside a clean sandbox/VM image after each job."
