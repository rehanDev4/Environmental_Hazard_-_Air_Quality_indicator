#Requires -Version 5.1
<#
.SYNOPSIS
  Stop frontend + Docker Compose stack for this project.
#>
$ErrorActionPreference = "Continue"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

$dockerBin = "C:\Program Files\Docker\Docker\resources\bin"
if (Test-Path $dockerBin) {
  $env:Path = "$dockerBin;$env:Path"
}

Write-Host "==> Stopping frontend" -ForegroundColor Cyan
$pidFile = Join-Path $Root ".run\frontend.pid"
if (Test-Path $pidFile) {
  $fePid = Get-Content $pidFile -ErrorAction SilentlyContinue
  if ($fePid) {
    Stop-Process -Id ([int]$fePid) -Force -ErrorAction SilentlyContinue
    # Also stop child node processes started by npm on this port
  }
  Remove-Item $pidFile -Force -ErrorAction SilentlyContinue
}

Get-NetTCPConnection -LocalPort 5173 -State Listen -ErrorAction SilentlyContinue |
  ForEach-Object {
    Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue
  }
Write-Host "    Frontend stopped" -ForegroundColor Green

Write-Host "==> Stopping Docker services" -ForegroundColor Cyan
if (Get-Command docker -ErrorAction SilentlyContinue) {
  # IMPORTANT: never use `docker compose down -v` here — that deletes postgres_data
  # and wipes users / air-quality / reports. Volumes are kept on purpose.
  docker compose down
  Write-Host "    Containers stopped (named volumes kept — data persists)" -ForegroundColor Green
} else {
  Write-Host "    Docker CLI not found — skipped" -ForegroundColor Yellow
}

Write-Host "Done." -ForegroundColor Green
Write-Host "Note: Postgres data survives in the postgres_data volume until you run 'docker compose down -v'." -ForegroundColor DarkGray
