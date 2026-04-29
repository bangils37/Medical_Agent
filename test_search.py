
import asyncio
import sys
import os

workspace_root = r"d:\A-Long-Time\retrieval-service"
if workspace_root not in sys.path:
    sys.path.append(workspace_root)

from retrieval_service.src.app.services.search_service import SearchService
from retrieval_service.src.app.schemas.search_schema import SearchRequest

async def test_search():
    print("Initializing SearchService...")
    try:
        service = SearchService()
        print("SearchService initialized successfully.")
        
        req = SearchRequest(q="test query", k=3)
        print(f"Performing search for: {req.q}")
        
        # This will actually call OpenAI and Qdrant
        # If credentials are valid and Qdrant is up, it should work.
        response = await service.search(req)
        print("Search completed.")
        print(f"Results: {len(response.results)}")
        for i, res in enumerate(response.results):
            print(f"{i+1}. {res.text[:100]}... (Score: {res.score})")
            
    except Exception as e:
        print(f"Error during search: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_search())
