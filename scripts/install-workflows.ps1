#Requires -Version 5.1
<#
.SYNOPSIS
    Copies hardened workflow templates from templates/workflows/ into .github/workflows/.
#>

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$repoRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
$srcDir = Join-Path $repoRoot "templates\workflows"
$dstDir = Join-Path $repoRoot ".github\workflows"

if (-not (Test-Path -Path $srcDir)) {
    throw "Template directory not found: $srcDir"
}

New-Item -ItemType Directory -Force -Path $dstDir | Out-Null
Get-ChildItem -Path $srcDir -Filter "*.yml" | ForEach-Object {
    $target = Join-Path $dstDir $_.Name
    Copy-Item -Path $_.FullName -Destination $target -Force
    Write-Host "Installed: .github/workflows/$($_.Name)"
}

Write-Host "Done. Review the installed workflows before committing to your PRIVATE repository." -ForegroundColor Green
