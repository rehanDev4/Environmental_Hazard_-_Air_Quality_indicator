#Requires -Version 5.1
<#
.SYNOPSIS
  Start Environmental Hazards & Air Quality Tracker (Docker DB+API + Vite frontend).
  Safe to re-run: already-running containers/frontend are reused (no error).

.EXAMPLE
  .\start.ps1
  .\start.ps1 -NoBrowser
  .\start.ps1 -Build
#>
param(
  [switch]$Build,
  [switch]$NoBrowser,
  [switch]$SkipFrontend
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

function Write-Step($msg) { Write-Host "`n==> $msg" -ForegroundColor Cyan }
function Write-Ok($msg) { Write-Host "    $msg" -ForegroundColor Green }
function Write-Warn($msg) { Write-Host "    $msg" -ForegroundColor Yellow }

function Test-ApiHealthy {
  try {
    $resp = Invoke-RestMethod "http://127.0.0.1:8000/health" -TimeoutSec 3
    if ($resp.status -eq "ok") { return $resp }
  } catch {}
  return $null
}

function Test-FrontendReady {
  try {
    $r = Invoke-WebRequest "http://127.0.0.1:5173/" -UseBasicParsing -TimeoutSec 2
    return ($r.StatusCode -eq 200)
  } catch {
    return $false
  }
}

function Get-ComposeRunningServices {
  $names = @()
  try {
    $raw = docker compose ps --status running --format "{{.Service}}" 2>$null
    if ($LASTEXITCODE -eq 0 -and $raw) {
      $names = @($raw | Where-Object { $_ -and $_.Trim() } | ForEach-Object { $_.Trim() })
    }
  } catch {}
  return $names
}

# Prefer Docker Desktop CLI if present
$dockerBin = "C:\Program Files\Docker\Docker\resources\bin"
if (Test-Path $dockerBin) {
  $env:Path = "$dockerBin;$env:Path"
}

Write-Step "Checking Docker"
$docker = Get-Command docker -ErrorAction SilentlyContinue
if (-not $docker) {
  throw "Docker CLI not found. Install/start Docker Desktop, then re-run .\start.ps1"
}

try {
  docker info 1>$null 2>$null
  if ($LASTEXITCODE -ne 0) { throw "engine down" }
  Write-Ok "Docker engine is running"
} catch {
  Write-Warn "Docker engine not ready — launching Docker Desktop..."
  $desktop = "C:\Program Files\Docker\Docker\Docker Desktop.exe"
  if (Test-Path $desktop) {
    Start-Process $desktop | Out-Null
  } else {
    throw "Docker Desktop is not installed."
  }
  $deadline = (Get-Date).AddMinutes(3)
  do {
    Start-Sleep -Seconds 5
    docker info 1>$null 2>$null
    if ($LASTEXITCODE -eq 0) { break }
    Write-Host "    waiting for Docker..." -ForegroundColor DarkGray
  } while ((Get-Date) -lt $deadline)
  docker info 1>$null 2>$null
  if ($LASTEXITCODE -ne 0) {
    throw "Docker engine did not become ready. Open Docker Desktop and wait until it says Running, then re-run."
  }
  Write-Ok "Docker engine is ready"
}

Write-Step "Environment file"
if (-not (Test-Path "$Root\.env")) {
  Copy-Item "$Root\.env.example" "$Root\.env"
  Write-Ok "Created .env from .env.example"
} else {
  Write-Ok ".env present"
}

Write-Step "PostGIS + FastAPI (Docker Compose)"
$resp = Test-ApiHealthy
$running = Get-ComposeRunningServices
$dbUp = $running -contains "db"
$apiUp = $running -contains "api"

if ($resp -and $dbUp -and $apiUp -and -not $Build) {
  Write-Ok "Containers already running — reusing them"
  Write-Ok "API already healthy (demo_mode=$($resp.demo_mode))"
} else {
  if ($Build) {
    Write-Ok "Rebuilding and starting containers..."
    docker compose up --build -d
  } elseif ($dbUp -or $apiUp) {
    Write-Ok "Some services already up — ensuring full stack is running..."
    docker compose up -d
  } else {
    Write-Ok "Starting containers..."
    docker compose up -d
  }

  # compose up is idempotent; only fail on real non-zero exit
  if ($LASTEXITCODE -ne 0) {
    # If API is somehow already healthy, continue anyway
    $resp = Test-ApiHealthy
    if ($resp) {
      Write-Warn "docker compose reported an error, but API is healthy — continuing"
    } else {
      Write-Warn "docker compose failed (exit $LASTEXITCODE). Trying to continue if API comes up..."
    }
  }

  Write-Step "Waiting for API health (http://127.0.0.1:8000/health)"
  $healthy = $false
  for ($i = 0; $i -lt 60; $i++) {
    $resp = Test-ApiHealthy
    if ($resp) {
      $healthy = $true
      break
    }
    Start-Sleep -Seconds 3
  }
  if (-not $healthy) {
    Write-Warn "API not healthy yet. Check: docker compose logs api --tail 80"
    throw "Timed out waiting for API."
  }
  Write-Ok "API is healthy (demo_mode=$($resp.demo_mode))"
}

if ($SkipFrontend) {
  Write-Step "Skipping frontend (-SkipFrontend)"
} else {
  Write-Step "Frontend (Vite)"
  $frontend = Join-Path $Root "frontend"

  if (Test-FrontendReady) {
    Write-Ok "Frontend already running on http://127.0.0.1:5173 — reusing it"
  } else {
    if (-not (Test-Path (Join-Path $frontend "node_modules"))) {
      Write-Ok "Installing npm dependencies..."
      Push-Location $frontend
      npm install
      if ($LASTEXITCODE -ne 0) { Pop-Location; throw "npm install failed" }
      Pop-Location
    }

    # Free port 5173 only if something is listening but not serving the app
    Get-NetTCPConnection -LocalPort 5173 -State Listen -ErrorAction SilentlyContinue |
      ForEach-Object {
        try { Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue } catch {}
      }

    $logDir = Join-Path $Root ".run"
    New-Item -ItemType Directory -Force -Path $logDir | Out-Null
    $outLog = Join-Path $logDir "frontend.out.log"
    $errLog = Join-Path $logDir "frontend.err.log"
    $pidFile = Join-Path $logDir "frontend.pid"

    # On Windows npm is npm.cmd — launch via cmd.exe so Start-Process works
    $proc = Start-Process -FilePath "cmd.exe" `
      -ArgumentList "/c", "npm run dev" `
      -WorkingDirectory $frontend `
      -RedirectStandardOutput $outLog `
      -RedirectStandardError $errLog `
      -WindowStyle Hidden `
      -PassThru
    Set-Content -Path $pidFile -Value $proc.Id

    $feReady = $false
    for ($i = 0; $i -lt 40; $i++) {
      if (Test-FrontendReady) { $feReady = $true; break }
      Start-Sleep -Seconds 2
    }
    if ($feReady) {
      Write-Ok "Frontend ready (PID $($proc.Id))"
    } else {
      Write-Warn "Frontend started but not responding yet. Logs: .run\frontend.*.log"
    }
  }
}

Write-Host ""
Write-Host "============================================" -ForegroundColor Green
Write-Host "  Project is running" -ForegroundColor Green
Write-Host "============================================" -ForegroundColor Green
Write-Host "  App:      http://localhost:5173"
Write-Host "  API:      http://localhost:8000"
Write-Host "  Swagger:  http://localhost:8000/docs"
Write-Host "  Health:   http://localhost:8000/health"
Write-Host ""
Write-Host "  Demo:  demo@eh-aqi.local  / Demo1234!"
Write-Host "  Admin: admin@eh-aqi.local / Admin123!"
Write-Host ""
Write-Host "  Stop with:  .\stop.ps1   or   stop.cmd"
Write-Host "============================================" -ForegroundColor Green

if (-not $NoBrowser -and -not $SkipFrontend) {
  Start-Process "http://localhost:5173"
}
