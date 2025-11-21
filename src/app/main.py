import asyncio
import sys
from fastapi import FastAPI
from src.app.api.v1.search import router as search_router
from src.app.log.logging_config import setup_logging
from src.app.clients.elastic_client import ElasticClient

setup_logging()

# Fix for Windows event loop issue with AsyncElasticsearch
if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

app = FastAPI(title="Medical Retrieval Service", version="0.1.0")
app.include_router(search_router)

@app.on_event("startup")
async def startup_event():
    app.state.elastic_client = ElasticClient()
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

@app.get("/")
def read_root():
    return {"message": "Medical Retrieval Service is running"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
