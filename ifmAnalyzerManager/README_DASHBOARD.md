# IFM Analyzer Manager - CLI Dashboard

An interactive command-line dashboard for monitoring and managing the IFM Analyzer microservices ecosystem.

## Features

### 🎯 Real-Time Monitoring
- **Service Status**: Live monitoring of all 8 microservices
- **Container Health**: Docker container status checking
- **HTTP Health Checks**: Automatic endpoint health verification
- **Color-Coded Display**: Visual status indicators (green=healthy, yellow=warning, red=error)

### 🛠️ Management Actions
1. **Start All Services** - Launch the entire ecosystem
2. **Stop All Services** - Graceful shutdown of all services
3. **Restart All Services** - Quick restart without rebuilding
4. **View Logs** - Real-time log streaming (all or individual services)
5. **Health Check** - Run comprehensive health check script
6. **Reset Database** - Complete database reset (with confirmation)
7. **Rebuild Services** - Rebuild and restart with latest code
8. **Docker Compose Status** - View detailed container information
9. **Refresh** - Update status display

### 📊 Service Monitoring

The dashboard monitors these services:
- PostgreSQL (port 5432)
- Redis (port 6379)
- DB Discovery Service (port 5690)
- Target App (port 2345)
- Celery Worker
- Proxy Service (port 5687)
- ML Trainer Service (port 5688)
- NLQ Service (port 5689)

## Installation

### Prerequisites
- **Python 3.7+** (already installed for the IFM services)
- **Docker Desktop** running
- **Docker Compose V2**

### Quick Start

#### Windows:
```batch
# Double-click or run:
dashboard.bat
```

#### Linux/Mac:
```bash
# Make executable (first time only):
chmod +x dashboard.sh

# Run:
./dashboard.sh
```

#### Direct Python:
```bash
python dashboard.py
# or
python3 dashboard.py
```

## Usage

### Main Dashboard Screen

```
================================================================================
          IFM ANALYZER MANAGER - CLI DASHBOARD          
================================================================================
Last Update: 2024-11-03 14:30:45

SERVICE STATUS
--------------------------------------------------------------------------------
Service              Container       Port     Status       Health         
--------------------------------------------------------------------------------
PostgreSQL           ifm_postgres    5432     running      running        
Redis                ifm_redis       6379     running      running        
DB Discovery         ifm_db_discovery 5690    running      ✓ healthy      
Target App           ifm_target_app  2345     running      ✓ healthy      
Celery Worker        ifm_celery_worker -      running      running        
Proxy                ifm_proxy       5687     running      ✓ healthy      
ML Trainer           ifm_ml_trainer  5688     running      ✓ healthy      
NLQ Service          ifm_nlq_service 5689     running      ✓ healthy      
--------------------------------------------------------------------------------
Running Services: 8/8

ACTIONS
--------------------------------------------------------------------------------
1. Start All Services
2. Stop All Services
3. Restart All Services
4. View Logs (All Services)
5. View Logs (Specific Service)
6. Run Health Check Script
7. Reset Database (WARNING: Deletes Data!)
8. Rebuild Services
9. Docker Compose Status
r. Refresh Status
q. Quit
--------------------------------------------------------------------------------

Select an option: _
```

### Status Indicators

#### Container Status Colors:
- 🟢 **Green** - Container is running
- 🔴 **Red** - Container is stopped or error
- ⚫ **Gray** - Container not found
- 🟡 **Yellow** - Container in intermediate state

#### Health Status:
- ✓ **healthy** - HTTP endpoint responding (200 OK)
- ✗ **unreachable** - Service not responding
- **running** - No HTTP endpoint (database services)

## Common Tasks

### Starting the System
1. Launch dashboard: `dashboard.bat` (Windows) or `./dashboard.sh` (Linux/Mac)
2. Press `1` to start all services
3. Wait 30-60 seconds for all services to initialize
4. Press `r` to refresh and verify all services are healthy

### Viewing Logs
**All Services:**
1. Press `4` for combined logs from all services
2. Press `Ctrl+C` to exit logs

**Specific Service:**
1. Press `5` to select a service
2. Enter the service number (1-8)
3. Press `Ctrl+C` to exit logs

### Troubleshooting

**Service Not Starting:**
1. Press `5` to view that service's logs
2. Check for error messages
3. Press `9` for detailed Docker status
4. Try `8` to rebuild the service

**Database Issues:**
1. Check PostgreSQL logs (option 5, select PostgreSQL)
2. If corrupted, use option `7` to reset database
3. ⚠️ WARNING: This deletes all data!

**Port Conflicts:**
1. Stop dashboard
2. Check for processes using ports 5432, 5687-5690, 2345, 6379
3. Stop conflicting processes
4. Restart dashboard and services

### Health Check Script
Press `6` to run the comprehensive health check script which:
- Tests all HTTP endpoints
- Verifies database connectivity
- Checks Redis connection
- Reports detailed status for each service

## Advanced Features

### Auto-Refresh
The dashboard shows real-time status. Press `r` at any time to manually refresh.

### Service Logs
Individual service logs help debug issues:
- Check startup errors
- Monitor transaction processing
- View ML training progress
- Debug query issues

### Database Reset
Complete database reset workflow:
1. Press `7`
2. Type `yes` to confirm
3. System stops all services
4. Removes database volume
5. Recreates database
6. Restarts PostgreSQL

**⚠️ WARNING:** This permanently deletes:
- All captured transactions
- All trained ML models
- All database records

### Rebuild Services
Press `8` to rebuild services when:
- Code changes were made
- Dependencies were updated
- Configuration was modified
- Containers are corrupted

This runs: `docker-compose up -d --build`

## Keyboard Shortcuts

- `1-9` - Select menu options
- `r` - Refresh status
- `q` - Quit dashboard
- `Ctrl+C` - Exit logs viewer
- `c` - Cancel service selection

## System Requirements

### Minimum:
- 4GB RAM available for Docker
- 10GB free disk space
- Python 3.7+
- Docker Desktop 20.10+

### Recommended:
- 8GB RAM available for Docker
- 20GB free disk space
- Python 3.9+
- Docker Desktop 24.0+

## Troubleshooting

### Dashboard Won't Start

**"Docker is not running":**
```bash
# Start Docker Desktop
# Wait for it to fully initialize
# Run dashboard again
```

**"Python not found":**
```bash
# Windows: Install from python.org
# Linux: sudo apt install python3
# Mac: brew install python3
```

### Services Show as "not found"

This means Docker containers don't exist yet:
1. Press `1` to start services
2. Wait 30 seconds
3. Press `r` to refresh

### Health Checks Failing

**"unreachable" status:**
- Service still starting (wait 15-30 seconds)
- Service crashed (check logs with option 5)
- Port conflict (check ports are available)

**Container running but health failing:**
1. View service logs (option 5)
2. Check for startup errors
3. Verify dependencies (database, Redis) are healthy
4. Try restarting (option 3)

### Performance Issues

**Dashboard slow to refresh:**
- Docker Desktop may be resource-constrained
- Close unnecessary containers
- Allocate more RAM to Docker

**Services slow to start:**
- Normal on first start (downloading images)
- Subsequent starts should be faster
- SSD recommended for better performance

## Files

```
ifmAnalyzerManager/
├── dashboard.py          # Main dashboard script
├── dashboard.bat         # Windows launcher
├── dashboard.sh          # Linux/Mac launcher
├── README_DASHBOARD.md   # This file
└── scripts/              # Management scripts
    ├── health-check.bat
    ├── health-check.sh
    └── ...
```

## Tips & Best Practices

### Daily Workflow
1. Start dashboard: `dashboard.bat`
2. Start services: Press `1`
3. Verify all healthy: Press `r`
4. Work with the system
5. Check logs as needed: Press `4` or `5`
6. Stop when done: Press `2`

### Development Workflow
1. Make code changes
2. Rebuild: Press `8`
3. Check logs: Press `5` for specific service
4. Test functionality
5. Repeat as needed

### Monitoring Workflow
1. Keep dashboard open
2. Periodically press `r` to refresh
3. Watch for services turning yellow/red
4. Investigate issues immediately
5. Use logs (options 4/5) for debugging

## Integration with Other Scripts

The dashboard works alongside existing scripts:

```batch
# Windows
start-all.bat     # Same as dashboard option 1
stop-all.bat      # Same as dashboard option 2
health-check.bat  # Same as dashboard option 6

# Linux/Mac
./start-all.sh    # Same as dashboard option 1
./stop-all.sh     # Same as dashboard option 2
./health-check.sh # Same as dashboard option 6
```

You can use either the dashboard or the scripts - they're fully compatible.

## Known Limitations

1. **No Auto-Refresh**: Must press `r` to update (prevents flickering)
2. **Windows Color Support**: May need Windows Terminal for best colors
3. **Log Viewing**: Exits to main menu when closing logs (Ctrl+C)
4. **Single User**: Not designed for concurrent access

## Future Enhancements

Potential features for future versions:
- [ ] Auto-refresh mode with configurable interval
- [ ] Transaction statistics dashboard
- [ ] ML model training status
- [ ] Resource usage monitoring (CPU/Memory)
- [ ] Custom alerts for service failures
- [ ] Service-specific actions (restart individual services)
- [ ] Configuration file editor
- [ ] Log search and filtering
- [ ] Export status reports
- [ ] Web-based dashboard option

## Support

### Getting Help
1. Check service logs first: Press `5`
2. Run health check: Press `6`
3. Review Docker status: Press `9`
4. Check main README.md for service details

### Reporting Issues
When reporting problems, include:
- Dashboard output/screenshots
- Service logs (from option 5)
- Docker status (from option 9)
- Operating system and version
- Docker Desktop version

## License

Same as parent project.

---

**Quick Reference Card**

```
╔════════════════════════════════════════╗
║  IFM Dashboard Quick Reference         ║
╠════════════════════════════════════════╣
║  1 - Start Services                    ║
║  2 - Stop Services                     ║
║  3 - Restart Services                  ║
║  4 - View All Logs                     ║
║  5 - View Service Log                  ║
║  6 - Health Check                      ║
║  7 - Reset Database ⚠️                 ║
║  8 - Rebuild Services                  ║
║  9 - Docker Status                     ║
║  r - Refresh                           ║
║  q - Quit                              ║
╚════════════════════════════════════════╝
```
