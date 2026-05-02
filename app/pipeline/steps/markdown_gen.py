from app.core.logging import get_logger
from app.core.exceptions import MarkdownGenError

logger = get_logger("markdown_gen")

def generate_differential_diagnosis_markdown(ranked_diseases: list, extracted_symptoms: list) -> str:
    """
    Generates a structured clinical report in Markdown format based on the ranked diseases
    and extracted clinical symptoms.
    
    Args:
        ranked_diseases (list[dict]): Scored and ranked disease candidates.
        extracted_symptoms (list[dict]): List of symptoms extracted from the raw clinical case.
        
    Returns:
        str: Polished Markdown report.
    """
    try:
        logger.info("Generating final clinical Markdown report...")
        
        lines = []
        lines.append("# 🩺 HPO Clinical Differential Diagnosis Report")
        lines.append("")
        
        # Section 1: Extracted Symptoms summary
        lines.append("## 🔍 1. Extracted Clinical Symptoms")
        lines.append("The following clinical findings were extracted from the clinical case description:")
        lines.append("")
        if not extracted_symptoms:
            lines.append("*No clinical symptoms were extracted.*")
        else:
            lines.append("| Extracted Symptom Span | NER Confidence |")
            lines.append("| :--- | :--- |")
            for item in extracted_symptoms:
                lines.append(f"| **{item['symptom']}** | {item['score']:.4f} |")
        lines.append("")
        
        # Section 2: Ranked Differential Diagnoses
        lines.append("## 📊 2. Ranked Differential Diagnoses")
        lines.append("The relevance score is computed as $\\sum (\\text{frequency\\_value} \\times \\text{semantic\\_similarity})$ boosted by multi-symptom matches:")
        lines.append("")
        
        top_diseases = ranked_diseases[:15]  # Show top 15 candidates in table
        if not top_diseases:
            lines.append("*No matching disease diagnoses could be established from the symptoms.*")
        else:
            lines.append("| Rank | Disease Name | Disease ID | Matching Symptoms | Clinical Relevance Score |")
            lines.append("| :---: | :--- | :--- | :---: | :--- |")
            for idx, dis in enumerate(top_diseases):
                # Format symptom list matched
                matched_str = ", ".join([f"**{sym['symptom']}**" for sym in dis["matched_symptoms"]])
                lines.append(f"| {idx+1} | {dis['disease_name']} | `{dis['disease_id']}` | {dis['matched_count']} ({matched_str}) | **{dis['score']:.4f}** |")
        lines.append("")
        
        # Section 3: Semantic Phenotype Mapping Details
        lines.append("## 🧬 3. Symptom to HPO Concept Mapping Details")
        lines.append("Details of the semantic alignment between clinical terms and the Human Phenotype Ontology (HPO) database:")
        lines.append("")
        
        # Gather all unique symptom-to-HPO mappings across the diseases
        seen_mappings = set()
        mapping_details = []
        for dis in ranked_diseases:
            for sym in dis["matched_symptoms"]:
                map_key = (sym["symptom"].lower(), sym["hpo_id"])
                if map_key not in seen_mappings:
                    seen_mappings.add(map_key)
                    mapping_details.append(sym)
                    
        if not mapping_details:
            lines.append("*No semantic mappings recorded.*")
        else:
            lines.append("| Clinical Term | Mapped HPO Term | HPO ID | Semantic Similarity | Annotation Frequency |")
            lines.append("| :--- | :--- | :--- | :---: | :---: |")
            for m in mapping_details:
                freq_val = m['frequency_value']
                freq_str = f"{freq_val:.4f}" if freq_val is not None else "0.1000 (Default)"
                lines.append(f"| **{m['symptom']}** | {m['hpo_name']} | `{m['hpo_id']}` | {m['similarity_score']:.4f} | {freq_str} |")
        lines.append("")
        
        # Section 4: Clinical Reasoning & Explanations for Top 3 candidates
        lines.append("## 🧠 4. Clinical Reasoning & Explanations")
        lines.append("Detailed analysis of the top candidate chẩn đoán:")
        lines.append("")
        
        reasoning_diseases = ranked_diseases[:3]
        if not reasoning_diseases:
            lines.append("*No clinical reasoning can be provided as no candidates were identified.*")
        else:
            for idx, dis in enumerate(reasoning_diseases):
                lines.append(f"### {idx+1}. {dis['disease_name']} (`{dis['disease_id']}`)")
                lines.append(f"- **Final Clinical Score**: **{dis['score']:.4f}** (Raw Score: {dis['raw_score']:.4f})")
                lines.append(f"- **Matching Phenotypes count**: {dis['matched_count']} symptom(s)")
                lines.append("- **Supporting Evidence Mapping**:")
                for sym in dis["matched_symptoms"]:
                    freq_val = sym['frequency_value']
                    freq_str = f"{freq_val:.4f}" if freq_val is not None else "0.1000 (Default)"
                    lines.append(f"  - **{sym['symptom']}** aligned to **{sym['hpo_name']}** (`{sym['hpo_id']}`) with cosine similarity **{sym['similarity_score']:.4f}** and HPO frequency coefficient **{freq_str}**.")
                    if sym.get("definition"):
                        lines.append(f"    *HPO Concept Definition: {sym['definition']}*")
                lines.append("")
                
        lines.append("---")
        lines.append("*Report generated by HPO Clinical Retrieval Service pipeline.*")
        
        logger.info("Markdown report generation completed.")
        return "\n".join(lines)
        
    except Exception as e:
        logger.error(f"Failed in Markdown report generation step: {e}")
        raise MarkdownGenError("Error executing Markdown generation step.", str(e))
