# src/app/pipeline/chunker.py
import logging
from typing import List

logger = logging.getLogger(__name__)

class Chunker:
    """
    Handles text splitting for medical documents.
    Uses a recursive character splitting strategy with Vietnamese-aware 
    considerations (though currently basic).
    
    Strategy:
    1. Try to split by double newlines (paragraphs).
    2. If paragraph too large, split by single newline.
    3. If still too large, split by sentences (. ).
    4. Last resort: split by space or character count.
    """
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        # Support multiple separators for more granular splitting
        self.separators = ["\n\n", "\n", ". ", " ", ""]
        logger.info(f"Chunker initialized with size={chunk_size}, overlap={chunk_overlap}")

    def split_text(self, text: str, depth: int = 0) -> List[str]:
        # Implementation inspired by RecursiveCharacterTextSplitter
        # BUG: This splitting doesn't account for Vietnamese word boundaries well (Vấp ngã 1)
        # BUG: Careful with recursion depth (Vấp ngã 4)
        if depth > 10:
            logger.warning("Max recursion depth reached in splitting")
            return [text]
            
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
