import logging
from qdrant_client import QdrantClient as BaseQdrantClient
from qdrant_client.models import PointStruct
from src.app.config import settings

logger = logging.getLogger(__name__)

class QdrantDB:
    def __init__(self, host: str = "localhost", port: int = 6333, timeout: int = 10):
        try:
            self.client = BaseQdrantClient(host=host, port=port, timeout=timeout)
            logger.info(f"QdrantDB initialized with {host}:{port} (timeout={timeout}s)")
        except Exception as e:
            logger.error(f"Failed to connect to Qdrant: {e}")
            raise

    def close(self):
        self.client.close()
        logger.info("Qdrant client closed")

    def create_collection(self, collection_name: str, vector_size: int = 1536):
        # Check if collection exists and has different vector size (Vấp ngã 1)
        try:
            existing = self.client.get_collection(collection_name)
            if existing.config.params.vectors.size != vector_size:
                logger.warning(f"Dimension mismatch for {collection_name}. Recreating...")
                self.client.recreate_collection(
                    collection_name=collection_name,
                    vectors_config={"size": vector_size, "distance": "Cosine"} # Vấp ngã 3: Đảm bảo dùng Cosine
                )
        except Exception:
            # Collection does not exist
            self.client.recreate_collection(
                collection_name=collection_name,
                vectors_config={"size": vector_size, "distance": "Cosine"}
            )
        logger.info(f"Collection {collection_name} ready with size {vector_size}")

    def upsert_points(self, collection_name: str, points: list):
        self.client.upsert(
            collection_name=collection_name,
            points=points
        )
        logger.info(f"Upserted {len(points)} points into {collection_name}")
