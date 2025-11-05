#!/bin/bash
echo "Stopping containers..."
docker-compose down

echo "Rebuilding containers..."
docker-compose build

echo "Starting containers..."
docker-compose up -d

echo "Done! Waiting 5 seconds for services to start..."
sleep 5

echo "Checking logs..."
docker-compose logs --tail=20
