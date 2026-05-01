#!/usr/bin/env python3
"""
Comprehensive Test Runner for Jini AI Agent Backend
This script runs all tests with detailed logging, coverage reporting, and HTML output.
"""

import os
import sys
import subprocess
import argparse
from datetime import datetime
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


def run_command(cmd, description, cwd=None):
    """Run a command and capture its output."""
    print(f"\n{'='*80}")
    print(f"🚀 {description}")
    print(f"Command: {' '.join(cmd)}")
    print(f"{'='*80}")
    
    try:
        result = subprocess.run(
            cmd,
            cwd=cwd or project_root / "backend",
            capture_output=True,
            text=True,
            check=False
        )
        
        print("STDOUT:")
        print(result.stdout)
        
        if result.stderr:
            print("STDERR:")
            print(result.stderr)
        
        print(f"Exit code: {result.returncode}")
        return result.returncode == 0, result
    
    except Exception as e:
        print(f"❌ Error running command: {e}")
        return False, None


def main():
    parser = argparse.ArgumentParser(description="Comprehensive Test Runner")
    parser.add_argument("--unit-only", action="store_true", help="Run only unit tests")
    parser.add_argument("--services-only", action="store_true", help="Run only service tests")
    parser.add_argument("--integration-only", action="store_true", help="Run only integration tests")
    parser.add_argument("--no-coverage", action="store_true", help="Skip coverage reporting")
    parser.add_argument("--no-html", action="store_true", help="Skip HTML report generation")
    parser.add_argument("--verbose", action="store_true", help="Extra verbose output")
    
    args = parser.parse_args()
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backend_dir = project_root / "backend"
    
    # Ensure we're in the backend directory
    os.chdir(backend_dir)
    
    print(f"📊 COMPREHENSIVE TEST EXECUTION STARTED")
    print(f"Timestamp: {timestamp}")
    print(f"Working directory: {backend_dir}")
    print(f"Python executable: {sys.executable}")
    
    all_success = True
    
    # Base command for pytest
    base_cmd = [
        "conda", "run", "--name", "jini-ai-agent", "python", "-m", "pytest"
    ]
    
    common_flags = [
        "-v",
        "--tb=short",
        "--durations=10",
        "--capture=no" if args.verbose else "--capture=sys"
    ]
    
    # Coverage flags
    coverage_flags = [] if args.no_coverage else [
        "--cov=backend",
        "--cov-report=term-missing",
        f"--cov-report=html:comprehensive_coverage_{timestamp}",
        "--cov-report=xml:comprehensive_coverage.xml",
        "--cov-fail-under=50"  # Set minimum coverage threshold
    ]
    
    # HTML report flags
    html_flags = [] if args.no_html else [
        f"--html=comprehensive_test_report_{timestamp}.html",
        "--self-contained-html"
    ]
    
    # Test paths
    test_paths = []
    if args.unit_only:
        test_paths = ["tests/unit/"]
        test_name = "UNIT TESTS"
    elif args.services_only:
        test_paths = ["tests/unit/services/"]
        test_name = "SERVICE TESTS"
    elif args.integration_only:
        test_paths = ["tests/integration/"]
        test_name = "INTEGRATION TESTS"
    else:
        test_paths = ["tests/"]
        test_name = "ALL TESTS"
    
    # Run tests
    cmd = base_cmd + common_flags + coverage_flags + html_flags + test_paths
    success, result = run_command(cmd, f"Running {test_name} with comprehensive reporting")
    
    if not success:
        all_success = False
        print(f"❌ {test_name} FAILED")
    else:
        print(f"✅ {test_name} COMPLETED SUCCESSFULLY")
    
    # Generate additional reports if tests ran
    if result:
        # Save output to file
        output_file = f"test_output_{timestamp}.txt"
        with open(output_file, 'w') as f:
            f.write(f"Test Execution Report - {timestamp}\n")
            f.write("="*80 + "\n")
            f.write("STDOUT:\n")
            f.write(result.stdout)
            f.write("\nSTDERR:\n")
            f.write(result.stderr)
        
        print(f"📄 Test output saved to: {output_file}")
    
    # Summary
    print(f"\n{'='*80}")
    print(f"📊 COMPREHENSIVE TEST EXECUTION SUMMARY")
    print(f"{'='*80}")
    print(f"Overall Status: {'✅ SUCCESS' if all_success else '❌ FAILED'}")
    print(f"Timestamp: {timestamp}")
    
    if not args.no_coverage and all_success:
        coverage_dir = f"comprehensive_coverage_{timestamp}"
        print(f"📊 Coverage Report: {coverage_dir}/index.html")
    
    if not args.no_html and result:
        html_report = f"comprehensive_test_report_{timestamp}.html"
        print(f"📋 HTML Test Report: {html_report}")
    
    print(f"📄 Detailed logs: test_execution.log")
    print(f"📊 Test results: comprehensive_test_results.json")
    
    print(f"{'='*80}")
    
    return 0 if all_success else 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
