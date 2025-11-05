#!/usr/bin/env python3
"""
Quick start script for IFM NLQ Service.
Runs basic tests and starts the service.
"""
import sys
import subprocess
from pathlib import Path

def main():
    """Run quick start"""
    print("=" * 70)
    print("IFM NLQ Service - Quick Start")
    print("=" * 70)
    print()
    
    # Check if we're in the right directory
    if not Path("config/config.yaml").exists():
        print("✗ Error: config/config.yaml not found")
        print("  Please run this script from the ifm-nlq-service directory")
        return 1
    
    # Run tests first
    print("Running basic tests...")
    print()
    
    try:
        result = subprocess.run(
            [sys.executable, "tests/test_basic.py"],
            check=False
        )
        
        if result.returncode != 0:
            print()
            print("⚠ Warning: Some tests failed")
            response = input("Continue anyway? (y/N): ")
            if response.lower() != 'y':
                return 1
    
    except Exception as e:
        print(f"✗ Error running tests: {e}")
        return 1
    
    print()
    print("=" * 70)
    print("Starting IFM NLQ Service...")
    print("=" * 70)
    print()
    print("Service will be available at: http://localhost:5689")
    print("API Documentation: http://localhost:5689/docs")
    print()
    print("Press Ctrl+C to stop")
    print()
    
    try:
        subprocess.run(
            [sys.executable, "-m", "src.api.app"],
            check=True
        )
    except KeyboardInterrupt:
        print("\n\nService stopped")
        return 0
    except Exception as e:
        print(f"\n✗ Error starting service: {e}")
        return 1
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
