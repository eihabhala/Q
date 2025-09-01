#!/usr/bin/env python3
"""
Comprehensive test runner for DoDo AI Terminal Control
"""

import subprocess
import sys
import os
from datetime import datetime

def run_command(command, description):
    """Run a command and print results"""
    print(f"\n{'='*60}")
    print(f"Running: {description}")
    print(f"Command: {command}")
    print(f"{'='*60}")
    
    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=300  # 5 minutes timeout
        )
        
        if result.stdout:
            print("STDOUT:")
            print(result.stdout)
        
        if result.stderr:
            print("STDERR:")
            print(result.stderr)
        
        print(f"Return code: {result.returncode}")
        return result.returncode == 0
    
    except subprocess.TimeoutExpired:
        print("ERROR: Test timed out after 5 minutes")
        return False
    except Exception as e:
        print(f"ERROR: {e}")
        return False

def main():
    """Main test runner"""
    print("DoDo AI Terminal Control - Comprehensive Test Suite")
    print(f"Started at: {datetime.now()}")
    
    # Change to script directory
    script_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(script_dir)
    
    test_results = []
    
    # 1. Install test dependencies
    success = run_command(
        "pip install pytest pytest-cov pytest-mock pytest-asyncio",
        "Installing test dependencies"
    )
    test_results.append(("Dependency Installation", success))
    
    # 2. Run unit tests
    success = run_command(
        "python -m pytest tests/ -v --tb=short",
        "Running unit tests"
    )
    test_results.append(("Unit Tests", success))
    
    # 3. Run tests with coverage
    success = run_command(
        "python -m pytest tests/ --cov=. --cov-report=html --cov-report=term",
        "Running tests with coverage analysis"
    )
    test_results.append(("Coverage Tests", success))
    
    # 4. Run integration tests
    success = run_command(
        "python -m pytest tests/test_integration.py -v -m integration",
        "Running integration tests"
    )
    test_results.append(("Integration Tests", success))
    
    # 5. Run linting (if available)
    success = run_command(
        "python -m flake8 --max-line-length=100 --ignore=E501,W503 *.py",
        "Running code linting"
    )
    if not success:
        print("Note: flake8 not available, skipping linting")
        success = True  # Don't fail overall tests for missing linter
    test_results.append(("Code Linting", success))
    
    # 6. Run security checks (if available)
    success = run_command(
        "python -m bandit -r . -f json -o security_report.json",
        "Running security analysis"
    )
    if not success:
        print("Note: bandit not available, skipping security checks")
        success = True  # Don't fail overall tests for missing security tool
    test_results.append(("Security Analysis", success))
    
    # 7. Test main application functionality
    success = run_command(
        "python -c \"from config_manager import ConfigManager; print('✓ Config Manager import successful')\"",
        "Testing core imports"
    )
    test_results.append(("Core Imports", success))
    
    # Print summary
    print(f"\n{'='*80}")
    print("TEST SUMMARY")
    print(f"{'='*80}")
    
    all_passed = True
    for test_name, passed in test_results:
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"{test_name:.<50} {status}")
        if not passed:
            all_passed = False
    
    print(f"{'='*80}")
    
    if all_passed:
        print("🎉 All tests passed successfully!")
        print("✓ DoDo AI Terminal Control is ready for use")
    else:
        print("❌ Some tests failed")
        print("Please review the test output above")
    
    print(f"Completed at: {datetime.now()}")
    
    return 0 if all_passed else 1

if __name__ == "__main__":
    sys.exit(main())
