# IFM Manager Dashboard

A Docker-based monitoring dashboard for the IFM Analyzer ecosystem.

## Features

- Real-time service status monitoring
- Health check visualization
- Container status tracking
- Auto-refreshing dashboard
- REST API for service management

## Quick Start

### Prerequisites

- Docker
- Docker Compose

### Running with Docker Compose

1. **Clone or navigate to the project directory:**
   ```bash
   cd ifm-manager-dashboard
   ```

2. **Start the dashboard:**
   ```bash
   docker-compose up
   ```

3. **Access the dashboard:**
   - Web Dashboard: http://localhost:5691/
   - API: http://localhost:5691/api/services

### Running in Detached Mode

```bash
docker-compose up -d
```

### Viewing Logs

```bash
docker-compose logs -f dashboard
```

### Stopping the Dashboard

```bash
docker-compose down
```

### Rebuilding After Changes

```bash
docker-compose up --build
```

## Components

### Backend API
- Flask-based REST API
- Docker API integration
- Exposes service status and health information

### Web Dashboard
- Clean, modern UI
- Real-time updates every 10 seconds
- Color-coded status indicators
- Responsive design

## API Endpoints

- `GET /` - Web dashboard interface
- `GET /health` - Dashboard health check
- `GET /api/services` - Get all service statuses
- `GET /api/services/<container_name>/logs` - Get container logs (last 100 lines)

## Architecture

The dashboard runs as a Docker container with access to the Docker socket, allowing it to monitor other containers in the stack without requiring additional configuration.

### Status Indicators

- **Green** - Service is healthy and running
- **Red** - Service is unhealthy or stopped
- **Yellow** - Service is starting

## Configuration

The dashboard can be configured through environment variables. Copy `.env.example` to `.env` and modify as needed:

```bash
cp .env.example .env
```

### Available Configuration

- `FLASK_ENV` - Flask environment (production/development)
- `FLASK_DEBUG` - Enable Flask debug mode (true/false)
- `API_PORT` - API port (default: 5691)
- `DOCKER_SOCKET` - Docker socket path (default: /var/run/docker.sock)

## Development

### Local Development Setup

1. **Install Python dependencies:**
   ```bash
   cd backend
   pip install -r requirements.txt
   ```

2. **Run the backend directly:**
   ```bash
   python backend/api.py
   ```

3. **Open the web interface:**
   - Open `web/index.html` in your browser, or
   - Navigate to http://localhost:5691/

### Making Changes

1. **Backend changes** - Edit `backend/api.py`
2. **Frontend changes** - Edit `web/index.html`
3. **Rebuild and restart:**
   ```bash
   docker-compose up --build
   ```

## Docker Compose Services

### Dashboard Service

- **Container Name:** `ifm_dashboard`
- **Ports:** 5691:5691
- **Volumes:**
  - `/var/run/docker.sock` - Docker socket for container monitoring (read-only)
  - `./web` - Web interface files (read-only)
- **Networks:** `ifm-network`
- **Restart Policy:** unless-stopped
- **Health Check:** HTTP check on `/health` endpoint

## Troubleshooting

### Dashboard not showing containers

- Ensure the Docker socket is properly mounted: `/var/run/docker.sock:/var/run/docker.sock:ro`
- Check that the dashboard container has permission to access the Docker socket
- On Linux, you may need to add your user to the `docker` group

### Cannot connect to API

- Verify the container is running: `docker-compose ps`
- Check logs for errors: `docker-compose logs dashboard`
- Ensure port 5691 is not in use by another application

### Container monitoring not working on Windows

- On Windows, the Docker socket path might be different
- Ensure Docker Desktop is running and accessible

## Security Notes

- The dashboard requires access to the Docker socket to monitor containers
- Only containers with names starting with `ifm_` are displayed
- The Docker socket is mounted as read-only for security
- In production, consider using Docker's API over TCP with TLS

## License

See LICENSE file for details.

## Support

For issues or questions, please open an issue on the project repository.
