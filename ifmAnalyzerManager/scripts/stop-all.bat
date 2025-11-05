@echo off
REM ============================================================================
REM IFM Analyzer System - Stop All Services (Windows)
REM ============================================================================

echo Stopping IFM Analyzer System...
echo.

REM Change to script directory parent
cd /d "%~dp0.."

REM Stop all services
docker-compose down

echo.
echo All services stopped successfully!
echo.
echo To remove all data (volumes), run: docker-compose down -v
echo To restart, run: scripts\start-all.bat
echo.
pause
