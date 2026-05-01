#!/usr/bin/env python3
"""
Service Test Runner for Jini AI Agent Backend
Python wrapper for service unit tests that can be integrated with main test runners.
"""

import os
import sys
import subprocess
import argparse
import platform
import json
import xml.etree.ElementTree as ET
from pathlib import Path
from datetime import datetime

# Add the tests utils directory to Python path
sys.path.append(str(Path(__file__).parent.parent.parent / "utils"))
from service_html_report_generator import ServiceHTMLReportGenerator

def parse_pytest_xml_output(xml_file_path):
    """Parse pytest XML output to extract test results."""
    results = []
    
    try:
        tree = ET.parse(xml_file_path)
        root = tree.getroot()
        
        for testcase in root.findall('.//testcase'):
            test_name = testcase.get('name', '')
            classname = testcase.get('classname', '')
            time = float(testcase.get('time', 0))
            
            # Extract service name from classname
            if '::' in classname:
                service_name = classname.split('::')[0].replace('test_', '').replace('_service', '')
            else:
                service_name = classname.replace('Test', '').replace('Service', '')
            
            # Determine if test passed or failed
            failure = testcase.find('failure')
            error = testcase.find('error')
            skipped = testcase.find('skipped')
            
            success = failure is None and error is None and skipped is None
            error_message = ""
            
            if failure is not None:
                error_message = failure.get('message', '') + '\n' + (failure.text or '')
            elif error is not None:
                error_message = error.get('message', '') + '\n' + (error.text or '')
            elif skipped is not None:
                error_message = "Test skipped: " + (skipped.get('message', '') or skipped.text or '')
            
            result = {
                'test_id': test_name,
                'agent': f"{service_name}_service",
                'question': f"Test case: {test_name}",
                'inputs': {'test_class': classname, 'test_method': test_name},
                'expected_tools': [],
                'actual_tool_calls': [],
                'success': success,
                'execution_time': time,
                'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                'error': error_message if not success else None
            }
            
            results.append(result)
            
    except Exception as e:
        print(f"⚠️  Error parsing XML results: {e}")
        
    return results

def generate_html_report(results, service=None, reports_dir=None):
    """Generate HTML report using the new ServiceHTMLReportGenerator."""
    try:
        if not reports_dir:
            # Use the tests/reports directory
            script_dir = Path(__file__).parent.absolute()
            reports_dir = script_dir.parent.parent / "reports" / "services"
        
        reports_dir.mkdir(parents=True, exist_ok=True)
        
        # Generate report filename
        if service:
            report_filename = f"service_test_results_{service}.html"
            service_name = f"{service.title()} Service"
        else:
            report_filename = "service_test_results_all.html"
            service_name = "All Services"
        
        report_path = reports_dir / report_filename
        
        # Use the new Service HTML report generator
        generator = ServiceHTMLReportGenerator()
        
        # The results should already be in the correct format from ServiceHTMLReportGenerator.parse_pytest_xml_output
        if isinstance(results, dict) and 'test_cases' in results:
            # This is the new format from ServiceHTMLReportGenerator
            generator.generate_service_html_report(results, str(report_path), service_name)
        else:
            print(f"⚠️  Invalid results format: {type(results)}")
            return None
        
        return str(report_path)
        
    except Exception as e:
        print(f"⚠️  Error generating HTML report: {e}")
        import traceback
        traceback.print_exc()
        return None

def run_service_tests(service=None, coverage=False, verbose=False, open_html=True):
    """Run service tests with optional coverage and HTML results."""
    
    # Get project root (go up from backend/tests/unit/services/ to project root)
    script_dir = Path(__file__).parent
    project_root = script_dir.parent.parent.parent.parent
    
    # Build pytest command
    cmd = [sys.executable, '-m', 'pytest']
    
    # Configure test paths
    if service:
        test_path = f"backend/tests/unit/services/test_{service}_service.py"
        service_info = f" for {service} service"
        coverage_module = f"backend.services.{service}_service"
        output_dir = f"{service}_service_coverage"
    else:
        test_path = "backend/tests/unit/services/"
        service_info = " for all services"
        coverage_module = "backend.services"
        output_dir = "backend/tests/unit/unit_test_coverage"
    
    cmd.append(test_path)
    
    # Create reports directory
    reports_dir = script_dir.parent.parent / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    
    # Add XML output for HTMLReportGenerator
    xml_report_path = reports_dir / "services" / f"pytest_results_{service if service else 'all'}.xml"
    cmd.extend(['--junit-xml', str(xml_report_path)])
    
    # Add common flags
    if verbose:
        cmd.append('-vv')
    else:
        cmd.append('-v')
    
    cmd.extend(['--tb=short'])
    
    # Add coverage flags if requested
    if coverage:
        coverage_path = project_root / output_dir
        coverage_path.mkdir(parents=True, exist_ok=True)
        cmd.extend([
            f'--cov={coverage_module}',
            f'--cov-report=html:{output_dir}',
            '--cov-report=term-missing'
        ])
        coverage_info = " with coverage"
    else:
        coverage_info = ""
    
    print(f"🚀 Running service tests{service_info}{coverage_info}...")
    print(f"Command: {' '.join(cmd)}")
    print(f"Working directory: {str(project_root)}")
    if coverage:
        print(f"Coverage report will be saved to: {output_dir}/index.html")
    print("-" * 80)
    
    # Run tests from project root
    result = subprocess.run(cmd, cwd=str(project_root))
    success = result.returncode == 0
    
    # Generate HTML report from XML results using ServiceHTMLReportGenerator
    html_report_path = None
    if xml_report_path.exists():
        generator = ServiceHTMLReportGenerator()
        xml_results = generator.parse_pytest_xml_output(str(xml_report_path))
        if xml_results:
            reports_services_dir = reports_dir / "services"
            html_report_path = generate_html_report(xml_results, service, reports_services_dir)
            print(f"📊 Service test results report generated: {html_report_path}")
    
    # Handle results
    if success:
        print(f"✅ Service tests{service_info} completed successfully!")
    else:
        print(f"❌ Service tests{service_info} completed with some failures!")
    
    # Open HTML coverage report if coverage was enabled
    if coverage and open_html:
        html_coverage_report = project_root / output_dir / 'index.html'
        if html_coverage_report.exists():
            print(f"📈 Opening coverage report...")
            try:
                if platform.system() == 'Windows':
                    os.startfile(str(html_coverage_report))
                elif platform.system() == 'Darwin':  # macOS
                    subprocess.call(['open', str(html_coverage_report)])
                else:  # Linux
                    subprocess.call(['xdg-open', str(html_coverage_report)])
            except Exception as e:
                print(f"⚠️  Could not auto-open coverage report: {e}")
        else:
            print(f"⚠️  HTML coverage report not found at: {html_coverage_report}")
    
    return success
    
    return success

def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='Service Test Runner for Jini AI Agent Backend',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Available Services:
  audio, database, direction, entertainment, event, food_recommendation,
  medical, serp, tavily, tv360, video_call

Examples:
  python run_service_tests.py                    # Run all service tests
  python run_service_tests.py --service audio   # Run audio service tests
  python run_service_tests.py --coverage        # Run all with coverage
  python run_service_tests.py --service database --coverage  # Database with coverage
        """
    )
    
    parser.add_argument('--service', type=str, metavar='SERVICE_NAME',
                       help='Run tests for specific service (e.g., audio, database)')
    parser.add_argument('--coverage', action='store_true',
                       help='Enable coverage reporting and HTML generation')
    parser.add_argument('--verbose', action='store_true',
                       help='Enable verbose output (-vv)')
    parser.add_argument('--no-open', action='store_true',
                       help='Do not auto-open HTML coverage report')
    parser.add_argument('--no-run-tests', action='store_true',
                       help='Only generate HTML report from existing XML results, do not run tests')
    
    args = parser.parse_args()
    
    # If --no-run-tests, only generate HTML from existing XML
    if args.no_run_tests:
        script_dir = Path(__file__).parent
        reports_dir = script_dir.parent.parent / "reports"
        reports_services_dir = reports_dir / "services"
        reports_services_dir.mkdir(parents=True, exist_ok=True)

        if args.service:
            xml_report_path = reports_services_dir / f"pytest_results_{args.service}.xml"
        else:
            xml_report_path = reports_services_dir / "pytest_results_all.xml"

        if xml_report_path.exists():
            generator = ServiceHTMLReportGenerator()
            xml_results = generator.parse_pytest_xml_output(str(xml_report_path))
            if xml_results:
                html_report_path = generate_html_report(xml_results, args.service, reports_services_dir)
                if html_report_path:
                    print(f"📊 Service test results report generated: {html_report_path}")
            else:
                print(f"⚠️  No test results found in XML file: {xml_report_path}")
        else:
            print(f"⚠️  XML results file not found: {xml_report_path}")
        
        sys.exit(0)
    
    # Run service tests
    success = run_service_tests(
        service=args.service,
        coverage=args.coverage,
        verbose=args.verbose,
        open_html=not args.no_open
    )
    
    # Print available services
    print()
    print("📋 Available services:")
    services = ['audio', 'database', 'direction', 'entertainment', 'event', 
               'food_recommendation', 'medical', 'serp', 'tavily', 'tv360', 'video_call']
    for service in services:
        print(f"  • {service}")
    
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()