@echo off
REM Cleanup unnecessary documentation and temporary files

echo ============================================================
echo Cleaning up unnecessary files...
echo ============================================================
echo.

cd /d "%~dp0"

REM ============================================================
REM ROOT DIRECTORY
REM ============================================================
echo [1/5] Cleaning root directory...
del /F /Q "DEPLOYMENT.md" 2>nul
del /F /Q "DNS_SOLUTION.md" 2>nul
del /F /Q "FIXED_AND_READY.md" 2>nul
del /F /Q "IMPLEMENTATION_SUMMARY.md" 2>nul
del /F /Q "ISSUES_FIXED_REPORT.md" 2>nul
del /F /Q "MONGODB_SETUP.md" 2>nul
del /F /Q "PROJECT_STRUCTURE.md" 2>nul
del /F /Q "QUICK_FIX.md" 2>nul
del /F /Q "QUICK_START_LOCAL.md" 2>nul
del /F /Q "README_MONGODB_DATA.md" 2>nul
del /F /Q "SYSTEM_STATUS.md" 2>nul
del /F /Q "WHY_NO_MONGODB_DATA.md" 2>nul
echo    Root directory cleaned.

REM ============================================================
REM BACKEND DIRECTORY
REM ============================================================
echo [2/5] Cleaning backend directory...

REM Remove duplicate MD files
del /F /Q "backend\ML_TRAINING_GUIDE.md" 2>nul
del /F /Q "backend\MONGODB_SETUP.md" 2>nul
del /F /Q "backend\README.md" 2>nul
del /F /Q "backend\app\ml\README.md" 2>nul

REM Remove seed data JSON files (can be regenerated)
del /F /Q "backend\emergencyevents.json" 2>nul
del /F /Q "backend\riskassessments.json" 2>nul
del /F /Q "backend\sensorreadings.json" 2>nul

REM Remove temporary directories
rmdir /S /Q "backend\tmpclaude-b15e-cwd" 2>nul
rmdir /S /Q "backend\tmpclaude-c18b-cwd" 2>nul

REM Remove Python cache
for /d /r backend %%i in (__pycache__) do @if exist "%%i" rmdir /s /q "%%i"
del /S /Q "backend\*.pyc" 2>nul

REM Remove unnecessary scripts
del /F /Q "backend\generate_json_data.py" 2>nul
echo    Backend directory cleaned.

REM ============================================================
REM FRONTEND DIRECTORY
REM ============================================================
echo [3/5] Cleaning frontend directory...

REM Remove duplicate MD files
del /F /Q "frontend\COMPLETION_CHECKLIST.md" 2>nul
del /F /Q "frontend\DASHBOARD_SETUP_GUIDE.md" 2>nul
del /F /Q "frontend\DASHBOARD_VISUAL_SHOWCASE.md" 2>nul
del /F /Q "frontend\DOCUMENTATION_INDEX.md" 2>nul
del /F /Q "frontend\ENHANCED_DASHBOARD_README.md" 2>nul
del /F /Q "frontend\FEATURE_SHOWCASE.md" 2>nul
del /F /Q "frontend\FINAL_SUMMARY.md" 2>nul
del /F /Q "frontend\IMPLEMENTATION_COMPLETE.md" 2>nul
del /F /Q "frontend\QUICK_REFERENCE.md" 2>nul
del /F /Q "frontend\README.md" 2>nul
del /F /Q "frontend\README_BEAUTIFUL_DASHBOARD.md" 2>nul
del /F /Q "frontend\START_HERE.md" 2>nul

REM Remove venv if exists (shouldn't be there)
rmdir /S /Q "frontend\venv" 2>nul

echo    Frontend directory cleaned.

REM ============================================================
REM DOCS DIRECTORY (if exists)
REM ============================================================
echo [4/5] Cleaning docs directory...
if exist "docs" (
    REM Keep important docs, remove duplicates
    del /F /Q "docs\IMPLEMENTATION_*.md" 2>nul
    del /F /Q "docs\FIXED_*.md" 2>nul
    del /F /Q "docs\ISSUES_*.md" 2>nul
    echo    Docs directory cleaned.
) else (
    echo    Docs directory not found, skipping.
)

REM ============================================================
REM GENERAL CLEANUP
REM ============================================================
echo [5/5] General cleanup...

REM Remove all .pyc files
del /S /Q "*.pyc" 2>nul

REM Remove all __pycache__ directories
for /d /r %%i in (__pycache__) do @if exist "%%i" rmdir /s /q "%%i" 2>nul

REM Remove .DS_Store (Mac files)
del /S /Q ".DS_Store" 2>nul

REM Remove Thumbs.db (Windows files)
del /S /Q "Thumbs.db" 2>nul

echo    General cleanup complete.

echo.
echo ============================================================
echo Cleanup Complete!
echo ============================================================
echo.
echo Cleaned:
echo   - Root: 12 duplicate MD files
echo   - Backend: 4 MD files, 3 JSON files, temp directories
echo   - Frontend: 12 MD files, venv directory
echo   - All Python cache files and directories
echo.
echo Kept:
echo   - Root: README.md, DOCUMENTATION.md
echo   - Backend: Essential code, .env.example, TRAIN_MODEL.bat
echo   - Frontend: Essential code, package.json
echo.
echo All documentation is now in: DOCUMENTATION.md
echo.

pause
