#!/usr/bin/env python3
"""
Unified Test Runner for Jini AI Agent Backend
Entry point for all testing capabilities with professional organization.
"""

import os
import sys
import argparse
import subprocess
from pathlib import Path

def main():
    """Main entry point for unified test execution."""
    parser = argparse.ArgumentParser(
        description='Unified Test Runner for Jini AI Agent Backend',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run_tests.py --mock                 # Run mock tests only
  python run_tests.py --integration          # Run integration tests only  
  python run_tests.py --services             # Run service unit tests only
  python run_tests.py --comprehensive        # Run comprehensive test suite
  python run_tests.py --mock --integration   # Run both mock and integration
  python run_tests.py --services --coverage  # Run services with coverage
  python run_tests.py --service audio --coverage  # Run audio service with coverage
  python run_tests.py --mock --agent WeatherAgent  # Run mock tests for WeatherAgent only
  python run_tests.py --integration --agents WeatherAgent FoodAgent  # Run integration tests for specific agents
  python run_tests.py --all                  # Run all tests (mock, integration, services, comprehensive)
        """
    )
    
    parser.add_argument('--mock', action='store_true', 
                       help='Run mock agent tests')
    parser.add_argument('--integration', action='store_true',
                       help='Run integration API tests')
    parser.add_argument('--services', action='store_true',
                       help='Run service unit tests')
    parser.add_argument('--comprehensive', action='store_true',
                       help='Run comprehensive test suite with coverage')
    parser.add_argument('--all', action='store_true',
                       help='Run all available tests (mock, integration, services, comprehensive)')
    parser.add_argument('--agent', type=str, metavar='AGENT_NAME',
                       help='Run tests for specific agent (e.g., WeatherAgent, FoodAgent)')
    parser.add_argument('--agents', nargs='+', metavar='AGENT_NAME',
                       help='Run tests for multiple specific agents')
    parser.add_argument('--service', type=str, metavar='SERVICE_NAME',
                       help='Run tests for specific service (e.g., audio, database)')
    parser.add_argument('--coverage', action='store_true',
                       help='Enable coverage reporting for service tests')
    
    args = parser.parse_args()
    
    # If no specific tests requested, show help
    if not any([args.mock, args.integration, args.services, args.comprehensive, args.all]):
        # Auto-enable services if specific service is requested
        if args.service:
            args.services = True
        else:
            parser.print_help()
            return
    
    # Prepare agent filter arguments
    agent_args = []
    if args.agent:
        agent_args.append(args.agent)
    elif args.agents:
        agent_args.extend(args.agents)
    
    test_runners = {
        'mock': os.path.join(os.path.dirname(__file__), 'mock', 'run_mock_tests.py'),
        'integration': os.path.join(os.path.dirname(__file__), 'integration', 'run_integration_tests.py'),
        'services': os.path.join(os.path.dirname(__file__), 'unit', 'services', 'run_service_tests.py'),
        'comprehensive': os.path.join(os.path.dirname(__file__), 'run_comprehensive_tests.py')
    }
    
    success = True
    
    # Run requested tests
    if args.all:
        tests_to_run = ['mock', 'integration', 'services', 'comprehensive']
    else:
        tests_to_run = []
        if args.mock:
            tests_to_run.append('mock')
        if args.integration:
            tests_to_run.append('integration')
        if args.services:
            tests_to_run.append('services')
        if args.comprehensive:
            tests_to_run.append('comprehensive')
    
    for test_type in tests_to_run:
        print(f"\n{'='*80}")
        print(f"🧪 Running {test_type.upper()} Tests")
        print(f"{'='*80}")
        
        try:
            # Build command with agent-specific arguments
            cmd = [sys.executable, test_runners[test_type]]
            
            if test_type == 'services':
                # Handle services-specific arguments
                if args.service:
                    cmd.extend(['--service', args.service])
                if args.coverage:
                    cmd.append('--coverage')
            elif agent_args:
                if test_type in ['integration', 'mock']:
                    # Both integration and mock tests expect comma-separated agents
                    cmd.extend(['--agents', ','.join(agent_args)])
                else:
                    # Other tests expect individual agent arguments
                    cmd.extend(agent_args)
                
            result = subprocess.run(cmd, cwd=os.path.dirname(test_runners[test_type]))
            if result.returncode != 0:
                success = False
                print(f"❌ {test_type.upper()} tests failed!")
            else:
                agent_info = f" for {', '.join(agent_args)}" if agent_args else ""
                print(f"✅ {test_type.upper()} tests{agent_info} completed successfully!")
        except Exception as e:
            print(f"❌ Error running {test_type} tests: {e}")
            success = False
    
    if success:
        print(f"\n🎉 All requested tests completed successfully!")
        sys.exit(0)
    else:
        print(f"\n💥 Some tests failed. Check the output above.")
        sys.exit(1)

if __name__ == "__main__":
    main()
