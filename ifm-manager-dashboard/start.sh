#!/bin/bash

# Quick start script - starts backend and CLI dashboard

echo "🚀 Starting IFM Manager Dashboard..."
echo ""

# Start backend in background
echo "Starting backend API..."
cd backend
python api.py &
BACKEND_PID=$!
cd ..

echo "Backend API started (PID: $BACKEND_PID)"
echo "Waiting for backend to be ready..."
sleep 3

# Check if backend is running
if ! curl -s http://localhost:5691/health > /dev/null; then
    echo "❌ Backend failed to start"
    kill $BACKEND_PID 2>/dev/null
    exit 1
fi

echo "✅ Backend is ready"
echo ""

# Start CLI dashboard
echo "Starting CLI dashboard..."
cd cli
python dashboard.py

# Cleanup on exit
echo ""
echo "Stopping backend..."
kill $BACKEND_PID 2>/dev/null
echo "✅ Shutdown complete"
