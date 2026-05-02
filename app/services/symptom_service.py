from app.pipeline.steps.symptom_extraction import extract_symptoms
from app.pipeline.steps.embedding import embed_symptoms
from app.core.logging import get_logger

logger = get_logger("symptom_service")

class SymptomService:
    """
    Business service handling clinical symptom extraction, normalization, and semantic embedding.
    """
    
    def process_text_symptoms(self, text: str, threshold: float = 0.3) -> list:
        """
        Extracts clinical symptoms from a raw description and generates their embeddings.
        """
        logger.info("Service: processing text to retrieve embedded symptoms.")
        ss = extract_symptoms(text, threshold=threshold)
        if not ss:
            return []
        return embed_symptoms(ss)

symptom_service = SymptomService()
