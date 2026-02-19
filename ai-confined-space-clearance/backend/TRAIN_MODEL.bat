@echo off
REM Train the risk assessment ML model

echo ============================================================
echo Training Confined Space Entry Risk Assessment Model
echo ============================================================
echo.

cd /d "%~dp0"

REM Activate virtual environment if it exists
if exist "venv\Scripts\activate.bat" (
    echo Activating virtual environment...
    call venv\Scripts\activate.bat
) else if exist ".venv\Scripts\activate.bat" (
    echo Activating virtual environment...
    call .venv\Scripts\activate.bat
) else (
    echo Warning: No virtual environment found
)

echo.
echo Starting training...
echo.

python -m app.ml.train_risk_model

echo.
echo ============================================================
echo Training complete!
echo ============================================================
echo.
echo Model files saved to: models\
echo.
echo To use the model, restart the backend server.
echo.

pause
