#!/bin/bash
set -e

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
