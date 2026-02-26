import logging
from src.app.schemas.search_schema import SearchRequest, SearchResponse

logger = logging.getLogger(__name__)

class SearchService:
    def __init__(self):
        logger.info("SearchService initialized")

    async def search(self, req: SearchRequest) -> SearchResponse:
        logger.info(f"Searching for: {req.q}")
        return SearchResponse(
            query=req.q,
            results=[],
            total=0
        )
