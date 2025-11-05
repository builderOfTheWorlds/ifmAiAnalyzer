#!/bin/bash

# Setup script for IFM Manager Dashboard

echo "🚀 Setting up IFM Manager Dashboard..."
echo ""

# Check Python version
echo "Checking Python version..."
python_version=$(python --version 2>&1 | awk '{print $2}')
echo "Python version: $python_version"

if ! command -v python &> /dev/null; then
    echo "❌ Python is not installed. Please install Python 3.11 or higher."
    exit 1
fi

# Check Docker
echo ""
echo "Checking Docker..."
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker."
    exit 1
fi

if ! docker ps &> /dev/null; then
    echo "❌ Docker is not running or you don't have permission to access it."
    exit 1
fi

echo "✅ Docker is running"

# Install backend dependencies
echo ""
echo "📦 Installing backend dependencies..."
cd backend
pip install -r requirements.txt
if [ $? -ne 0 ]; then
    echo "❌ Failed to install backend dependencies"
    exit 1
fi
cd ..
echo "✅ Backend dependencies installed"

# Install CLI dependencies
echo ""
echo "📦 Installing CLI dependencies..."
cd cli
pip install -r requirements.txt
if [ $? -ne 0 ]; then
    echo "❌ Failed to install CLI dependencies"
    exit 1
fi
cd ..
echo "✅ CLI dependencies installed"

echo ""
echo "✅ Setup complete!"
echo ""
echo "To start the dashboard:"
echo ""
echo "1. Start the backend API:"
echo "   cd backend && python api.py"
echo ""
echo "2. In another terminal, start the CLI dashboard:"
echo "   cd cli && python dashboard.py"
echo ""
echo "3. Or open the web dashboard:"
echo "   Open web/index.html in your browser"
echo ""
