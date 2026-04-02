# src/app/pipeline/chunker.py
import logging
from typing import List

logger = logging.getLogger(__name__)

class Chunker:
    """
    Initial chunker module.
    Will implement RecursiveCharacterTextSplitter soon.
    """
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        logger.info(f"Chunker initialized with size={chunk_size}, overlap={chunk_overlap}")

    def split_text(self, text: str) -> List[str]:
        # Placeholder for splitting logic
        return [text]
