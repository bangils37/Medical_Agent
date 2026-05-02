from app.pipeline.models.gliner_model import gliner_manager
from app.core.logging import get_logger
from app.core.exceptions import NERError

logger = get_logger("symptom_extraction")

def extract_symptoms(text: str, threshold: float = 0.3) -> list:
    """
    Extracts, cleans, deduplicates, and filters clinical symptoms from input text using GLiNER.
    
    Args:
        text (str): Raw clinical text input.
        threshold (float): Confidence threshold for GLiNER extraction.
        
    Returns:
        list[dict]: A list of up to 10 unique symptoms with keys 'symptom' and 'score'.
    """
    if not text or not text.strip():
        return []
        
    try:
        raw_entities = gliner_manager.extract_entities(text, threshold=threshold)
        logger.info(f"GLiNER extracted {len(raw_entities)} raw entities.")
        
        # Clean and filter symptoms
        extracted_symptoms = []
        seen_symptoms = set()
        
        # Sort by confidence score descending
        sorted_entities = sorted(raw_entities, key=lambda x: x.get("score", 0), reverse=True)
        
        for ent in sorted_entities:
            label = ent.get("label")
            symptom_text = ent.get("text", "").strip()
            score = ent.get("score", 0.0)
            
            if label != "Symptom" or not symptom_text:
                continue
                
            # Normalize to lowercase for deduplication
            norm_symptom = symptom_text.lower()
            if norm_symptom not in seen_symptoms:
                seen_symptoms.add(norm_symptom)
                extracted_symptoms.append({
                    "symptom": symptom_text,  # Keep original casing
                    "score": float(score)
                })
                
            # Return top 10 symptoms maximum
            if len(extracted_symptoms) >= 10:
                break
                
        logger.info(f"Retained {len(extracted_symptoms)} unique symptom spans.")
        return extracted_symptoms
        
    except Exception as e:
        logger.error(f"Failed in symptom extraction step: {e}")
        raise NERError("Error executing symptom extraction step.", str(e))
