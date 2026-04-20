#!/bin/bash
set -e

# Fix: ensure logs folder exists and is writable (Vấp ngã 3 fix)
mkdir -p /app/logs
chmod 777 /app/logs

# Wait for Elasticsearch to be ready
echo "Waiting for Elasticsearch..."
until curl -s http://elasticsearch:9200 > /dev/null; do
  sleep 2
done

# Wait for Qdrant to be ready
echo "Waiting for Qdrant..."
until curl -s http://qdrant:6333 > /dev/null; do
  sleep 2
done

echo "Starting application..."
exec python src/app/main.py
