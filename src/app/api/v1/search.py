from fastapi import APIRouter, Depends, Request
from src.app.schemas.search_schema import SearchRequest, SearchResponse
from src.app.services.search_service import SearchService

router = APIRouter(prefix="/api/v1/search", tags=["search"])

def get_search_service(request: Request) -> SearchService:
    return request.app.state.search_service

@router.post("/", response_model=SearchResponse, summary="Vector Search for Medical Docs")
async def search(
    request: SearchRequest,
    service: SearchService = Depends(get_search_service)
):
    """
    Perform a semantic search on medical documents using OpenAI embeddings and Qdrant.
    
    - **q**: The natural language query
    - **k**: Number of results to return
    """
    return await service.search(request)
