import unittest
from unittest.mock import patch
from app.pipeline.steps.symptom_extraction import extract_symptoms

class TestSymptomExtraction(unittest.TestCase):
    
    @patch('app.pipeline.steps.symptom_extraction.gliner_manager')
    def test_symptom_extraction_success(self, mock_gliner):
        # Mock GLiNER output
        mock_gliner.extract_entities.return_value = [
            {"label": "Symptom", "text": "Fever", "score": 0.95},
            {"label": "Symptom", "text": "seizures", "score": 0.85},
            {"label": "Symptom", "text": "fever", "score": 0.90},  # Duplicate case-insensitive
            {"label": "OtherLabel", "text": "Metformin", "score": 0.99}  # Non-Symptom
        ]
        
        result = extract_symptoms("Some clinical text describing Metformin, fever, and seizures.", threshold=0.3)
        
        # Assertions
        # Should:
        # 1. Keep only label "Symptom"
        # 2. Deduplicate "fever" and "Fever" (case-insensitive deduplication, keeping first/highest)
        # 3. Sort by score descending
        self.assertEqual(len(result), 2)
        self.assertEqual(result[0]["symptom"], "Fever")
        self.assertEqual(result[0]["score"], 0.95)
        self.assertEqual(result[1]["symptom"], "seizures")
        self.assertEqual(result[1]["score"], 0.85)

    def test_empty_input(self):
        result = extract_symptoms("")
        self.assertEqual(result, [])

if __name__ == "__main__":
    unittest.main()
