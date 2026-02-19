@echo off
REM MongoDB Atlas Data Seeding Script for Windows
REM This script activates the virtual environment and runs the seeding process

echo ======================================================================
echo  ^> MongoDB Atlas Data Seeding Script
echo ======================================================================
echo.

REM Check if virtual environment exists
if not exist ".venv\Scripts\activate.bat" (
    echo [ERROR] Virtual environment not found at .venv\Scripts\activate.bat
    echo Please run: python -m venv .venv
    pause
    exit /b 1
)

REM Activate virtual environment
echo [1/3] Activating Python virtual environment...
call .venv\Scripts\activate.bat
if errorlevel 1 (
    echo [ERROR] Failed to activate virtual environment
    pause
    exit /b 1
)
echo [OK] Virtual environment activated

echo.

REM Install dependencies if needed
echo [2/3] Installing required packages...
pip install motor pymongo beanie pydantic python-dotenv structlog -q
if errorlevel 1 (
    echo [WARNING] Some packages may have failed to install
)
echo [OK] Packages ready

echo.

REM Run the seeding script
echo [3/3] Starting MongoDB Atlas seeding...
echo.
python seed_atlas_full.py

if errorlevel 1 (
    echo.
    echo [ERROR] Seeding failed
    echo Please check the error messages above
    pause
    exit /b 1
)

echo.
echo ======================================================================
echo [SUCCESS] Seeding completed!
echo.
echo Next Steps:
echo   1. Start backend: python main.py
echo   2. Open: http://localhost:5174/
echo   3. Dashboard should now show REAL data from MongoDB Atlas
echo ======================================================================
echo.
pause
