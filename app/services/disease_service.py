from app.pipeline.steps.qdrant_search import search_hpo_mappings
from app.pipeline.steps.merge_layer import merge_phenotypes
from app.pipeline.steps.scoring import score_diseases
from app.pipeline.steps.markdown_gen import generate_differential_diagnosis_markdown
from app.core.logging import get_logger

logger = get_logger("disease_service")

class DiseaseService:
    """
    Business service executing vector matching, phenotype aggregation, scoring, and clinical reporting.
    """
    
    def construct_differential_diagnosis(self, embedded_symptoms: list, original_symptoms: list) -> tuple:
        """
        Runs vector lookup, aggregates clinical phenotypes, ranks disease candidates,
        and generates a formatted differential diagnosis report.
        """
        logger.info("Service: constructing differential diagnosis based on symptom embeddings.")
        matched_results = search_hpo_mappings(embedded_symptoms)
        merged_diseases = merge_phenotypes(matched_results)
        ranked_diseases = score_diseases(merged_diseases)
        markdown_report = generate_differential_diagnosis_markdown(ranked_diseases, original_symptoms)
        
        return markdown_report, ranked_diseases

disease_service = DiseaseService()
