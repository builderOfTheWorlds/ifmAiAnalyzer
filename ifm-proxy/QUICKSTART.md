# IFM Proxy - Quick Start Guide

## 🚀 Get Running in 5 Minutes

### Prerequisites
- Python 3.11+
- Target application running (ifmAnalyzerTestApp)
- PostgreSQL database (if using database monitoring)

---

## Option 1: Local Development (Fastest)

### Step 1: Install Dependencies
```bash
cd C:\Users\matt\PycharmProjects\ifm-proxy
pip install -r requirements.txt
```

### Step 2: Configure
Edit `config/config.yaml` and update the target endpoint:

```yaml
target:
  endpoint: "http://localhost:2345/ifmAnalyzerTestApp/receive/json"
```

If you want database monitoring, also configure:
```yaml
database:
  monitor_enabled: true
  connections:
    - name: "database1"
      host: "localhost"  # or "postgres" for Docker
      port: 5432
      username: "ifm_user"
      password: "ifm_password"  # or use ${DB_PASSWORD}
      database: "ifm_test_db"
```

### Step 3: Run
```bash
python main.py
```

✅ Service is now running at `http://localhost:5687`

---

## Option 2: Docker (Recommended for Testing)

### Step 1: Build Image
```bash
cd C:\Users\matt\PycharmProjects\ifm-proxy
docker build -t ifm-proxy:latest .
```

### Step 2: Run Container
```bash
docker run -d \
  --name ifm-proxy \
  -p 5687:5687 \
  -v ${PWD}/data:/app/data \
  -v ${PWD}/logs:/app/logs \
  -e DB_PASSWORD=ifm_password \
  ifm-proxy:latest
```

✅ Service is now running at `http://localhost:5687`

---

## Testing the Service

### 1. Health Check
```bash
curl http://localhost:5687/health
```

**Expected Response**:
```json
{
  "status": "healthy",
  "service": "ifm-proxy",
  "version": "1.0.0"
}
```

### 2. Statistics
```bash
curl http://localhost:5687/stats
```

**Expected Response**:
```json
{
  "total_received": 0,
  "total_forwarded": 0,
  "avg_latency_ms": 0,
  "uptime_seconds": 42.5,
  ...
}
```

### 3. Send Test Transaction
```bash
curl -X POST http://localhost:5687/receive/json \
  -H "Content-Type: application/json" \
  -d '{
    "transaction_type": "test",
    "amount": 100.00,
    "timestamp": "2024-01-01T12:00:00Z"
  }'
```

**Expected**: Response from target application (if running)

### 4. Check Captured Data
```bash
# Local
ls data/captured/

# Docker
docker exec ifm-proxy ls /app/data/captured/
```

You should see JSON files like: `transactions_20240101_120000.json`

---

## Troubleshooting

### Service Won't Start
**Check**: Configuration file exists and is valid YAML
```bash
python -c "import yaml; yaml.safe_load(open('config/config.yaml'))"
```

### Can't Connect to Target
**Check**: Target application is running
```bash
curl http://localhost:2345/health
```

**Fix**: Update `config/config.yaml` with correct endpoint

### Database Connection Error
**Check**: PostgreSQL is accessible
```bash
psql -h localhost -U ifm_user -d ifm_test_db
```

**Fix**: Update database credentials in config or disable monitoring:
```yaml
database:
  monitor_enabled: false
```

### Port Already in Use
**Check**: Nothing else is using port 5687
```bash
# Windows
netstat -ano | findstr :5687

# Linux/Mac
lsof -i :5687
```

**Fix**: Change port in `config/config.yaml`:
```yaml
service:
  port: 5688  # or any other available port
```

---

## View Logs

### Local
```bash
tail -f logs/proxy.log
```

### Docker
```bash
docker logs -f ifm-proxy
```

---

## Stop the Service

### Local
Press `Ctrl+C` in the terminal

### Docker
```bash
docker stop ifm-proxy
docker rm ifm-proxy
```

---

## Integration with Existing System

### Update Client to Use Proxy

**Before** (direct to target app):
```
http://localhost:2345/ifmAnalyzerTestApp/receive/json
```

**After** (through proxy):
```
http://localhost:5687/receive/json
```

The proxy automatically forwards to the configured target endpoint.

### Access Captured Data

Captured transaction files are in:
- **Local**: `data/captured/transactions_*.json`
- **Docker**: Volume mounted at `/app/data/captured/`

These files can be read by the ML Trainer service for model training.

---

## Performance Tips

### High Throughput
Edit `config/config.yaml`:
```yaml
proxy:
  max_queue_size: 50000
  batch_size: 500
  max_connections: 1000
```

### Low Latency
Edit `config/config.yaml`:
```yaml
proxy:
  batch_size: 10
  batch_timeout_seconds: 0.1
```

### Disable Data Capture (Testing Only)
```yaml
proxy:
  capture_enabled: false
```

---

## Next Steps

1. ✅ **Test standalone** - Verify proxy works with your target app
2. ✅ **Check captured data** - Ensure transactions are being saved
3. ✅ **Monitor performance** - Use `/stats` endpoint
4. 🔄 **Integrate with Docker Compose** - Move to full microservices setup
5. 🔄 **Add ML Trainer** - Start Phase 3

---

## Quick Reference

| Task | Command |
|------|---------|
| Install deps | `pip install -r requirements.txt` |
| Run locally | `python main.py` |
| Run with make | `make run` |
| Run tests | `make test` |
| Build Docker | `make docker-build` |
| Run Docker | `make docker-run` |
| Health check | `curl localhost:5687/health` |
| View stats | `curl localhost:5687/stats` |
| View logs | `make logs` or `make docker-logs` |

---

## Support

- 📖 Full documentation: `README.md`
- 🧪 Phase 2 details: `PHASE2_SUMMARY.md`
- 🔧 Configuration: `config/config.yaml`
- 🐛 Issues: Check logs in `logs/proxy.log`

**Version**: 1.0.0  
**Status**: Ready to Test ✅
