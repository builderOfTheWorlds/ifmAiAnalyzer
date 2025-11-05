# IFM Analyzer Dashboard - Setup & Testing Guide

## Quick Setup

### 1. Verify Python Installation

```bash
# Check Python version (requires 3.7+)
python --version
# or
python3 --version
```

If Python is not installed:
- **Windows**: Download from [python.org](https://python.org)
- **Linux**: `sudo apt install python3`
- **Mac**: `brew install python3`

### 2. Test the Dashboard

Run the test script to verify everything is working:

```bash
# Windows
python test_dashboard.py

# Linux/Mac
python3 test_dashboard.py
```

Expected output:
```
============================================================
  IFM Analyzer Dashboard - Quick Test
============================================================

Testing Colors:
Green
Red
Yellow
Cyan
Magenta
✓ Colors work

Testing ServiceConfig:
✓ ServiceConfig works

Testing Dashboard Initialization:
✓ Dashboard initializes correctly
  - Found 8 services configured

Testing Service List:
  ✓ PostgreSQL (port: 5432)
  ✓ Redis (port: 6379)
  ✓ DB Discovery (port: 5690)
  ✓ Target App (port: 2345)
  ✓ Celery Worker (port: N/A)
  ✓ Proxy (port: 5687)
  ✓ ML Trainer (port: 5688)
  ✓ NLQ Service (port: 5689)

Testing Docker Check:
✓ Docker is running and accessible

============================================================
All tests passed! Dashboard is ready to use.
============================================================
```

### 3. Make Scripts Executable (Linux/Mac only)

```bash
chmod +x dashboard.sh
chmod +x scripts/*.sh
```

## First Run

### Option 1: Using the Dashboard (Recommended)

**Windows:**
```batch
dashboard.bat
```

**Linux/Mac:**
```bash
./dashboard.sh
```

### Option 2: Direct Python

```bash
# Windows
python dashboard.py

# Linux/Mac
python3 dashboard.py
```

## What You'll See

On first run, the dashboard will display:

```
================================================================================
          IFM ANALYZER MANAGER - CLI DASHBOARD          
================================================================================
Last Update: 2024-11-03 14:30:45

SERVICE STATUS
--------------------------------------------------------------------------------
Service              Container       Port     Status       Health         
--------------------------------------------------------------------------------
PostgreSQL           ifm_postgres    5432     not found    -              
Redis                ifm_redis       6379     not found    -              
...
--------------------------------------------------------------------------------
Running Services: 0/8

ACTIONS
--------------------------------------------------------------------------------
1. Start All Services
2. Stop All Services
...
```

All services will show "not found" initially - this is normal! The containers don't exist yet.

## First Time Workflow

1. **Start the dashboard**: `dashboard.bat` (or `./dashboard.sh`)

2. **Start services**: Press `1` and hit Enter
   - This will run `docker-compose up -d`
   - Takes 2-5 minutes on first run (downloading images)

3. **Wait for services to initialize**: 
   - Press `r` to refresh every 30 seconds
   - Services will transition from "not found" → "running" → "✓ healthy"
   - Full initialization takes 1-2 minutes

4. **Verify all healthy**: 
   - When all services show "✓ healthy", system is ready
   - Running Services should show: 8/8

5. **Work with the system**:
   - View logs: Press `4` (all) or `5` (specific service)
   - Monitor health: Press `r` to refresh
   - Manage services as needed

## Troubleshooting First Run

### Issue: "Docker is not running!"

**Solution:**
1. Start Docker Desktop
2. Wait for it to fully initialize (whale icon stops animating)
3. Run dashboard again

### Issue: "Python not found"

**Windows:**
```batch
# Check if Python is installed
python --version

# If not found, download from python.org
# Make sure to check "Add Python to PATH" during installation
```

**Linux:**
```bash
sudo apt update
sudo apt install python3
```

**Mac:**
```bash
brew install python3
```

### Issue: Services stuck in "exited" status

**Solution:**
1. Press `5` to view logs for the specific service
2. Check for error messages
3. Common causes:
   - Port already in use
   - Missing environment variables
   - Database not ready yet (wait 30 more seconds)

### Issue: Health checks showing "unreachable"

**Solution:**
1. Wait 30-60 seconds - services take time to start
2. Press `r` to refresh
3. If still unreachable after 2 minutes:
   - Press `5` to check service logs
   - Look for startup errors

### Issue: Port conflicts

**Symptoms:**
- Service won't start
- Logs show "address already in use"

**Solution:**

**Windows:**
```batch
# Check what's using the port (example for 5687)
netstat -ano | findstr :5687

# Kill the process (replace PID with actual process ID)
taskkill /PID <PID> /F
```

**Linux/Mac:**
```bash
# Check what's using the port
lsof -i :5687

# Kill the process
kill -9 <PID>
```

## Understanding the Display

### Container Status Colors

- 🟢 **Green "running"** - Container is running
- 🔴 **Red "stopped"** - Container is stopped
- 🔴 **Red "exited"** - Container crashed
- ⚫ **Gray "not found"** - Container doesn't exist yet

### Health Status

- **✓ healthy** - Service responding to HTTP health checks
- **✗ unreachable** - Service not responding (may still be starting)
- **running** - Services without HTTP endpoints (DB, Redis, Celery)
- **-** - No health check available (container not running)

## Testing Service Functionality

Once all services are healthy (✓), test them:

### 1. Test Proxy Service

```bash
curl -X POST http://localhost:5687/receive/json \
  -H "Content-Type: application/json" \
  -d '{"test": "transaction"}'
```

### 2. Test ML Trainer

```bash
curl http://localhost:5688/health
```

### 3. Test NLQ Service

```bash
curl -X POST http://localhost:5689/query \
  -H "Content-Type: application/json" \
  -d '{"query": "Show recent transactions"}'
```

### 4. Test Database

From dashboard, press `5`, select PostgreSQL, check for startup messages.

## Daily Usage Pattern

### Starting Your Work Session

1. Open terminal/command prompt
2. Run: `dashboard.bat` (or `./dashboard.sh`)
3. Check services: If not running, press `1`
4. Wait for all services to become healthy
5. Leave dashboard open for monitoring

### During Work

- Press `r` periodically to refresh status
- Press `4` to view all logs when debugging
- Press `5` for specific service logs
- Press `3` if a service gets stuck (restart)

### Ending Your Work Session

1. Press `2` to stop all services
2. Wait for confirmation
3. Press `q` to quit dashboard

## Advanced Testing

### Load Testing

1. Start all services (dashboard option 1)
2. Send multiple test transactions
3. Monitor in dashboard:
   - Watch for services turning yellow/red
   - Check logs (option 4) for errors
   - Verify services recover

### Recovery Testing

1. Stop a specific service:
   ```bash
   docker-compose stop proxy
   ```

2. In dashboard:
   - Press `r` to see service go red
   - Other services should stay healthy

3. Restart:
   - Press `3` to restart all
   - Or: `docker-compose start proxy`

4. Verify recovery:
   - Press `r` to refresh
   - Service should go green again

### Database Reset Testing

**⚠️ WARNING: This deletes all data!**

1. Press `7` in dashboard
2. Type `yes` to confirm
3. Wait for reset to complete
4. Press `1` to restart services
5. Verify fresh database (no data)

## Performance Benchmarks

### Typical Startup Times

| Phase | Time | Notes |
|-------|------|-------|
| First docker-compose up | 3-5 min | Downloading images |
| Subsequent starts | 30-60 sec | Images cached |
| PostgreSQL ready | 5-10 sec | Usually first |
| Redis ready | 3-5 sec | Very fast |
| Application services | 15-30 sec | After DB ready |
| All health checks pass | 30-60 sec | Full initialization |

### Resource Usage

Typical resource consumption:
- **RAM**: 2-4 GB for all services
- **CPU**: 10-30% during normal operation
- **Disk**: 500MB-2GB (varies with data)

## Common Questions

### Q: Can I run the dashboard and services on different machines?

**A:** No, the dashboard is designed to manage services on the same machine. It uses `localhost` for health checks and `docker-compose` commands.

### Q: Can multiple people use the dashboard simultaneously?

**A:** No, only one dashboard instance should run at a time. Multiple instances would conflict when managing services.

### Q: Do I need to keep the dashboard open?

**A:** No, services continue running after closing the dashboard. The dashboard is just for monitoring and management.

### Q: Can I use the scripts without the dashboard?

**A:** Yes! All the original scripts (`start-all.bat`, `stop-all.bat`, etc.) still work. The dashboard is just a convenient wrapper.

### Q: How do I update a service?

**A:** 
1. Make code changes in the service directory
2. In dashboard, press `8` (Rebuild Services)
3. This runs `docker-compose up -d --build`
4. Wait for rebuild to complete

### Q: Where are the logs stored?

**A:** 
- Container logs: In Docker (view with dashboard or `docker-compose logs`)
- Service logs: In named volumes (see docker-compose.yml)
- Dashboard doesn't store logs, just displays them

## Next Steps

Once your dashboard is working:

1. ✅ **Read the full documentation**: [README_DASHBOARD.md](README_DASHBOARD.md)
2. ✅ **Review service architecture**: [README.md](README.md)
3. ✅ **Test each service individually**: Send test transactions
4. ✅ **Monitor during development**: Keep dashboard open while coding
5. ✅ **Learn the shortcuts**: Memorize common actions (1=start, 2=stop, r=refresh)

## Getting Help

If you encounter issues:

1. **Check logs first**: 
   - Dashboard option 5 (specific service)
   - Look for error messages

2. **Run health check**:
   - Dashboard option 6
   - Comprehensive system check

3. **Check Docker status**:
   - Dashboard option 9
   - Shows container details

4. **Review documentation**:
   - This file (SETUP_GUIDE.md)
   - [README_DASHBOARD.md](README_DASHBOARD.md)
   - [README.md](README.md)

## Success Checklist

Your dashboard is working correctly when:

- ✅ Test script passes all tests
- ✅ Dashboard launches without errors
- ✅ Docker is detected as running
- ✅ Services can be started (option 1)
- ✅ All services show "running" after start
- ✅ Health checks show "✓ healthy" for HTTP services
- ✅ Logs are viewable (options 4 & 5)
- ✅ Services can be stopped (option 2)
- ✅ Dashboard exits cleanly (option q)

Congratulations! Your IFM Analyzer Dashboard is ready to use! 🎉
