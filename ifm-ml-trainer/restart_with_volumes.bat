@echo off
REM Script to restart ML Trainer with proper volumes and verify files

echo ========================================
echo IFM ML Trainer - Volume Setup
echo ========================================
echo.

echo [Step 1/5] Stopping existing container...
docker-compose down
echo.

echo [Step 2/5] Ensuring local directories exist...
if not exist "data" mkdir data
if not exist "models" mkdir models
if not exist "logs" mkdir logs
if not exist "data\captured" mkdir data\captured

echo   - data/captured: Created
echo   - models: Created
echo   - logs: Created
echo.

echo [Step 3/5] Starting container with volumes...
docker-compose up -d
echo.

echo [Step 4/5] Waiting for service to be ready...
timeout /t 5 /nobreak > nul

echo   Checking health...
curl -s http://localhost:5688/health > nul 2>&1
if %errorlevel% equ 0 (
    echo   - Service is UP
) else (
    echo   - Service is starting... (may take a moment)
)
echo.

echo [Step 5/5] Verifying volumes are mounted...
docker inspect ifm-ml-trainer --format="{{range .Mounts}}{{.Source}} -> {{.Destination}}{{println}}{{end}}" > temp_mounts.txt
echo   Mounted volumes:
type temp_mounts.txt
del temp_mounts.txt
echo.

echo ========================================
echo Setup Complete!
echo ========================================
echo.
echo Next steps:
echo   1. Trigger training: curl -X POST http://localhost:5688/train
echo   2. Watch logs: docker-compose logs -f
echo   3. Check local files: dir models
echo.
echo To view logs now: docker-compose logs -f
echo.
pause
