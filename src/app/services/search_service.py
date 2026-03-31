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
        """
        Hybrid search implementation:
        1. Executes Vector Search (Qdrant) and Keyword Search (ES) in parallel.
        2. Merges results based on shared doc_id.
        3. Sorts by a combined score.
        """
        if not req.q or not req.q.strip():
            logger.warning("Received empty query string (Vấp ngã 4)")
            return SearchResponse(query=req.q, results=[], total=0)
            
        start_time = time.time()
        
        # 2. Parallel Search
        async def vector_search():
            query_vector = await self.openai_client.embed_query(req.q)
            return self.qdrant_client.client.search(
                collection_name="medical_docs",
                query_vector=query_vector,
                limit=req.k * 2 # Fetch more for better merging
            )

        v_task = vector_search()
        k_task = self.elastic_client.search(
            index="medical_docs",
            query={"match": {"text": req.q}},
            size=req.k * 2 # Fetch more for better merging
        )
        
        try:
            # Added timeout to avoid hanging (Vấp ngã 2)
            v_results, k_results = await asyncio.gather(
                asyncio.wait_for(v_task, timeout=5.0),
                asyncio.wait_for(k_task, timeout=3.0)
            )
        except asyncio.TimeoutError as e:
            logger.error(f"Search timeout: {e}")
            v_results, k_results = [], {"hits": {"hits": []}}

        # 3. Normalization & Merging (Vấp ngã 1)
        max_v = max([hit.score for hit in v_results]) if v_results else 1.0
        max_k = max([hit["_score"] for hit in k_results["hits"]["hits"]]) if k_results["hits"]["hits"] else 1.0
        
        final_hits = {}
        
        # Process Vector results
        for hit in v_results:
            doc_id = hit.payload.get("doc_id") or str(hit.id)
            norm_v = hit.score / max_v
            
            provenance = {
                "source": hit.payload.get("source", "N/A"),
                "url": hit.payload.get("url", ""),
                "author": hit.payload.get("author", "Unknown"),
                "updated_at": hit.payload.get("updated_at")
            }
            
            final_hits[doc_id] = SearchResult(
                doc_id=doc_id,
                text=hit.payload.get("text", ""),
                score=norm_v,
                vector_sim=float(hit.score),
                provenance={k: v for k, v in provenance.items() if v},
                metadata=hit.payload
            )
            
        # Process ES results (BM25)
        for hit in k_results["hits"]["hits"]:
            source = hit["_source"]
            doc_id = source.get("doc_id") or hit["_id"]
            norm_k = hit["_score"] / max_k
            
            if doc_id in final_hits:
                # Weighted combination (Refined after benchmarking)
                v_weight, k_weight = 0.8, 0.2
                final_hits[doc_id].score = (final_hits[doc_id].score * v_weight) + (norm_k * k_weight)
                final_hits[doc_id].bm25_score = float(hit["_score"])
            else:
                provenance = {
                    "source": source.get("source", "N/A"),
                    "url": source.get("url", ""),
                    "author": source.get("author", "Unknown"),
                    "updated_at": source.get("updated_at")
                }
                final_hits[doc_id] = SearchResult(
                    doc_id=doc_id,
                    text=source.get("text", ""),
                    score=norm_k,
                    bm25_score=float(hit["_score"]),
                    provenance={k: v for k, v in provenance.items() if v},
                    metadata=source
                )
        
        # Sort by final score
        sorted_results = sorted(final_hits.values(), key=lambda x: x.score, reverse=True)[:req.k]
        
        if req.debug:
            for i, res in enumerate(sorted_results):
                logger.debug(f"Rank {i+1}: {res.doc_id} - Score: {res.score:.4f} (V:{res.vector_sim or 0:.4f}, K:{res.bm25_score or 0:.4f})")
        
        processing_time_ms = int((time.time() - start_time) * 1000)
        logger.info(f"Search took {processing_time_ms}ms")
        
        return SearchResponse(
            query=req.q,
            results=sorted_results,
            total=len(sorted_results),
            meta={"processing_time_ms": processing_time_ms}
        )
