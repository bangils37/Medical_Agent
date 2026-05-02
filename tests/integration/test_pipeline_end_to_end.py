import unittest
import os
from dotenv import load_dotenv
from app.pipeline.orchestrator import orchestrator

class TestPipelineEndToEnd(unittest.TestCase):
    
    @classmethod
    def setUpClass(cls):
        # Load project environment configuration
        project_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        load_dotenv(os.path.join(project_dir, ".env"))

    def test_end_to_end_pipeline(self):
        # Short clinical text for fast test run
        text = "Patient presents with mild fever and severe sensorineural hearing loss."
        
        markdown_report, structured_data = orchestrator.run(text, confidence_threshold=0.4)
        
        # Basic layout validations
        self.assertIn("# 🩺 HPO Clinical Differential Diagnosis Report", markdown_report)
        self.assertIn("## 🔍 1. Extracted Clinical Symptoms", markdown_report)
        self.assertIn("## 📊 2. Ranked Differential Diagnoses", markdown_report)
        
        # Data validations
        self.assertTrue(len(structured_data["extracted_symptoms"]) >= 1)
        self.assertTrue(structured_data["process_time_ms"] > 0)
        self.assertIn("ranked_diseases", structured_data)

if __name__ == "__main__":
    unittest.main()
