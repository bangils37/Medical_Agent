from app.pipeline.models.embedding_model import embedding_manager
from app.core.logging import get_logger
from app.core.exceptions import EmbeddingError

logger = get_logger("embedding_step")

def embed_symptoms(symptoms: list) -> list:
    """
    Generates embeddings for a list of symptoms.
    
    Args:
        symptoms (list[dict]): List of symptom dicts containing 'symptom' and 'score'.
        
    Returns:
        list[dict]: List of symptoms with added 'vector' key.
    """
    if not symptoms:
        return []
        
    try:
        symptom_texts = [item["symptom"] for item in symptoms]
        logger.info(f"Embedding {len(symptom_texts)} symptoms...")
        
        vectors = embedding_manager.embed_texts(symptom_texts)
        
        embedded_symptoms = []
        for i, item in enumerate(symptoms):
            embedded_symptoms.append({
                "symptom": item["symptom"],
                "score": item["score"],
                "vector": vectors[i]
            })
            
        logger.info("Successfully generated embeddings for all symptoms.")
        return embedded_symptoms
        
    except Exception as e:
        logger.error(f"Failed in symptom embedding step: {e}")
        raise EmbeddingError("Error executing symptom embedding step.", str(e))
