# CLI vs Web Dashboard Comparison

## Feature Comparison

| Feature | CLI Dashboard | Web Dashboard |
|---------|---------------|---------------|
| **Real-time Updates** | ✅ Every 2s | ✅ Every 2s |
| **Service Status** | ✅ | ✅ |
| **Health Checks** | ✅ | ✅ |
| **Uptime Display** | ✅ | ✅ |
| **Port Mappings** | ✅ | ✅ |
| **Restart Count** | ✅ | ✅ |
| **View Logs** | ❌ | ✅ |
| **Restart Service** | ❌ | ✅ |
| **Stop Service** | ❌ | ✅ |
| **Start Service** | ❌ | ✅ |
| **Grouping** | ✅ | ✅ |
| **Color Coding** | ✅ | ✅ |
| **Keyboard Controls** | ✅ Ctrl+C | ✅ Esc |
| **Resource Usage** | Minimal | Minimal |
| **Accessibility** | Terminal | Browser |

## When to Use CLI

✅ **Best for:**
- Quick status checks
- Terminal-only environments
- SSH sessions
- Minimal resource usage
- Server monitoring
- Automation/scripting

**Example Use Cases:**
```bash
# Quick check during deployment
python cli/dashboard.py

# Monitor in tmux/screen session
tmux new -s ifm-monitor
python cli/dashboard.py

# Via SSH
ssh user@server "cd /path/to/dashboard && python cli/dashboard.py"
```

## When to Use Web

✅ **Best for:**
- Interactive management
- Viewing logs
- Restarting services
- Sharing with team members
- Visual presentation
- Multiple simultaneous viewers

**Example Use Cases:**
- Operations dashboard on wall monitor
- Team collaboration
- Troubleshooting with logs
- Service management
- Presentations/demos

## Quick Decision Guide

```
Need to restart a service? → Use Web
Just checking status? → Use CLI
Need to view logs? → Use Web
Working in terminal only? → Use CLI
Want to share with others? → Use Web
Need minimal resources? → Use CLI
Need interactive controls? → Use Web
Checking from SSH? → Use CLI
```

## Visual Comparison

### CLI Dashboard
```
┌─────────────────────────────────────┐
│  Simple, clean terminal interface   │
│  Auto-refreshing                    │
│  Color-coded status                 │
│  Grouped services                   │
│  Read-only                          │
└─────────────────────────────────────┘
```

### Web Dashboard
```
┌─────────────────────────────────────┐
│  Modern, gradient interface         │
│  Auto-refreshing                    │
│  Interactive buttons               │
│  Log viewer modal                  │
│  Full service control              │
└─────────────────────────────────────┘
```

## Running Both Simultaneously

You can run both dashboards at the same time since they share the same backend:

**Terminal 1:**
```bash
cd backend
python api.py
```

**Terminal 2:**
```bash
cd cli
python dashboard.py
```

**Browser:**
Open `web/index.html`

All three will show the same data in real-time!

## Performance

### CLI Dashboard
- **Memory**: ~30-50 MB
- **CPU**: <1%
- **Network**: ~1 KB/s (API calls)
- **Startup**: Instant

### Web Dashboard  
- **Memory**: ~50-100 MB (browser)
- **CPU**: <1%
- **Network**: ~2 KB/s (API calls + page load)
- **Startup**: Instant

### Backend API
- **Memory**: ~50-80 MB
- **CPU**: <2%
- **Network**: Minimal
- **Startup**: 1-2 seconds

## Customization

### CLI
Edit `cli/dashboard.py`:
- Line 118-155: Modify table structure
- Line 158-174: Change summary panel
- Line 177-188: Update header/footer
- Line 247: Change refresh interval

### Web
Edit `web/index.html`:
- Lines 9-337: Modify CSS styles
- Lines 347-631: Change JavaScript logic
- Line 631: Change refresh interval

### Backend
Edit `backend/api.py`:
- Lines 82-112: Add new helper functions
- Lines 115-250: Add new API endpoints
- Line 286: Change port

## Best Practices

### For Monitoring
1. Use CLI for quick checks
2. Use Web for detailed investigation
3. Keep backend running continuously
4. Set up Web on a dedicated monitor

### For Operations
1. Use Web for service management
2. Check logs before restarting services
3. Monitor restart count for problematic services
4. Use CLI for automated checks

### For Development
1. Use Web during development
2. Use CLI for CI/CD pipelines
3. Integrate backend API with other tools
4. Add custom endpoints as needed

## Integration Examples

### With Shell Scripts
```bash
#!/bin/bash
# Check if all services are healthy
STATUS=$(curl -s http://localhost:5691/status | jq '.healthy_count')
if [ "$STATUS" -lt 6 ]; then
    echo "Some services are unhealthy!"
    exit 1
fi
```

### With Monitoring Tools
```python
import requests

def check_ifm_health():
    response = requests.get('http://localhost:5691/status')
    data = response.json()
    
    if data['unhealthy_count'] > 0:
        send_alert(f"{data['unhealthy_count']} services unhealthy")
```

### With Automation
```bash
# Restart unhealthy services automatically
curl -s http://localhost:5691/status | \
  jq -r '.services[] | select(.health=="unhealthy") | .container_name' | \
  xargs -I {} curl -X POST http://localhost:5691/services/{}/restart
```

## Conclusion

Both dashboards serve different purposes:
- **CLI**: Quick, lightweight, read-only monitoring
- **Web**: Full-featured, interactive management

Use the one that fits your current task, or use both together!
