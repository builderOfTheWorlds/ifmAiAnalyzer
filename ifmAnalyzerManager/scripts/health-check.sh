#!/bin/bash

# ============================================================================
# IFM Analyzer System - Health Check All Services
# ============================================================================

echo "🏥 Checking health of all IFM Analyzer services..."
echo ""

# Change to script directory
cd "$(dirname "$0")/.." || exit 1

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to check HTTP endpoint
check_http() {
    local name=$1
    local url=$2
    
    if curl -f -s "$url" > /dev/null 2>&1; then
        echo -e "${GREEN}✅ $name${NC} - $url"
        return 0
    else
        echo -e "${RED}❌ $name${NC} - $url"
        return 1
    fi
}

# Function to check Docker container status
check_container() {
    local name=$1
    local container=$2
    
    local status=$(docker ps --format "{{.Names}}: {{.Status}}" | grep "$container" | cut -d ':' -f2)
    
    if [ -n "$status" ]; then
        if [[ $status == *"healthy"* ]] || [[ $status == *"Up"* ]]; then
            echo -e "${GREEN}✅ $name${NC} - $status"
            return 0
        else
            echo -e "${YELLOW}⚠️  $name${NC} - $status"
            return 1
        fi
    else
        echo -e "${RED}❌ $name${NC} - Not running"
        return 1
    fi
}

echo "📦 Docker Container Status:"
echo ""
check_container "PostgreSQL" "ifm_postgres"
check_container "Redis" "ifm_redis"
check_container "DB Discovery" "ifm_db_discovery"
check_container "Target App" "ifm_target_app"
check_container "Celery Worker" "ifm_celery_worker"
check_container "Proxy" "ifm_proxy"
check_container "ML Trainer" "ifm_ml_trainer"
check_container "NLQ Service" "ifm_nlq_service"

echo ""
echo "🌐 HTTP Health Check Endpoints:"
echo ""
check_http "DB Discovery" "http://localhost:5690/health"
check_http "Target App" "http://localhost:2345/ifmAnalyzerTestApp/health"
check_http "Proxy" "http://localhost:5687/health"
check_http "ML Trainer" "http://localhost:5688/health"
check_http "NLQ Service" "http://localhost:5689/health"

echo ""
echo "📊 Quick Stats:"
echo ""
docker-compose ps

echo ""
echo "💡 View logs: docker-compose logs -f [service-name]"
echo "💡 Restart service: docker-compose restart [service-name]"
echo ""
