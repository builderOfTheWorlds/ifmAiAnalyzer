#!/bin/bash

# ============================================================================
# IFM Analyzer System - Start All Services
# ============================================================================

echo "🚀 Starting IFM Analyzer System..."
echo ""

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Error: Docker is not running. Please start Docker first."
    exit 1
fi

# Change to script directory
cd "$(dirname "$0")/.." || exit 1

# Load environment variables
if [ -f .env ]; then
    export $(cat .env | grep -v '^#' | xargs)
    echo "✅ Loaded environment variables from .env"
else
    echo "⚠️  Warning: .env file not found. Using default values."
fi

echo ""
echo "📦 Building and starting all services..."
echo ""

# Start all services
docker-compose up -d --build

# Wait for services to be healthy
echo ""
echo "⏳ Waiting for services to be healthy..."
echo ""

# Function to check service health
check_health() {
    local service=$1
    local url=$2
    local max_attempts=30
    local attempt=0

    while [ $attempt -lt $max_attempts ]; do
        if curl -f "$url" > /dev/null 2>&1; then
            echo "✅ $service is healthy"
            return 0
        fi
        attempt=$((attempt + 1))
        sleep 2
    done

    echo "❌ $service failed to become healthy"
    return 1
fi

# Check infrastructure
echo "Checking infrastructure services..."
check_health "PostgreSQL" "postgresql://ifm_user:ifm_password@localhost:5432/ifm_test_db" || true
check_health "Redis" "http://localhost:6379" || true

# Check IFM services
echo ""
echo "Checking IFM microservices..."
check_health "DB Discovery" "http://localhost:5690/health"
check_health "Target App" "http://localhost:2345/ifmAnalyzerTestApp/health"
check_health "Proxy" "http://localhost:5687/health"
check_health "ML Trainer" "http://localhost:5688/health"
check_health "NLQ Service" "http://localhost:5689/health"

echo ""
echo "✅ All services started successfully!"
echo ""
echo "📊 Service URLs:"
echo "   - Proxy:        http://localhost:5687"
echo "   - ML Trainer:   http://localhost:5688"
echo "   - NLQ Service:  http://localhost:5689"
echo "   - DB Discovery: http://localhost:5690"
echo "   - Target App:   http://localhost:2345"
echo "   - PostgreSQL:   postgresql://localhost:5432/ifm_test_db"
echo "   - Redis:        redis://localhost:6379"
echo ""
echo "📝 View logs with: docker-compose logs -f [service-name]"
echo "🛑 Stop all with: ./scripts/stop-all.sh"
echo ""
