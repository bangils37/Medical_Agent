import os
import sqlite3
import json
import concurrent.futures
from app.db.qdrant_client import qdrant_manager
from app.core.config import settings
from app.core.logging import get_logger
from app.core.exceptions import VectorSearchError

logger = get_logger("qdrant_search")

def process_single_symptom(item: dict, db_path: str) -> list:
    """
    Worker function to process a single symptom: queries Qdrant to find HPO mapping
    and queries SQLite to expand into candidate diseases.
    """
    symptom_results = []
    symptom_name = item["symptom"]
    vector = item["vector"]
    symptom_score = item["score"]
    
    # Query Qdrant for top 1 nearest neighbor to map clinical text to HPO ID
    search_results = qdrant_manager.search_symptom(vector, limit=1)
    
    if search_results:
        best_point = search_results[0]
        similarity_score = float(best_point.score)
        payload = best_point.payload
        hpo_id = payload.get("hpo_id")
        hpo_name = payload.get("hpo_name")
        
        logger.info(f"Symptom '{symptom_name}' matched HPO: {hpo_name} ({hpo_id}) with similarity: {similarity_score:.4f}")
        
        # Fetch all disease mappings for this hpo_id from SQLite
        diseases = []
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute(
                "SELECT disease_id, disease_name, definition, synonyms, frequency_value FROM hpo_disease_annotations WHERE hpo_id = ? AND frequency_value >= 0.2;",
                (hpo_id,)
            )
            for row in cursor.fetchall():
                disease_id, disease_name, definition, synonyms_raw, frequency_value = row
                try:
                    synonyms = json.loads(synonyms_raw) if synonyms_raw else []
                except Exception:
                    synonyms = []
                
                diseases.append({
                    "disease_id": disease_id,
                    "disease_name": disease_name,
                    "definition": definition,
                    "synonyms": synonyms,
                    "frequency_value": frequency_value
                })
            conn.close()
        except Exception as db_err:
            logger.error(f"SQLite disease annotation query failed for HPO {hpo_id}: {db_err}")
        
        if diseases:
            logger.info(f"HPO '{hpo_id}' expanded to {len(diseases)} candidate diseases in SQLite.")
            for disease in diseases:
                symptom_results.append({
                    "symptom": symptom_name,
                    "symptom_score": symptom_score,
                    "similarity_score": similarity_score,
                    "payload": {
                        "hpo_id": hpo_id,
                        "hpo_name": hpo_name,
                        "definition": disease["definition"],
                        "synonyms": disease["synonyms"],
                        "disease_id": disease["disease_id"],
                        "disease_name": disease["disease_name"],
                        "frequency_value": disease["frequency_value"]
                    }
                })
        else:
            # Fallback to the single Qdrant point mapping if SQLite search yields nothing
            logger.warning(f"SQLite database lookup returned no diseases for HPO {hpo_id}. Falling back to Qdrant payload.")
            symptom_results.append({
                "symptom": symptom_name,
                "symptom_score": symptom_score,
                "similarity_score": similarity_score,
                "payload": {
                    "hpo_id": hpo_id,
                    "hpo_name": hpo_name,
                    "definition": payload.get("definition"),
                    "synonyms": payload.get("synonyms", []),
                    "disease_id": payload.get("disease_id"),
                    "disease_name": payload.get("disease_name"),
                    "frequency_value": payload.get("frequency_value")
                }
            })
    else:
        logger.warning(f"Symptom '{symptom_name}' yielded no Qdrant vector search results.")
        
    return symptom_results

def search_hpo_mappings(embedded_symptoms: list) -> list:
    """
    Queries Qdrant for the single nearest HPO concept (TOP-1 vector search)
    for each symptom's embedding, then queries the SQLite HPO database 
    to retrieve ALL candidate diseases associated with that HPO term.
    Uses concurrent ThreadPoolExecutor for parallel queries across symptoms.
    
    Args:
        embedded_symptoms (list[dict]): List of symptoms containing 'symptom', 'score', and 'vector'.
        
    Returns:
        list[dict]: List of matched symptom-HPO-disease mapping records with similarity scores.
    """
    if not embedded_symptoms:
        return []
        
    matched_results = []
    
    # Resolve SQLite database path relative to project root
    current_dir = os.path.dirname(os.path.abspath(__file__))
    project_dir = os.path.abspath(os.path.join(current_dir, "..", "..", ".."))
    db_path = os.path.join(project_dir, settings.SQLITE_DB_PATH)
    
    try:
        logger.info(f"Initiating parallel HPO vector mapping and SQLite disease lookup for {len(embedded_symptoms)} symptoms...")
        
        # Parallelize symptom processing using thread pool
        with concurrent.futures.ThreadPoolExecutor(max_workers=len(embedded_symptoms)) as executor:
            # Submit all symptoms to the executor
            futures = [executor.submit(process_single_symptom, item, db_path) for item in embedded_symptoms]
            
            # Gather results as they complete
            for future in concurrent.futures.as_completed(futures):
                symptom_results = future.result()
                matched_results.extend(symptom_results)
                
        logger.info(f"Symptom mapping complete. Generated {len(matched_results)} unique (symptom, HPO, disease) triples.")
        return matched_results
        
    except Exception as e:
        logger.error(f"Failed in Qdrant search and SQLite lookup step: {e}")
        raise VectorSearchError("Error executing Qdrant search and SQLite lookup step.", str(e))


