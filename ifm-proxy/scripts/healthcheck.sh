#!/bin/bash
# Health check script for IFM Proxy Service

set -e

# Default values
HOST="${PROXY_HOST:-localhost}"
PORT="${PROXY_PORT:-5687}"
TIMEOUT="${HEALTH_TIMEOUT:-5}"

# Check health endpoint
response=$(curl -s -o /dev/null -w "%{http_code}" \
    --connect-timeout "$TIMEOUT" \
    "http://$HOST:$PORT/health")

if [ "$response" = "200" ]; then
    echo "✓ Proxy service is healthy"
    exit 0
else
    echo "✗ Proxy service is unhealthy (HTTP $response)"
    exit 1
fi
