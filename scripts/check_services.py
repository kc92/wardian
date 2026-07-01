#!/usr/bin/env python3
"""
Service Health Check Script for AI Moderator

This script checks the health of all critical services:
- PostgreSQL database (port 5432)
- Backend API (http://localhost:8000/health)
- Dashboard (http://localhost:5173)

Usage:
    python scripts/check_services.py

Exit Codes:
    0 - All services healthy
    1 - One or more services down

Features:
    - Color-coded output
    - Detailed status for each service
    - Suggestions for fixing down services
    - Connection timeout handling
    - JSON output option
"""

import sys
import socket
import time
from typing import Dict, List, Tuple
from datetime import datetime
import json
import os

# Try to import requests for HTTP checks
try:
    import requests
    REQUESTS_AVAILABLE = True
except ImportError:
    REQUESTS_AVAILABLE = False
    print("Warning: 'requests' library not found. HTTP checks will use basic socket connections.")

# Try to import psycopg2 for PostgreSQL checks
try:
    import psycopg2
    PSYCOPG2_AVAILABLE = True
except ImportError:
    PSYCOPG2_AVAILABLE = False

# ANSI color codes
class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    RESET = '\033[0m'
    BOLD = '\033[1m'

# Configuration
POSTGRES_HOST = os.getenv('POSTGRES_HOST', 'localhost')
POSTGRES_PORT = int(os.getenv('POSTGRES_PORT', '5432'))
POSTGRES_USER = os.getenv('POSTGRES_USER', 'aimod')
POSTGRES_PASSWORD = os.getenv('POSTGRES_PASSWORD', 'dev_password')
POSTGRES_DB = os.getenv('POSTGRES_DB', 'aimod_development')

BACKEND_URL = os.getenv('BACKEND_URL', 'http://localhost:8000')
DASHBOARD_URL = os.getenv('DASHBOARD_URL', 'http://localhost:5173')

TIMEOUT = 5  # seconds


class ServiceChecker:
    """Checks health of all services."""

    def __init__(self, json_output: bool = False):
        """Initialize the service checker."""
        self.json_output = json_output
        self.results: Dict[str, Dict] = {}

    def print_header(self):
        """Print header."""
        if not self.json_output:
            print(f"\n{Colors.BOLD}{'=' * 70}{Colors.RESET}")
            print(f"{Colors.BOLD}{Colors.CYAN}AI MODERATOR - SERVICE HEALTH CHECK{Colors.RESET}")
            print(f"{Colors.BOLD}{'=' * 70}{Colors.RESET}")
            print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"{'=' * 70}\n")

    def check_port(self, host: str, port: int, timeout: int = TIMEOUT) -> bool:
        """Check if a port is open."""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(timeout)
            result = sock.connect_ex((host, port))
            sock.close()
            return result == 0
        except Exception:
            return False

    def check_postgres(self) -> Tuple[bool, str, Dict]:
        """
        Check PostgreSQL database connectivity.

        Returns:
            Tuple of (is_healthy, status_message, details)
        """
        details = {
            'host': POSTGRES_HOST,
            'port': POSTGRES_PORT,
            'database': POSTGRES_DB,
        }

        # First check if port is open
        if not self.check_port(POSTGRES_HOST, POSTGRES_PORT):
            return False, f"Port {POSTGRES_PORT} not accessible", details

        # If psycopg2 is available, try to connect
        if PSYCOPG2_AVAILABLE:
            try:
                conn = psycopg2.connect(
                    host=POSTGRES_HOST,
                    port=POSTGRES_PORT,
                    user=POSTGRES_USER,
                    password=POSTGRES_PASSWORD,
                    database=POSTGRES_DB,
                    connect_timeout=TIMEOUT
                )

                # Get PostgreSQL version
                cursor = conn.cursor()
                cursor.execute('SELECT version();')
                version = cursor.fetchone()[0]
                details['version'] = version.split(',')[0]

                cursor.close()
                conn.close()

                return True, "Connected successfully", details

            except psycopg2.OperationalError as e:
                error_msg = str(e).split('\n')[0]
                return False, f"Connection failed: {error_msg}", details
            except Exception as e:
                return False, f"Error: {str(e)}", details
        else:
            # Fallback to basic port check
            return True, "Port accessible (psycopg2 not installed for full check)", details

    def check_backend(self) -> Tuple[bool, str, Dict]:
        """
        Check Backend API health.

        Returns:
            Tuple of (is_healthy, status_message, details)
        """
        details = {
            'url': BACKEND_URL,
            'health_endpoint': f"{BACKEND_URL}/health",
        }

        if not REQUESTS_AVAILABLE:
            # Fallback to basic port check
            try:
                host = BACKEND_URL.split('://')[1].split(':')[0]
                port = int(BACKEND_URL.split(':')[-1].split('/')[0])
                if self.check_port(host, port):
                    return True, "Port accessible (requests library not installed)", details
                else:
                    return False, f"Port {port} not accessible", details
            except Exception as e:
                return False, f"Error parsing URL: {str(e)}", details

        # Use requests library for proper HTTP check
        try:
            start_time = time.time()
            response = requests.get(f"{BACKEND_URL}/health", timeout=TIMEOUT)
            response_time = (time.time() - start_time) * 1000  # ms

            details['response_time_ms'] = round(response_time, 2)
            details['status_code'] = response.status_code

            if response.status_code == 200:
                try:
                    data = response.json()
                    details['status'] = data.get('status', 'unknown')
                    details['version'] = data.get('version', 'unknown')
                    details['database_status'] = data.get('database', {}).get('status', 'unknown')

                    if data.get('status') == 'healthy':
                        return True, f"Healthy (response: {response_time:.0f}ms)", details
                    else:
                        return False, f"Status: {data.get('status', 'unknown')}", details
                except Exception:
                    return True, "Responding but invalid JSON", details
            else:
                return False, f"HTTP {response.status_code}", details

        except requests.exceptions.ConnectionError:
            return False, "Connection refused - service not running", details
        except requests.exceptions.Timeout:
            return False, f"Timeout after {TIMEOUT}s", details
        except Exception as e:
            return False, f"Error: {str(e)}", details

    def check_dashboard(self) -> Tuple[bool, str, Dict]:
        """
        Check Dashboard health.

        Returns:
            Tuple of (is_healthy, status_message, details)
        """
        details = {
            'url': DASHBOARD_URL,
        }

        if not REQUESTS_AVAILABLE:
            # Fallback to basic port check
            try:
                host = DASHBOARD_URL.split('://')[1].split(':')[0]
                port = int(DASHBOARD_URL.split(':')[-1].split('/')[0])
                if self.check_port(host, port):
                    return True, "Port accessible (requests library not installed)", details
                else:
                    return False, f"Port {port} not accessible", details
            except Exception as e:
                return False, f"Error parsing URL: {str(e)}", details

        # Use requests library for proper HTTP check
        try:
            start_time = time.time()
            response = requests.get(DASHBOARD_URL, timeout=TIMEOUT)
            response_time = (time.time() - start_time) * 1000  # ms

            details['response_time_ms'] = round(response_time, 2)
            details['status_code'] = response.status_code

            if response.status_code == 200:
                return True, f"Responding (response: {response_time:.0f}ms)", details
            else:
                return False, f"HTTP {response.status_code}", details

        except requests.exceptions.ConnectionError:
            return False, "Connection refused - service not running", details
        except requests.exceptions.Timeout:
            return False, f"Timeout after {TIMEOUT}s", details
        except Exception as e:
            return False, f"Error: {str(e)}", details

    def print_service_status(self, name: str, is_healthy: bool, status_msg: str, details: Dict):
        """Print status for a single service."""
        if self.json_output:
            return

        status_icon = f"{Colors.GREEN}✓{Colors.RESET}" if is_healthy else f"{Colors.RED}✗{Colors.RESET}"
        status_text = f"{Colors.GREEN}HEALTHY{Colors.RESET}" if is_healthy else f"{Colors.RED}DOWN{Colors.RESET}"

        print(f"{status_icon} {Colors.BOLD}{name}{Colors.RESET}")
        print(f"  Status: {status_text}")
        print(f"  Details: {status_msg}")

        # Print additional details
        for key, value in details.items():
            if key not in ['host', 'port', 'url']:  # Skip redundant info
                print(f"  {key.replace('_', ' ').title()}: {value}")

        print()

    def suggest_fix(self, service_name: str, is_healthy: bool):
        """Suggest fixes for down services."""
        if self.json_output or is_healthy:
            return

        suggestions = {
            'PostgreSQL': [
                "1. Check if PostgreSQL is running:",
                "   Windows: Check Services or run 'pg_ctl status'",
                "   Linux/Mac: sudo systemctl status postgresql",
                "2. Verify connection settings in .env file",
                "3. Check PostgreSQL logs for errors",
                f"4. Try connecting manually: psql -h {POSTGRES_HOST} -p {POSTGRES_PORT} -U {POSTGRES_USER} -d {POSTGRES_DB}",
            ],
            'Backend API': [
                "1. Check if the backend is running:",
                "   cd ai-backend && python src/main.py",
                "2. Check for errors in the terminal/logs",
                "3. Verify DATABASE_URL in .env file",
                "4. Check if port 8000 is already in use",
                "5. Ensure all dependencies are installed: pip install -r requirements.txt",
            ],
            'Dashboard': [
                "1. Check if the dashboard is running:",
                "   cd dashboard && npm run dev",
                "2. Check for errors in the terminal",
                "3. Verify the Vite dev server is running on port 5173",
                "4. Check if port 5173 is already in use",
                "5. Ensure all dependencies are installed: npm install",
            ],
        }

        print(f"{Colors.YELLOW}Suggestions to fix {service_name}:{Colors.RESET}")
        for suggestion in suggestions.get(service_name, []):
            print(f"  {suggestion}")
        print()

    def run_checks(self) -> bool:
        """
        Run all service checks.

        Returns:
            bool: True if all services are healthy, False otherwise
        """
        self.print_header()

        all_healthy = True

        # Check PostgreSQL
        is_healthy, status_msg, details = self.check_postgres()
        self.results['postgres'] = {
            'healthy': is_healthy,
            'message': status_msg,
            'details': details,
        }
        self.print_service_status('PostgreSQL Database', is_healthy, status_msg, details)
        self.suggest_fix('PostgreSQL', is_healthy)
        all_healthy = all_healthy and is_healthy

        # Check Backend API
        is_healthy, status_msg, details = self.check_backend()
        self.results['backend'] = {
            'healthy': is_healthy,
            'message': status_msg,
            'details': details,
        }
        self.print_service_status('Backend API', is_healthy, status_msg, details)
        self.suggest_fix('Backend API', is_healthy)
        all_healthy = all_healthy and is_healthy

        # Check Dashboard
        is_healthy, status_msg, details = self.check_dashboard()
        self.results['dashboard'] = {
            'healthy': is_healthy,
            'message': status_msg,
            'details': details,
        }
        self.print_service_status('Dashboard', is_healthy, status_msg, details)
        self.suggest_fix('Dashboard', is_healthy)
        all_healthy = all_healthy and is_healthy

        return all_healthy

    def print_summary(self, all_healthy: bool):
        """Print summary."""
        if self.json_output:
            # Output JSON
            output = {
                'timestamp': datetime.now().isoformat(),
                'all_healthy': all_healthy,
                'services': self.results,
            }
            print(json.dumps(output, indent=2))
            return

        print(f"{'=' * 70}")
        if all_healthy:
            print(f"{Colors.GREEN}{Colors.BOLD}✓ ALL SERVICES HEALTHY{Colors.RESET}")
        else:
            print(f"{Colors.RED}{Colors.BOLD}✗ SOME SERVICES ARE DOWN{Colors.RESET}")

            down_services = [
                name for name, result in self.results.items()
                if not result['healthy']
            ]
            print(f"{Colors.YELLOW}Down services: {', '.join(down_services).upper()}{Colors.RESET}")

        print(f"{'=' * 70}\n")


def main():
    """Main entry point."""
    # Check for --json flag
    json_output = '--json' in sys.argv

    checker = ServiceChecker(json_output=json_output)
    all_healthy = checker.run_checks()
    checker.print_summary(all_healthy)

    # Exit with appropriate code
    sys.exit(0 if all_healthy else 1)


if __name__ == "__main__":
    main()
