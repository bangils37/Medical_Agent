import threading
from qdrant_client import QdrantClient
from app.core.config import settings
from app.core.logging import get_logger
from app.core.exceptions import VectorSearchError

logger = get_logger("qdrant_client")

class QdrantManager:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(QdrantManager, cls).__new__(cls)
                cls._instance._client = None
        return cls._instance

    @property
    def client(self) -> QdrantClient:
        if self._client is None:
            with self._lock:
                if self._client is None:
                    try:
                        logger.info(f"Initializing Qdrant client with URL: {settings.QDRANT_URL}")
                        self._client = QdrantClient(
                            url=settings.QDRANT_URL,
                            api_key=settings.QDRANT_API_KEY
                        )
                        # Verify connection
                        self._client.get_collections()
                        logger.info("Successfully connected to Qdrant Cloud.")
                    except Exception as e:
                        logger.error(f"Failed to connect to Qdrant: {e}")
                        raise VectorSearchError("Could not connect to Qdrant vector database.", str(e))
        return self._client

    def search_symptom(self, vector: list[float], limit: int = 1) -> list:
        """
        Search for top-k HPO-disease mapping points closest to the input symptom vector.
        """
        try:
            results = self.client.query_points(
                collection_name=settings.QDRANT_COLLECTION_NAME,
                query=vector,
                limit=limit
            )
            return results.points
        except Exception as e:
            logger.error(f"Error searching Qdrant: {e}")
            raise VectorSearchError("Failed during vector search in Qdrant.", str(e))

qdrant_manager = QdrantManager()
