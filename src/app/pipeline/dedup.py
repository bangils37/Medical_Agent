# src/app/pipeline/dedup.py
import hashlib
import logging

logger = logging.getLogger(__name__)

def calculate_checksum(content: str) -> str:
    """
    Calculates MD5 hash for content-based deduplication.
    """
    return hashlib.md5(content.encode("utf-8")).hexdigest()

class Deduplicator:
    def __init__(self):
        self.seen_hashes = set()

    def is_duplicate(self, content: str) -> bool:
        content_hash = calculate_checksum(content).lower()
        if content_hash in self.seen_hashes:
            return True
        self.seen_hashes.add(content_hash)
        return False
