import unittest
from unittest.mock import patch
from app.pipeline.steps.embedding import embed_symptoms

class TestEmbedding(unittest.TestCase):
    
    @patch('app.pipeline.steps.embedding.embedding_manager')
    def test_embedding_success(self, mock_embed_mgr):
        # Mock embedding manager
        mock_embed_mgr.embed_texts.return_value = [
            [0.1, 0.2, 0.3],
            [0.4, 0.5, 0.6]
        ]
        
        symptoms = [
            {"symptom": "Fever", "score": 0.95},
            {"symptom": "Seizures", "score": 0.85}
        ]
        
        result = embed_symptoms(symptoms)
        
        self.assertEqual(len(result), 2)
        self.assertEqual(result[0]["symptom"], "Fever")
        self.assertEqual(result[0]["vector"], [0.1, 0.2, 0.3])
        self.assertEqual(result[1]["symptom"], "Seizures")
        self.assertEqual(result[1]["vector"], [0.4, 0.5, 0.6])

    def test_empty_input(self):
        self.assertEqual(embed_symptoms([]), [])

if __name__ == "__main__":
    unittest.main()
