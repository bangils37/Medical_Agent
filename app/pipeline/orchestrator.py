import time
from app.pipeline.steps.symptom_extraction import extract_symptoms
from app.pipeline.steps.embedding import embed_symptoms
from app.pipeline.steps.qdrant_search import search_hpo_mappings
from app.pipeline.steps.merge_layer import merge_phenotypes
from app.pipeline.steps.scoring import score_diseases
from app.pipeline.steps.markdown_gen import generate_differential_diagnosis_markdown
from app.core.logging import get_logger

logger = get_logger("orchestrator")

class PipelineOrchestrator:
    """
    Main pipeline controller that sequences all 6 steps:
    1. Symptom Extraction (GLiNER)
    2. Symptom Embedding (Qwen3)
    3. Qdrant HPO Search (TOP-1 Vector Search)
    4. Merge Layer (Phenotype Aggregation)
    5. Disease Scoring Layer (Ranked candidates)
    6. Markdown Generation Layer (Polished output report)
    """
    
    def run(self, text: str, confidence_threshold: float = 0.3) -> tuple:
        """
        Executes the HPO clinical retrieval pipeline end-to-end.
        
        Args:
            text (str): Raw clinical case description.
            confidence_threshold (float): GLiNER confidence threshold (default 0.3).
            
        Returns:
            tuple[str, dict]: Formatted markdown report and structured data dictionary.
        """
        logger.info("Starting end-to-end clinical retrieval pipeline run...")
        start_time = time.perf_counter()
        
        # Step 1: Symptom Extraction (GLiNER)
        step_start = time.perf_counter()
        symptoms = extract_symptoms(text, threshold=confidence_threshold)
        logger.info(f"Step 1 (Symptom Extraction) completed in {(time.perf_counter() - step_start)*1000:.2f} ms")
        
        if not symptoms:
            logger.warning("No clinical symptoms extracted from text. Returning empty report.")
            duration_ms = (time.perf_counter() - start_time) * 1000
            empty_markdown = "# 🩺 HPO Clinical Differential Diagnosis Report\n\n**No clinical symptoms could be identified in the text.**"
            return empty_markdown, {
                "ranked_diseases": [],
                "extracted_symptoms": [],
                "process_time_ms": duration_ms
            }
            
        # Step 2: Symptom Embedding (Qwen3)
        step_start = time.perf_counter()
        embedded_symptoms = embed_symptoms(symptoms)
        logger.info(f"Step 2 (Embedding) completed in {(time.perf_counter() - step_start)*1000:.2f} ms")
        
        # Step 3: Qdrant Search (TOP-1 Only)
        step_start = time.perf_counter()
        matched_results = search_hpo_mappings(embedded_symptoms)
        logger.info(f"Step 3 (Qdrant Search) completed in {(time.perf_counter() - step_start)*1000:.2f} ms")
        
        # Step 4: Merge Layer (Phenotype Aggregation)
        step_start = time.perf_counter()
        merged_diseases = merge_phenotypes(matched_results)
        logger.info(f"Step 4 (Merge Layer) completed in {(time.perf_counter() - step_start)*1000:.2f} ms")
        
        # Step 5: Scoring Layer
        step_start = time.perf_counter()
        ranked_diseases = score_diseases(merged_diseases)
        logger.info(f"Step 5 (Scoring Layer) completed in {(time.perf_counter() - step_start)*1000:.2f} ms")
        
        # Step 6: Markdown Generation
        step_start = time.perf_counter()
        markdown_report = generate_differential_diagnosis_markdown(ranked_diseases, symptoms)
        logger.info(f"Step 6 (Markdown Generation) completed in {(time.perf_counter() - step_start)*1000:.2f} ms")
        
        total_duration_ms = (time.perf_counter() - start_time) * 1000
        logger.info(f"End-to-end HPO Pipeline completed successfully in {total_duration_ms:.2f} ms")
        
        structured_data = {
            "ranked_diseases": ranked_diseases,
            "extracted_symptoms": symptoms,
            "process_time_ms": total_duration_ms
        }
        
        return markdown_report, structured_data

orchestrator = PipelineOrchestrator()
