# IFM Analyzer Manager

Docker Compose orchestration for the IFM Analyzer microservices ecosystem.

## 📋 Overview

The IFM Analyzer Manager provides centralized orchestration for all IFM Analyzer microservices:

- **ifm-proxy** (Port 5687) - Transaction proxy and data capture
- **ifm-ml-trainer** (Port 5688) - ML model training service  
- **ifm-nlq-service** (Port 5689) - Natural language query interface
- **ifm-db-discovery** (Port 5690) - Database schema discovery
- **ifm-target-app** (Port 2345) - Target application simulator
- **PostgreSQL** (Port 5432) - Database
- **Redis** (Port 6379) - Message broker for Celery

## 🚀 Quick Start

### Prerequisites

- Docker Desktop 20.10+ with Docker Compose V2
- Python 3.7+ (for CLI dashboard)
- 4GB+ RAM available for Docker
- Ports 5432, 5687-5690, 2345, 6379 available

### CLI Dashboard (Recommended)

**Interactive dashboard with real-time monitoring:**

**Windows:**
```batch
dashboard.bat
```

**Linux/Mac:**
```bash
chmod +x dashboard.sh
./dashboard.sh
```

The dashboard provides:
- 🎯 Real-time service status monitoring
- 🛠️ One-click service management (start/stop/restart)
- 📊 Live health checks for all services
- 📝 Integrated log viewer
- 🎨 Color-coded status indicators

[📖 Full Dashboard Documentation](README_DASHBOARD.md)

### Command Line Scripts

**Windows:**
```batch
scripts\start-all.bat
```

**Linux/Mac:**
```bash
chmod +x scripts/*.sh
./scripts/start-all.sh
```

Or manually:
```bash
docker-compose up -d
```

### Stopping the System

**Windows:**
```batch
scripts\stop-all.bat
```

**Linux/Mac:**
```bash
./scripts/stop-all.sh
```

## 🔧 Configuration

### Environment Variables

Copy `.env.example` to `.env` and configure:

```bash
# Database
DB_NAME=ifm_test_db
DB_USER=ifm_user
DB_PASSWORD=ifm_password

# ML Training
AUTO_TRAIN_ENABLED=true
TRAINING_INTERVAL=24
MIN_TRANSACTIONS=100

# LLM (Optional)
LLM_API_KEY=
OLLAMA_HOST=http://host.docker.internal:11434
```

### Service Ports

| Service | Port | Health Check Endpoint |
|---------|------|----------------------|
| Proxy | 5687 | http://localhost:5687/health |
| ML Trainer | 5688 | http://localhost:5688/health |
| NLQ Service | 5689 | http://localhost:5689/health |
| DB Discovery | 5690 | http://localhost:5690/health |
| Target App | 2345 | http://localhost:2345/ifmAnalyzerTestApp/health |
| PostgreSQL | 5432 | - |
| Redis | 6379 | - |

## 📊 Service Architecture

```
Client Request
     ↓
[Proxy Service] ←→ [DB Discovery Service]
     ↓
[Target App] → [Celery Worker]
     ↓
[PostgreSQL]
     ↓
[ML Trainer] ←→ [DB Discovery Service]
     ↓
[NLQ Service] ←→ [DB Discovery Service]
```

## 🛠️ Management Tools

### CLI Dashboard

The interactive CLI dashboard is the recommended way to manage the system:

```batch
# Windows
dashboard.bat

# Linux/Mac
./dashboard.sh
```

**Features:**
- Real-time service monitoring
- Start/Stop/Restart all services
- View logs (all or specific services)
- Run health checks
- Reset database
- Rebuild services
- Docker status information

See [README_DASHBOARD.md](README_DASHBOARD.md) for detailed instructions.

### Health Check Scripts

Check the status of all services:

**Windows:**
```batch
scripts\health-check.bat
```

**Linux/Mac:**
```bash
./scripts/health-check.sh
```

### Reset Database

**⚠️ WARNING: This deletes all data!**

**Windows:**
```batch
scripts\reset-db.bat
```

**Linux/Mac:**
```bash
./scripts/reset-db.sh
```

## 📝 Docker Commands

### View Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f proxy
docker-compose logs -f ml-trainer
docker-compose logs -f nlq-service
```

### Restart Services

```bash
# Restart all
docker-compose restart

# Restart specific service
docker-compose restart proxy
```

### Rebuild Services

```bash
# Rebuild all
docker-compose up -d --build

# Rebuild specific service
docker-compose up -d --build proxy
```

### Stop and Remove Everything

```bash
# Stop and remove containers, networks
docker-compose down

# Also remove volumes (deletes all data)
docker-compose down -v
```

## 🐛 Troubleshooting

### Services Won't Start

1. Check Docker is running:
   ```bash
   docker info
   ```

2. Check ports aren't in use:
   ```bash
   # Windows
   netstat -ano | findstr :5687
   
   # Linux/Mac
   lsof -i :5687
   ```

3. Check logs:
   ```bash
   docker-compose logs [service-name]
   ```

### Database Connection Issues

1. Check PostgreSQL is healthy:
   ```bash
   docker-compose ps postgres
   ```

2. Test connection:
   ```bash
   docker-compose exec postgres psql -U ifm_user -d ifm_test_db -c "\dt"
   ```

### Service Health Checks Failing

1. Wait longer - services need 15-30 seconds to start
2. Check container logs for errors
3. Verify environment variables in `.env`

## 📦 Docker Volumes

Persistent data is stored in named volumes:

- `postgres_data` - Database data
- `proxy_data` - Captured transactions
- `trainer_models` - ML models
- `discovery_cache` - Schema cache
- `*_logs` - Service logs

### Backup Volumes

```bash
# Backup database
docker-compose exec postgres pg_dump -U ifm_user ifm_test_db > backup.sql

# Restore database
docker-compose exec -T postgres psql -U ifm_user ifm_test_db < backup.sql
```

## 🔒 Security Notes

### Production Deployment

Before deploying to production:

1. **Change default passwords** in `.env`
2. **Use secrets management** (Docker Secrets, Vault)
3. **Enable SSL/TLS** for all services
4. **Configure firewalls** - only expose necessary ports
5. **Set up monitoring** and alerting
6. **Regular backups** of database and models
7. **Use specific image versions** (not `latest`)

### Network Security

The services communicate on an isolated Docker network (`ifm_shared_network`). Only mapped ports are accessible from the host.

## 📈 Scaling

### Horizontal Scaling

Scale specific services:

```bash
# Scale Celery workers
docker-compose up -d --scale celery-worker=3

# Scale proxy (requires load balancer)
docker-compose up -d --scale proxy=2
```

### Resource Limits

Add resource limits in `docker-compose.yml`:

```yaml
proxy:
  # ... other config ...
  deploy:
    resources:
      limits:
        cpus: '2.0'
        memory: 2G
      reservations:
        cpus: '0.5'
        memory: 512M
```

## 🧪 Testing

### Send Test Transaction

```bash
curl -X POST http://localhost:5687/receive/json \
  -H "Content-Type: application/json" \
  -d @test_transaction.json
```

### Check Service Health

```bash
curl http://localhost:5687/health
curl http://localhost:5688/health
curl http://localhost:5689/health
curl http://localhost:5690/health
```

### Query NLQ Service

```bash
curl -X POST http://localhost:5689/query \
  -H "Content-Type: application/json" \
  -d '{"query": "How many transactions were processed today?"}'
```

## 📚 Additional Documentation

- [Architecture Documentation](../docs/architecture.md)
- [API Reference](../docs/api-reference.md)
- [Development Guide](../docs/development.md)
- [Deployment Guide](../docs/deployment.md)

## 🤝 Contributing

1. Each microservice is in its own directory
2. Update `docker-compose.yml` when adding services
3. Update health checks and dependencies
4. Test changes with `docker-compose up --build`

## 📄 License

[Your License Here]

## 🆘 Support

For issues and questions:
- Check service logs: `docker-compose logs -f [service]`
- Review health checks: `./scripts/health-check.sh`
- Contact: [Your Contact Info]
