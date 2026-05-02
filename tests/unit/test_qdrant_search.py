import unittest
from unittest.mock import patch, MagicMock
from app.pipeline.steps.qdrant_search import search_hpo_mappings

class TestQdrantSearch(unittest.TestCase):
    
    @patch('app.pipeline.steps.qdrant_search.sqlite3')
    @patch('app.pipeline.steps.qdrant_search.qdrant_manager')
    def test_qdrant_search_success(self, mock_qdrant_mgr, mock_sqlite):
        # Create a mock search result point
        mock_point = MagicMock()
        mock_point.score = 0.95
        mock_point.payload = {
            "hpo_id": "HP:0001945",
            "hpo_name": "Fever",
            "definition": "Elevation of body temperature.",
            "synonyms": ["Pyrexia"],
            "disease_id": "OMIM:209950",
            "disease_name": "Immunodeficiency 27A, mycobacteriosis, AR",
            "frequency_value": 0.8
        }
        
        mock_qdrant_mgr.search_symptom.return_value = [mock_point]
        
        # Mock sqlite connection, cursor and return values to isolate database
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_sqlite.connect.return_value = mock_conn
        mock_conn.cursor.return_value = mock_cursor
        mock_cursor.fetchall.return_value = [
            ("OMIM:209950", "Immunodeficiency 27A, mycobacteriosis, AR", "Elevation of body temperature.", '["Pyrexia"]', 0.8)
        ]
        
        symptoms = [{
            "symptom": "Fever",
            "score": 0.9,
            "vector": [0.1, 0.2]
        }]
        
        result = search_hpo_mappings(symptoms)
        
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["symptom"], "Fever")
        self.assertEqual(result[0]["similarity_score"], 0.95)
        self.assertEqual(result[0]["payload"]["hpo_id"], "HP:0001945")
        self.assertEqual(result[0]["payload"]["disease_id"], "OMIM:209950")
        self.assertEqual(result[0]["payload"]["disease_name"], "Immunodeficiency 27A, mycobacteriosis, AR")


    def test_empty_input(self):
        self.assertEqual(search_hpo_mappings([]), [])

if __name__ == "__main__":
    unittest.main()
