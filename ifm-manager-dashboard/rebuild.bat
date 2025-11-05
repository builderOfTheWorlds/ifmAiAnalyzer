@echo off
echo Rebuilding IFM Dashboard with ML Integration...
echo.

cd /d "%~dp0"

echo Stopping current dashboard container...
docker stop ifm_dashboard 2>nul
docker rm ifm_dashboard 2>nul

echo.
echo Rebuilding dashboard image...
docker-compose build --no-cache

echo.
echo Starting dashboard...
docker-compose up -d

echo.
echo Waiting for dashboard to be healthy...
timeout /t 5 /nobreak > nul

echo.
echo Dashboard status:
docker ps --filter "name=ifm_dashboard" --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"

echo.
echo ✓ Dashboard rebuilt and restarted!
echo   Access it at: http://localhost:5691
echo.
pause
