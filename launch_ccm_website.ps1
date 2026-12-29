param(
    [switch]$CheckOnly
)

$ErrorActionPreference = 'Stop'
$RepoRoot = $PSScriptRoot
Set-Location $RepoRoot

$Port = 8000
$BaseUrl = "http://127.0.0.1:$Port"
$HealthUrl = "$BaseUrl/api/v1/ccm/health"

Write-Host "=== CCM MFI-DLMS Local Launcher ===" -ForegroundColor Cyan
Write-Host "Workspace: $RepoRoot"

$pythonCmd = Get-Command python -ErrorAction SilentlyContinue
if (-not $pythonCmd) {
    Write-Error "Python was not found in PATH. Please install Python 3.10+ and retry."
    exit 1
}

python -c "import fastapi, uvicorn" 2>$null
if ($LASTEXITCODE -ne 0) {
    if ($CheckOnly) {
        Write-Error "Missing fastapi or uvicorn in Python environment."
        exit 1
    }
    Write-Host "Installing Python dependencies from prototype/backend/requirements.txt..." -ForegroundColor Yellow
    python -m pip install -r (Join-Path $RepoRoot "prototype\backend\requirements.txt")
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Failed to install required Python packages."
        exit 1
    }
}

function Test-CcmHealth {
    try {
        $resp = Invoke-RestMethod -Uri $HealthUrl -TimeoutSec 2 -ErrorAction Stop
        return ($resp.status -eq 'ok')
    } catch {
        return $false
    }
}

if ($CheckOnly) {
    $healthy = Test-CcmHealth
    Write-Host "CheckOnly OK (Python + FastAPI + Uvicorn available; server healthy=$healthy)." -ForegroundColor Green
    exit 0
}

if (Test-CcmHealth) {
    Write-Host "CCM MFI-DLMS server is already running at $BaseUrl" -ForegroundColor Green
    Start-Process $BaseUrl
    exit 0
}

Write-Host "Starting CCM MFI-DLMS server on $BaseUrl ..." -ForegroundColor Yellow
$serverCmd = "Set-Location '$RepoRoot'; `$Host.UI.RawUI.WindowTitle = 'CCM MFI-DLMS Server ($BaseUrl)'; python -m uvicorn ccm_system.backend.app:app --host 127.0.0.1 --port $Port"
Start-Process powershell -ArgumentList "-NoExit", "-NoProfile", "-Command", $serverCmd

$ready = $false
for ($i = 0; $i -lt 30; $i++) {
    Start-Sleep -Milliseconds 500
    if (Test-CcmHealth) {
        $ready = $true
        break
    }
}

if ($ready) {
    Write-Host "Server is ready! Opening $BaseUrl in your default browser..." -ForegroundColor Green
    Start-Process $BaseUrl
} else {
    Write-Warning "Server did not respond on $HealthUrl within 15 seconds. Check the server window for details."
    exit 1
}
