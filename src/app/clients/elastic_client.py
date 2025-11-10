import logging
from typing import Optional, Any, Dict
from elasticsearch import AsyncElasticsearch
from src.app.config import settings

logger = logging.getLogger(__name__)

class ElasticClient:
    """Wrapper for AsyncElasticsearch client."""

    def __init__(
        self,
        url: Optional[str] = None,
        username: Optional[str] = None,
        password: Optional[str] = None,
    ):
        """
        Initialize the Elasticsearch client.
        
        Args:
            url: The URL of the Elasticsearch cluster.
            username: Optional username for basic auth.
            password: Optional password for basic auth.
        """
        self.url = url or settings.ELASTIC_URL
        self.username = username or settings.ELASTIC_USER
        self.password = password or settings.ELASTIC_PASS

        self._client = AsyncElasticsearch(
            self.url,
            basic_auth=(self.username, self.password)
            if self.username and self.password
            else None,
            verify_certs=False,  # Disable SSL verification for local dev (Vấp ngã 2)
            ssl_show_warn=False, # Also silence SSL warnings
        )
        logger.info(f"ElasticClient initialized with {self.url}")

    @property
    def client(self) -> AsyncElasticsearch:
        """Returns the raw AsyncElasticsearch client."""
        return self._client

    async def ping(self) -> bool:
        """
        Ping the Elasticsearch cluster to check connectivity.
        
        Returns:
            bool: True if ping is successful, False otherwise.
        """
        try:
            return await self._client.ping()
        except Exception as e:
            logger.error(f"Ping to ES failed: {e}")
            return False

    async def close(self) -> None:
        """Close the Elasticsearch client connection."""
        await self._client.close()
        logger.info("ES client closed")

    async def create_index(self, index_name: str, mapping: Dict[str, Any]) -> None:
        """
        Create an index with the given mapping if it doesn't exist.
        
        Args:
            index_name: Name of the index to create.
            mapping: The mapping definition for the index.
        """
        if not await self._client.indices.exists(index=index_name):
            await self._client.indices.create(index=index_name, body=mapping)
            logger.info(f"Index {index_name} created")
        else:
            logger.info(f"Index {index_name} already exists")
