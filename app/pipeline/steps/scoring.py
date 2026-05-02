from app.core.logging import get_logger
from app.core.exceptions import ScoringError

logger = get_logger("scoring")

def score_diseases(grouped_diseases: dict) -> list:
    """
    Computes clinical relevance score for each disease candidate using the formula:
    score = sum(frequency_value * similarity_score)
    with a multi-symptom boost.
    
    Args:
        grouped_diseases (dict): Aggregated dictionary of diseases and their matched symptoms.
        
    Returns:
        list[dict]: A sorted list of ranked disease candidates.
    """
    if not grouped_diseases:
        return []
        
    try:
        logger.info("Computing disease relevance scores...")
        ranked_diseases = []
        
        for disease_id, info in grouped_diseases.items():
            raw_score = 0.0
            matched_symptoms = info["matched_symptoms"]
            
            for sym_match in matched_symptoms:
                sim_score = sym_match["similarity_score"]
                freq_val = sym_match["frequency_value"]
                
                # Fallback to 0.1 if frequency_value is missing or None
                if freq_val is None:
                    freq_val = 0.1
                else:
                    freq_val = float(freq_val)
                    
                raw_score += freq_val * sim_score
                
            # Apply clinical multi-symptom boost:
            # 1 match = multiplier 1.0
            # 2 matches = multiplier 1.25 (25% boost)
            # 3 matches = multiplier 1.50 (50% boost)
            matched_count = len(matched_symptoms)
            boost_multiplier = 1.0 + 0.25 * (matched_count - 1)
            final_score = raw_score * boost_multiplier
            
            ranked_diseases.append({
                "disease_id": disease_id,
                "disease_name": info["disease_name"],
                "raw_score": float(raw_score),
                "score": float(final_score),  # Final boosted score for ranking
                "matched_count": matched_count,
                "matched_symptoms": matched_symptoms
            })
            
        # Sort by final boosted score descending, secondary sort on matched count
        ranked_diseases.sort(key=lambda x: (x["score"], x["matched_count"]), reverse=True)
        
        logger.info(f"Scored and ranked {len(ranked_diseases)} disease candidates.")
        return ranked_diseases
        
    except Exception as e:
        logger.error(f"Failed in disease scoring step: {e}")
        raise ScoringError("Error executing disease scoring step.", str(e))
