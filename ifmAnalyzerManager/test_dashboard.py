#!/usr/bin/env python3
"""
Quick test script for the dashboard
Tests basic functionality without requiring Docker to be running
"""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from dashboard import Dashboard, Colors, ServiceConfig
    print(f"{Colors.GREEN}✓ Dashboard module imported successfully{Colors.RESET}")
except ImportError as e:
    print(f"{Colors.RED}✗ Failed to import dashboard module: {e}{Colors.RESET}")
    sys.exit(1)

def test_colors():
    """Test color codes"""
    print(f"\n{Colors.BOLD}Testing Colors:{Colors.RESET}")
    print(f"{Colors.GREEN}Green{Colors.RESET}")
    print(f"{Colors.RED}Red{Colors.RESET}")
    print(f"{Colors.YELLOW}Yellow{Colors.RESET}")
    print(f"{Colors.CYAN}Cyan{Colors.RESET}")
    print(f"{Colors.MAGENTA}Magenta{Colors.RESET}")
    print(f"✓ Colors work")

def test_service_config():
    """Test ServiceConfig class"""
    print(f"\n{Colors.BOLD}Testing ServiceConfig:{Colors.RESET}")
    service = ServiceConfig("Test Service", "test_container", 8080, "/health")
    assert service.name == "Test Service"
    assert service.container == "test_container"
    assert service.port == 8080
    assert service.health_endpoint == "/health"
    assert service.url == "http://localhost:8080/health"
    print("✓ ServiceConfig works")

def test_dashboard_init():
    """Test Dashboard initialization"""
    print(f"\n{Colors.BOLD}Testing Dashboard Initialization:{Colors.RESET}")
    dashboard = Dashboard()
    assert dashboard.running == True
    assert dashboard.last_update is None
    assert dashboard.error_message is None
    assert len(dashboard.SERVICES) == 8
    print(f"✓ Dashboard initializes correctly")
    print(f"  - Found {len(dashboard.SERVICES)} services configured")

def test_service_list():
    """Test service list"""
    print(f"\n{Colors.BOLD}Testing Service List:{Colors.RESET}")
    dashboard = Dashboard()
    
    expected_services = [
        "PostgreSQL",
        "Redis", 
        "DB Discovery",
        "Target App",
        "Celery Worker",
        "Proxy",
        "ML Trainer",
        "NLQ Service"
    ]
    
    for expected, service in zip(expected_services, dashboard.SERVICES):
        assert service.name == expected
        print(f"  ✓ {service.name} (port: {service.port or 'N/A'})")

def test_docker_check():
    """Test Docker availability check"""
    print(f"\n{Colors.BOLD}Testing Docker Check:{Colors.RESET}")
    dashboard = Dashboard()
    is_running = dashboard.check_docker_running()
    
    if is_running:
        print(f"{Colors.GREEN}✓ Docker is running and accessible{Colors.RESET}")
    else:
        print(f"{Colors.YELLOW}⚠ Docker is not running (this is OK for testing){Colors.RESET}")

def main():
    """Run all tests"""
    print(f"{Colors.CYAN}{Colors.BOLD}")
    print("=" * 60)
    print("  IFM Analyzer Dashboard - Quick Test")
    print("=" * 60)
    print(f"{Colors.RESET}\n")
    
    try:
        test_colors()
        test_service_config()
        test_dashboard_init()
        test_service_list()
        test_docker_check()
        
        print(f"\n{Colors.GREEN}{Colors.BOLD}{'=' * 60}{Colors.RESET}")
        print(f"{Colors.GREEN}{Colors.BOLD}All tests passed! Dashboard is ready to use.{Colors.RESET}")
        print(f"{Colors.GREEN}{Colors.BOLD}{'=' * 60}{Colors.RESET}\n")
        
        print(f"{Colors.CYAN}To start the dashboard:{Colors.RESET}")
        if os.name == 'nt':
            print(f"  {Colors.WHITE}dashboard.bat{Colors.RESET}")
        else:
            print(f"  {Colors.WHITE}./dashboard.sh{Colors.RESET}")
            print(f"  or")
            print(f"  {Colors.WHITE}python3 dashboard.py{Colors.RESET}")
        
        return 0
        
    except AssertionError as e:
        print(f"\n{Colors.RED}✗ Test failed: {e}{Colors.RESET}")
        return 1
    except Exception as e:
        print(f"\n{Colors.RED}✗ Unexpected error: {e}{Colors.RESET}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == '__main__':
    sys.exit(main())
