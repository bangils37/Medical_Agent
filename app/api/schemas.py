from pydantic import BaseModel, Field
from typing import List, Optional, Any

class PredictRequest(BaseModel):
    text: str = Field(..., description="Raw clinical text describing the patient's symptoms and history.", min_length=5)
    confidence_threshold: float = Field(0.3, description="GLiNER confidence score threshold for entity extraction (0.0 to 1.0).", ge=0.0, le=1.0)

class SymptomInfo(BaseModel):
    symptom: str = Field(..., description="Original clinical symptom text span.")
    score: float = Field(..., description="GLiNER model NER extraction confidence score.")

class SymptomMatchDetail(BaseModel):
    symptom: str
    symptom_score: float
    hpo_id: str
    hpo_name: str
    definition: Optional[str] = None
    synonyms: List[str] = []
    similarity_score: float
    frequency_value: Optional[float] = None

class DiseaseRankInfo(BaseModel):
    disease_id: str = Field(..., description="Disease identifier (e.g. OMIM or ORPHANET code).")
    disease_name: str = Field(..., description="Name of the disease.")
    raw_score: float = Field(..., description="Raw aggregated score prior to boosting.")
    score: float = Field(..., description="Final boosted score used for ranking.")
    matched_count: int = Field(..., description="Number of distinct HPO terms mapped to this disease.")
    matched_symptoms: List[SymptomMatchDetail] = Field(..., description="Detailed symptom mappings supporting this disease diagnosis.")

class PredictResponse(BaseModel):
    markdown: str = Field(..., description="Beautiful, clinically formatted Markdown differential diagnosis report.")
    ranked_diseases: List[DiseaseRankInfo] = Field(..., description="Ranked differential diagnosis list sorted by relevance score.")
    extracted_symptoms: List[SymptomInfo] = Field(..., description="List of the clinical symptoms extracted by NER.")
    process_time_ms: float = Field(..., description="Overall pipeline execution duration in milliseconds.")
