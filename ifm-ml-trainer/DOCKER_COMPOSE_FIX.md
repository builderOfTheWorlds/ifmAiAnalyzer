# Docker Compose Volume Fix

## Problem
The ml-trainer service uses Docker named volumes which are stored in Docker's internal storage, not your local filesystem.

Current config:
```yaml
ml-trainer:
  volumes:
    - proxy_data:/app/data:ro        # Docker volume (invisible)
    - trainer_models:/app/models      # Docker volume (invisible)
    - trainer_logs:/app/logs          # Docker volume (invisible)
```

## Solution

Replace the ml-trainer volumes section with bind mounts to local directories:

```yaml
ml-trainer:
  build:
    context: ../ifm-ml-trainer
    dockerfile: Dockerfile
  container_name: ifm_ml_trainer
  environment:
    - DATA_SOURCE=http://proxy:5687
    - DB_DISCOVERY_URL=http://db-discovery:5690
    - AUTO_TRAIN_ENABLED=${AUTO_TRAIN_ENABLED:-true}
    - TRAINING_INTERVAL=${TRAINING_INTERVAL:-24}
    - MIN_TRANSACTIONS=${MIN_TRANSACTIONS:-100}
    - PYTHONUNBUFFERED=1
  ports:
    - "5688:5688"
  depends_on:
    proxy:
      condition: service_healthy
    db-discovery:
      condition: service_healthy
  volumes:
    # CHANGE THESE: Use bind mounts to local directories
    - ../ifm-proxy/data:/app/data:ro              # Shared with proxy
    - ../ifm-ml-trainer/models:/app/models        # Local models directory
    - ../ifm-ml-trainer/logs:/app/logs            # Local logs directory
  healthcheck:
    test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:5688/health').read()"]
    interval: 10s
    timeout: 5s
    retries: 3
    start_period: 15s
  networks:
    - ifm_shared_network
  restart: unless-stopped
```

## Important Notes

1. **Data sharing with proxy**: Since proxy also uses a named volume (`proxy_data`), you have two options:
   
   **Option A**: Change proxy to use bind mount too (recommended):
   ```yaml
   proxy:
     volumes:
       - ../ifm-proxy/data:/app/data     # Local directory
       - ../ifm-proxy/logs:/app/logs      # Local directory
   ```
   
   **Option B**: Keep proxy volume, mount it read-only in trainer:
   ```yaml
   ml-trainer:
     volumes:
       - proxy_data:/app/data:ro          # Shared named volume
       - ../ifm-ml-trainer/models:/app/models
       - ../ifm-ml-trainer/logs:/app/logs
   ```

2. **NLQ Service**: Also update nlq-service to use the same local models directory:
   ```yaml
   nlq-service:
     volumes:
       - ../ifm-ml-trainer/models:/app/models:ro  # Read from same location
       - ../ifm-nlq-service/logs:/app/logs
   ```

## Steps to Apply

1. Stop all services:
   ```bash
   docker-compose down
   ```

2. Create local directories:
   ```bash
   mkdir -p ../ifm-ml-trainer/models
   mkdir -p ../ifm-ml-trainer/logs
   mkdir -p ../ifm-proxy/data
   ```

3. (Optional) Copy existing data from volumes:
   ```bash
   # Copy models
   docker run --rm -v trainer_models:/source -v "$(pwd)/../ifm-ml-trainer/models":/dest alpine cp -r /source/. /dest/
   
   # Copy logs
   docker run --rm -v trainer_logs:/source -v "$(pwd)/../ifm-ml-trainer/logs":/dest alpine cp -r /source/. /dest/
   
   # Copy proxy data
   docker run --rm -v proxy_data:/source -v "$(pwd)/../ifm-proxy/data":/dest alpine cp -r /source/. /dest/
   ```

4. Update docker-compose.yml with the changes above

5. Restart services:
   ```bash
   docker-compose up -d
   ```

6. Verify files appear locally:
   ```bash
   ls ../ifm-ml-trainer/models
   ls ../ifm-ml-trainer/logs
   ```

## Verification

After training runs, you should see files in your local filesystem:

```
ifm-ml-trainer/
├── models/
│   ├── model_latest.pkl
│   ├── feature_extractor_latest.pkl
│   └── model_YYYYMMDD_HHMMSS.pkl
└── logs/
    └── trainer.log
```

## Alternative: Keep Named Volumes

If you prefer to keep named volumes for production, you can access them via:

```bash
# View files
docker run --rm -v trainer_models:/models alpine ls -lah /models

# Copy out specific file
docker cp ifm_ml_trainer:/app/models/model_latest.pkl ./model_latest.pkl

# Interactive exploration
docker run --rm -it -v trainer_models:/models alpine sh
# cd /models
# ls -la
```
