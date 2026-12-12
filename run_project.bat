@echo off
title Retail Promotion ROI & Margin Lift Engine - Setup & Launch
echo ============================================================================
echo   RETAIL PROMOTION ROI & MARGIN LIFT ENGINE - ONE-CLICK WINDOWS LAUNCHER
echo ============================================================================
echo.

python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed or not added to PATH.
    echo Please install Python 3.10+ from https://www.python.org/downloads/ and check "Add Python to PATH".
    pause
    exit /b 1
)

if not exist ".venv" (
    echo [1/4] Creating isolated Python virtual environment (.venv)...
    python -m venv .venv
)

echo [2/4] Activating virtual environment and installing dependencies...
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip --quiet
pip install -r requirements.txt --quiet

echo [3/4] Running forensic data cleaning and statistical modeling pipelines...
python src/ingest_and_clean.py
python src/analysis_and_modeling.py

echo [4/4] Launching Executive Live Dashboard on http://localhost:8501 ...
echo (Press Ctrl+C in this window to stop the server)
streamlit run src/app.py
pause
