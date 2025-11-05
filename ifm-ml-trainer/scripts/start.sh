#!/bin/bash
# Start IFM ML Trainer service

echo "Starting IFM ML Trainer..."

# Check if running in Docker
if [ -f /.dockerenv ]; then
    echo "Running in Docker container"
    python /app/main.py
else
    echo "Running locally"
    cd "$(dirname "$0")/.."
    python main.py
fi
