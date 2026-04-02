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
        # Using a simple list of separators for now
        self.separators = ["\n\n", "\n", " ", ""]
        logger.info(f"Chunker initialized with size={chunk_size}, overlap={chunk_overlap}")

    def split_text(self, text: str) -> List[str]:
        # Implementation inspired by RecursiveCharacterTextSplitter
        # TODO: integrate langchain splitters later for better performance
        chunks = []
        current_text = text
        
        # Simple splitting logic for base implementation
        for sep in self.separators:
            if not sep:
                # Fallback to character splitting
                chunks.extend([current_text[i:i+self.chunk_size] for i in range(0, len(current_text), self.chunk_size)])
                break
            
            parts = current_text.split(sep)
            # This is very naive, just to show progress
            if len(parts) > 1:
                chunks = parts
                break
                
        logger.debug(f"Split text into {len(chunks)} chunks")
        return chunks
