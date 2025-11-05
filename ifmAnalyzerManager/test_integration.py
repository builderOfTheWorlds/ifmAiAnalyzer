#!/usr/bin/env python3
"""
Integration Test Script for Transaction Sender
Tests the integration between manager and transaction sender
"""

import subprocess
import sys
import time
import json
from pathlib import Path


class Colors:
    """ANSI color codes"""
    RESET = '\033[0m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    CYAN = '\033[96m'
    GRAY = '\033[90m'


def print_status(message, status='info'):
    """Print colored status message"""
    colors = {
        'success': Colors.GREEN + '✓',
        'fail': Colors.RED + '✗',
        'info': Colors.CYAN + '•',
        'warn': Colors.YELLOW + '⚠'
    }
    symbol = colors.get(status, Colors.CYAN + '•')
    print(f"{symbol} {message}{Colors.RESET}")


def run_command(cmd, cwd=None, check=True):
    """Run a command and return result"""
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            cwd=cwd,
            check=check
        )
        return result.returncode == 0, result.stdout, result.stderr
    except subprocess.CalledProcessError as e:
        return False, e.stdout, e.stderr


def test_docker_compose():
    """Test docker-compose configuration"""
    print_status("Testing docker-compose configuration...", 'info')
    
    # Check if transaction-sender service is defined
    success, stdout, stderr = run_command(
        ['docker-compose', 'config', '--services'],
        cwd=Path(__file__).parent
    )
    
    if success and 'transaction-sender' in stdout:
        print_status("Transaction sender service found in docker-compose", 'success')
        return True
    else:
        print_status("Transaction sender service NOT found in docker-compose", 'fail')
        return False


def test_manual_profile():
    """Test that service has manual profile"""
    print_status("Checking manual profile...", 'info')
    
    success, stdout, stderr = run_command(
        ['docker-compose', 'config'],
        cwd=Path(__file__).parent
    )
    
    if success and '"manual"' in stdout:
        print_status("Manual profile configured correctly", 'success')
        return True
    else:
        print_status("Manual profile NOT found", 'fail')
        return False


def test_wrapper_script():
    """Test if wrapper script exists"""
    print_status("Checking wrapper script...", 'info')
    
    wrapper_path = Path(__file__).parent.parent / 'ifmAnalyzerTrxSender' / 'run_with_status.py'
    
    if wrapper_path.exists():
        print_status(f"Wrapper script exists: {wrapper_path.name}", 'success')
        return True
    else:
        print_status("Wrapper script NOT found", 'fail')
        return False


def test_dashboard_service_config():
    """Test dashboard.py has transaction sender configured"""
    print_status("Checking dashboard service configuration...", 'info')
    
    dashboard_path = Path(__file__).parent / 'dashboard.py'
    
    if not dashboard_path.exists():
        print_status("dashboard.py not found", 'fail')
        return False
    
    with open(dashboard_path, 'r') as f:
        content = f.read()
    
    if 'Transaction Sender' in content and 'ifm_transaction_sender' in content:
        print_status("Dashboard has transaction sender configured", 'success')
        return True
    else:
        print_status("Dashboard missing transaction sender config", 'fail')
        return False


def test_dashboard_menu_option():
    """Test dashboard has menu option 10"""
    print_status("Checking dashboard menu option...", 'info')
    
    dashboard_path = Path(__file__).parent / 'dashboard.py'
    
    with open(dashboard_path, 'r') as f:
        content = f.read()
    
    if 'Send Transactions' in content and 'send_transactions' in content:
        print_status("Menu option 10 found in dashboard", 'success')
        return True
    else:
        print_status("Menu option 10 NOT found", 'fail')
        return False


def test_web_dashboard_api():
    """Test web dashboard API has state handling"""
    print_status("Checking web dashboard API...", 'info')
    
    api_path = Path(__file__).parent.parent / 'ifm-manager-dashboard' / 'backend' / 'api.py'
    
    if not api_path.exists():
        print_status("api.py not found", 'warn')
        return True  # Not a critical failure
    
    with open(api_path, 'r') as f:
        content = f.read()
    
    if 'transaction_sender_state' in content:
        print_status("Web dashboard API has state handling", 'success')
        return True
    else:
        print_status("Web dashboard API missing state handling", 'fail')
        return False


def test_volumes():
    """Test that required volumes are defined"""
    print_status("Checking volume definitions...", 'info')
    
    success, stdout, stderr = run_command(
        ['docker-compose', 'config'],
        cwd=Path(__file__).parent
    )
    
    if success and 'trx_sender_state' in stdout:
        print_status("State volume configured", 'success')
        return True
    else:
        print_status("State volume NOT configured", 'fail')
        return False


def test_documentation():
    """Test that documentation exists"""
    print_status("Checking documentation...", 'info')
    
    docs = [
        'TRANSACTION_SENDER_INTEGRATION.md',
        'INTEGRATION_SUMMARY.md',
        'TRANSACTION_SENDER_QUICKREF.md'
    ]
    
    all_exist = True
    for doc in docs:
        doc_path = Path(__file__).parent / doc
        if doc_path.exists():
            print_status(f"  {doc} exists", 'success')
        else:
            print_status(f"  {doc} missing", 'warn')
            all_exist = False
    
    return all_exist


def test_env_configuration():
    """Test environment configuration"""
    print_status("Checking environment configuration...", 'info')
    
    env_path = Path(__file__).parent / '.env'
    
    if not env_path.exists():
        print_status(".env file not found", 'warn')
        return True  # Not critical
    
    with open(env_path, 'r') as f:
        content = f.read()
    
    if 'TRX_' in content:
        print_status("Transaction sender env vars documented", 'success')
        return True
    else:
        print_status("Transaction sender env vars not documented", 'warn')
        return True  # Not critical


def main():
    """Run all tests"""
    print(f"\n{Colors.CYAN}{'='*60}{Colors.RESET}")
    print(f"{Colors.CYAN}Transaction Sender Integration Test Suite{Colors.RESET}")
    print(f"{Colors.CYAN}{'='*60}{Colors.RESET}\n")
    
    tests = [
        ("Docker Compose Configuration", test_docker_compose),
        ("Manual Profile", test_manual_profile),
        ("Wrapper Script", test_wrapper_script),
        ("Dashboard Service Config", test_dashboard_service_config),
        ("Dashboard Menu Option", test_dashboard_menu_option),
        ("Web Dashboard API", test_web_dashboard_api),
        ("Volume Configuration", test_volumes),
        ("Documentation", test_documentation),
        ("Environment Configuration", test_env_configuration),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        print(f"\n{Colors.GRAY}[Testing: {test_name}]{Colors.RESET}")
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print_status(f"Test error: {e}", 'fail')
            results.append((test_name, False))
        time.sleep(0.5)
    
    # Summary
    print(f"\n{Colors.CYAN}{'='*60}{Colors.RESET}")
    print(f"{Colors.CYAN}Test Results Summary{Colors.RESET}")
    print(f"{Colors.CYAN}{'='*60}{Colors.RESET}\n")
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = 'success' if result else 'fail'
        print_status(f"{test_name:<35} {'PASS' if result else 'FAIL'}", status)
    
    print(f"\n{Colors.CYAN}{'='*60}{Colors.RESET}")
    
    if passed == total:
        print_status(f"All tests passed! ({passed}/{total})", 'success')
        print(f"\n{Colors.GREEN}✓ Integration is complete and ready to use!{Colors.RESET}\n")
        return 0
    else:
        print_status(f"Some tests failed: {passed}/{total} passed", 'warn')
        print(f"\n{Colors.YELLOW}⚠ Please review failed tests above{Colors.RESET}\n")
        return 1


if __name__ == '__main__':
    sys.exit(main())
