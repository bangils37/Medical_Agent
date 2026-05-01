"""
Test Result Manager for handling test result persistence and formatting.
"""

import json
import os
from typing import Dict, List, Any
from datetime import datetime


class TestResultManager:
    """Manages test result storage and retrieval"""
    
    def save_results(self, results: List[Dict[str, Any]], filepath: str) -> str:
        """
        Save test results to a JSON file.
        
        Args:
            results: List of test result dictionaries
            filepath: Path to save the results file
            
        Returns:
            The filepath where results were saved
        """
        # Ensure directory exists
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        
        # Add metadata
        output_data = {
            "metadata": {
                "generated_at": datetime.now().isoformat(),
                "total_tests": len(results),
                "successful_tests": sum(1 for r in results if r.get("success", False)),
                "failed_tests": sum(1 for r in results if not r.get("success", False)),
                "version": "1.0.0"
            },
            "results": results
        }
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, ensure_ascii=False, indent=2, default=str)
        
        print(f"Test results saved to {filepath}")
        return filepath
    
    def load_results(self, filepath: str) -> Dict[str, Any]:
        """
        Load test results from a JSON file.
        
        Args:
            filepath: Path to the results file
            
        Returns:
            Dictionary containing metadata and results
        """
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def calculate_summary(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Calculate summary statistics from test results.
        
        Args:
            results: List of test result dictionaries
            
        Returns:
            Dictionary containing summary statistics
        """
        total = len(results)
        successful = sum(1 for r in results if r.get("success", False))
        failed = total - successful
        success_rate = (successful / total * 100) if total > 0 else 0
        
        # Calculate execution time statistics
        execution_times = [r.get("execution_time", 0) for r in results]
        total_time = sum(execution_times)
        avg_time = total_time / total if total > 0 else 0
        
        # Group by agent
        agent_stats = {}
        for result in results:
            agent = result.get("agent", "Unknown")
            if agent not in agent_stats:
                agent_stats[agent] = {"total": 0, "successful": 0, "failed": 0}
            
            agent_stats[agent]["total"] += 1
            if result.get("success", False):
                agent_stats[agent]["successful"] += 1
            else:
                agent_stats[agent]["failed"] += 1
        
        return {
            "total_tests": total,
            "successful_tests": successful,
            "failed_tests": failed,
            "success_rate": success_rate,
            "total_execution_time": total_time,
            "average_execution_time": avg_time,
            "agent_statistics": agent_stats
        }
