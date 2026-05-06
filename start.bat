@echo off
title Next Best Action — AI Shelf Assistant
echo.
echo  =============================================
echo   Next Best Action - On-Device AI Retail Demo
echo  =============================================
echo.

cd /d "%~dp0"

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found. Please install Python 3.10+ and try again.
    pause
    exit /b 1
)

REM Install dependencies if needed
if not exist ".venv" (
    echo [SETUP] Creating virtual environment ...
    python -m venv .venv
    call .venv\Scripts\activate.bat
    echo [SETUP] Installing dependencies ...
    pip install -r requirements.txt
) else (
    call .venv\Scripts\activate.bat
)

echo.
echo  Starting application ...
echo.
python app.py

pause
