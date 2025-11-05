# IFM Proxy Service

High-performance transaction proxy with data capture capabilities for the IFM Analyzer system.

## 📋 Overview

The IFM Proxy Service acts as a transparent middleware layer that:
- **Receives** transactions from clients
- **Forwards** them to the target application with minimal latency
- **Captures** request/response pairs for ML training
- **Monitors** database changes (optional)
- **Stores** captured data for analysis

Designed to handle **1000+ transactions per second** with sub-millisecond overhead.

## 🏗️ Architecture

```
Client → [Proxy Service] → Target Application
             ↓
       Data Capture
             ↓
       JSON Storage → ML Training
```

## ✨ Features

- **High Performance**: Async/await with connection pooling
- **Minimal Latency**: Non-blocking data capture
- **Database Monitoring**: Track DB changes correlated with transactions
- **Flexible Configuration**: YAML-based with environment variable support
- **Health Checks**: Built-in health and readiness endpoints
- **Statistics**: Real-time proxy statistics and metrics
- **Docker Ready**: Containerized with health checks

## 🚀 Quick Start

### Local Development

1. **Install dependencies**:
```bash
pip install -r requirements.txt
```

2. **Configure the service**:
```bash
cp config/config.yaml config/config.local.yaml
# Edit config/config.local.yaml with your settings
```

3. **Run the service**:
```bash
python -m src.api.app
```

The service will be available at `http://localhost:5687`

### Docker

1. **Build the image**:
```bash
docker build -t ifm-proxy:latest .
```

2. **Run the container**:
```bash
docker run -d \
  --name ifm-proxy \
  -p 5687:5687 \
  -v $(pwd)/data:/app/data \
  -v $(pwd)/logs:/app/logs \
  -e DB_PASSWORD=your_password \
  ifm-proxy:latest
```

### Docker Compose

See the `ifm-manager` project for the full Docker Compose setup.

## 📝 Configuration

Configuration is managed via YAML files with environment variable substitution.

### Main Configuration File: `config/config.yaml`

```yaml
service:
  name: "ifm-proxy"
  port: 5687
  workers: 4
  log_level: "INFO"

proxy:
  max_queue_size: 10000
  batch_size: 100
  capture_enabled: true

target:
  endpoint: "http://target-app:2345/receive/json"
  timeout: 30

database:
  monitor_enabled: true
  connections:
    - name: "database1"
      host: "postgres"
      port: 5432
      username: "user"
      password: "${DB_PASSWORD}"
      database: "ifm_test_db"
```

### Environment Variables

- `CONFIG_PATH`: Path to config file (default: auto-detect)
- `DB_PASSWORD`: Database password
- `PROXY_API_KEY`: API key for securing endpoints (optional)
- `DOCKER_CONTAINER`: Set to "1" when running in Docker

## 📡 API Endpoints

### Transaction Endpoints

#### POST /receive/json
Receive and forward JSON transactions.

**Request**:
```bash
curl -X POST http://localhost:5687/receive/json \
  -H "Content-Type: application/json" \
  -d '{"transaction": "data"}'
```

#### POST /receive/xml
Receive and forward XML transactions.

**Request**:
```bash
curl -X POST http://localhost:5687/receive/xml \
  -H "Content-Type: application/xml" \
  -d '<transaction>data</transaction>'
```

### Monitoring Endpoints

#### GET /health
Health check endpoint.

**Response**:
```json
{
  "status": "healthy",
  "service": "ifm-proxy",
  "version": "1.0.0"
}
```

#### GET /ready
Readiness check endpoint.

**Response**:
```json
{
  "status": "ready",
  "service": "ifm-proxy",
  "version": "1.0.0"
}
```

#### GET /stats
Get proxy statistics.

**Response**:
```json
{
  "total_received": 1234,
  "total_forwarded": 1230,
  "total_failed": 4,
  "avg_latency_ms": 12.5,
  "queue_size": 45,
  "uptime_seconds": 3600,
  "transactions_per_second": 0.34,
  "success_rate": 99.68,
  "captured_count": 1230
}
```

## 📊 Data Capture

Captured transaction data is stored in JSON format:

```json
{
  "transaction_id": "uuid",
  "timestamp": "2024-01-01T12:00:00",
  "input_format": "json",
  "input_payload": {...},
  "response_status": 200,
  "latency_ms": 12.5,
  "output_records": {...},
  "matched": true
}
```

Files are saved to `data/captured/` with the pattern: `transactions_YYYYMMDD_HHMMSS.json`

## 🧪 Testing

Run unit tests:
```bash
pytest tests/
```

Run with coverage:
```bash
pytest --cov=src tests/
```

## 📈 Performance Tuning

### High Throughput Configuration

For high-volume scenarios (>1000 TPS):

```yaml
proxy:
  max_queue_size: 50000
  batch_size: 500
  batch_timeout_seconds: 0.5
  max_connections: 1000
  max_connections_per_host: 200
```

### Low Latency Configuration

For latency-sensitive scenarios:

```yaml
proxy:
  batch_size: 10
  batch_timeout_seconds: 0.1
  max_connections: 200
```

## 🔒 Security

### API Key Authentication

Enable API key authentication in config:

```yaml
security:
  api_key: "${PROXY_API_KEY}"
  api_key_header: "X-API-Key"
```

Then include the header in requests:
```bash
curl -X POST http://localhost:5687/receive/json \
  -H "X-API-Key: your-secret-key" \
  -H "Content-Type: application/json" \
  -d '{"data": "value"}'
```

### SSL/TLS

Enable SSL verification for production:

```yaml
proxy:
  verify_ssl: true
```

## 🐛 Troubleshooting

### Proxy Not Forwarding

Check target endpoint configuration and connectivity:
```bash
curl http://target-app:2345/health
```

### High Latency

Check statistics for bottlenecks:
```bash
curl http://localhost:5687/stats
```

Common causes:
- Target application slow
- Database monitoring overhead
- Disk I/O for data capture

### Queue Full Errors

Increase queue size or reduce batch timeout:
```yaml
proxy:
  max_queue_size: 20000
  batch_timeout_seconds: 0.5
```

## 📦 Directory Structure

```
ifm-proxy/
├── config/
│   ├── config.yaml           # Local configuration
│   └── config.docker.yaml    # Docker configuration
├── src/
│   ├── api/
│   │   └── app.py            # FastAPI application
│   ├── proxy/
│   │   └── server.py         # Core proxy logic
│   └── utils/
│       ├── config.py         # Configuration loader
│       └── logger.py         # Logging setup
├── tests/
│   ├── test_proxy.py
│   └── test_integration.py
├── scripts/
│   ├── start.sh
│   └── healthcheck.sh
├── data/                     # Captured data (created at runtime)
├── logs/                     # Log files (created at runtime)
├── Dockerfile
├── requirements.txt
└── README.md
```

## 🔗 Integration

### With Target Application

The proxy forwards requests to the configured target endpoint. Ensure the target application is running and accessible.

### With ML Trainer

The ML Trainer service reads captured transaction files from the shared `data/captured` directory.

### With DB Discovery

The proxy can optionally integrate with the DB Discovery service for enhanced database monitoring.

## 📚 Related Services

- **ifm-target-app**: Target transaction application
- **ifm-ml-trainer**: ML model training service
- **ifm-nlq-service**: Natural language query service
- **ifm-db-discovery**: Database schema discovery service
- **ifm-manager**: Docker orchestration manager

## 📝 License

Part of the IFM Analyzer system.

## 👥 Support

For issues or questions, please refer to the main IFM Analyzer documentation.

---

**Version**: 1.0.0  
**Status**: Production Ready ✅
