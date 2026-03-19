import logging
import time
import asyncio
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
        
        # 2. Parallel Search
        async def vector_search():
            query_vector = await self.openai_client.embed_query(req.q)
            return self.qdrant_client.client.search(
                collection_name="medical_docs",
                query_vector=query_vector,
                limit=req.k
            )

        v_task = vector_search()
        k_task = self.elastic_client.search(
            index="medical_docs",
            query={"match": {"text": req.q}},
            size=req.k
        )
        
        try:
            # Added timeout to avoid hanging (Vấp ngã 2)
            v_results, k_results = await asyncio.gather(
                asyncio.wait_for(v_task, timeout=5.0),
                asyncio.wait_for(k_task, timeout=3.0)
            )
        except asyncio.TimeoutError as e:
            logger.error(f"Search timeout: {e}")
            # Fallback or partial results logic here
            v_results, k_results = [], {"hits": {"hits": []}}
        
        # 3. Format results (Temporary merging logic)
        results = v_results + k_results["hits"]["hits"]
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
