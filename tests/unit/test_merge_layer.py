import unittest
from app.pipeline.steps.merge_layer import merge_phenotypes

class TestMergeLayer(unittest.TestCase):
    
    def test_merge_success(self):
        matched_results = [
            {
                "symptom": "Fever",
                "symptom_score": 0.9,
                "similarity_score": 0.8,
                "payload": {
                    "hpo_id": "HP:0001945",
                    "hpo_name": "Fever",
                    "definition": "Definition 1",
                    "synonyms": [],
                    "disease_id": "OMIM:209950",
                    "disease_name": "Disease 1",
                    "frequency_value": 0.1
                }
            },
            {
                "symptom": "High fever",
                "symptom_score": 0.85,
                "similarity_score": 0.9,  # Higher similarity score
                "payload": {
                    "hpo_id": "HP:0001945",  # Same HPO & Disease => Duplicate
                    "hpo_name": "Fever",
                    "definition": "Definition 1",
                    "synonyms": [],
                    "disease_id": "OMIM:209950",
                    "disease_name": "Disease 1",
                    "frequency_value": 0.1
                }
            },
            {
                "symptom": "seizures",
                "symptom_score": 0.95,
                "similarity_score": 0.85,
                "payload": {
                    "hpo_id": "HP:0001250",
                    "hpo_name": "Seizures",
                    "definition": "Definition 2",
                    "synonyms": [],
                    "disease_id": "OMIM:209950",  # Same disease, different HPO
                    "disease_name": "Disease 1",
                    "frequency_value": 0.8
                }
            }
        ]
        
        result = merge_phenotypes(matched_results)
        
        # Check that OMIM:209950 is the only disease
        self.assertEqual(len(result), 1)
        self.assertIn("OMIM:209950", result)
        
        matched_symptoms = result["OMIM:209950"]["matched_symptoms"]
        # Should have 2 elements (the duplicate Fever was removed, keeping "High fever" with 0.9 similarity)
        self.assertEqual(len(matched_symptoms), 2)
        
        # Verify the Fever match kept the one with higher similarity score (0.9 vs 0.8)
        fever_match = [m for m in matched_symptoms if m["hpo_id"] == "HP:0001945"][0]
        self.assertEqual(fever_match["symptom"], "High fever")
        self.assertEqual(fever_match["similarity_score"], 0.9)

    def test_empty_input(self):
        self.assertEqual(merge_phenotypes([]), {})

if __name__ == "__main__":
    unittest.main()
