import logging
from src.app.clients.openai_client import OpenAIEmbeddingClient
from src.app.clients.qdrant_client import QdrantDB
from src.app.config import settings

logger = logging.getLogger(__name__)

class IndexingPipeline:
    def __init__(self, collection_name: str = "medical_docs"):
        self.collection_name = collection_name
        self.openai_client = OpenAIEmbeddingClient()
        self.qdrant_client = QdrantDB()
        logger.info(f"IndexingPipeline initialized for {collection_name}")

    async def run(self):
        logger.info("Pipeline started")
        # TODO: Implement indexing logic
        pass
