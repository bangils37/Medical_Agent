import threading
import torch
from sentence_transformers import SentenceTransformer
from app.core.config import settings
from app.core.logging import get_logger
from app.core.exceptions import EmbeddingError

logger = get_logger("embedding_model")

class EmbeddingModelManager:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(EmbeddingModelManager, cls).__new__(cls)
                cls._instance._model = None
        return cls._instance

    def load_model(self):
        if self._model is None:
            with self._lock:
                if self._model is None:
                    try:
                        logger.info(f"Loading embedding model '{settings.EMBEDDING_MODEL_NAME}' on CPU...")
                        # Optimize CPU threading for sentence-transformers
                        torch.set_num_threads(4)
                        self._model = SentenceTransformer(
                            settings.EMBEDDING_MODEL_NAME,
                            model_kwargs={"torch_dtype": torch.bfloat16},
                            device="cpu"
                        )
                        logger.info("Embedding model loaded successfully.")
                    except Exception as e:
                        logger.error(f"Failed to load embedding model: {e}")
                        raise EmbeddingError("Could not load embedding model.", str(e))

    @property
    def model(self) -> SentenceTransformer:
        if self._model is None:
            self.load_model()
        return self._model

    def embed_texts(self, texts: list[str]) -> list:
        if not texts:
            return []
        try:
            logger.info(f"Generating embeddings for {len(texts)} texts...")
            embeddings = self.model.encode(texts, prompt_name="query", show_progress_bar=False)
            # Convert NumPy float32 elements to standard float representation
            return [list(map(float, emb)) for emb in embeddings]
        except Exception as e:
            logger.error(f"Error during embedding generation: {e}")
            raise EmbeddingError("Error generating text embeddings.", str(e))

embedding_manager = EmbeddingModelManager()
