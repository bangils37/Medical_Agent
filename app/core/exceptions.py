class HPOException(Exception):
    """Base exception class for all HPO pipeline errors."""
    def __init__(self, message: str, detail: str = None):
        super().__init__(message)
        self.message = message
        self.detail = detail

class NERError(HPOException):
    """Raised when clinical symptom extraction (NER) fails."""
    pass

class EmbeddingError(HPOException):
    """Raised when generating symptom text embeddings fails."""
    pass

class VectorSearchError(HPOException):
    """Raised when querying the Qdrant vector database fails."""
    pass

class AggregationError(HPOException):
    """Raised during the merge layer of phenotype aggregation."""
    pass

class ScoringError(HPOException):
    """Raised during clinical disease scoring."""
    pass

class MarkdownGenError(HPOException):
    """Raised during Markdown report generation."""
    pass
