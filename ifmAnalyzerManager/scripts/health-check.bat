@echo off
REM ============================================================================
REM IFM Analyzer System - Health Check All Services (Windows)
REM ============================================================================

echo Checking health of all IFM Analyzer services...
echo.

REM Change to script directory parent
cd /d "%~dp0.."

echo Docker Container Status:
echo.
docker-compose ps

echo.
echo HTTP Health Check Endpoints:
echo.

REM Check each service
curl -f -s http://localhost:5690/health >nul 2>&1
if %errorlevel%==0 (echo [OK] DB Discovery - http://localhost:5690/health) else (echo [FAIL] DB Discovery - http://localhost:5690/health)

curl -f -s http://localhost:2345/ifmAnalyzerTestApp/health >nul 2>&1
if %errorlevel%==0 (echo [OK] Target App - http://localhost:2345/ifmAnalyzerTestApp/health) else (echo [FAIL] Target App - http://localhost:2345/ifmAnalyzerTestApp/health)

curl -f -s http://localhost:5687/health >nul 2>&1
if %errorlevel%==0 (echo [OK] Proxy - http://localhost:5687/health) else (echo [FAIL] Proxy - http://localhost:5687/health)

curl -f -s http://localhost:5688/health >nul 2>&1
if %errorlevel%==0 (echo [OK] ML Trainer - http://localhost:5688/health) else (echo [FAIL] ML Trainer - http://localhost:5688/health)

curl -f -s http://localhost:5689/health >nul 2>&1
if %errorlevel%==0 (echo [OK] NLQ Service - http://localhost:5689/health) else (echo [FAIL] NLQ Service - http://localhost:5689/health)

echo.
echo View logs: docker-compose logs -f [service-name]
echo Restart service: docker-compose restart [service-name]
echo.
pause
