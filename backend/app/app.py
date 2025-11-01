from backend.services.tavily_service import TavilyService
import os

# Tạm thời để API key ở đây để test nhanh, sau này sẽ chuyển sang config/.env
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "tvly-placeholder-key")
tavily_service = TavilyService(api_key=TAVILY_API_KEY)

app = FastAPI(title="Medical Agent API", description="API cho ứng dụng tư vấn y tế")

@app.get("/")
async def root():
    return {"message": "Welcome to Medical Agent API"}

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

@app.get("/test-search")
async def test_search(q: str):
    """Endpoint để test nhanh Tavily search."""
    if not q:
        return {"error": "Query 'q' is required"}
    
    results = await tavily_service.search(q)
    return results

if __name__ == "__main__":
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
