#!/usr/bin/env pwsh

# MongoDB Atlas Data Seeding Script for Windows PowerShell
# Usage: .\SEED_ATLAS.ps1

Write-Host "=" * 70 -ForegroundColor Cyan
Write-Host " MONGODB ATLAS DATA SEEDING SCRIPT" -ForegroundColor Cyan
Write-Host "=" * 70 -ForegroundColor Cyan
Write-Host ""

# Step 1: Check virtual environment
Write-Host "[1/4] Checking virtual environment..." -ForegroundColor Yellow

if (-not (Test-Path ".venv\Scripts\Activate.ps1")) {
    Write-Host "[ERROR] Virtual environment not found" -ForegroundColor Red
    Write-Host "Run: python -m venv .venv" -ForegroundColor Yellow
    exit 1
}

Write-Host "[OK] Virtual environment found" -ForegroundColor Green

# Step 2: Activate virtual environment
Write-Host ""
Write-Host "[2/4] Activating virtual environment..." -ForegroundColor Yellow

try {
    & ".venv\Scripts\Activate.ps1"
    Write-Host "[OK] Virtual environment activated" -ForegroundColor Green
} catch {
    Write-Host "[ERROR] Failed to activate: $_" -ForegroundColor Red
    exit 1
}

# Step 3: Install dependencies
Write-Host ""
Write-Host "[3/4] Installing dependencies..." -ForegroundColor Yellow

$packages = @(
    "motor",
    "pymongo",
    "beanie",
    "pydantic",
    "python-dotenv",
    "structlog"
)

foreach ($package in $packages) {
    pip install $package -q 2>$null
}

Write-Host "[OK] Dependencies installed" -ForegroundColor Green

# Step 4: Run seeding script
Write-Host ""
Write-Host "[4/4] Running seed_atlas_full.py..." -ForegroundColor Yellow
Write-Host ""

try {
    python seed_atlas_full.py
    $exitCode = $LASTEXITCODE
    
    if ($exitCode -eq 0) {
        Write-Host ""
        Write-Host "=" * 70 -ForegroundColor Green
        Write-Host "SUCCESS: Data seeding completed!" -ForegroundColor Green
        Write-Host "=" * 70 -ForegroundColor Green
        Write-Host ""
        Write-Host "NEXT STEPS:" -ForegroundColor Cyan
        Write-Host "  1. Start the backend:"
        Write-Host "     python main.py" -ForegroundColor White
        Write-Host ""
        Write-Host "  2. Open dashboard:"
        Write-Host "     http://localhost:5174/" -ForegroundColor White
        Write-Host ""
        Write-Host "  3. Verify real data is displayed (not mock data)" -ForegroundColor Cyan
        Write-Host ""
    } else {
        Write-Host ""
        Write-Host "=" * 70 -ForegroundColor Red
        Write-Host "ERROR: Seeding failed (exit code: $exitCode)" -ForegroundColor Red
        Write-Host "=" * 70 -ForegroundColor Red
        exit $exitCode
    }
} catch {
    Write-Host "[ERROR] Failed to run script: $_" -ForegroundColor Red
    exit 1
}
