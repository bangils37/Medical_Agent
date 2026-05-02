import threading
from gliner import GLiNER
from app.core.config import settings
from app.core.logging import get_logger
from app.core.exceptions import NERError

logger = get_logger("gliner_model")

class GLiNERModelManager:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(GLiNERModelManager, cls).__new__(cls)
                cls._instance._model = None
        return cls._instance

    def load_model(self):
        if self._model is None:
            with self._lock:
                if self._model is None:
                    try:
                        logger.info(f"Loading GLiNER model: {settings.GLINER_MODEL_NAME}...")
                        self._model = GLiNER.from_pretrained(settings.GLINER_MODEL_NAME)
                        logger.info("GLiNER model loaded successfully.")
                    except Exception as e:
                        logger.error(f"Failed to load GLiNER model: {e}")
                        raise NERError("Could not load GLiNER NER model.", str(e))

    @property
    def model(self) -> GLiNER:
        if self._model is None:
            self.load_model()
        return self._model

    def extract_entities(self, text: str, threshold: float = 0.3) -> list:
        try:
            logger.info("Running GLiNER entity extraction...")
            # Predict entities using GLiNER
            entities = self.model.predict_entities(
                text,
                labels=["Symptom"],
                flat_ner=True,
                threshold=threshold
            )
            return entities
        except Exception as e:
            logger.error(f"Error during GLiNER prediction: {e}")
            raise NERError("Error predicting entities with GLiNER.", str(e))

gliner_manager = GLiNERModelManager()
