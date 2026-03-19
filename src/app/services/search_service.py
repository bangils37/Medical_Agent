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
        from src.app.clients.elastic_client import ElasticClient
        self.openai_client = OpenAIEmbeddingClient()
        self.qdrant_client = QdrantDB()
        self.elastic_client = ElasticClient()
        logger.info("SearchService initialized with Hybrid Search support (ES + Qdrant)")

    async def search(self, req: SearchRequest) -> SearchResponse:
        start_time = time.time()
        
        # 1. Embed query for Qdrant
        query_vector = await self.openai_client.embed_query(req.q)
        
        # 2. Parallel Search (Planned for next commit)
        # Vector Search
        v_results = self.qdrant_client.client.search(
            collection_name="medical_docs",
            query_vector=query_vector,
            limit=req.k
        )
        
        # Keyword Search (ES)
        k_results = await self.elastic_client.search(
            index="medical_docs",
            query={"match": {"text": req.q}},
            size=req.k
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
