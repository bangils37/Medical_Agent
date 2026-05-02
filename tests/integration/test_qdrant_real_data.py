import unittest
import os
from dotenv import load_dotenv
from app.db.qdrant_client import qdrant_manager

class TestQdrantRealData(unittest.TestCase):
    
    @classmethod
    def setUpClass(cls):
        # Load environment configuration
        project_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        load_dotenv(os.path.join(project_dir, ".env"))

    def test_qdrant_query_points(self):
        # Generate a dummy vector of 1024 dimensions
        dummy_vector = [0.0] * 1024
        
        # Query live database
        points = qdrant_manager.search_symptom(dummy_vector, limit=2)
        
        # Verify we got a matching response
        self.assertTrue(len(points) >= 1)
        
        # Verify payload fields match HPO-disease design
        first_point = points[0]
        self.assertTrue(hasattr(first_point, "score"))
        self.assertTrue(hasattr(first_point, "payload"))
        
        payload = first_point.payload
        self.assertIn("hpo_id", payload)
        self.assertIn("hpo_name", payload)
        self.assertIn("disease_id", payload)
        self.assertIn("disease_name", payload)
        
        # Confirm HPO format (starts with HP:)
        self.assertTrue(payload["hpo_id"].startswith("HP:"))

if __name__ == "__main__":
    unittest.main()
