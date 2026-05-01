"""
Service Test HTML Report Generator for pytest service test results.

This module provides functionality to generate comprehensive HTML reports
specifically designed for service unit test results with proper formatting
and relevant information for service testing.
"""

import xml.etree.ElementTree as ET
import os
import webbrowser
import platform
import subprocess
from typing import Dict, List, Any, Optional
from datetime import datetime


class ServiceHTMLReportGenerator:
    """Generates HTML reports specifically for service test results from pytest XML output"""
    
    def parse_pytest_xml_output(self, xml_file: str) -> Dict[str, Any]:
        """
        Parse pytest XML output to extract service test results.
        
        Args:
            xml_file: Path to the pytest XML output file
            
        Returns:
            Dictionary containing parsed test results
        """
        try:
            tree = ET.parse(xml_file)
            root = tree.getroot()
            
            # Find the testsuite element
            testsuite = root.find('testsuite')
            if testsuite is None:
                testsuite = root  # Sometimes the root element is the testsuite
            
            # Extract summary information
            total_tests = int(testsuite.get('tests', 0))
            failures = int(testsuite.get('failures', 0))
            errors = int(testsuite.get('errors', 0))
            skipped = int(testsuite.get('skipped', 0))
            total_time = float(testsuite.get('time', 0))
            
            # Calculate success metrics
            successful_tests = total_tests - failures - errors - skipped
            success_rate = (successful_tests / total_tests) * 100 if total_tests > 0 else 0
            
            # Extract test cases
            test_cases = []
            testcases = testsuite.findall('testcase')
            
            for testcase in testcases:
                test_info = {
                    'classname': testcase.get('classname', ''),
                    'name': testcase.get('name', ''),
                    'time': float(testcase.get('time', 0)),
                    'status': 'passed',  # Default to passed
                    'error_message': None,
                    'failure_message': None,
                    'skipped_message': None,
                    'service_name': self._extract_service_name(testcase.get('classname', '')),
                    'test_method': testcase.get('name', ''),
                    'test_description': self._generate_test_description(testcase.get('name', ''))
                }
                
                # Check for failures, errors, or skipped
                failure = testcase.find('failure')
                if failure is not None:
                    test_info['status'] = 'failed'
                    test_info['failure_message'] = failure.text
                
                error = testcase.find('error')
                if error is not None:
                    test_info['status'] = 'error'
                    test_info['error_message'] = error.text
                
                skipped = testcase.find('skipped')
                if skipped is not None:
                    test_info['status'] = 'skipped'
                    test_info['skipped_message'] = skipped.text
                
                test_cases.append(test_info)
            
            return {
                'summary': {
                    'total_tests': total_tests,
                    'successful_tests': successful_tests,
                    'failed_tests': failures,
                    'error_tests': errors,
                    'skipped_tests': skipped,
                    'success_rate': success_rate,
                    'total_time': total_time,
                    'timestamp': testsuite.get('timestamp', datetime.now().isoformat())
                },
                'test_cases': test_cases
            }
            
        except Exception as e:
            print(f"Error parsing XML file: {e}")
            return {
                'summary': {
                    'total_tests': 0,
                    'successful_tests': 0,
                    'failed_tests': 0,
                    'error_tests': 0,
                    'skipped_tests': 0,
                    'success_rate': 0,
                    'total_time': 0,
                    'timestamp': datetime.now().isoformat()
                },
                'test_cases': []
            }
    
    def _extract_service_name(self, classname: str) -> str:
        """Extract service name from test class name"""
        if 'test_audio_service' in classname:
            return 'AudioService'
        elif 'test_database_service' in classname:
            return 'DatabaseService'
        elif 'test_direction_service' in classname:
            return 'DirectionService'
        elif 'test_entertainment_service' in classname:
            return 'EntertainmentService'
        elif 'test_food_recommendation_service' in classname:
            return 'FoodRecommendationService'
        elif 'test_medical_service' in classname:
            return 'MedicalService'
        elif 'test_serp_service' in classname:
            return 'SerpService'
        elif 'test_tavily_service' in classname:
            return 'TavilyService'
        elif 'test_tv360_service' in classname:
            return 'TV360Service'
        elif 'test_video_call_service' in classname:
            return 'VideoCallService'
        else:
            # Try to extract from classname pattern
            parts = classname.split('.')
            for part in parts:
                if 'test_' in part and '_service' in part:
                    service_name = part.replace('test_', '').replace('_service', '')
                    return ''.join(word.capitalize() for word in service_name.split('_')) + 'Service'
            return 'UnknownService'
    
    def _generate_test_description(self, test_name: str) -> str:
        """Generate a human-readable description from test method name"""
        # Remove 'test_' prefix
        desc = test_name.replace('test_', '')
        
        # Split on underscores and join with spaces
        words = desc.split('_')
        
        # Capitalize first word
        if words:
            words[0] = words[0].capitalize()
        
        return ' '.join(words)
    
    def generate_service_html_report(self, test_results: Dict[str, Any], filepath: str, service_name: str = "Service") -> str:
        """
        Generate an HTML report specifically for service test results.
        
        Args:
            test_results: Dictionary containing parsed test results
            filepath: Path to save the HTML report
            service_name: Name of the service being tested
            
        Returns:
            The filepath where the report was saved
        """
        summary = test_results['summary']
        test_cases = test_results['test_cases']
        
        # Group test cases by service
        service_groups = {}
        for test_case in test_cases:
            service = test_case['service_name']
            if service not in service_groups:
                service_groups[service] = []
            service_groups[service].append(test_case)
        
        # Generate HTML content
        html_content = self._get_service_html_template()
        
        # Add summary metrics to HTML
        summary_html = f"""
                    <div class="summary-item">
                        <div class="metric-value total-count">{summary['total_tests']}</div>
                        <div class="metric-label">Total Tests</div>
                    </div>
                    <div class="summary-item">
                        <div class="metric-value success-count">{summary['successful_tests']}</div>
                        <div class="metric-label">Passed</div>
                    </div>
                    <div class="summary-item">
                        <div class="metric-value failed-count">{summary['failed_tests']}</div>
                        <div class="metric-label">Failed</div>
                    </div>
                    <div class="summary-item">
                        <div class="metric-value error-count">{summary['error_tests']}</div>
                        <div class="metric-label">Errors</div>
                    </div>
                    <div class="summary-item">
                        <div class="metric-value skipped-count">{summary['skipped_tests']}</div>
                        <div class="metric-label">Skipped</div>
                    </div>
                    <div class="summary-item">
                        <div class="metric-value success-rate">{summary['success_rate']:.1f}%</div>
                        <div class="metric-label">Success Rate</div>
                    </div>
                    <div class="summary-item">
                        <div class="metric-value execution-time">{summary['total_time']:.3f}s</div>
                        <div class="metric-label">Total Time</div>
                    </div>
        """
        
        # Generate HTML for each service and its test cases
        services_html = ""
        for service, tests in service_groups.items():
            service_success = sum(1 for t in tests if t['status'] == 'passed')
            service_failed = sum(1 for t in tests if t['status'] == 'failed')
            service_errors = sum(1 for t in tests if t['status'] == 'error')
            service_skipped = sum(1 for t in tests if t['status'] == 'skipped')
            service_total = len(tests)
            service_time = sum(t['time'] for t in tests)
            
            services_html += f"""
                    <div class="service-section">
                        <div class="service-header" onclick="toggleService(this)">
                            <h2 class="service-name">{service}</h2>
                            <div class="service-stats">
                                <span class="stat-item passed">✓ {service_success}</span>
                                <span class="stat-item failed">✗ {service_failed}</span>
                                <span class="stat-item error">⚠ {service_errors}</span>
                                <span class="stat-item skipped">⊘ {service_skipped}</span>
                                <span class="stat-item time">⏱ {service_time:.3f}s</span>
                            </div>
                        </div>
                        <div class="service-tests" style="display: none;">
            """
            
            # Generate HTML for each test case
            for test in tests:
                status_class = f"test-{test['status']}"
                status_icon = {
                    'passed': '✅',
                    'failed': '❌',
                    'error': '⚠️',
                    'skipped': '⊘'
                }.get(test['status'], '❓')
                
                services_html += f"""
                            <div class="test-case {status_class}">
                                <div class="test-header" onclick="toggleTest(this)">
                                    <div class="test-info">
                                        <span class="test-icon">{status_icon}</span>
                                        <span class="test-name">{test['test_method']}</span>
                                        <span class="test-time">{test['time']:.3f}s</span>
                                    </div>
                                    <div class="test-status status-{test['status']}">{test['status'].upper()}</div>
                                </div>
                                <div class="test-details">
                                    <div class="detail-section">
                                        <h4>Test Information</h4>
                                        <div class="detail-grid">
                                            <div class="detail-item">
                                                <label>Test Method:</label>
                                                <span>{test['test_method']}</span>
                                            </div>
                                            <div class="detail-item">
                                                <label>Description:</label>
                                                <span>{test['test_description']}</span>
                                            </div>
                                            <div class="detail-item">
                                                <label>Class:</label>
                                                <span>{test['classname'].split('.')[-1]}</span>
                                            </div>
                                            <div class="detail-item">
                                                <label>Execution Time:</label>
                                                <span>{test['time']:.3f} seconds</span>
                                            </div>
                                            <div class="detail-item">
                                                <label>Status:</label>
                                                <span class="status-{test['status']}">{test['status'].upper()}</span>
                                            </div>
                                        </div>
                                    </div>
                """
                
                # Add error/failure information if present
                if test['failure_message']:
                    services_html += f"""
                                    <div class="detail-section">
                                        <h4>Failure Details</h4>
                                        <div class="error-message">
                                            <pre>{test['failure_message']}</pre>
                                        </div>
                                    </div>
                    """
                
                if test['error_message']:
                    services_html += f"""
                                    <div class="detail-section">
                                        <h4>Error Details</h4>
                                        <div class="error-message">
                                            <pre>{test['error_message']}</pre>
                                        </div>
                                    </div>
                    """
                
                if test['skipped_message']:
                    services_html += f"""
                                    <div class="detail-section">
                                        <h4>Skip Reason</h4>
                                        <div class="skip-message">
                                            <pre>{test['skipped_message']}</pre>
                                        </div>
                                    </div>
                    """
                
                services_html += """
                                </div>
                            </div>
                """
            
            services_html += """
                        </div>
                    </div>
            """
        
        # Replace placeholders in template
        html_content = html_content.replace("{{SERVICE_NAME}}", service_name)
        html_content = html_content.replace("{{SUMMARY_CONTENT}}", summary_html)
        html_content = html_content.replace("{{SERVICES_CONTENT}}", services_html)
        html_content = html_content.replace("{{GENERATION_TIME}}", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        html_content = html_content.replace("{{TEST_TIMESTAMP}}", summary['timestamp'])
        
        # Save HTML file
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        print(f"📊 Service test HTML report generated: {filepath}")
        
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
                print(f"📖 Opening service test report in browser: {file_url}")
            elif system == "Darwin":  # macOS
                subprocess.run(["open", abs_filepath])
                print(f"📖 Opening service test report in default browser on macOS")
            elif system == "Linux":
                subprocess.run(["xdg-open", abs_filepath])
                print(f"📖 Opening service test report in default browser on Linux")
            else:
                # Fallback to webbrowser module
                webbrowser.open(f"file://{abs_filepath}")
                print(f"📖 Opening service test report in browser (fallback method)")
                
        except Exception as e:
            print(f"⚠️  Could not auto-open service test report: {e}")
            print(f"   Please manually open: {filepath}")
    
    def _get_service_html_template(self) -> str:
        """Get the HTML template for service test reports"""
        return """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{SERVICE_NAME}} Test Results - Jini AI Agent Backend</title>
    <style>
        * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }
        
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', 'Oxygen', 'Ubuntu', 'Cantarell', sans-serif;
            line-height: 1.6;
            color: #333;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }
        
        .container {
            max-width: 1400px;
            margin: 0 auto;
            background: white;
            border-radius: 12px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.1);
            overflow: hidden;
        }
        
        .header {
            background: linear-gradient(135deg, #2c3e50 0%, #34495e 100%);
            color: white;
            padding: 30px;
            text-align: center;
        }
        
        .header h1 {
            font-size: 2.5rem;
            font-weight: 700;
            margin-bottom: 10px;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        }
        
        .header .subtitle {
            font-size: 1.1rem;
            opacity: 0.9;
            font-weight: 300;
        }
        
        .summary {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 20px;
            padding: 30px;
            background: #f8f9fa;
            border-bottom: 1px solid #e9ecef;
        }
        
        .summary-item {
            text-align: center;
            padding: 20px;
            background: white;
            border-radius: 8px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
            transition: transform 0.2s ease;
        }
        
        .summary-item:hover {
            transform: translateY(-2px);
            box-shadow: 0 4px 16px rgba(0,0,0,0.15);
        }
        
        .metric-value {
            font-size: 2.5rem;
            font-weight: bold;
            margin-bottom: 5px;
        }
        
        .metric-label {
            font-size: 0.9rem;
            color: #6c757d;
            font-weight: 500;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }
        
        .success-count { color: #28a745; }
        .failed-count { color: #dc3545; }
        .error-count { color: #fd7e14; }
        .skipped-count { color: #6c757d; }
        .total-count { color: #007bff; }
        .success-rate { color: #20c997; }
        .execution-time { color: #6f42c1; }
        
        .content {
            padding: 30px;
        }
        
        .controls {
            margin-bottom: 30px;
            text-align: center;
        }
        
        .toggle-btn {
            background: linear-gradient(135deg, #007bff, #0056b3);
            color: white;
            border: none;
            padding: 12px 24px;
            border-radius: 6px;
            font-size: 1rem;
            font-weight: 500;
            cursor: pointer;
            transition: all 0.2s ease;
            margin: 0 5px;
        }
        
        .toggle-btn:hover {
            transform: translateY(-1px);
            box-shadow: 0 4px 12px rgba(0,123,255,0.3);
        }
        
        .service-section {
            margin-bottom: 25px;
            border: 1px solid #dee2e6;
            border-radius: 8px;
            overflow: hidden;
            background: white;
        }
        
        .service-header {
            background: linear-gradient(135deg, #495057, #6c757d);
            color: white;
            padding: 20px;
            cursor: pointer;
            display: flex;
            justify-content: space-between;
            align-items: center;
            transition: background 0.2s ease;
        }
        
        .service-header:hover {
            background: linear-gradient(135deg, #343a40, #495057);
        }
        
        .service-name {
            font-size: 1.4rem;
            font-weight: 600;
        }
        
        .service-stats {
            display: flex;
            gap: 15px;
            align-items: center;
        }
        
        .stat-item {
            background: rgba(255,255,255,0.2);
            padding: 4px 8px;
            border-radius: 4px;
            font-size: 0.9rem;
            font-weight: 500;
        }
        
        .stat-item.passed { background: rgba(40, 167, 69, 0.3); }
        .stat-item.failed { background: rgba(220, 53, 69, 0.3); }
        .stat-item.error { background: rgba(253, 126, 20, 0.3); }
        .stat-item.skipped { background: rgba(108, 117, 125, 0.3); }
        
        .service-tests {
            padding: 20px;
            background: #f8f9fa;
        }
        
        .test-case {
            background: white;
            border: 1px solid #e9ecef;
            border-radius: 6px;
            margin-bottom: 15px;
            overflow: hidden;
            transition: box-shadow 0.2s ease;
        }
        
        .test-case:hover {
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }
        
        .test-passed { border-left: 4px solid #28a745; }
        .test-failed { border-left: 4px solid #dc3545; }
        .test-error { border-left: 4px solid #fd7e14; }
        .test-skipped { border-left: 4px solid #6c757d; }
        
        .test-header {
            padding: 15px 20px;
            cursor: pointer;
            display: flex;
            justify-content: space-between;
            align-items: center;
            background: #fff;
            transition: background 0.2s ease;
        }
        
        .test-header:hover {
            background: #f8f9fa;
        }
        
        .test-info {
            display: flex;
            align-items: center;
            gap: 12px;
        }
        
        .test-icon {
            font-size: 1.2rem;
        }
        
        .test-name {
            font-weight: 600;
            color: #495057;
        }
        
        .test-time {
            color: #6c757d;
            font-size: 0.9rem;
            background: #f8f9fa;
            padding: 2px 8px;
            border-radius: 4px;
        }
        
        .test-status {
            font-weight: 600;
            padding: 4px 12px;
            border-radius: 20px;
            font-size: 0.8rem;
            text-transform: uppercase;
        }
        
        .status-passed { background: #d4edda; color: #155724; }
        .status-failed { background: #f8d7da; color: #721c24; }
        .status-error { background: #fff3cd; color: #856404; }
        .status-skipped { background: #e2e3e5; color: #383d41; }
        
        .test-details {
            padding: 20px;
            background: #f8f9fa;
            border-top: 1px solid #e9ecef;
            display: none;
        }
        
        .detail-section {
            margin-bottom: 20px;
        }
        
        .detail-section:last-child {
            margin-bottom: 0;
        }
        
        .detail-section h4 {
            color: #495057;
            margin-bottom: 10px;
            font-size: 1.1rem;
            border-bottom: 2px solid #dee2e6;
            padding-bottom: 5px;
        }
        
        .detail-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 15px;
        }
        
        .detail-item {
            display: flex;
            flex-direction: column;
            background: white;
            padding: 12px;
            border-radius: 4px;
            border: 1px solid #e9ecef;
        }
        
        .detail-item label {
            font-weight: 600;
            color: #6c757d;
            font-size: 0.9rem;
            margin-bottom: 4px;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }
        
        .detail-item span {
            color: #495057;
            font-weight: 500;
        }
        
        .error-message, .skip-message {
            background: #f8f9fa;
            border: 1px solid #dee2e6;
            border-radius: 4px;
            padding: 15px;
        }
        
        .error-message pre, .skip-message pre {
            color: #dc3545;
            font-family: 'Consolas', 'Monaco', 'Courier New', monospace;
            font-size: 0.9rem;
            line-height: 1.4;
            white-space: pre-wrap;
            word-wrap: break-word;
        }
        
        .skip-message pre {
            color: #6c757d;
        }
        
        .footer {
            background: #f8f9fa;
            padding: 20px 30px;
            border-top: 1px solid #dee2e6;
            text-align: center;
            color: #6c757d;
            font-size: 0.9rem;
        }
        
        /* Responsive design */
        @media (max-width: 768px) {
            .header h1 {
                font-size: 2rem;
            }
            
            .summary {
                grid-template-columns: repeat(2, 1fr);
            }
            
            .service-header {
                flex-direction: column;
                gap: 10px;
                text-align: center;
            }
            
            .test-header {
                flex-direction: column;
                gap: 10px;
            }
            
            .detail-grid {
                grid-template-columns: 1fr;
            }
        }
        
        @media (max-width: 480px) {
            body {
                padding: 10px;
            }
            
            .summary {
                grid-template-columns: 1fr;
            }
            
            .metric-value {
                font-size: 2rem;
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>{{SERVICE_NAME}} Test Results</h1>
            <div class="subtitle">Jini AI Agent Backend - Service Unit Tests</div>
        </div>
        
        <div class="summary">
            {{SUMMARY_CONTENT}}
        </div>
        
        <div class="content">
            <div class="controls">
                <button class="toggle-btn" id="expandAllBtn">Expand All Tests</button>
                <button class="toggle-btn" id="collapseAllBtn">Collapse All Tests</button>
                <button class="toggle-btn" id="showFailedBtn">Show Failed Only</button>
                <button class="toggle-btn" id="showAllBtn">Show All Tests</button>
            </div>
            
            <div class="services-container">
                {{SERVICES_CONTENT}}
            </div>
        </div>
        
        <div class="footer">
            <div>Report generated on {{GENERATION_TIME}}</div>
            <div>Test execution timestamp: {{TEST_TIMESTAMP}}</div>
            <div>Jini AI Agent Backend - Service Testing Framework</div>
        </div>
    </div>
    
    <script>
        function toggleTest(element) {
            const details = element.nextElementSibling;
            if (details && details.classList.contains('test-details')) {
                if (details.style.display === "none" || !details.style.display) {
                    details.style.display = "block";
                } else {
                    details.style.display = "none";
                }
            }
        }
        
        function toggleService(element) {
            const tests = element.nextElementSibling;
            if (tests && tests.classList.contains('service-tests')) {
                if (tests.style.display === "none") {
                    tests.style.display = "block";
                } else {
                    tests.style.display = "none";
                }
            }
        }
        
        // Control buttons
        document.getElementById('expandAllBtn').addEventListener('click', function() {
            const testDetails = document.querySelectorAll('.test-details');
            const serviceSections = document.querySelectorAll('.service-tests');
            
            serviceSections.forEach(section => {
                section.style.display = "block";
            });
            
            testDetails.forEach(detail => {
                detail.style.display = "block";
            });
        });
        
        document.getElementById('collapseAllBtn').addEventListener('click', function() {
            const testDetails = document.querySelectorAll('.test-details');
            const serviceSections = document.querySelectorAll('.service-tests');
            
            testDetails.forEach(detail => {
                detail.style.display = "none";
            });
            
            serviceSections.forEach(section => {
                section.style.display = "none";
            });
        });
        
        document.getElementById('showFailedBtn').addEventListener('click', function() {
            const testCases = document.querySelectorAll('.test-case');
            const serviceSections = document.querySelectorAll('.service-tests');
            
            // Show all service sections first
            serviceSections.forEach(section => {
                section.style.display = "block";
            });
            
            testCases.forEach(testCase => {
                if (testCase.classList.contains('test-failed') || testCase.classList.contains('test-error')) {
                    testCase.style.display = "block";
                } else {
                    testCase.style.display = "none";
                }
            });
        });
        
        document.getElementById('showAllBtn').addEventListener('click', function() {
            const testCases = document.querySelectorAll('.test-case');
            const serviceSections = document.querySelectorAll('.service-tests');
            
            serviceSections.forEach(section => {
                section.style.display = "block";
            });
            
            testCases.forEach(testCase => {
                testCase.style.display = "block";
            });
        });
    </script>
</body>
</html>"""
