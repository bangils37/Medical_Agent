#!/usr/bin/env python
from pathlib import Path
import requests
import yaml
import json
import os
import time
import uuid
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, date

class DateTimeEncoder(json.JSONEncoder):
    """Custom JSON encoder that handles datetime and date objects."""
    def default(self, obj):
        if isinstance(obj, (datetime, date)):
            return obj.isoformat()
        return super().default(obj)

# Configuration
API_BASE_URL = "http://localhost:8000"  # Adjust if your server runs on a different host/port
API_ENDPOINT = "/chat"  # Endpoint as specified in the requirements
MAX_CONCURRENT_TESTS = 2  # Limit concurrent tests to avoid overwhelming the server
RESULTS_FILE = os.path.join(os.path.dirname(__file__), "..", "reports", "integration", "integration_test_results.json")
HTML_REPORT_FILE = os.path.join(os.path.dirname(__file__), "..", "reports", "integration", "JINI_INTEGRATION_TEST_RESULTS.html")
def ensure_file(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch(exist_ok=True)

ensure_file(Path(RESULTS_FILE))
ensure_file(Path(HTML_REPORT_FILE))

def load_test_plan(yaml_file):
    """Load the test plan from YAML file."""
    with open(yaml_file, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)

def create_session():
    """Create a new session for testing."""
    response = requests.post(f"{API_BASE_URL}/session")
    if response.status_code == 200:
        return response.json().get("session_id")
    raise Exception(f"Failed to create session: {response.status_code}, {response.text}")

def execute_test(test_case, agent_name, session_id):
    """Execute a single test case against the backend API."""
    test_id = test_case["id"]
    question = test_case["question"]
    inputs = test_case.get("inputs", {})
    
    # Get expected tools information if available
    expected_tools = test_case.get("expected_tools", [])
    
    # Get the message content from inputs
    message = inputs.get("message", {"text": "Test message"})
    
    # Make sure message has the required 'type' field - API requires this
    if isinstance(message, dict) and "type" not in message:
        message["type"] = "text"  # Default type is text
    
    # Add trace_id for tracking
    trace_id = str(uuid.uuid4())
    
    # Set up complete request payload based on the API structure observed in the logs
    payload = {
        "session_id": session_id,
        "app_user_id": inputs.get("app_user_id", "test_user"),
        "medical_id": inputs.get("medical_id", None),
        "messages": [
            {"role": "user", "content": message}
        ],
        "content_type": "text",
        "stream": False,
        "trace_id": trace_id,
        "latitude": inputs.get("latitude", None),
        "longitude": inputs.get("longitude", None)
    }
    
    # Log the test being executed
    print(f"Executing test {test_id} for {agent_name}: {question}")
    
    # Record start time
    start_time = time.time()
    
    try:
        # Make the request to the API with Basic Auth
        response = requests.post(
            f"{API_BASE_URL}{API_ENDPOINT}", 
            json=payload,
            auth=("admin", "password")  # Basic authentication as specified in requirements
        )
        
        # Calculate execution time
        execution_time = time.time() - start_time
        
        # Process the response
        if response.status_code == 200:
            try:
                response_data = response.json()
                success = True
            except json.JSONDecodeError:
                response_data = {"raw_text": response.text}
                success = True
        else:
            response_data = {
                "error": f"HTTP Error {response.status_code}",
                "detail": response.text
            }
            success = False
            
        # Prepare result data
        result = {
            "test_id": test_id,
            "agent": agent_name,
            "question": question,
            "inputs": inputs,
            "expected_tools": expected_tools,
            "trace_id": trace_id,
            "success": success,
            "status_code": response.status_code,
            "execution_time": execution_time,
            "response": response_data,
            "timestamp": datetime.now().isoformat()
        }
        
        # Give the server a small breather between requests
        time.sleep(1)
        
        return result
    
    except Exception as e:
        # Handle request exceptions
        error_result = {
            "test_id": test_id,
            "agent": agent_name,
            "question": question,
            "inputs": inputs,
            "expected_tools": expected_tools,
            "trace_id": trace_id,
            "success": False,
            "error": str(e),
            "execution_time": time.time() - start_time,
            "timestamp": datetime.now().isoformat()
        }
        
        # Give the server a small breather between requests
        time.sleep(1)
        
        return error_result

def run_tests(test_plan, agent_filter=None):
    """Run all tests from the test plan."""
    results = []
    
    try:
        session_id = create_session()
        print(f"Created test session: {session_id}")
    except Exception as e:
        print(f"Error creating session: {e}")
        # Fallback to a generated session ID if session creation fails
        session_id = str(uuid.uuid4())
        print(f"Using fallback session ID: {session_id}")
    
    # Filter agents if specified
    if agent_filter:
        agent_list = [a.strip() for a in agent_filter.split(',')]
        filtered_plan = [agent_data for agent_data in test_plan if agent_data["agent"] in agent_list]
        print(f"Filtered test plan to include only: {', '.join(agent_list)}")
        if not filtered_plan:
            print(f"Warning: No agents matched the filter criteria: {agent_filter}")
            return []
        test_plan = filtered_plan
    
    # Process tests one agent at a time to avoid overloading the server
    for agent_data in test_plan:
        agent_name = agent_data["agent"]
        agent_tests = agent_data["tests"]
        
        print(f"\nProcessing tests for {agent_name} ({len(agent_tests)} tests)...")
        
        # Use ThreadPoolExecutor with limited concurrency
        with ThreadPoolExecutor(max_workers=MAX_CONCURRENT_TESTS) as executor:
            futures = []
            
            # Submit all tests for this agent to the executor
            for test_case in agent_tests:
                futures.append(
                    executor.submit(execute_test, test_case, agent_name, session_id)
                )
            
            # Collect results as they complete
            for future in futures:
                try:
                    result = future.result()
                    results.append(result)
                    
                    # Print a summary of the result
                    status = "✅ PASSED" if result["success"] else "❌ FAILED"
                    print(f"  {result['test_id']}: {status} ({result['execution_time']:.2f}s)")
                except Exception as e:
                    print(f"  Error executing test: {e}")
        
        # Give the server a break between agent test batches
        print(f"Completed tests for {agent_name}")
        time.sleep(2)
    
    return results

def save_results(results):
    """Save test results to a JSON file."""
    with open(RESULTS_FILE, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2, cls=DateTimeEncoder)
    print(f"Test results saved to {RESULTS_FILE}")

def generate_html_report(results):
    """Generate an HTML report from the test results."""
    html_content = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Jini AI Agent Backend Test Results</title>
    <style>
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            line-height: 1.6;
            color: #333;
            margin: 0;
            padding: 20px;
            background-color: #f5f5f5;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
            background-color: white;
            border-radius: 8px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            padding: 20px;
        }
        h1 {
            color: #2c3e50;
            text-align: center;
            margin-bottom: 30px;
            border-bottom: 2px solid #3498db;
            padding-bottom: 10px;
        }
        .summary {
            display: flex;
            justify-content: space-around;
            margin-bottom: 30px;
            background-color: #f8f9fa;
            padding: 15px;
            border-radius: 8px;
        }
        .summary-item {
            text-align: center;
        }
        .summary-item .value {
            font-size: 2em;
            font-weight: bold;
        }
        .success-count { color: #27ae60; }
        .failed-count { color: #e74c3c; }
        .total-count { color: #3498db; }
        .execution-time { color: #f39c12; }
        
        .test-categories {
            margin-bottom: 20px;
        }
        .category-header {
            background-color: #3498db;
            color: white;
            padding: 10px 15px;
            border-radius: 5px;
            margin-top: 20px;
            cursor: pointer;
            display: flex;
            justify-content: space-between;
        }
        .category-header h2 {
            margin: 0;
            font-size: 1.2em;
        }
        .category-stats {
            font-size: 0.9em;
        }
        .test-case {
            border: 1px solid #ddd;
            border-radius: 5px;
            margin-bottom: 15px;
            overflow: hidden;
        }
        .test-header {
            display: flex;
            justify-content: space-between;
            padding: 10px 15px;
            background-color: #f8f9fa;
            cursor: pointer;
        }
        .test-success { border-left: 5px solid #27ae60; }
        .test-failed { border-left: 5px solid #e74c3c; }
        .test-id {
            font-weight: bold;
            color: #7f8c8d;
        }
        .test-status {
            font-weight: bold;
        }
        .status-success { color: #27ae60; }
        .status-failed { color: #e74c3c; }
        .test-details {
            padding: 15px;
            display: none; /* Hidden by default */
        }
        .detail-row {
            margin-bottom: 10px;
        }
        .detail-label {
            font-weight: bold;
            color: #7f8c8d;
        }
        .code-block {
            background-color: #f8f9fa;
            border: 1px solid #ddd;
            border-radius: 4px;
            padding: 10px;
            font-family: monospace;
            white-space: pre-wrap;
            overflow-x: auto;
            margin-top: 5px;
        }
        .response-container {
            margin-top: 15px;
        }
        .timestamp {
            color: #7f8c8d;
            font-size: 0.9em;
            text-align: right;
            margin-top: 10px;
        }
        .toggle-all-btn {
            margin: 20px 0;
            padding: 10px 15px;
            background-color: #3498db;
            color: white;
            border: none;
            border-radius: 5px;
            cursor: pointer;
            font-size: 1em;
        }
        .toggle-all-btn:hover {
            background-color: #2980b9;
        }
        .execution-metrics {
            margin-bottom: 15px;
            color: #7f8c8d;
            font-size: 0.9em;
        }
        
        /* Responsive design */
        @media (max-width: 768px) {
            .summary {
                flex-direction: column;
            }
            .summary-item {
                margin-bottom: 15px;
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>Jini AI Agent Backend Test Results</h1>
        
        <div class="summary">
"""
    
    # Calculate summary metrics
    total_tests = len(results)
    successful_tests = sum(1 for r in results if r["success"])
    failed_tests = total_tests - successful_tests
    total_time = sum(r["execution_time"] for r in results)
    success_rate = (successful_tests / total_tests) * 100 if total_tests > 0 else 0
    
    # Add summary metrics to HTML
    html_content += f"""
            <div class="summary-item">
                <div class="label">Total Tests</div>
                <div class="value total-count">{total_tests}</div>
            </div>
            <div class="summary-item">
                <div class="label">Successful</div>
                <div class="value success-count">{successful_tests}</div>
            </div>
            <div class="summary-item">
                <div class="label">Failed</div>
                <div class="value failed-count">{failed_tests}</div>
            </div>
            <div class="summary-item">
                <div class="label">Success Rate</div>
                <div class="value">{success_rate:.1f}%</div>
            </div>
            <div class="summary-item">
                <div class="label">Total Execution Time</div>
                <div class="value execution-time">{total_time:.2f}s</div>
            </div>
        </div>
        
        <button class="toggle-all-btn" id="toggleAllBtn">Expand All Test Details</button>
        
        <div class="test-categories">
"""
    
    # Group results by agent
    agent_results = {}
    for result in results:
        agent = result["agent"]
        if agent not in agent_results:
            agent_results[agent] = []
        agent_results[agent].append(result)
    
    # Generate HTML for each agent and its test cases
    for agent, tests in agent_results.items():
        agent_success = sum(1 for t in tests if t["success"])
        agent_total = len(tests)
        
        html_content += f"""
            <div class="agent-category">
                <div class="category-header" onclick="toggleCategory(this)">
                    <h2>{agent}</h2>
                    <span class="category-stats">{agent_success}/{agent_total} passed</span>
                </div>
                <div class="category-tests" style="display: none;">
"""
        
        # Generate HTML for each test case
        for test in tests:
            status_class = "test-success" if test["success"] else "test-failed"
            status_text = "Success" if test["success"] else "Failed"
            status_class_text = "status-success" if test["success"] else "status-failed"
            
            html_content += f"""
                    <div class="test-case {status_class}">
                        <div class="test-header" onclick="toggleTest(this)">
                            <span class="test-id">{test["test_id"]}</span>
                            <span class="test-status {status_class_text}">{status_text}</span>
                        </div>
                        <div class="test-details">
                            <div class="detail-row">
                                <span class="detail-label">Question:</span>
                                <div>{test["question"]}</div>
                            </div>
                            <div class="detail-row">
                                <span class="detail-label">Input:</span>
                                <div class="code-block">{json.dumps(test["inputs"], ensure_ascii=False, indent=2, cls=DateTimeEncoder)}</div>
                            </div>
                            <div class="detail-row">
                                <span class="detail-label">Expected Tool Calls:</span>
                                <div class="code-block">{json.dumps(test["expected_tools"], ensure_ascii=False, indent=2, cls=DateTimeEncoder)}</div>
                            </div>
                            <div class="execution-metrics">
                                <div>Execution Time: {test["execution_time"]:.2f}s</div>
                                <div>Trace ID: {test["trace_id"]}</div>
                            </div>
"""
            
            # Add response or error information
            if test["success"]:
                html_content += f"""
                            <div class="response-container">
                                <span class="detail-label">Response:</span>
                                <div class="code-block">{json.dumps(test["response"], ensure_ascii=False, indent=2, cls=DateTimeEncoder)}</div>
                            </div>
"""
            else:
                html_content += f"""
                            <div class="response-container">
                                <span class="detail-label">Error:</span>
                                <div class="code-block">{test.get("error", json.dumps(test.get("response", {}), ensure_ascii=False, indent=2, cls=DateTimeEncoder))}</div>
                            </div>
"""
            
            html_content += f"""
                            <div class="timestamp">Executed: {test["timestamp"]}</div>
                        </div>
                    </div>
"""
        
        html_content += """
                </div>
            </div>
"""
    
    # Close the HTML document and add JavaScript for interactivity
    html_content += """
        </div>
    </div>
    
    <script>
        function toggleTest(element) {
            const details = element.nextElementSibling;
            if (details.style.display === "none" || !details.style.display) {
                details.style.display = "block";
            } else {
                details.style.display = "none";
            }
        }
        
        function toggleCategory(element) {
            const tests = element.nextElementSibling;
            if (tests.style.display === "none") {
                tests.style.display = "block";
            } else {
                tests.style.display = "none";
            }
        }
        
        let allExpanded = false;
        document.getElementById('toggleAllBtn').addEventListener('click', function() {
            allExpanded = !allExpanded;
            
            const testDetails = document.querySelectorAll('.test-details');
            const categoryTests = document.querySelectorAll('.category-tests');
            
            testDetails.forEach(detail => {
                detail.style.display = allExpanded ? "block" : "none";
            });
            
            categoryTests.forEach(category => {
                category.style.display = allExpanded ? "block" : "none";
            });
            
            this.textContent = allExpanded ? "Collapse All Test Details" : "Expand All Test Details";
        });
    </script>
</body>
</html>
"""
    
    with open(HTML_REPORT_FILE, 'w', encoding='utf-8') as f:
        f.write(html_content)
    
    print(f"HTML report generated at {HTML_REPORT_FILE}")

def main():
    # Parse command line arguments
    parser = argparse.ArgumentParser(description='Run tests for Jini AI Agent Backend')
    parser.add_argument('--agents', type=str, help='Comma-separated list of agent names to test (e.g., "WeatherAgent,FoodAgent")')
    args = parser.parse_args()
    
    # Load test plan
    test_plan_file = os.path.join(os.path.dirname(__file__), "..", "configs", "agent_test_plan.yaml")
    print(f"Loading test plan from {test_plan_file}")
    test_plan = load_test_plan(test_plan_file)
    
    # Run tests
    print("Starting test execution...")
    results = run_tests(test_plan, args.agents)
    
    # Save raw results
    save_results(results)
    
    # Generate HTML report
    print("Generating HTML report...")
    generate_html_report(results)
    
    # Print summary
    total = len(results)
    successful = sum(1 for r in results if r["success"])
    print(f"\nTest Execution Summary:")
    print(f"Total tests: {total}")
    print(f"Successful: {successful}")
    print(f"Failed: {total - successful}")
    if total > 0:
        print(f"Success rate: {(successful/total)*100:.1f}%")
    print(f"\nResults available in {RESULTS_FILE}")
    print(f"HTML report available in {HTML_REPORT_FILE}")

if __name__ == "__main__":
    main()

