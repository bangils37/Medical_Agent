import os
import sqlite3
from fastapi import APIRouter, HTTPException, Depends
from app.api.schemas import PredictRequest, PredictResponse
from app.pipeline.orchestrator import orchestrator
from app.db.qdrant_client import qdrant_manager
from app.core.config import settings
from app.core.logging import get_logger

router = APIRouter()
logger = get_logger("routes")

@router.post("/predict", response_model=PredictResponse, summary="Generate Differential Diagnosis", description="Extracts clinical symptoms from clinical descriptions, searches the HPO database using Qdrant vector semantic search, and ranks potential diseases.")
def predict(payload: PredictRequest):
    try:
        logger.info(f"Received predict request with text length {len(payload.text)}")
        markdown_report, structured_data = orchestrator.run(
            text=payload.text,
            confidence_threshold=payload.confidence_threshold
        )
        
        return PredictResponse(
            markdown=markdown_report,
            ranked_diseases=structured_data["ranked_diseases"],
            extracted_symptoms=structured_data["extracted_symptoms"],
            process_time_ms=structured_data["process_time_ms"]
        )
    except Exception as e:
        logger.error(f"Error during prediction pipeline execution: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"An error occurred while executing the diagnosis pipeline: {str(e)}"
        )

@router.get("/health", summary="Service Health Status", description="Returns detailed health metrics about neural models and connected databases.")
def health_check():
    health_status = {
        "status": "healthy",
        "databases": {
            "qdrant": "disconnected",
            "sqlite": "not found"
        }
    }
    
    # 1. Check Qdrant Connection
    try:
        collections = qdrant_manager.client.get_collections()
        col_names = [c.name for c in collections.collections]
        if settings.QDRANT_COLLECTION_NAME in col_names:
            health_status["databases"]["qdrant"] = "connected (GREEN)"
        else:
            health_status["databases"]["qdrant"] = "connected (Collection missing)"
            health_status["status"] = "degraded"
    except Exception as e:
        logger.error(f"Health Check: Qdrant unreachable: {e}")
        health_status["databases"]["qdrant"] = f"unreachable: {str(e)}"
        health_status["status"] = "unhealthy"
        
    # 2. Check SQLite DB Local existence
    project_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    db_path = os.path.join(project_dir, settings.SQLITE_DB_PATH)
    if os.path.exists(db_path):
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM hpo_disease_annotations;")
            rows = cursor.fetchone()[0]
            health_status["databases"]["sqlite"] = f"found (annotations count: {rows})"
            conn.close()
        except Exception as e:
            health_status["databases"]["sqlite"] = f"corrupted: {str(e)}"
            health_status["status"] = "degraded"
    else:
        health_status["databases"]["sqlite"] = "missing"
        health_status["status"] = "degraded"
        
    if health_status["status"] == "unhealthy":
        raise HTTPException(status_code=503, detail=health_status)
        
    return health_status
