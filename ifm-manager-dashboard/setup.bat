@echo off
REM Setup script for IFM Manager Dashboard (Windows)

echo 🚀 Setting up IFM Manager Dashboard...
echo.

REM Check Python version
echo Checking Python version...
python --version
if %ERRORLEVEL% NEQ 0 (
    echo ❌ Python is not installed. Please install Python 3.11 or higher.
    exit /b 1
)

REM Check Docker
echo.
echo Checking Docker...
docker --version >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo ❌ Docker is not installed. Please install Docker.
    exit /b 1
)

docker ps >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo ❌ Docker is not running or you don't have permission to access it.
    exit /b 1
)

echo ✅ Docker is running

REM Install backend dependencies
echo.
echo 📦 Installing backend dependencies...
cd backend
pip install -r requirements.txt
if %ERRORLEVEL% NEQ 0 (
    echo ❌ Failed to install backend dependencies
    exit /b 1
)
cd ..
echo ✅ Backend dependencies installed

REM Install CLI dependencies
echo.
echo 📦 Installing CLI dependencies...
cd cli
pip install -r requirements.txt
if %ERRORLEVEL% NEQ 0 (
    echo ❌ Failed to install CLI dependencies
    exit /b 1
)
cd ..
echo ✅ CLI dependencies installed

echo.
echo ✅ Setup complete!
echo.
echo To start the dashboard:
echo.
echo 1. Start the backend API:
echo    cd backend ^&^& python api.py
echo.
echo 2. In another terminal, start the CLI dashboard:
echo    cd cli ^&^& python dashboard.py
echo.
echo 3. Or open the web dashboard:
echo    Open web\index.html in your browser
echo.

pause
