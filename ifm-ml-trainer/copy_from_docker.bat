@echo off
REM Copy files from Docker volumes to local directories

echo ========================================
echo Copying ML Trainer Files from Docker
echo ========================================
echo.

echo This will copy files from Docker volumes to your local filesystem.
echo.
pause

echo [1/4] Creating local directories...
if not exist "models" mkdir models
if not exist "logs" mkdir logs
echo   - Created models/ and logs/

echo.
echo [2/4] Copying model files from Docker volume...
docker run --rm -v trainer_models:/source -v "%cd%\models":/dest alpine sh -c "cp -r /source/* /dest/ 2>/dev/null || echo 'No files to copy'"
if %errorlevel% equ 0 (
    echo   - Models copied successfully
) else (
    echo   - Warning: Could not copy models or no files exist
)

echo.
echo [3/4] Copying log files from Docker volume...
docker run --rm -v trainer_logs:/source -v "%cd%\logs":/dest alpine sh -c "cp -r /source/* /dest/ 2>/dev/null || echo 'No files to copy'"
if %errorlevel% equ 0 (
    echo   - Logs copied successfully
) else (
    echo   - Warning: Could not copy logs or no files exist
)

echo.
echo [4/4] Verifying copied files...
echo.
echo Models directory:
if exist "models\model_latest.pkl" (
    echo   [OK] model_latest.pkl
) else (
    echo   [--] model_latest.pkl (not found)
)

if exist "models\feature_extractor_latest.pkl" (
    echo   [OK] feature_extractor_latest.pkl
) else (
    echo   [--] feature_extractor_latest.pkl (not found)
)

echo.
echo   All files in models\:
dir /b models 2>nul || echo   (empty)

echo.
echo Logs directory:
if exist "logs\trainer.log" (
    echo   [OK] trainer.log
) else (
    echo   [--] trainer.log (not found)
)

echo.
echo ========================================
echo Copy Complete!
echo ========================================
echo.
echo Files are now in your local directories:
echo   - %cd%\models\
echo   - %cd%\logs\
echo.
echo To use local directories going forward, update
echo your main docker-compose.yml file as described
echo in DOCKER_COMPOSE_FIX.md
echo.
pause
