from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

class SearchRequest(BaseModel):
    q: str = Field(..., description="The search query")
    k: int = Field(default=10, description="Number of results")

class SearchResult(BaseModel):
    doc_id: str
    text: str
    score: float
    bm25_score: Optional[float] = None
    vector_sim: Optional[float] = None
    provenance: Dict[str, Any] = {}
    metadata: Dict[str, Any] = {}

class SearchResponse(BaseModel):
    query: str
    results: List[SearchResult]
    total: int
