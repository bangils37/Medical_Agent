# Medical Retrieval Service

Service for retrieving medical information using Elasticsearch and Vector Search.

## Tech Stack
- Python 3.10+
- FastAPI
- Elasticsearch (Async)
- Qdrant (Planned)
- OpenAI Embeddings (Planned)

## Setup

### 1. Run Elasticsearch locally
Using Docker:
```bash
docker run -d --name elasticsearch -p 9200:9200 -e "discovery.type=single-node" -e "xpack.security.enabled=false" elasticsearch:8.10.2
```

### 2. Run the application
```bash
# Setup Environment Variables
# export OPENAI_API_KEY=sk-...

pip install -r requirements.txt
python src/app/main.py
```

### 3. Run using Docker
```bash
docker build -t medical-retrieval .
docker run -p 8000:8000 --env-file .env medical-retrieval
```

### 4. Deploy using Docker Compose
```bash
docker-compose up -d
```
This will start the app, Elasticsearch, and Qdrant in a single network. The app will wait for database services to be healthy before starting.

### 5. Health Check
You can check the service health at:
`http://localhost:8000/health`

### 6. Index data
```bash
python -m src.app.pipeline.indexing --path /path/to/your/data
```

## Features
- **Hybrid Search**: Combines Qdrant (Vector) and Elasticsearch (BM25).
- **Latency Tracking**: `processing_time_ms` included in API response.
- **Provenance**: Tracks source and author for each document chunk.
- **Content Deduplication**: Uses MD5 hashes to skip redundant indexing of identical chunks.
- **Chunking Strategy**: Recursive character splitting with configurable size and overlap.