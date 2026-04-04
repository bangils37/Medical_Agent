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
        # Support multiple separators for more granular splitting
        self.separators = ["\n\n", "\n", ". ", " ", ""]
        logger.info(f"Chunker initialized with size={chunk_size}, overlap={chunk_overlap}")

    def split_text(self, text: str) -> List[str]:
        # Implementation inspired by RecursiveCharacterTextSplitter
        # BUG: This splitting doesn't account for Vietnamese word boundaries well (Vấp ngã 1)
        # We should use something like underthesea or pyvi later.
        chunks = []
        
        # Naive split by space for Vietnamese
        # TODO: Fix this later to use a proper tokenizer
        raw_chunks = text.split("\n\n")
        for chunk in raw_chunks:
            if len(chunk.split()) > self.chunk_size:
                # Naive sub-splitting
                words = chunk.split()
                for i in range(0, len(words), self.chunk_size):
                    chunks.append(" ".join(words[i : i + self.chunk_size]))
            else:
                chunks.append(chunk)
                
        logger.debug(f"Split text into {len(chunks)} chunks using naive space tokenizer")
        return chunks
