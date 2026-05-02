import unittest
from app.pipeline.steps.scoring import score_diseases

class TestScoring(unittest.TestCase):
    
    def test_scoring_success(self):
        grouped_diseases = {
            "OMIM:100100": {
                "disease_id": "OMIM:100100",
                "disease_name": "Disease A",
                "matched_symptoms": [
                    {
                        "symptom": "Fever",
                        "similarity_score": 0.9,
                        "frequency_value": 0.5
                    },
                    {
                        "symptom": "Seizures",
                        "similarity_score": 0.8,
                        "frequency_value": 0.8
                    }
                ]
            },
            "OMIM:200200": {
                "disease_id": "OMIM:200200",
                "disease_name": "Disease B",
                "matched_symptoms": [
                    {
                        "symptom": "Fever",
                        "similarity_score": 0.9,
                        "frequency_value": None  # Should fallback to 0.1
                    }
                ]
            }
        }
        
        result = score_diseases(grouped_diseases)
        
        self.assertEqual(len(result), 2)
        
        # Verify sorting (OMIM:100100 should be rank 1 since it has higher score and multiple symptoms)
        self.assertEqual(result[0]["disease_id"], "OMIM:100100")
        
        # Verify OMIM:100100 scores
        # Raw score: (0.9 * 0.5) + (0.8 * 0.8) = 0.45 + 0.64 = 1.09
        # Multi-symptom boost for 2 symptoms: 1.09 * (1.0 + 0.25 * (2 - 1)) = 1.09 * 1.25 = 1.3625
        self.assertAlmostEqual(result[0]["raw_score"], 1.09)
        self.assertAlmostEqual(result[0]["score"], 1.3625)
        
        # Verify OMIM:200200 scores (Fever, frequency fallback 0.1)
        # Raw score: 0.9 * 0.1 = 0.09
        # Boost for 1 symptom: 0.09 * 1.0 = 0.09
        self.assertEqual(result[1]["disease_id"], "OMIM:200200")
        self.assertAlmostEqual(result[1]["raw_score"], 0.09)
        self.assertAlmostEqual(result[1]["score"], 0.09)

    def test_empty_input(self):
        self.assertEqual(score_diseases({}), [])

if __name__ == "__main__":
    unittest.main()
