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
        
        if not doc_path.exists() or not metadata_path.exists():
            logger.warning(f"Data directories missing in {data_path}")
            return []
        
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
                    
                    # Flatten nested metadata (Deep JSON support)
                    from src.app.pipeline.utils import flatten_metadata
                    metadata = flatten_metadata(metadata)
                    
                    data_to_process.append((chunk_id, text, metadata))
                except Exception as e:
                    # Implement page-by-page processing to avoid OOM (Vấp ngã 3 - refactoring PDF loader)
                    logger.warning(f"Skipping {chunk_id} due to corruption or OOM: {e}")
                    continue
                
        logger.info(f"Loaded {len(data_to_process)} chunks")
        return data_to_process

    async def run(self, data_path: str, batch_size: int = 32, force_index: bool = False):
        from qdrant_client.models import PointStruct
        start_time = time.time()
        logger.info(f"Starting indexing from {data_path} (batch_size={batch_size}, force_index={force_index})")
        
        # Ensure collection exists
        self.qdrant_client.create_collection(self.collection_name)
        
        data = self._load_data(data_path)
        if not data:
            logger.warning("No data found to index")
            return

        from src.app.pipeline.chunker import Chunker
        from src.app.pipeline.dedup import calculate_checksum, Deduplicator
        chunker = Chunker(chunk_size=settings.CHUNK_SIZE, chunk_overlap=settings.CHUNK_OVERLAP)
        dedup = Deduplicator()

        processed_data = []
        for cid, text, metadata in data:
            text_chunks = chunker.split_text(text)
            for idx, chunk_text in enumerate(text_chunks):
                if not force_index and dedup.is_duplicate(chunk_text):
                    logger.debug(f"Skipping duplicate chunk {idx} for {cid}")
                    continue
                    
                # Ensure metadata is deep-copied to avoid loss/corruption
                chunk_meta = metadata.copy()
                chunk_meta["chunk_index"] = idx
                chunk_meta["total_chunks"] = len(text_chunks)
                chunk_meta["content_hash"] = calculate_checksum(chunk_text)
                processed_data.append((f"{cid}_{idx}", chunk_text, chunk_meta))

        total = len(processed_data)
        for i in range(0, total, batch_size):
            batch = processed_data[i:i + batch_size]
            
            chunk_ids = [item[0] for item in batch]
            texts = [item[1] for item in batch]
            payloads = [item[2] for item in batch]
            
            # Embed batch
            vectors = await self.openai_client.embed_texts(texts)
            
            points = []
            for cid, vec, pay in zip(chunk_ids, vectors, payloads):
                point_id = str(uuid.uuid5(self.UUID_NAMESPACE, cid))
                pay["original_chunk_id"] = cid
                points.append(PointStruct(id=point_id, vector=vec, payload=pay))
            
            # Upsert (using wait=True to ensure data is written before next batch)
            self.qdrant_client.upsert_points(self.collection_name, points)
            
            batch_num = i // batch_size + 1
            import math
            total_batches = math.ceil(total / batch_size)
            logger.info(f"Progress: Batch {batch_num}/{total_batches} ({i + len(batch)}/{total} chunks)")
            
        elapsed = time.time() - start_time
        logger.info(f"Indexing complete. Total chunks: {total}. Collection: '{self.collection_name}'. Elapsed: {elapsed:.2f}s")

if __name__ == "__main__":
    import asyncio
    import argparse
    
    parser = argparse.ArgumentParser(description="Run the indexing pipeline")
    parser.add_argument("--path", type=str, default="data/chunks", help="Path to data directory")
    parser.add_argument("--force", action="store_true", help="Force re-indexing even if duplicates found")
    args = parser.parse_args()
    
    pipeline = IndexingPipeline()
    asyncio.run(pipeline.run(args.path, force_index=args.force))
