from app.core.logging import get_logger
from app.core.exceptions import AggregationError

logger = get_logger("merge_layer")

def merge_phenotypes(matched_results: list) -> dict:
    """
    Deduplicates HPO-disease mappings by (hpo_id, disease_id) pairs, keeping the 
    highest similarity score in case of duplicates, and groups the mappings by disease_id.
    
    Args:
        matched_results (list[dict]): Raw list of matched symptom-HPO-disease pairs from Qdrant.
        
    Returns:
        dict: A dictionary mapping disease_id to its aggregated metadata and matched symptom list.
    """
    if not matched_results:
        return {}
        
    try:
        logger.info("Starting phenotype merge and deduplication layer...")
        
        # Step 1: Deduplicate by (hpo_id, disease_id)
        deduplicated = {}
        for item in matched_results:
            symptom = item["symptom"]
            similarity_score = item["similarity_score"]
            payload = item["payload"]
            
            hpo_id = payload["hpo_id"]
            disease_id = payload["disease_id"]
            
            key = (hpo_id, disease_id)
            
            if key not in deduplicated:
                deduplicated[key] = item
            else:
                # Keep the match with the higher semantic similarity score
                if similarity_score > deduplicated[key]["similarity_score"]:
                    deduplicated[key] = item
                    
        logger.info(f"Deduplicated raw matches from {len(matched_results)} down to {len(deduplicated)} unique (HPO, Disease) links.")
        
        # Step 2: Group by disease_id
        grouped_diseases = {}
        for key, item in deduplicated.items():
            payload = item["payload"]
            disease_id = payload["disease_id"]
            disease_name = payload["disease_name"]
            
            hpo_id = payload["hpo_id"]
            hpo_name = payload["hpo_name"]
            definition = payload["definition"]
            synonyms = payload["synonyms"]
            frequency_value = payload["frequency_value"]
            
            if disease_id not in grouped_diseases:
                grouped_diseases[disease_id] = {
                    "disease_id": disease_id,
                    "disease_name": disease_name,
                    "matched_symptoms": []
                }
                
            grouped_diseases[disease_id]["matched_symptoms"].append({
                "symptom": item["symptom"],
                "symptom_score": item["symptom_score"],
                "hpo_id": hpo_id,
                "hpo_name": hpo_name,
                "definition": definition,
                "synonyms": synonyms,
                "similarity_score": item["similarity_score"],
                "frequency_value": frequency_value
            })
            
        logger.info(f"Phenotypes successfully aggregated into {len(grouped_diseases)} candidate diseases.")
        return grouped_diseases
        
    except Exception as e:
        logger.error(f"Failed in phenotype merge step: {e}")
        raise AggregationError("Error executing phenotype merge layer.", str(e))
