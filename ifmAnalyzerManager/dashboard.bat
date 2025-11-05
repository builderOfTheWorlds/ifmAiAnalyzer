@echo off
REM IFM Analyzer Manager - Dashboard Launcher (Windows)

echo Starting IFM Analyzer Dashboard...
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.7 or higher
    pause
    exit /b 1
)

REM Run the dashboard
python "%~dp0dashboard.py"

pause
