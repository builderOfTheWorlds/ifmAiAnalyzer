#!/bin/bash

# ============================================================================
# IFM Analyzer System - Reset Database
# ============================================================================

echo "⚠️  WARNING: This will delete all data in the database!"
echo ""
read -p "Are you sure you want to continue? (yes/no): " -r
echo ""

if [[ ! $REPLY =~ ^[Yy][Ee][Ss]$ ]]; then
    echo "❌ Database reset cancelled."
    exit 1
fi

echo "🗄️ Resetting database..."
echo ""

# Change to script directory
cd "$(dirname "$0")/.." || exit 1

# Stop and remove postgres container and volume
docker-compose stop postgres
docker-compose rm -f postgres
docker volume rm ifmanalyzerManager_postgres_data 2>/dev/null || echo "Volume not found (already removed)"

# Restart postgres
docker-compose up -d postgres

# Wait for postgres to be ready
echo "⏳ Waiting for PostgreSQL to be ready..."
sleep 10

# Check if postgres is healthy
if docker-compose exec postgres pg_isready -U ifm_user -d ifm_test_db > /dev/null 2>&1; then
    echo "✅ Database reset complete!"
else
    echo "❌ Database failed to start. Check logs: docker-compose logs postgres"
    exit 1
fi

echo ""
echo "💡 Restart all services with: ./scripts/start-all.sh"
echo ""
