from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, ConfigDict

class SearchRequest(BaseModel):
    q: str = Field(..., description="The search query")
    k: int = Field(default=10, description="Number of results")
    debug: bool = Field(default=False, description="Enable debug mode")

class SearchResult(BaseModel):
    model_config = ConfigDict(extra="ignore") # Vấp ngã 3
    doc_id: str
    text: str
    score: float
    bm25_score: Optional[float] = Field(None, description="Keyword search score (BM25)")
    vector_sim: Optional[float] = Field(None, description="Vector similarity score")
    provenance: Dict[str, Any] = Field({}, description="Source information (source, url, author, etc.)")
    metadata: Dict[str, Any] = Field({}, description="Raw metadata from the document")

class SearchResponse(BaseModel):
    query: str
    results: List[SearchResult]
    total: int
    meta: Dict[str, Any] = {}
