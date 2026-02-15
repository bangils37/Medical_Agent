import logging
from qdrant_client import QdrantClient as BaseQdrantClient
from src.app.config import settings

logger = logging.getLogger(__name__)

class QdrantDB:
    def __init__(self, host: str = "localhost", port: int = 6333):
        self.client = BaseQdrantClient(host=host, port=port)
        logger.info(f"QdrantDB initialized with {host}:{port}")

    def close(self):
        self.client.close()
        logger.info("Qdrant client closed")

    def create_collection(self, collection_name: str, vector_size: int = 1536):
        self.client.recreate_collection(
            collection_name=collection_name,
            vectors_config={"size": vector_size, "distance": "Cosine"}
        )
        logger.info(f"Collection {collection_name} created")
