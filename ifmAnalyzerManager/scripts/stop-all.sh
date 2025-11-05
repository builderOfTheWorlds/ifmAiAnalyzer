#!/bin/bash

# ============================================================================
# IFM Analyzer System - Stop All Services
# ============================================================================

echo "🛑 Stopping IFM Analyzer System..."
echo ""

# Change to script directory
cd "$(dirname "$0")/.." || exit 1

# Stop all services
docker-compose down

echo ""
echo "✅ All services stopped successfully!"
echo ""
echo "💡 To remove all data (volumes), run: docker-compose down -v"
echo "💡 To restart, run: ./scripts/start-all.sh"
echo ""
