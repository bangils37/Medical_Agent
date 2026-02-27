import logging
import time
from typing import List
from src.app.schemas.search_schema import SearchRequest, SearchResponse, SearchResult
from src.app.clients.openai_client import OpenAIEmbeddingClient
from src.app.clients.qdrant_client import QdrantDB
from src.app.config import settings

logger = logging.getLogger(__name__)

class SearchService:
    def __init__(self):
        self.openai_client = OpenAIEmbeddingClient()
        self.qdrant_client = QdrantDB()
        logger.info("SearchService integrated with OpenAI and Qdrant")

    async def search(self, req: SearchRequest) -> SearchResponse:
        start_time = time.time()
        
        # 1. Embed query
        query_vector = await self.openai_client.embed_query(req.q)
        
        # 2. Vector search in Qdrant
        # We assume a collection 'medical_docs' for now
        results = self.qdrant_client.client.search(
            collection_name="medical_docs",
            query_vector=query_vector,
            limit=req.k
        )
        
        # 3. Format results
        formatted_results = []
        for hit in results:
            payload = hit.payload or {}
            # Ensure everything is serializable (Vấp ngã 3)
            formatted_results.append(
                SearchResult(
                    doc_id=str(payload.get("doc_id", "unknown")),
                    text=str(payload.get("text", "")),
                    score=float(hit.score),
                    metadata=payload
                )
            )
        
        return SearchResponse(
            query=req.q,
            results=formatted_results,
            total=len(formatted_results)
        )
