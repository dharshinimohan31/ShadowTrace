$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot

Write-Host "=== ShadowTrace Windows Setup ===" -ForegroundColor Magenta

if (-not (Test-Path "$Root\.env")) {
    Copy-Item "$Root\.env.example" "$Root\.env"
    Write-Host "Created .env from .env.example (update SECRET_KEY and DB password before production)." -ForegroundColor Yellow
}

if (-not (Test-Path "$Root\backend\.env")) {
    Copy-Item "$Root\.env" "$Root\backend\.env"
}

if (-not (Test-Path "$Root\backend\.venv\Scripts\python.exe")) {
    Write-Host "Creating Python 3.12 virtual environment..."
    python -m venv "$Root\backend\.venv"
}

Write-Host "Installing Python backend dependencies..."
& "$Root\backend\.venv\Scripts\python.exe" -m pip install -r "$Root\backend\requirements.txt"

Write-Host "Applying Alembic database migrations..."
Push-Location "$Root\backend"
try {
    & ".\.venv\Scripts\alembic.exe" upgrade head
} finally {
    Pop-Location
}

Write-Host "Installing frontend dependencies..."
Push-Location "$Root\frontend"
try {
    npm install
} finally {
    Pop-Location
}

Write-Host "Setup complete. Review docs/installation-windows.md to start backend, frontend, and hindsight-embed." -ForegroundColor Green
