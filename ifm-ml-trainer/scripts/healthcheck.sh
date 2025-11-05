#!/bin/bash
# Health check for IFM ML Trainer

HEALTH_URL="${HEALTH_URL:-http://localhost:5688/health}"

response=$(curl -s -o /dev/null -w "%{http_code}" "$HEALTH_URL")

if [ "$response" = "200" ]; then
    echo "✓ Service is healthy"
    exit 0
else
    echo "✗ Service is unhealthy (HTTP $response)"
    exit 1
fi
