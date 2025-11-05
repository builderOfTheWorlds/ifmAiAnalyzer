#!/bin/bash
# Start IFM Proxy Service

set -e

echo "Starting IFM Proxy Service..."

# Check if running in Docker
if [ -f /.dockerenv ]; then
    echo "Running in Docker container"
    export CONFIG_PATH="/app/config/config.docker.yaml"
else
    echo "Running locally"
    export CONFIG_PATH="config/config.yaml"
fi

# Start the service
python -m src.api.app
