@echo off
REM Quick start script - starts backend and CLI dashboard (Windows)

echo 🚀 Starting IFM Manager Dashboard...
echo.

REM Start backend in background
echo Starting backend API...
start "IFM Dashboard Backend" /B python backend\api.py

echo Backend API started
echo Waiting for backend to be ready...
timeout /t 3 /nobreak >nul

REM Check if backend is running
curl -s http://localhost:5691/health >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo ❌ Backend failed to start
    exit /b 1
)

echo ✅ Backend is ready
echo.

REM Start CLI dashboard
echo Starting CLI dashboard...
echo Press Ctrl+C to exit (will also stop the backend)
python cli\dashboard.py

REM Note: On Windows, the backend process will continue running
REM Users should manually stop it or close the terminal window
echo.
echo To stop the backend, close this window or press Ctrl+C again
