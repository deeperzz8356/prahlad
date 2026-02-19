@echo off
REM MongoDB + Backend + Frontend Startup Script for Windows

echo.
echo ================================================
echo Confined Space Entry Clearance System - Startup
echo ================================================
echo.

REM Check if Docker is installed
docker --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Docker is not installed or not in PATH
    echo Please install Docker Desktop from: https://www.docker.com/products/docker-desktop
    pause
    exit /b 1
)

REM Start MongoDB using Docker
echo.
echo [1/3] Starting MongoDB...
docker run -d --name confined-space-mongodb -p 27017:27017 -e MONGO_INITDB_ROOT_USERNAME=admin -e MONGO_INITDB_ROOT_PASSWORD=password mongo:7.0
if %errorlevel% neq 0 (
    echo WARNING: Could not start MongoDB (may already be running)
) else (
    echo ✅ MongoDB started on port 27017
    timeout /t 3 /nobreak
)

REM Check if Python virtual environment exists
if not exist backend\.venv (
    echo.
    echo [2/3] Creating Python virtual environment...
    cd backend
    python -m venv .venv
    call .venv\Scripts\activate.bat
    pip install -r requirements.txt
    cd ..
)

REM Activate venv and seed database
echo.
echo [2/3] Seeding MongoDB with mock data...
cd backend
call .venv\Scripts\activate.bat
python scripts/seed_mongodb.py
if %errorlevel% neq 0 (
    echo ERROR: Failed to seed database
    pause
    exit /b 1
)
cd ..

REM Check if Node modules exist
if not exist frontend\node_modules (
    echo.
    echo [3/3] Installing frontend dependencies...
    cd frontend
    npm install
    cd ..
)

echo.
echo ================================================
echo ✅ System Ready!
echo ================================================
echo.
echo Starting services...
echo.
echo Open new terminals and run:
echo   1. Backend: cd backend ^& python main.py
echo   2. Frontend: cd frontend ^& npm run dev
echo.
echo Then open: http://localhost:5174/
echo.
pause
