@echo off
REM ============================================================================
REM IFM Analyzer System - Start All Services (Windows)
REM ============================================================================

echo Starting IFM Analyzer System...
echo.

REM Check if Docker is running
docker info >nul 2>&1
if errorlevel 1 (
    echo Error: Docker is not running. Please start Docker Desktop first.
    pause
    exit /b 1
)

REM Change to script directory parent
cd /d "%~dp0.."

REM Load environment variables
if exist .env (
    echo Loaded environment variables from .env
) else (
    echo Warning: .env file not found. Using default values.
)

echo.
echo Building and starting all services...
echo.

REM Start all services
docker-compose up -d --build

echo.
echo Waiting for services to be healthy...
timeout /t 15 /nobreak >nul

echo.
echo All services started successfully!
echo.
echo Service URLs:
echo    - Proxy:        http://localhost:5687
echo    - ML Trainer:   http://localhost:5688
echo    - NLQ Service:  http://localhost:5689
echo    - DB Discovery: http://localhost:5690
echo    - Target App:   http://localhost:2345
echo    - PostgreSQL:   postgresql://localhost:5432/ifm_test_db
echo    - Redis:        redis://localhost:6379
echo.
echo View logs with: docker-compose logs -f [service-name]
echo Stop all with: scripts\stop-all.bat
echo.
pause
