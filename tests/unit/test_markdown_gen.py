import unittest
from app.pipeline.steps.markdown_gen import generate_differential_diagnosis_markdown

class TestMarkdownGen(unittest.TestCase):
    
    def test_markdown_generation(self):
        ranked_diseases = [
            {
                "disease_id": "OMIM:100100",
                "disease_name": "Disease A",
                "raw_score": 1.0,
                "score": 1.1,
                "matched_count": 2,
                "matched_symptoms": [
                    {
                        "symptom": "Fever",
                        "similarity_score": 0.9,
                        "frequency_value": 0.5,
                        "hpo_id": "HP:0001945",
                        "hpo_name": "Fever",
                        "definition": "Elevation of body temp."
                    }
                ]
            }
        ]
        
        extracted_symptoms = [
            {"symptom": "Fever", "score": 0.95}
        ]
        
        report = generate_differential_diagnosis_markdown(ranked_diseases, extracted_symptoms)
        
        # Check headings are present
        self.assertIn("# 🩺 HPO Clinical Differential Diagnosis Report", report)
        self.assertIn("## 🔍 1. Extracted Clinical Symptoms", report)
        self.assertIn("## 📊 2. Ranked Differential Diagnoses", report)
        self.assertIn("## 🧬 3. Symptom to HPO Concept Mapping Details", report)
        
        # Check matching table components
        self.assertIn("Disease A", report)
        self.assertIn("OMIM:100100", report)
        self.assertIn("HP:0001945", report)

if __name__ == "__main__":
    unittest.main()
