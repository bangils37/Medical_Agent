import unittest
import os
from dotenv import load_dotenv
from fastapi.testclient import TestClient

class TestAPI(unittest.TestCase):
    
    @classmethod
    def setUpClass(cls):
        # Load environment configuration
        project_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        load_dotenv(os.path.join(project_dir, ".env"))
        
        # Import app after loading environment
        from app.main import app
        cls.client = TestClient(app)

    def test_health_check(self):
        response = self.client.get("/api/v1/health")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "healthy")
        self.assertIn("qdrant", data["databases"])
        self.assertIn("sqlite", data["databases"])

    def test_predict_endpoint(self):
        payload = {
            "text": "The patient shows clear developmental delay and sensorineural hearing impairment.",
            "confidence_threshold": 0.4
        }
        
        response = self.client.post("/api/v1/predict", json=payload)
        self.assertEqual(response.status_code, 200)
        
        data = response.json()
        self.assertIn("markdown", data)
        self.assertIn("ranked_diseases", data)
        self.assertIn("extracted_symptoms", data)
        self.assertIn("process_time_ms", data)
        
        # Verify schema mapping
        self.assertTrue(len(data["extracted_symptoms"]) >= 1)
        self.assertEqual(data["extracted_symptoms"][0]["symptom"], "developmental delay")

if __name__ == "__main__":
    unittest.main()
