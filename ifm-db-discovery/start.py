"""
Quick start script for IFM DB Discovery Service.
Runs tests and starts the service.
"""
import sys
import subprocess
from pathlib import Path


def print_banner():
    """Print service banner"""
    print("=" * 60)
    print("IFM DB Discovery Service")
    print("=" * 60)
    print()


def run_tests():
    """Run basic tests"""
    print("Running basic tests...")
    print("-" * 60)
    
    test_file = Path(__file__).parent / "tests" / "test_basic.py"
    
    try:
        result = subprocess.run(
            [sys.executable, str(test_file)],
            capture_output=True,
            text=True
        )
        
        print(result.stdout)
        
        if result.returncode != 0:
            print("⚠️  Some tests failed, but continuing...")
            print(result.stderr)
        else:
            print("✓ All tests passed!")
        
        print("-" * 60)
        print()
        return True
        
    except Exception as e:
        print(f"✗ Error running tests: {e}")
        print("-" * 60)
        print()
        return False


def start_service():
    """Start the service"""
    print("Starting IFM DB Discovery Service...")
    print("-" * 60)
    print()
    print("Service will be available at: http://localhost:5690")
    print("API Documentation: http://localhost:5690/docs")
    print()
    print("Press Ctrl+C to stop")
    print("-" * 60)
    print()
    
    try:
        # Run the service
        subprocess.run([
            sys.executable, "-m", "src.api.app"
        ])
    except KeyboardInterrupt:
        print("\n\nService stopped by user")
    except Exception as e:
        print(f"\n\nError starting service: {e}")
        return False
    
    return True


def main():
    """Main entry point"""
    print_banner()
    
    # Run tests
    if not run_tests():
        response = input("Tests failed. Continue anyway? (y/N): ")
        if response.lower() != 'y':
            print("Exiting...")
            return 1
    
    # Start service
    start_service()
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
