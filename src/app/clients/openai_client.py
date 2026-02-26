import logging
from typing import List, Optional
from langchain_openai import OpenAIEmbeddings
from src.app.config import settings

logger = logging.getLogger(__name__)

class OpenAIEmbeddingClient:
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or settings.OPENAI_API_KEY
        self._embeddings = OpenAIEmbeddings(
            openai_api_key=self.api_key,
            model="text-embedding-3-small",
            max_retries=3,
            chunk_size=16  # Reduce batch size to avoid 413 error (Vấp ngã 4)
        )
        logger.info("OpenAIEmbeddingClient initialized")

    async def close(self):
        logger.info("OpenAIEmbeddingClient closed")

    async def embed_texts(self, texts: List[str]) -> List[List[float]]:
        return await self._embeddings.aembed_documents(texts)

    async def embed_query(self, query: str) -> List[float]:
        return await self._embeddings.aembed_query(query)
