import asyncio
import sys
import uuid
import time
from datetime import datetime
from fastapi import FastAPI, Request, Header, HTTPException
from src.app.api.v1.search import router as search_router
from src.app.log.logging_config import setup_logging
from src.app.clients.elastic_client import ElasticClient
from src.app.services.search_service import SearchService

setup_logging()

# Fix for Windows event loop issue with AsyncElasticsearch
if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

app = FastAPI(title="Medical Retrieval Service", version="0.1.0")
app.include_router(search_router)

@app.middleware("http")
async def add_request_id(request: Request, call_next):
    request_id = str(uuid.uuid4())
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Process-Time"] = str(process_time)
    print(f"Request {request_id} processed in {process_time:.4f}s")
    return response

@app.on_event("startup")
async def startup_event():
    app.state.elastic_client = ElasticClient()
    app.state.search_service = SearchService()
    
    # Ensure connection is established (Vấp ngã 3)
    await app.state.elastic_client.client.info()
    
    # Check connection
    if await app.state.elastic_client.ping():
        print("Connected to Elasticsearch")
    else:
        print("Could not connect to Elasticsearch")

@app.on_event("shutdown")
async def shutdown_event():
    await app.state.elastic_client.close()

@app.get("/env")
async def get_env_info(x_api_key: str = Header(None)):
    if x_api_key != "secret-admin-key":
        raise HTTPException(status_code=403, detail="Unauthorized")
    return {
        "app_name": settings.APP_NAME,
        "version": settings.VERSION,
        "elastic_url": settings.ELASTIC_URL,
        "qdrant_url": settings.QDRANT_URL
    }

@app.get("/health")
async def health_check():
    es_status = "connected" if await app.state.elastic_client.ping() else "disconnected"
    
    # Simple qdrant check
    try:
        from src.app.clients.qdrant_client import QdrantDB
        q_client = QdrantDB() # Uses default or settings
        q_status = "connected"
    except Exception:
        q_status = "disconnected"

    return {
        "status": "healthy" if es_status == "connected" and q_status == "connected" else "degraded",
        "version": settings.VERSION,
        "timestamp": datetime.now().isoformat(),
        "services": {
            "elasticsearch": es_status,
            "qdrant": q_status
        }
    }

@app.get("/")
def read_root():
    return {"message": "Medical Retrieval Service is running"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
