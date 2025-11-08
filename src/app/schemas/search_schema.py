from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

class SearchRequest(BaseModel):
    q: str = Field(..., description="The search query")
    k: int = Field(default=10, description="Number of results")

class SearchResult(BaseModel):
    doc_id: str
    text: str
    score: float
    metadata: Optional[Dict[str, Any]] = None

class SearchResponse(BaseModel):
    query: str
    results: List[SearchResult]
    total: int
