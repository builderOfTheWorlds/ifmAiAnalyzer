#!/bin/bash
echo "Stopping celery worker..."
docker-compose stop celery_worker

echo "Starting celery worker..."
docker-compose up -d celery_worker

echo "Watching logs (press Ctrl+C to exit)..."
docker-compose logs -f celery_worker
