import logging
from typing import Optional
from elasticsearch import AsyncElasticsearch
from src.app.config import settings

logger = logging.getLogger(__name__)

class ElasticClient:
    def __init__(
        self,
        url: Optional[str] = None,
        username: Optional[str] = None,
        password: Optional[str] = None,
    ):
        self.url = url or settings.ELASTIC_URL
        self.username = username or settings.ELASTIC_USER
        self.password = password or settings.ELASTIC_PASS

        self._client = AsyncElasticsearch(
            self.url,
            basic_auth=(self.username, self.password)
            if self.username and self.password
            else None,
        )
        logger.info(f"ElasticClient initialized with {self.url}")

    @property
    def client(self) -> AsyncElasticsearch:
        return self._client

    async def ping(self) -> bool:
        try:
            return await self._client.ping()
        except Exception as e:
            logger.error(f"Ping to ES failed: {e}")
            return False

    async def close(self) -> None:
        await self._client.close()
        logger.info("ES client closed")
