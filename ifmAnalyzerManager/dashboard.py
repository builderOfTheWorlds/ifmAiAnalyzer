#!/usr/bin/env python3
"""
IFM Analyzer Manager - CLI Dashboard
Interactive dashboard for monitoring and managing the IFM Analyzer microservices ecosystem
"""

import os
import sys
import time
import subprocess
import json
import threading
from datetime import datetime
from typing import Dict, List, Optional, Tuple
import urllib.request
import urllib.error

class Colors:
    """ANSI color codes for terminal output"""
    RESET = '\033[0m'
    BOLD = '\033[1m'
    RED = '\033[91m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    MAGENTA = '\033[95m'
    CYAN = '\033[96m'
    WHITE = '\033[97m'
    GRAY = '\033[90m'
    
    # Cursor control
    CLEAR_LINE = '\033[2K'
    MOVE_UP = '\033[F'
    HOME = '\033[H'
    CLEAR_SCREEN = '\033[2J'
    HIDE_CURSOR = '\033[?25l'
    SHOW_CURSOR = '\033[?25h'
    SAVE_CURSOR = '\033[s'
    RESTORE_CURSOR = '\033[u'

class ServiceConfig:
    """Configuration for each service"""
    def __init__(self, name: str, container: str, port: Optional[int], health_endpoint: Optional[str], manual_only: bool = False):
        self.name = name
        self.container = container
        self.port = port
        self.health_endpoint = health_endpoint
        self.url = f"http://localhost:{port}{health_endpoint}" if port and health_endpoint else None
        self.manual_only = manual_only

class Dashboard:
    """Main dashboard class"""
    
    SERVICES = [
        ServiceConfig("PostgreSQL", "ifm_postgres", 5432, None),
        ServiceConfig("Redis", "ifm_redis", 6379, None),
        ServiceConfig("DB Discovery", "ifm_db_discovery", 5690, "/health"),
        ServiceConfig("Target App", "ifm_target_app", 2345, "/ifmAnalyzerTestApp/health"),
        ServiceConfig("Celery Worker", "ifm_celery_worker", None, None),
        ServiceConfig("Proxy", "ifm_proxy", 5687, "/health"),
        ServiceConfig("ML Trainer", "ifm_ml_trainer", 5688, "/health"),
        ServiceConfig("NLQ Service", "ifm_nlq_service", 5689, "/health"),
        ServiceConfig("Web Dashboard", "ifm_dashboard", 5691, "/health"),
        ServiceConfig("Transaction Sender", "ifm_transaction_sender", None, None, manual_only=True),
    ]
    
    def __init__(self):
        self.running = True
        self.auto_refresh = False
        self.refresh_interval = 3  # seconds - default to 3 for smoother experience
        self.last_update = None
        self.error_message = None
        self.refresh_thread = None
        self.refresh_lock = threading.Lock()
        self.last_display = None  # Cache last display output
        self.display_lines = 0  # Track number of lines displayed
        self.input_active = False  # Flag to pause refresh during user input
        self.last_input_time = 0  # Track when input last changed
        self.input_timeout = 10  # Seconds before clearing stale input
        self.prompt_cleared = False  # Flag to indicate if prompt was cleared by timeout
        
    def clear_screen(self):
        """Clear the terminal screen"""
        os.system('cls' if os.name == 'nt' else 'clear')
    
    def move_cursor_up(self, lines: int):
        """Move cursor up N lines"""
        if lines > 0:
            print(f"\033[{lines}A", end='', flush=True)
    
    def clear_from_cursor(self):
        """Clear from cursor to end of screen"""
        print('\033[J', end='', flush=True)
    
    def check_docker_running(self) -> bool:
        """Check if Docker is running"""
        try:
            result = subprocess.run(
                ['docker', 'info'],
                capture_output=True,
                text=True,
                timeout=5
            )
            return result.returncode == 0
        except Exception:
            return False
    
    def get_container_status(self, container_name: str) -> Tuple[str, str]:
        """Get the status of a Docker container"""
        try:
            result = subprocess.run(
                ['docker', 'inspect', '-f', '{{.State.Status}}', container_name],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                status = result.stdout.strip()
                if status == 'running':
                    return 'running', Colors.GREEN
                elif status == 'exited':
                    return 'stopped', Colors.RED
                else:
                    return status, Colors.YELLOW
            else:
                return 'not found', Colors.GRAY
        except Exception as e:
            return 'error', Colors.RED
    
    def check_http_health(self, url: str) -> Tuple[bool, str]:
        """Check HTTP health endpoint"""
        try:
            req = urllib.request.Request(url, method='GET')
            with urllib.request.urlopen(req, timeout=2) as response:
                if response.status == 200:
                    return True, "healthy"
                else:
                    return False, f"status {response.status}"
        except urllib.error.URLError as e:
            return False, "unreachable"
        except Exception as e:
            return False, str(e)[:20]
    
    def get_service_status(self, service: ServiceConfig) -> Dict:
        """Get comprehensive status for a service"""
        container_status, color = self.get_container_status(service.container)
        
        health_status = None
        health_color = Colors.GRAY
        
        if container_status == 'running' and service.url:
            is_healthy, health_msg = self.check_http_health(service.url)
            if is_healthy:
                health_status = "[OK] healthy"
                health_color = Colors.GREEN
            else:
                health_status = f"[X] {health_msg}"
                health_color = Colors.YELLOW
        elif container_status == 'running' and not service.url:
            # For services without HTTP health checks
            health_status = "running"
            health_color = Colors.GREEN
        
        return {
            'name': service.name,
            'container': service.container,
            'port': service.port,
            'container_status': container_status,
            'container_color': color,
            'health_status': health_status,
            'health_color': health_color,
            'manual_only': service.manual_only
        }
    
    def get_all_services_status(self) -> List[Dict]:
        """Get status for all services"""
        return [self.get_service_status(service) for service in self.SERVICES]
    
    def count_running_services(self, statuses: List[Dict]) -> Tuple[int, int]:
        """Count running and healthy services"""
        running = sum(1 for s in statuses if s['container_status'] == 'running')
        total = len(statuses)
        return running, total
    
    def build_display(self) -> str:
        """Build the complete display as a string"""
        lines = []
        
        # Header
        lines.append(f"{Colors.BOLD}{Colors.CYAN}{'=' * 80}{Colors.RESET}")
        lines.append(f"{Colors.BOLD}{Colors.CYAN}          IFM ANALYZER MANAGER - CLI DASHBOARD          {Colors.RESET}")
        lines.append(f"{Colors.BOLD}{Colors.CYAN}{'=' * 80}{Colors.RESET}")
        
        refresh_status = f"AUTO-REFRESH: {Colors.GREEN}ON{Colors.RESET} ({self.refresh_interval}s)" if self.auto_refresh else f"AUTO-REFRESH: {Colors.GRAY}OFF{Colors.RESET}"
        lines.append(f"{Colors.GRAY}Last Update: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  |  {refresh_status}{Colors.RESET}")
        lines.append("")
        
        # Check Docker
        if not self.check_docker_running():
            lines.append(f"{Colors.RED}ERROR: Docker is not running!{Colors.RESET}")
            lines.append("Please start Docker Desktop and try again.")
            return '\n'.join(lines)
        
        # Get status
        statuses = self.get_all_services_status()
        
        # Services table
        lines.append(f"{Colors.BOLD}SERVICE STATUS{Colors.RESET}")
        lines.append("-" * 90)
        lines.append(f"{'Service':<30} {'Container':<20} {'Port':<8} {'Status':<12} {'Health':<15}")
        lines.append("-" * 90)
        
        for status in statuses:
            port_str = str(status['port']) if status['port'] else '-'
            health_str = status['health_status'] if status['health_status'] else '-'
            
            # Add manual indicator for manual-only services
            name_display = status['name']
            if status.get('manual_only'):
                name_display = f"{status['name']} {Colors.GRAY}[Manual]{Colors.RESET}"
            
            line = (f"{name_display:<30} "
                   f"{status['container']:<20} "
                   f"{port_str:<8} "
                   f"{status['container_color']}{status['container_status']:<12}{Colors.RESET} "
                   f"{status['health_color']}{health_str:<15}{Colors.RESET}")
            lines.append(line)
        
        lines.append("-" * 90)
        running, total = self.count_running_services(statuses)
        lines.append(f"Running Services: {Colors.GREEN if running == total else Colors.YELLOW}{running}/{total}{Colors.RESET}")
        lines.append("")
        
        # Menu
        lines.append(f"{Colors.BOLD}ACTIONS{Colors.RESET}")
        lines.append("-" * 80)
        lines.append(f"{Colors.GREEN}1.{Colors.RESET} Start All Services")
        lines.append(f"{Colors.YELLOW}2.{Colors.RESET} Stop All Services")
        lines.append(f"{Colors.BLUE}3.{Colors.RESET} Restart All Services")
        lines.append(f"{Colors.CYAN}4.{Colors.RESET} View Logs (All Services)")
        lines.append(f"{Colors.CYAN}5.{Colors.RESET} View Logs (Specific Service)")
        lines.append(f"{Colors.MAGENTA}6.{Colors.RESET} Run Health Check Script")
        lines.append(f"{Colors.YELLOW}7.{Colors.RESET} Reset Database (WARNING: Deletes Data!)")
        lines.append(f"{Colors.BLUE}8.{Colors.RESET} Rebuild Services")
        lines.append(f"{Colors.CYAN}9.{Colors.RESET} Docker Compose Status")
        lines.append(f"{Colors.MAGENTA}10.{Colors.RESET} Send Transactions (Manual)")
        lines.append(f"{Colors.RED}11.{Colors.RESET} Reset Docker Networks (Fix Network Errors)")
        lines.append(f"{Colors.YELLOW}12.{Colors.RESET} Clean Up Orphaned Containers")
        lines.append(f"{Colors.RED}{Colors.BOLD}13.{Colors.RESET} Full Reset (Database + Networks + Cleanup)")
        
        if self.auto_refresh:
            lines.append(f"{Colors.YELLOW}a.{Colors.RESET} Stop Auto-Refresh")
        else:
            lines.append(f"{Colors.GREEN}a.{Colors.RESET} Start Auto-Refresh")
        
        lines.append(f"{Colors.MAGENTA}s.{Colors.RESET} Set Refresh Interval (current: {self.refresh_interval}s)")
        lines.append(f"{Colors.WHITE}r.{Colors.RESET} Refresh Status Now")
        lines.append(f"{Colors.RED}q.{Colors.RESET} Quit")
        lines.append("-" * 80)
        
        if self.error_message:
            lines.append(f"{Colors.RED}Error: {self.error_message}{Colors.RESET}")
            lines.append("")
        
        return '\n'.join(lines)
    
    def display_dashboard(self):
        """Display the main dashboard"""
        # Check if input has been stale for too long
        if self.input_active:
            time_since_input = time.time() - self.last_input_time
            if time_since_input > self.input_timeout:
                # Input has been stale for too long, force a refresh
                # This will clear the stale prompt
                self.input_active = False
                self.prompt_cleared = True
            else:
                # Still within timeout, don't refresh
                return
            
        with self.refresh_lock:
            display_text = self.build_display()
            
            if self.auto_refresh and self.last_display is not None:
                # In auto-refresh mode, clear screen and redraw
                # Use Home + Clear Screen for reliable positioning
                print(f"{Colors.HOME}{Colors.CLEAR_SCREEN}", end='', flush=True)
            else:
                # Initial display or manual refresh
                if not self.auto_refresh:
                    self.clear_screen()
            
            # Always print the display
            print(display_text, flush=True)
            
            # Track lines for next refresh
            self.display_lines = display_text.count('\n') + 1
            self.last_display = display_text
    
    def auto_refresh_worker(self):
        """Background thread for auto-refresh"""
        while self.auto_refresh and self.running:
            time.sleep(self.refresh_interval)
            if self.auto_refresh and self.running:
                self.display_dashboard()
    
    def toggle_auto_refresh(self):
        """Toggle auto-refresh on/off"""
        self.auto_refresh = not self.auto_refresh
        
        if self.auto_refresh:
            # Clear screen and reset display cache for fresh start
            self.clear_screen()
            self.last_display = None
            self.display_lines = 0
            
            # Display initial state
            self.display_dashboard()
            
            # Start refresh thread
            self.refresh_thread = threading.Thread(target=self.auto_refresh_worker, daemon=True)
            self.refresh_thread.start()
            # No status messages - they interfere with the display
        else:
            # Stop refresh thread
            self.last_display = None  # Reset display cache
            self.display_lines = 0
            # Clear screen for clean display after stopping auto-refresh
            self.clear_screen()
    
    def set_refresh_interval(self):
        """Set the refresh interval"""
        self.auto_refresh = False  # Temporarily stop
        print(f"\n{Colors.CYAN}Current refresh interval: {self.refresh_interval}s{Colors.RESET}")
        print(f"{Colors.GRAY}Recommended: 1-5 seconds (3s is good for most terminals){Colors.RESET}")
        
        try:
            self.input_active = True
            new_interval = input(f"{Colors.CYAN}Enter new interval in seconds (or 'c' to cancel): {Colors.RESET}").strip()
            self.input_active = False
            
            if new_interval.lower() == 'c':
                return
            
            interval = float(new_interval)
            if interval < 1:
                print(f"{Colors.YELLOW}Warning: Minimum interval is 1s{Colors.RESET}")
                interval = 1
            elif interval > 60:
                print(f"{Colors.YELLOW}Warning: Maximum interval is 60s{Colors.RESET}")
                interval = 60
            
            self.refresh_interval = interval
            print(f"{Colors.GREEN}Refresh interval set to {self.refresh_interval}s{Colors.RESET}")
            time.sleep(2)
        except ValueError:
            self.input_active = False
            print(f"{Colors.RED}Invalid interval{Colors.RESET}")
            time.sleep(2)
        except KeyboardInterrupt:
            self.input_active = False
            print(f"\n{Colors.YELLOW}Cancelled.{Colors.RESET}")
            time.sleep(1)
    
    def start_services(self):
        """Start all services"""
        was_auto = self.auto_refresh
        self.auto_refresh = False
        
        print(f"\n{Colors.YELLOW}Starting all services...{Colors.RESET}")
        try:
            # Set environment to disable Docker Compose fancy output
            env = os.environ.copy()
            env['COMPOSE_ANSI'] = 'never'
            
            subprocess.run(
                ['docker-compose', 'up', '-d'],
                cwd=os.path.dirname(os.path.abspath(__file__)),
                check=True,
                env=env
            )
            print(f"{Colors.GREEN}Services started successfully!{Colors.RESET}")
            time.sleep(2)
        except subprocess.CalledProcessError as e:
            self.error_message = f"Failed to start services: {e}"
            print(f"{Colors.RED}{self.error_message}{Colors.RESET}")
            time.sleep(3)
        
        if was_auto:
            self.auto_refresh = True
            self.refresh_thread = threading.Thread(target=self.auto_refresh_worker, daemon=True)
            self.refresh_thread.start()
    
    def stop_services(self):
        """Stop all services"""
        was_auto = self.auto_refresh
        self.auto_refresh = False
        
        print(f"\n{Colors.YELLOW}Stopping all services...{Colors.RESET}")
        try:
            # Set environment to disable Docker Compose fancy output
            env = os.environ.copy()
            env['COMPOSE_ANSI'] = 'never'
            
            subprocess.run(
                ['docker-compose', 'down'],
                cwd=os.path.dirname(os.path.abspath(__file__)),
                check=True,
                env=env
            )
            print(f"{Colors.GREEN}Services stopped successfully!{Colors.RESET}")
            time.sleep(2)
        except subprocess.CalledProcessError as e:
            self.error_message = f"Failed to stop services: {e}"
            print(f"{Colors.RED}{self.error_message}{Colors.RESET}")
            time.sleep(3)
        
        if was_auto:
            self.auto_refresh = True
            self.refresh_thread = threading.Thread(target=self.auto_refresh_worker, daemon=True)
            self.refresh_thread.start()
    
    def restart_services(self):
        """Restart all services"""
        was_auto = self.auto_refresh
        self.auto_refresh = False
        
        print(f"\n{Colors.YELLOW}Restarting all services...{Colors.RESET}")
        try:
            # Set environment to disable Docker Compose fancy output
            env = os.environ.copy()
            env['COMPOSE_ANSI'] = 'never'
            
            subprocess.run(
                ['docker-compose', 'restart'],
                cwd=os.path.dirname(os.path.abspath(__file__)),
                check=True,
                env=env
            )
            print(f"{Colors.GREEN}Services restarted successfully!{Colors.RESET}")
            time.sleep(2)
        except subprocess.CalledProcessError as e:
            self.error_message = f"Failed to restart services: {e}"
            print(f"{Colors.RED}{self.error_message}{Colors.RESET}")
            time.sleep(3)
        
        if was_auto:
            self.auto_refresh = True
            self.refresh_thread = threading.Thread(target=self.auto_refresh_worker, daemon=True)
            self.refresh_thread.start()
    
    def view_all_logs(self):
        """View logs for all services"""
        self.auto_refresh = False
        self.last_display = None
        print(f"\n{Colors.CYAN}Opening logs for all services (Ctrl+C to exit)...{Colors.RESET}")
        time.sleep(1)
        try:
            subprocess.run(
                ['docker-compose', 'logs', '-f'],
                cwd=os.path.dirname(os.path.abspath(__file__))
            )
        except KeyboardInterrupt:
            print(f"\n{Colors.YELLOW}Logs closed.{Colors.RESET}")
            time.sleep(1)
    
    def view_service_logs(self):
        """View logs for a specific service"""
        self.auto_refresh = False
        self.last_display = None
        print(f"\n{Colors.CYAN}Select a service:{Colors.RESET}")
        for i, service in enumerate(self.SERVICES, 1):
            print(f"{i}. {service.name} ({service.container})")
        
        try:
            self.input_active = True
            choice = input(f"\n{Colors.CYAN}Enter service number (or 'c' to cancel): {Colors.RESET}").strip()
            self.input_active = False
            
            if choice.lower() == 'c':
                return
            
            idx = int(choice) - 1
            if 0 <= idx < len(self.SERVICES):
                service = self.SERVICES[idx]
                print(f"\n{Colors.CYAN}Opening logs for {service.name} (Ctrl+C to exit)...{Colors.RESET}")
                time.sleep(1)
                
                subprocess.run(
                    ['docker', 'logs', '-f', service.container],
                    cwd=os.path.dirname(os.path.abspath(__file__))
                )
            else:
                print(f"{Colors.RED}Invalid selection{Colors.RESET}")
                time.sleep(2)
        except (ValueError, KeyboardInterrupt):
            self.input_active = False
            print(f"\n{Colors.YELLOW}Cancelled.{Colors.RESET}")
            time.sleep(1)
    
    def run_health_check(self):
        """Run the health check script"""
        self.auto_refresh = False
        self.last_display = None
        print(f"\n{Colors.CYAN}Running health check...{Colors.RESET}")
        script_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'scripts')
        
        if os.name == 'nt':  # Windows
            script = os.path.join(script_dir, 'health-check.bat')
        else:  # Linux/Mac
            script = os.path.join(script_dir, 'health-check.sh')
        
        try:
            subprocess.run([script], cwd=script_dir, check=True)
            self.input_active = True
            input(f"\n{Colors.GREEN}Press Enter to continue...{Colors.RESET}")
            self.input_active = False
        except subprocess.CalledProcessError as e:
            print(f"{Colors.RED}Health check failed: {e}{Colors.RESET}")
            self.input_active = True
            input(f"\nPress Enter to continue...")
            self.input_active = False
    
    def reset_database(self):
        """Reset the database (with confirmation)"""
        self.auto_refresh = False
        self.last_display = None
        print(f"\n{Colors.RED}WARNING: This will delete ALL data in the database!{Colors.RESET}")
        
        self.input_active = True
        confirm = input(f"{Colors.YELLOW}Type 'yes' to confirm: {Colors.RESET}").strip().lower()
        self.input_active = False
        
        if confirm == 'yes':
            print(f"\n{Colors.RED}Resetting database...{Colors.RESET}")
            
            # Set environment to disable Docker Compose fancy output
            env = os.environ.copy()
            env['COMPOSE_ANSI'] = 'never'
            
            try:
                subprocess.run(
                    ['docker-compose', 'down', '-v'],
                    cwd=os.path.dirname(os.path.abspath(__file__)),
                    check=True,
                    env=env
                )
                subprocess.run(
                    ['docker-compose', 'up', '-d', 'postgres'],
                    cwd=os.path.dirname(os.path.abspath(__file__)),
                    check=True,
                    env=env
                )
                print(f"{Colors.GREEN}Database reset successfully!{Colors.RESET}")
            except subprocess.CalledProcessError as e:
                print(f"{Colors.RED}Failed to reset database: {e}{Colors.RESET}")
            
            time.sleep(2)
        else:
            print(f"{Colors.YELLOW}Database reset cancelled.{Colors.RESET}")
            time.sleep(1)
    
    # def rebuild_services(self):
    #     """Rebuild all services"""
    #     self.auto_refresh = False
    #     self.last_display = None
    #     print(f"\n{Colors.YELLOW}Rebuilding all services...{Colors.RESET}")
    #     print("This may take several minutes...")
    #     try:
    #         # Set environment to disable Docker Compose fancy output
    #         env = os.environ.copy()
    #         env['COMPOSE_ANSI'] = 'never'
            
    #         subprocess.run(
    #             ['docker-compose', 'up', '-d', '--build'],
    #             cwd=os.path.dirname(os.path.abspath(__file__)),
    #             check=True,
    #             env=env
    #         )
    #         print(f"{Colors.GREEN}Services rebuilt successfully!{Colors.RESET}")
    #         time.sleep(2)
    #     except subprocess.CalledProcessError as e:
    #         self.error_message = f"Failed to rebuild services: {e}"
    #         print(f"{Colors.RED}{self.error_message}{Colors.RESET}")
    #         time.sleep(3)
    def rebuild_services(self):
        """Rebuild all services and stream output to monitor progress"""
        self.auto_refresh = False
        self.last_display = None
        
        # --- Pre-command setup ---
        print(f"\n{Colors.YELLOW}Rebuilding all services... (Ctrl+C to interrupt){Colors.RESET}")
        print("This may take several minutes...")
        
        # Set environment to disable Docker Compose fancy output but keep streaming
        env = os.environ.copy()
        env['COMPOSE_ANSI'] = 'never'
        
        command = ['docker-compose', 'up', '-d', '--build']
        
        try:
            # 💡 Use Popen to allow real-time output streaming
            process = subprocess.Popen(
                command,
                cwd=os.path.dirname(os.path.abspath(__file__)),
                stdout=subprocess.PIPE,  # Capture stdout for streaming
                stderr=subprocess.STDOUT, # Direct stderr to stdout for easier single stream
                text=True,
                encoding='utf-8',
                bufsize=1, # Line-buffered output
                env=env
            )
            
            # 💡 Stream the output line by line
            for line in iter(process.stdout.readline, ''):
                sys.stdout.write(line)
                sys.stdout.flush()
                
            # Wait for the process to complete and get the return code
            process.wait()
            
            if process.returncode == 0:
                print(f"{Colors.GREEN}Services rebuilt successfully!{Colors.RESET}")
            else:
                raise subprocess.CalledProcessError(process.returncode, command)

            time.sleep(2)
            
        except subprocess.CalledProcessError as e:
            self.error_message = f"Failed to rebuild services. Exited with code {e.returncode}."
            print(f"{Colors.RED}ERROR: {self.error_message}{Colors.RESET}")
            time.sleep(3)
        except KeyboardInterrupt:
            # Handle user interruption (Ctrl+C)
            print(f"\n{Colors.YELLOW}Build interrupted by user. Cleaning up...{Colors.RESET}")
            process.terminate() # Kill the docker-compose process
            process.wait()
            time.sleep(1)
        except Exception as e:
            self.error_message = f"An unexpected error occurred during rebuild: {e}"
            print(f"{Colors.RED}ERROR: {self.error_message}{Colors.RESET}")
            time.sleep(3)

            
    
    def show_docker_compose_status(self):
        """Show docker-compose ps status"""
        self.auto_refresh = False
        self.last_display = None
        print(f"\n{Colors.CYAN}Docker Compose Status:{Colors.RESET}\n")
        try:
            subprocess.run(
                ['docker-compose', 'ps'],
                cwd=os.path.dirname(os.path.abspath(__file__)),
                check=True
            )
            self.input_active = True
            input(f"\n{Colors.GREEN}Press Enter to continue...{Colors.RESET}")
            self.input_active = False
        except subprocess.CalledProcessError as e:
            print(f"{Colors.RED}Failed to get status: {e}{Colors.RESET}")
            self.input_active = True
            input(f"\nPress Enter to continue...")
            self.input_active = False
    
    def send_transactions(self):
        """Run the transaction sender service"""
        self.auto_refresh = False
        self.last_display = None
        
        print(f"\n{Colors.CYAN}{'='*60}{Colors.RESET}")
        print(f"{Colors.CYAN}Transaction Sender{Colors.RESET}")
        print(f"{Colors.CYAN}{'='*60}{Colors.RESET}\n")
        
        # Check if proxy is running
        proxy_status, _ = self.get_container_status('ifm_proxy')
        if proxy_status != 'running':
            print(f"{Colors.RED}Error: Proxy service is not running!{Colors.RESET}")
            print(f"{Colors.YELLOW}Please start the proxy service first.{Colors.RESET}")
            self.input_active = True
            input(f"\n{Colors.GRAY}Press Enter to continue...{Colors.RESET}")
            self.input_active = False
            return
        
        print(f"{Colors.GRAY}This will run the transaction sender with the configurations from:{Colors.RESET}")
        print(f"{Colors.GRAY}  ../ifmAnalyzerTrxSender/.env{Colors.RESET}\n")
        
        self.input_active = True
        confirm = input(f"{Colors.YELLOW}Do you want to proceed? (yes/no): {Colors.RESET}").strip().lower()
        self.input_active = False
        
        if confirm != 'yes':
            print(f"{Colors.YELLOW}Transaction sending cancelled.{Colors.RESET}")
            time.sleep(1)
            return
        
        # Clean up any existing transaction sender container first
        print(f"\n{Colors.GRAY}Cleaning up previous transaction sender container...{Colors.RESET}")
        try:
            subprocess.run(
                ['docker', 'rm', '-f', 'ifm_transaction_sender'],
                capture_output=True,
                stderr=subprocess.DEVNULL
            )
        except:
            pass  # Container might not exist, that's fine
        
        print(f"\n{Colors.CYAN}Starting transaction sender...{Colors.RESET}")
        print(f"{Colors.GRAY}Press Ctrl+C to stop{Colors.RESET}\n")
        print(f"{Colors.CYAN}{'='*60}{Colors.RESET}\n")
        
        try:
            # Set environment to disable Docker Compose fancy output
            env = os.environ.copy()
            env['COMPOSE_ANSI'] = 'never'
            
            # Run the transaction sender with the manual profile
            result = subprocess.run(
                ['docker-compose', '--profile', 'manual', 'up', 'transaction-sender'],
                cwd=os.path.dirname(os.path.abspath(__file__)),
                env=env
            )
            
            print(f"\n{Colors.CYAN}{'='*60}{Colors.RESET}")
            
            if result.returncode == 0:
                print(f"{Colors.GREEN}Transaction sending completed successfully!{Colors.RESET}")
            else:
                print(f"{Colors.YELLOW}Transaction sender exited with code {result.returncode}{Colors.RESET}")
            
            self.input_active = True
            input(f"\n{Colors.GRAY}Press Enter to continue...{Colors.RESET}")
            self.input_active = False
            
        except KeyboardInterrupt:
            print(f"\n\n{Colors.YELLOW}Transaction sending interrupted by user.{Colors.RESET}")
            print(f"{Colors.GRAY}Stopping container...{Colors.RESET}")
            
            try:
                subprocess.run(
                    ['docker-compose', '--profile', 'manual', 'down'],
                    cwd=os.path.dirname(os.path.abspath(__file__)),
                    timeout=10
                )
            except:
                pass
            
            time.sleep(2)
        except Exception as e:
            print(f"\n{Colors.RED}Error running transaction sender: {e}{Colors.RESET}")
            self.input_active = True
            input(f"\n{Colors.GRAY}Press Enter to continue...{Colors.RESET}")
            self.input_active = False
    
    def reset_networks(self):
        """Reset Docker networks to fix network errors"""
        self.auto_refresh = False
        self.last_display = None
        
        print(f"\n{Colors.CYAN}{'='*70}{Colors.RESET}")
        print(f"{Colors.CYAN}Reset Docker Networks{Colors.RESET}")
        print(f"{Colors.CYAN}{'='*70}{Colors.RESET}\n")
        
        print(f"{Colors.GRAY}This fixes errors like:{Colors.RESET}")
        print(f"{Colors.GRAY}  'failed to set up container networking: network ... not found'{Colors.RESET}\n")
        
        print(f"{Colors.YELLOW}This will:{Colors.RESET}")
        print(f"  1. Stop all containers")
        print(f"  2. Remove the 'ifm_shared_network' network")
        print(f"  3. Recreate the network with fresh configuration")
        print(f"\n{Colors.GRAY}Note: You'll need to manually start services after this.{Colors.RESET}\n")
        
        self.input_active = True
        confirm = input(f"{Colors.YELLOW}Type 'yes' to confirm network reset: {Colors.RESET}").strip().lower()
        self.input_active = False
        
        if confirm != 'yes':
            print(f"{Colors.YELLOW}Network reset cancelled.{Colors.RESET}")
            time.sleep(1)
            return
        
        print(f"\n{Colors.CYAN}Step 1: Stopping all containers...{Colors.RESET}")
        try:
            # Set environment to disable Docker Compose fancy output
            env = os.environ.copy()
            env['COMPOSE_ANSI'] = 'never'
            
            subprocess.run(
                ['docker-compose', 'down'],
                cwd=os.path.dirname(os.path.abspath(__file__)),
                check=True,
                capture_output=True,
                env=env
            )
            print(f"{Colors.GREEN}[OK] Containers stopped{Colors.RESET}")
        except subprocess.CalledProcessError as e:
            print(f"{Colors.YELLOW}[WARN] Warning stopping containers: {e.stderr.decode() if e.stderr else str(e)}{Colors.RESET}")
        
        print(f"\n{Colors.CYAN}Step 2: Removing ifm_shared_network...{Colors.RESET}")
        try:
            result = subprocess.run(
                ['docker', 'network', 'rm', 'ifm_shared_network'],
                capture_output=True,
                text=True
            )
            if result.returncode == 0:
                print(f"{Colors.GREEN}[OK] Network removed successfully{Colors.RESET}")
            else:
                # Network might not exist, which is fine
                if 'not found' in result.stderr.lower():
                    print(f"{Colors.GRAY}[OK] Network didn't exist (already clean){Colors.RESET}")
                else:
                    print(f"{Colors.YELLOW}[WARN] {result.stderr.strip()}{Colors.RESET}")
        except Exception as e:
            print(f"{Colors.YELLOW}[WARN] Warning removing network: {e}{Colors.RESET}")
        
        print(f"\n{Colors.CYAN}Step 3: Recreating network with docker-compose...{Colors.RESET}")
        try:
            # Set environment to disable Docker Compose fancy output
            env = os.environ.copy()
            env['COMPOSE_ANSI'] = 'never'
            
            # Create network by running docker-compose config (which validates and creates networks)
            subprocess.run(
                ['docker-compose', 'config'],
                cwd=os.path.dirname(os.path.abspath(__file__)),
                check=True,
                capture_output=True,
                env=env
            )
            print(f"{Colors.GREEN}[OK] Network configuration validated{Colors.RESET}")
        except subprocess.CalledProcessError as e:
            print(f"{Colors.RED}[FAIL] Failed to validate configuration{Colors.RESET}")
            print(f"{Colors.RED}{e.stderr.decode() if e.stderr else str(e)}{Colors.RESET}")
        
        print(f"\n{Colors.CYAN}{'='*70}{Colors.RESET}")
        print(f"{Colors.GREEN}Network reset complete!{Colors.RESET}")
        print(f"{Colors.GRAY}You can now start services using option 1.{Colors.RESET}")
        print(f"{Colors.CYAN}{'='*70}{Colors.RESET}\n")
        
        self.input_active = True
        input(f"{Colors.GRAY}Press Enter to continue...{Colors.RESET}")
        self.input_active = False
    
    def cleanup_orphaned_containers(self):
        """Clean up orphaned containers that might be causing network issues"""
        self.auto_refresh = False
        self.last_display = None
        
        print(f"\n{Colors.CYAN}{'='*70}{Colors.RESET}")
        print(f"{Colors.CYAN}Clean Up Orphaned Containers{Colors.RESET}")
        print(f"{Colors.CYAN}{'='*70}{Colors.RESET}\n")
        
        print(f"{Colors.YELLOW}This will:{Colors.RESET}")
        print(f"  1. List all stopped/orphaned containers")
        print(f"  2. Remove containers that are no longer needed")
        print(f"  3. Clean up any dangling networks")
        print(f"\n{Colors.GRAY}Note: This only affects stopped containers.{Colors.RESET}\n")
        
        self.input_active = True
        confirm = input(f"{Colors.YELLOW}Type 'yes' to confirm cleanup: {Colors.RESET}").strip().lower()
        self.input_active = False
        
        if confirm != 'yes':
            print(f"{Colors.YELLOW}Cleanup cancelled.{Colors.RESET}")
            time.sleep(1)
            return
        
        print(f"\n{Colors.CYAN}Step 1: Finding orphaned containers...{Colors.RESET}")
        try:
            # List stopped containers
            result = subprocess.run(
                ['docker', 'ps', '-a', '--filter', 'status=exited', '--format', '{{.Names}}'],
                capture_output=True,
                text=True,
                check=True
            )
            
            stopped_containers = [c.strip() for c in result.stdout.split('\n') if c.strip()]
            
            if stopped_containers:
                print(f"{Colors.YELLOW}Found {len(stopped_containers)} stopped container(s):{Colors.RESET}")
                for container in stopped_containers:
                    print(f"  - {container}")
            else:
                print(f"{Colors.GREEN}[OK] No stopped containers found{Colors.RESET}")
        except subprocess.CalledProcessError as e:
            print(f"{Colors.RED}[FAIL] Failed to list containers: {e}{Colors.RESET}")
            stopped_containers = []
        
        print(f"\n{Colors.CYAN}Step 2: Removing orphaned containers...{Colors.RESET}")
        try:
            result = subprocess.run(
                ['docker', 'container', 'prune', '-f'],
                capture_output=True,
                text=True,
                check=True
            )
            print(f"{Colors.GREEN}[OK] Orphaned containers removed{Colors.RESET}")
            if result.stdout.strip():
                print(f"{Colors.GRAY}{result.stdout.strip()}{Colors.RESET}")
        except subprocess.CalledProcessError as e:
            print(f"{Colors.RED}[FAIL] Failed to remove containers: {e}{Colors.RESET}")
        
        print(f"\n{Colors.CYAN}Step 3: Cleaning up dangling networks...{Colors.RESET}")
        try:
            result = subprocess.run(
                ['docker', 'network', 'prune', '-f'],
                capture_output=True,
                text=True,
                check=True
            )
            print(f"{Colors.GREEN}[OK] Dangling networks removed{Colors.RESET}")
            if result.stdout.strip() and 'No' not in result.stdout:
                print(f"{Colors.GRAY}{result.stdout.strip()}{Colors.RESET}")
        except subprocess.CalledProcessError as e:
            print(f"{Colors.RED}[FAIL] Failed to clean networks: {e}{Colors.RESET}")
        
        print(f"\n{Colors.CYAN}{'='*70}{Colors.RESET}")
        print(f"{Colors.GREEN}Cleanup complete!{Colors.RESET}")
        print(f"{Colors.CYAN}{'='*70}{Colors.RESET}\n")
        
        self.input_active = True
        input(f"{Colors.GRAY}Press Enter to continue...{Colors.RESET}")
        self.input_active = False
    
    def full_reset(self):
        """Perform a complete system reset (database, networks, cleanup, rebuild)"""
        self.auto_refresh = False
        self.last_display = None
        
        print(f"\n{Colors.RED}{Colors.BOLD}{'='*70}{Colors.RESET}")
        print(f"{Colors.RED}{Colors.BOLD}FULL SYSTEM RESET{Colors.RESET}")
        print(f"{Colors.RED}{Colors.BOLD}{'='*70}{Colors.RESET}\n")
        
        print(f"{Colors.RED}WARNING: This will perform a complete system reset!{Colors.RESET}\n")
        print(f"{Colors.YELLOW}This operation will:{Colors.RESET}")
        print(f"  1. Stop all running services")
        print(f"  2. Clean up orphaned containers")
        print(f"  3. Reset Docker networks")
        print(f"  4. Delete ALL database data and recreate")
        print(f"  5. Rebuild all Docker containers")
        print(f"\n{Colors.RED}This action CANNOT be undone!{Colors.RESET}\n")
        
        self.input_active = True
        confirm = input(f"{Colors.RED}{Colors.BOLD}Type 'RESET' to confirm full system reset: {Colors.RESET}").strip()
        self.input_active = False
        
        if confirm != 'RESET':
            print(f"\n{Colors.YELLOW}Full reset cancelled.{Colors.RESET}")
            time.sleep(1)
            return
        
        print(f"\n{Colors.CYAN}{'='*70}{Colors.RESET}")
        print(f"{Colors.CYAN}Starting Full System Reset...{Colors.RESET}")
        print(f"{Colors.CYAN}{'='*70}{Colors.RESET}\n")
        
        # Track which operations succeeded
        operations = []
        
        # Set environment to disable Docker Compose fancy output
        env = os.environ.copy()
        env['COMPOSE_ANSI'] = 'never'
        
        # Step 1: Stop all services
        print(f"{Colors.CYAN}[1/5] Stopping all services...{Colors.RESET}")
        try:
            subprocess.run(
                ['docker-compose', 'down'],
                cwd=os.path.dirname(os.path.abspath(__file__)),
                check=True,
                capture_output=True,
                env=env
            )
            print(f"{Colors.GREEN}      [OK] All services stopped{Colors.RESET}")
            operations.append(("Stop Services", True, None))
        except subprocess.CalledProcessError as e:
            error_msg = e.stderr.decode() if e.stderr else str(e)
            print(f"{Colors.RED}      [FAIL] Failed to stop services{Colors.RESET}")
            operations.append(("Stop Services", False, error_msg))
        
        time.sleep(1)
        
        # Step 2: Clean up orphaned containers
        print(f"\n{Colors.CYAN}[2/5] Cleaning up orphaned containers...{Colors.RESET}")
        try:
            result = subprocess.run(
                ['docker', 'container', 'prune', '-f'],
                capture_output=True,
                text=True,
                check=True
            )
            print(f"{Colors.GREEN}      [OK] Orphaned containers removed{Colors.RESET}")
            operations.append(("Cleanup Containers", True, None))
        except subprocess.CalledProcessError as e:
            error_msg = e.stderr if e.stderr else str(e)
            print(f"{Colors.YELLOW}      [WARN] Container cleanup had issues{Colors.RESET}")
            operations.append(("Cleanup Containers", False, error_msg))
        
        time.sleep(1)
        
        # Step 3: Reset Docker networks
        print(f"\n{Colors.CYAN}[3/5] Resetting Docker networks...{Colors.RESET}")
        try:
            # Remove the network
            result = subprocess.run(
                ['docker', 'network', 'rm', 'ifm_shared_network'],
                capture_output=True,
                text=True
            )
            if result.returncode == 0 or 'not found' in result.stderr.lower():
                print(f"{Colors.GREEN}      [OK] Network removed{Colors.RESET}")
            
            # Validate docker-compose config (recreates network)
            subprocess.run(
                ['docker-compose', 'config'],
                cwd=os.path.dirname(os.path.abspath(__file__)),
                check=True,
                capture_output=True
            )
            print(f"{Colors.GREEN}      [OK] Network configuration validated{Colors.RESET}")
            operations.append(("Reset Networks", True, None))
        except subprocess.CalledProcessError as e:
            error_msg = e.stderr.decode() if e.stderr else str(e)
            print(f"{Colors.RED}      [FAIL] Network reset failed{Colors.RESET}")
            operations.append(("Reset Networks", False, error_msg))
        
        time.sleep(1)
        
        # Step 4: Reset database
        print(f"\n{Colors.CYAN}[4/5] Resetting database...{Colors.RESET}")
        try:
            # Stop and remove postgres container and volume
            subprocess.run(
                ['docker-compose', 'stop', 'postgres'],
                cwd=os.path.dirname(os.path.abspath(__file__)),
                capture_output=True,
                timeout=30,
                env=env
            )
            
            subprocess.run(
                ['docker-compose', 'rm', '-f', 'postgres'],
                cwd=os.path.dirname(os.path.abspath(__file__)),
                capture_output=True,
                timeout=30,
                env=env
            )
            
            # Try to remove the volume (might not exist)
            subprocess.run(
                ['docker', 'volume', 'rm', 'ifmanalyzerManager_postgres_data'],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=30
            )
            
            print(f"{Colors.GREEN}      [OK] Old database removed{Colors.RESET}")
            
            # Restart postgres
            subprocess.run(
                ['docker-compose', 'up', '-d', 'postgres'],
                cwd=os.path.dirname(os.path.abspath(__file__)),
                check=True,
                capture_output=True,
                timeout=60,
                env=env
            )
            
            print(f"{Colors.GREEN}      [OK] PostgreSQL container started{Colors.RESET}")
            print(f"{Colors.GRAY}      [WAIT] Waiting for database to be ready...{Colors.RESET}")
            
            # Wait for postgres to be ready
            max_attempts = 15
            for attempt in range(max_attempts):
                time.sleep(2)
                try:
                    result = subprocess.run(
                        ['docker-compose', 'exec', '-T', 'postgres', 'pg_isready', '-U', 'ifm_user', '-d', 'ifm_test_db'],
                        cwd=os.path.dirname(os.path.abspath(__file__)),
                        capture_output=True,
                        timeout=5,
                        env=env
                    )
                    if result.returncode == 0:
                        print(f"{Colors.GREEN}      [OK] Database is ready{Colors.RESET}")
                        operations.append(("Reset Database", True, None))
                        break
                except:
                    pass
                
                if attempt == max_attempts - 1:
                    print(f"{Colors.YELLOW}      [WARN] Database may not be fully ready (timeout){Colors.RESET}")
                    operations.append(("Reset Database", False, "Timeout waiting for database"))
            
        except subprocess.CalledProcessError as e:
            error_msg = e.stderr.decode() if e.stderr else str(e)
            print(f"{Colors.RED}      [FAIL] Database reset failed{Colors.RESET}")
            operations.append(("Reset Database", False, error_msg))
        except Exception as e:
            print(f"{Colors.RED}      [FAIL] Database reset failed: {str(e)}{Colors.RESET}")
            operations.append(("Reset Database", False, str(e)))
        
        time.sleep(1)
        
        # Step 5: Rebuild all containers
        print(f"\n{Colors.CYAN}[5/5] Rebuilding all Docker containers...{Colors.RESET}")
        print(f"{Colors.GRAY}      [INFO] This may take several minutes...{Colors.RESET}")
        try:
            subprocess.run(
                ['docker-compose', 'build', '--no-cache'],
                cwd=os.path.dirname(os.path.abspath(__file__)),
                check=True,
                capture_output=True,
                env=env
            )
            print(f"{Colors.GREEN}      [OK] All containers rebuilt{Colors.RESET}")
            operations.append(("Rebuild Containers", True, None))
        except subprocess.CalledProcessError as e:
            error_msg = e.stderr.decode() if e.stderr else str(e)
            print(f"{Colors.RED}      [FAIL] Container rebuild failed{Colors.RESET}")
            operations.append(("Rebuild Containers", False, error_msg))
        except Exception as e:
            print(f"{Colors.RED}      [FAIL] Container rebuild failed: {str(e)}{Colors.RESET}")
            operations.append(("Rebuild Containers", False, str(e)))
        
        # Summary
        print(f"\n{Colors.CYAN}{'='*70}{Colors.RESET}")
        print(f"{Colors.CYAN}Reset Summary{Colors.RESET}")
        print(f"{Colors.CYAN}{'='*70}{Colors.RESET}\n")
        
        success_count = sum(1 for _, success, _ in operations if success)
        total_count = len(operations)
        
        for operation, success, error in operations:
            status = f"{Colors.GREEN}[OK]{Colors.RESET}" if success else f"{Colors.RED}[FAIL]{Colors.RESET}"
            print(f"  {status} {operation}")
            if not success and error:
                print(f"    {Colors.GRAY}Error: {error[:60]}...{Colors.RESET}" if len(error) > 60 else f"    {Colors.GRAY}Error: {error}{Colors.RESET}")
        
        print(f"\n{Colors.CYAN}{'='*70}{Colors.RESET}")
        
        if success_count == total_count:
            print(f"{Colors.GREEN}{Colors.BOLD}Full reset completed successfully!{Colors.RESET}")
        elif success_count > 0:
            print(f"{Colors.YELLOW}Reset completed with some warnings ({success_count}/{total_count} succeeded){Colors.RESET}")
        else:
            print(f"{Colors.RED}Reset failed - please check the errors above{Colors.RESET}")
        
        print(f"\n{Colors.GRAY}TIP: Start services with option 1 when ready{Colors.RESET}")
        print(f"{Colors.CYAN}{'='*70}{Colors.RESET}\n")
        
        self.input_active = True
        input(f"{Colors.GRAY}Press Enter to continue...{Colors.RESET}")
        self.input_active = False
    
    def handle_input(self, choice: str):
        """Handle user input"""
        self.error_message = None
        
        if choice == '1':
            self.start_services()
        elif choice == '2':
            self.stop_services()
        elif choice == '3':
            self.restart_services()
        elif choice == '4':
            self.view_all_logs()
        elif choice == '5':
            self.view_service_logs()
        elif choice == '6':
            self.run_health_check()
        elif choice == '7':
            self.reset_database()
        elif choice == '8':
            self.rebuild_services()
        elif choice == '9':
            self.show_docker_compose_status()
        elif choice == '10':
            self.send_transactions()
        elif choice == '11':
            self.reset_networks()
        elif choice == '12':
            self.cleanup_orphaned_containers()
        elif choice == '13':
            self.full_reset()
        elif choice.lower() == 'a':
            self.toggle_auto_refresh()
        elif choice.lower() == 's':
            self.set_refresh_interval()
        elif choice.lower() == 'r':
            pass  # Just refresh
        elif choice.lower() == 'q':
            self.running = False
            self.auto_refresh = False
        else:
            self.error_message = "Invalid option"
            time.sleep(1)
    
    def run(self):
        """Main run loop"""
        print(f"{Colors.CYAN}IFM Analyzer Manager Dashboard Starting...{Colors.RESET}")
        time.sleep(1)
        
        try:
            while self.running:
                if not self.auto_refresh:
                    self.display_dashboard()
                
                try:
                    if self.auto_refresh:
                        prompt = f"\n{Colors.BOLD}[Auto-refresh ON] Select option: {Colors.RESET}"
                    else:
                        prompt = f"\n{Colors.BOLD}Select an option: {Colors.RESET}"
                    
                    # Set flag to pause auto-refresh while getting input
                    self.input_active = True
                    self.last_input_time = time.time()
                    self.prompt_cleared = False
                    
                    choice = input(prompt).strip()
                    
                    # Check if prompt was cleared due to timeout
                    if self.prompt_cleared:
                        # Prompt was cleared, ignore any input and continue
                        self.input_active = False
                        self.prompt_cleared = False
                        continue
                    
                    self.input_active = False
                    
                    self.handle_input(choice)
                except KeyboardInterrupt:
                    self.input_active = False
                    print(f"\n{Colors.YELLOW}Exiting...{Colors.RESET}")
                    break
                except Exception as e:
                    self.input_active = False
                    self.error_message = str(e)
                    time.sleep(2)
        finally:
            self.auto_refresh = False
        
        print(f"\n{Colors.GREEN}Thank you for using IFM Analyzer Manager!{Colors.RESET}\n")

def main():
    """Main entry point"""
    try:
        dashboard = Dashboard()
        dashboard.run()
    except KeyboardInterrupt:
        print(f"\n{Colors.YELLOW}Dashboard closed.{Colors.RESET}\n")
        sys.exit(0)
    except Exception as e:
        print(f"{Colors.RED}Fatal error: {e}{Colors.RESET}")
        sys.exit(1)

if __name__ == '__main__':
    main()
