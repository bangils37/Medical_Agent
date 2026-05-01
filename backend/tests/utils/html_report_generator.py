"""
HTML Report Generator for test results.

This module provides functionality to generate comprehensive HTML reports
from test results with interactive features and professional styling.
"""

import json
import os
import webbrowser
import platform
import subprocess
from typing import Dict, List, Any, Optional
from datetime import datetime


class HTMLReportGenerator:
    """Generates HTML reports from test results"""
    
    def generate_html_report(self, results: List[Dict[str, Any]], filepath: str, report_type: str = "Mock") -> str:
        """
        Generate an HTML report from test results.
        
        Args:
            results: List of test result dictionaries
            filepath: Path to save the HTML report
            report_type: Type of report ("Mock" or "Integration")
            
        Returns:
            The filepath where the report was saved
        """
        # Calculate summary metrics
        total_tests = len(results)
        successful_tests = sum(1 for r in results if r.get("success", False))
        failed_tests = total_tests - successful_tests
        total_time = sum(r.get("execution_time", 0) for r in results)
        success_rate = (successful_tests / total_tests) * 100 if total_tests > 0 else 0
        
        # Generate HTML content
        html_content = self._get_html_template(report_type)
        
        # Add summary metrics to HTML
        summary_html = f"""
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
        """
        
        # Group results by agent
        agent_results = {}
        for result in results:
            agent = result.get("agent", "Unknown")
            if agent not in agent_results:
                agent_results[agent] = []
            agent_results[agent].append(result)
        
        # Generate HTML for each agent and its test cases
        categories_html = ""
        for agent, tests in agent_results.items():
            agent_success = sum(1 for t in tests if t.get("success", False))
            agent_total = len(tests)
            
            categories_html += f"""
                    <div class="agent-category">
                        <div class="category-header" onclick="toggleCategory(this)">
                            <h2>{agent}</h2>
                            <span class="category-stats">{agent_success}/{agent_total} passed</span>
                        </div>
                        <div class="category-tests" style="display: none;">
            """
            
            # Generate HTML for each test case
            for test in tests:
                status_class = "test-success" if test.get("success", False) else "test-failed"
                status_text = "Success" if test.get("success", False) else "Failed"
                status_class_text = "status-success" if test.get("success", False) else "status-failed"
                
                categories_html += f"""
                            <div class="test-case {status_class}">
                                <div class="test-header" onclick="toggleTest(this)">
                                    <span class="test-id">{test.get('test_id', 'N/A')}</span>
                                    <span class="test-status {status_class_text}">{status_text}</span>
                                </div>
                                <div class="test-details">
                                    <div class="detail-row">
                                        <span class="detail-label">Question:</span>
                                        <div>{test.get('question', 'N/A')}</div>
                                    </div>
                                    <div class="detail-row">
                                        <span class="detail-label">Input:</span>
                                        <div class="code-block">{json.dumps(test.get('inputs', {}), ensure_ascii=False, indent=2, default=str)}</div>
                                    </div>
                                    <div class="detail-row">
                                        <span class="detail-label">Expected Tools:</span>
                                        <div>{', '.join([t.get('name', str(t)) if isinstance(t, dict) else str(t) for t in test.get('expected_tools', [])]) if test.get('expected_tools') else "None specified"}</div>
                                    </div>
                """
                
                # Add tool calls
                actual_tool_calls = test.get("actual_tool_calls", [])
                if actual_tool_calls:
                    categories_html += """
                                    <div class="tool-calls">
                                        <span class="detail-label">Tool Calls:</span>
                    """
                    
                    for call in actual_tool_calls:
                        tool_name = call.get("tool", call.get("name", "Unknown"))
                        call_kwargs = call.get("kwargs", call.get("args", {}))
                        categories_html += f"""
                                        <div class="tool-call">
                                            <span class="tool-name">{tool_name}</span>
                                            <div class="code-block">{json.dumps(call_kwargs, ensure_ascii=False, indent=2, default=str)}</div>
                                        </div>
                        """
                    
                    categories_html += """
                                    </div>
                    """
                else:
                    categories_html += """
                                    <div class="detail-row">
                                        <span class="detail-label">Tool Calls:</span>
                                        <div>No tools were called</div>
                                    </div>
                    """
                
                # Add error message if failed
                if not test.get("success", False) and test.get("error"):
                    categories_html += f"""
                                    <div class="detail-row">
                                        <span class="detail-label">Error:</span>
                                        <div class="code-block">{test.get('error', '')}</div>
                                    </div>
                    """
                
                # Add execution time and timestamp
                categories_html += f"""
                                    <div class="detail-row">
                                        <span class="detail-label">Execution Time:</span>
                                        <div>{test.get('execution_time', 0):.3f} seconds</div>
                                    </div>
                                    <div class="timestamp">Executed: {test.get('timestamp', 'N/A')}</div>
                                </div>
                            </div>
                """
            
            categories_html += """
                        </div>
                    </div>
            """
        
        # Replace placeholders in template
        html_content = html_content.replace("{{REPORT_TYPE}}", report_type)
        html_content = html_content.replace("{{SUMMARY_CONTENT}}", summary_html)
        html_content = html_content.replace("{{CATEGORIES_CONTENT}}", categories_html)
        html_content = html_content.replace("{{GENERATION_TIME}}", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        
        # Save HTML file
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        print(f"HTML report generated at {filepath}")
        
        # Auto-open the HTML report in default browser
        self.auto_open_report(filepath)
        
        return filepath
    
    def auto_open_report(self, filepath: str) -> None:
        """
        Automatically open the HTML report in the default browser.
        
        Args:
            filepath: Path to the HTML report file
        """
        try:
            # Convert to absolute path
            abs_filepath = os.path.abspath(filepath)
            
            # Different approaches based on OS
            system = platform.system()
            
            if system == "Windows":
                # Windows: use file:// protocol
                file_url = f"file:///{abs_filepath.replace(os.sep, '/')}"
                webbrowser.open(file_url)
                print(f"📖 Opening report in browser: {file_url}")
            elif system == "Darwin":  # macOS
                subprocess.run(["open", abs_filepath])
                print(f"📖 Opening report in default browser on macOS")
            elif system == "Linux":
                subprocess.run(["xdg-open", abs_filepath])
                print(f"📖 Opening report in default browser on Linux")
            else:
                # Fallback to webbrowser module
                webbrowser.open(f"file://{abs_filepath}")
                print(f"📖 Opening report in browser (fallback method)")
                
        except Exception as e:
            print(f"⚠️  Could not auto-open report: {e}")
            print(f"   Please manually open: {filepath}")
    
    def _get_html_template(self, report_type: str) -> str:
        """Get the HTML template for the report"""
        return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Jini AI Agent {{{{REPORT_TYPE}}}} Test Results</title>
    <style>
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            line-height: 1.6;
            color: #333;
            margin: 0;
            padding: 20px;
            background-color: #f5f5f5;
        }}
        .container {{
            max-width: 1200px;
            margin: 0 auto;
            background-color: white;
            border-radius: 8px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            padding: 20px;
        }}
        h1 {{
            color: #2c3e50;
            text-align: center;
            margin-bottom: 30px;
            border-bottom: 2px solid #3498db;
            padding-bottom: 10px;
        }}
        .summary {{
            display: flex;
            justify-content: space-around;
            margin-bottom: 30px;
            background-color: #f8f9fa;
            padding: 15px;
            border-radius: 8px;
        }}
        .summary-item {{
            text-align: center;
        }}
        .summary-item .value {{
            font-size: 2em;
            font-weight: bold;
        }}
        .success-count {{ color: #27ae60; }}
        .failed-count {{ color: #e74c3c; }}
        .total-count {{ color: #3498db; }}
        .execution-time {{ color: #f39c12; }}
        
        .test-categories {{
            margin-bottom: 20px;
        }}
        .category-header {{
            background-color: #3498db;
            color: white;
            padding: 10px 15px;
            border-radius: 5px;
            margin-top: 20px;
            cursor: pointer;
            display: flex;
            justify-content: space-between;
        }}
        .category-header h2 {{
            margin: 0;
            font-size: 1.2em;
        }}
        .category-stats {{
            font-size: 0.9em;
        }}
        .test-case {{
            border: 1px solid #ddd;
            border-radius: 5px;
            margin-bottom: 15px;
            overflow: hidden;
        }}
        .test-header {{
            display: flex;
            justify-content: space-between;
            padding: 10px 15px;
            background-color: #f8f9fa;
            cursor: pointer;
        }}
        .test-success {{ border-left: 5px solid #27ae60; }}
        .test-failed {{ border-left: 5px solid #e74c3c; }}
        .test-id {{
            font-weight: bold;
            color: #7f8c8d;
        }}
        .test-status {{
            font-weight: bold;
        }}
        .status-success {{ color: #27ae60; }}
        .status-failed {{ color: #e74c3c; }}
        .test-details {{
            padding: 15px;
            display: none; /* Hidden by default */
        }}
        .detail-row {{
            margin-bottom: 10px;
        }}
        .detail-label {{
            font-weight: bold;
            color: #7f8c8d;
        }}
        .code-block {{
            background-color: #f8f9fa;
            border: 1px solid #ddd;
            border-radius: 4px;
            padding: 10px;
            font-family: monospace;
            white-space: pre-wrap;
            overflow-x: auto;
            margin-top: 5px;
        }}
        .tool-calls {{
            margin-top: 15px;
        }}
        .tool-call {{
            background-color: #e8f4f8;
            border-radius: 4px;
            padding: 8px;
            margin-bottom: 8px;
        }}
        .tool-name {{
            font-weight: bold;
            color: #2980b9;
        }}
        .toggle-all-btn {{
            margin: 20px 0;
            padding: 10px 15px;
            background-color: #3498db;
            color: white;
            border: none;
            border-radius: 5px;
            cursor: pointer;
            font-size: 1em;
        }}
        .toggle-all-btn:hover {{
            background-color: #2980b9;
        }}
        .timestamp {{
            color: #7f8c8d;
            font-size: 0.9em;
            text-align: right;
            margin-top: 10px;
        }}
        .generation-info {{
            text-align: center;
            color: #7f8c8d;
            font-size: 0.9em;
            margin-top: 30px;
            padding-top: 20px;
            border-top: 1px solid #ddd;
        }}
        
        /* Responsive design */
        @media (max-width: 768px) {{
            .summary {{
                flex-direction: column;
            }}
            .summary-item {{
                margin-bottom: 15px;
            }}
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>Jini AI Agent {{{{REPORT_TYPE}}}} Test Results</h1>
        
        <div class="summary">
            {{{{SUMMARY_CONTENT}}}}
        </div>
        
        <button class="toggle-all-btn" id="toggleAllBtn">Expand All Test Details</button>
        
        <div class="test-categories">
            {{{{CATEGORIES_CONTENT}}}}
        </div>
        
        <div class="generation-info">
            Report generated on {{{{GENERATION_TIME}}}}
        </div>
    </div>
    
    <script>
        function toggleTest(element) {{
            const details = element.nextElementSibling;
            if (details.style.display === "none" || !details.style.display) {{
                details.style.display = "block";
            }} else {{
                details.style.display = "none";
            }}
        }}
        
        function toggleCategory(element) {{
            const tests = element.nextElementSibling;
            if (tests.style.display === "none") {{
                tests.style.display = "block";
            }} else {{
                tests.style.display = "none";
            }}
        }}
        
        let allExpanded = false;
        document.getElementById('toggleAllBtn').addEventListener('click', function() {{
            allExpanded = !allExpanded;
            
            const testDetails = document.querySelectorAll('.test-details');
            const categoryTests = document.querySelectorAll('.category-tests');
            
            testDetails.forEach(detail => {{
                detail.style.display = allExpanded ? "block" : "none";
            }});
            
            categoryTests.forEach(category => {{
                category.style.display = allExpanded ? "block" : "none";
            }});
            
            this.textContent = allExpanded ? "Collapse All Test Details" : "Expand All Test Details";
        }});
    </script>
</body>
</html>"""
