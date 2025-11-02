from fastapi import APIRouter
from src.app.schemas.search_schema import SearchRequest, SearchResponse

router = APIRouter(prefix="/api/v1/search", tags=["search"])

@router.post("/", response_model=SearchResponse)
async def search(request: SearchRequest):
    # Stub response
    return SearchResponse(
        query=request.q,
        results=[],
        total=0
    )
