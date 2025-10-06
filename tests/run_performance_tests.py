#!/usr/bin/env python3
"""
Performance test runner for Amnesia Cero.
Runs comprehensive performance and load tests with detailed reporting.
"""

import pytest
import sys
import time
import json
from pathlib import Path
import argparse


def run_performance_tests(test_type="all", verbose=False, output_file=None):
    """
    Run performance tests with detailed reporting.
    
    Args:
        test_type: Type of tests to run ("all", "integration", "performance", "load")
        verbose: Enable verbose output
        output_file: File to save results to
    """
    
    # Test file mapping
    test_files = {
        "integration": ["tests/test_integration_e2e.py"],
        "performance": ["tests/test_performance.py"],
        "load": ["tests/test_load_testing.py"],
        "all": [
            "tests/test_integration_e2e.py",
            "tests/test_performance.py", 
            "tests/test_load_testing.py"
        ]
    }
    
    if test_type not in test_files:
        print(f"Invalid test type: {test_type}")
        print(f"Available types: {list(test_files.keys())}")
        return False
    
    # Prepare pytest arguments
    pytest_args = []
    
    # Add test files
    pytest_args.extend(test_files[test_type])
    
    # Add verbose flag
    if verbose:
        pytest_args.append("-v")
    
    # Add performance markers
    pytest_args.extend([
        "-m", "not slow",  # Skip slow tests by default
        "--tb=short",      # Short traceback format
        "--durations=10"   # Show 10 slowest tests
    ])
    
    # Add output options
    if output_file:
        pytest_args.extend([
            f"--junitxml={output_file}",
            "--html=performance_report.html",
            "--self-contained-html"
        ])
    
    print(f"Running {test_type} tests...")
    print(f"Command: pytest {' '.join(pytest_args)}")
    print("-" * 60)
    
    start_time = time.time()
    
    # Run tests
    exit_code = pytest.main(pytest_args)
    
    end_time = time.time()
    duration = end_time - start_time
    
    print("-" * 60)
    print(f"Tests completed in {duration:.2f} seconds")
    
    if exit_code == 0:
        print("✅ All tests passed!")
    else:
        print("❌ Some tests failed!")
    
    return exit_code == 0


def run_benchmark_suite():
    """Run a comprehensive benchmark suite."""
    
    print("🚀 Starting Amnesia Cero Performance Benchmark Suite")
    print("=" * 60)
    
    results = {}
    
    # Run integration tests
    print("\n📋 Running Integration Tests...")
    start_time = time.time()
    integration_success = run_performance_tests("integration", verbose=True)
    integration_time = time.time() - start_time
    results["integration"] = {
        "success": integration_success,
        "duration": integration_time
    }
    
    # Run performance tests
    print("\n⚡ Running Performance Tests...")
    start_time = time.time()
    performance_success = run_performance_tests("performance", verbose=True)
    performance_time = time.time() - start_time
    results["performance"] = {
        "success": performance_success,
        "duration": performance_time
    }
    
    # Run load tests
    print("\n🔥 Running Load Tests...")
    start_time = time.time()
    load_success = run_performance_tests("load", verbose=True)
    load_time = time.time() - start_time
    results["load"] = {
        "success": load_success,
        "duration": load_time
    }
    
    # Generate summary report
    print("\n" + "=" * 60)
    print("📊 BENCHMARK SUMMARY")
    print("=" * 60)
    
    total_time = sum(r["duration"] for r in results.values())
    passed_suites = sum(1 for r in results.values() if r["success"])
    total_suites = len(results)
    
    for suite_name, result in results.items():
        status = "✅ PASS" if result["success"] else "❌ FAIL"
        print(f"{suite_name.upper():12} | {status} | {result['duration']:6.2f}s")
    
    print("-" * 60)
    print(f"TOTAL TIME: {total_time:.2f}s")
    print(f"SUCCESS RATE: {passed_suites}/{total_suites} ({passed_suites/total_suites*100:.1f}%)")
    
    # Save results
    results_file = Path("performance_results.json")
    with open(results_file, "w") as f:
        json.dump({
            "timestamp": time.time(),
            "total_duration": total_time,
            "success_rate": passed_suites / total_suites,
            "results": results
        }, f, indent=2)
    
    print(f"📄 Results saved to: {results_file}")
    
    return passed_suites == total_suites


def main():
    """Main entry point for performance test runner."""
    
    parser = argparse.ArgumentParser(description="Run Amnesia Cero performance tests")
    parser.add_argument(
        "test_type", 
        nargs="?", 
        default="all",
        choices=["all", "integration", "performance", "load", "benchmark"],
        help="Type of tests to run"
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable verbose output"
    )
    parser.add_argument(
        "-o", "--output",
        help="Output file for test results"
    )
    parser.add_argument(
        "--slow",
        action="store_true", 
        help="Include slow tests"
    )
    
    args = parser.parse_args()
    
    if args.test_type == "benchmark":
        success = run_benchmark_suite()
    else:
        success = run_performance_tests(
            test_type=args.test_type,
            verbose=args.verbose,
            output_file=args.output
        )
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()