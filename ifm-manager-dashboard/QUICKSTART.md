# Quick Start Guide

## 🚀 Getting Started in 3 Steps

### Option 1: Automated Setup (Recommended)

**Windows:**
```bash
setup.bat
start.bat
```

**Linux/Mac:**
```bash
chmod +x setup.sh start.sh
./setup.sh
./start.sh
```

### Option 2: Manual Setup

**Step 1: Install Dependencies**
```bash
cd backend
pip install -r requirements.txt

cd ../cli
pip install -r requirements.txt
```

**Step 2: Start Backend**
```bash
cd backend
python api.py
```

**Step 3: Start a Frontend**

CLI Dashboard:
```bash
cd cli
python dashboard.py
```

Web Dashboard:
```bash
# Just open web/index.html in your browser
# Or use:
cd web
python -m http.server 8000
# Then go to http://localhost:8000
```

## 📊 What You'll See

### CLI Dashboard
```
╔════════════════════════════════════════════════════════════╗
║          IFM Manager Dashboard                             ║
║          Last Updated: 2025-11-03 22:30:45                 ║
╚════════════════════════════════════════════════════════════╝

┌─────────────────── Summary ───────────────────┐
│   Total Services: 8                           │
│   ✅ Healthy: 6  ❌ Unhealthy: 0  ⭕ Stopped: 2 │
└───────────────────────────────────────────────┘

┌──────────── IFM Microservices Status ─────────────┐
│ Status │ Service      │ Health   │ Uptime        │
├────────┼──────────────┼──────────┼───────────────┤
│   ✅   │ postgres     │ HEALTHY  │ 2h 34m 12s    │
│   ✅   │ redis        │ HEALTHY  │ 2h 34m 10s    │
│   ✅   │ db-discovery │ HEALTHY  │ 2h 33m 45s    │
│   ✅   │ target-app   │ HEALTHY  │ 2h 33m 42s    │
└────────┴──────────────┴──────────┴───────────────┘
```

### Web Dashboard
- Beautiful gradient background
- Summary cards showing totals
- Service cards with status indicators
- Click "Logs" to view container logs
- Click "Restart/Stop/Start" to manage services

## 🎯 Common Tasks

### View Service Logs
**CLI:** Not available in CLI (use web dashboard)
**Web:** Click the "📋 Logs" button on any service

### Restart a Service
**CLI:** Not available in CLI (use web dashboard)  
**Web:** Click the "🔄 Restart" button

### Check Service Health
Both dashboards show health status with color coding:
- ✅ Green = Healthy
- 🟡 Yellow = Starting
- ❌ Red = Unhealthy
- ⭕ Gray = Stopped

## 🔧 Configuration

### Change Port
Edit `backend/api.py` line ~286:
```python
uvicorn.run(app, host="0.0.0.0", port=5691)
```

Then update `cli/dashboard.py` line ~15:
```python
API_BASE_URL = "http://localhost:5691"
```

And `web/index.html` line ~347:
```javascript
const API_BASE_URL = 'http://localhost:5691';
```

### Change Refresh Rate
**CLI:** Edit `cli/dashboard.py` line ~247:
```python
await asyncio.sleep(2)  # seconds
```

**Web:** Edit `web/index.html` line ~631:
```javascript
updateInterval = setInterval(fetchStatus, 2000);  // milliseconds
```

## 🐛 Troubleshooting

### Backend won't start
```bash
# Check if port 5691 is in use
netstat -an | grep 5691

# Kill process using the port (if needed)
# Windows:
netstat -ano | findstr :5691
taskkill /PID <PID> /F

# Linux/Mac:
lsof -ti:5691 | xargs kill -9
```

### CLI shows "Cannot connect to API"
1. Make sure backend is running
2. Check backend logs for errors
3. Try accessing http://localhost:5691/health in your browser

### Web dashboard is blank
1. Open browser console (F12)
2. Check for error messages
3. Make sure backend is running
4. Try refreshing the page

### Services not showing
1. Make sure IFM services are running:
   ```bash
   cd ../ifmAnalyzerManager
   docker-compose ps
   ```
2. Check docker-compose.yml path in `backend/api.py` line ~36

## 📝 API Reference

### Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | API info |
| GET | `/health` | Health check |
| GET | `/status` | All services status |
| GET | `/services/{name}/logs?tail=100` | Container logs |
| POST | `/services/{name}/restart` | Restart service |
| POST | `/services/{name}/stop` | Stop service |
| POST | `/services/{name}/start` | Start service |
| WS | `/ws/status` | Real-time updates |

### Example Usage

```bash
# Get status
curl http://localhost:5691/status

# Get logs
curl http://localhost:5691/services/ifm_target_app/logs?tail=50

# Restart service
curl -X POST http://localhost:5691/services/ifm_target_app/restart
```

## 💡 Tips

1. **Keep backend running**: Both CLI and web need it
2. **Use web for actions**: CLI is read-only, web allows restart/stop/start
3. **Check logs often**: They help diagnose issues
4. **Monitor health**: Red services need attention
5. **Restart count**: High restart count indicates problems

## 🆘 Getting Help

1. Check the README.md for detailed information
2. Look at backend logs: console output from `python api.py`
3. Check browser console for web dashboard issues
4. Verify Docker is running: `docker ps`
5. Ensure IFM services are up: `docker-compose ps`

## 🎉 You're Ready!

The dashboard should now be monitoring your IFM microservices. Enjoy!
