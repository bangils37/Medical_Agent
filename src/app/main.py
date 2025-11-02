import asyncio
import sys
from fastapi import FastAPI
from src.app.api.v1.search import router as search_router

# Fix for Windows event loop issue with AsyncElasticsearch
if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

app = FastAPI(title="Medical Retrieval Service", version="0.1.0")
app.include_router(search_router)

@app.get("/")
def read_root():
    return {"message": "Medical Retrieval Service is running"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
