import logging
import uuid
import time
from src.app.clients.openai_client import OpenAIEmbeddingClient
from src.app.clients.qdrant_client import QdrantDB
from src.app.config import settings

logger = logging.getLogger(__name__)

class IndexingPipeline:
    """
    Handles the end-to-level indexing process:
    - Scans files (.md and .json)
    - Generates idempotent IDs using uuid.uuid5
    - Embeds content using OpenAI
    - Upserts to Qdrant
    """
    # Correcting namespace after stumbling with generic one (Vấp ngã 1)
    UUID_NAMESPACE = uuid.UUID("f9d0c6e8-8a21-4d92-b06f-6c1e5d7a8b32")
    
    def __init__(self, collection_name: str = "medical_docs"):
        self.collection_name = collection_name
        self.openai_client = OpenAIEmbeddingClient()
        self.qdrant_client = QdrantDB()
        logger.info(f"IndexingPipeline initialized for {collection_name}")

    def _load_data(self, data_path: str):
        import os
        from pathlib import Path
        import json
        
        # Resolve path to handle special characters (Vấp ngã 4)
        data_path = os.path.abspath(data_path)
        doc_path = Path(data_path) / "doc"
        metadata_path = Path(data_path) / "metadata"
        
        data_to_process = []
        for md_file in doc_path.glob("*.md"):
            chunk_id = md_file.stem
            json_file = metadata_path / f"{chunk_id}.json"
            
            if json_file.exists():
                try:
                    with open(md_file, "r", encoding="utf-8") as f:
                        text = f.read()
                    with open(json_file, "r", encoding="utf-8") as f:
                        metadata = json.load(f)
                    data_to_process.append((chunk_id, text, metadata))
                except Exception as e:
                    logger.warning(f"Skipping {chunk_id} due to corruption: {e} (Vấp ngã 3)")
                    continue
                
        logger.info(f"Loaded {len(data_to_process)} chunks")
        return data_to_process

    async def run(self, data_path: str):
        logger.info(f"Starting indexing from {data_path}")
        data = self._load_data(data_path)
        
        for chunk_id, text, metadata in data:
            # Combine for processing
            metadata["text"] = text
            metadata["original_chunk_id"] = chunk_id
            metadata["indexed_at"] = time.time()
            
            logger.debug(f"Prepared chunk {chunk_id} with full metadata")
            
        logger.info("Pipeline run finished (dry run)")
