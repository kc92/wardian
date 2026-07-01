#!/usr/bin/env python3
"""
AI Moderator - Environment Setup Script
========================================
Checks and validates development environment requirements.
Installs dependencies and creates necessary configuration files.

Requirements:
- Python 3.11+
- Node.js 18+
- PostgreSQL 15+ (via Docker)
- Git

Usage:
    python scripts/setup_environment.py
"""

import os
import sys
import subprocess
import platform
import shutil
from pathlib import Path
from typing import Tuple, Optional

# ANSI color codes for terminal output
class Colors:
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BLUE = '\033[94m'
    BOLD = '\033[1m'
    RESET = '\033[0m'

def print_header(text: str):
    """Print a formatted header."""
    print(f"\n{Colors.BOLD}{'=' * 70}{Colors.RESET}")
    print(f"{Colors.BOLD}{text:^70}{Colors.RESET}")
    print(f"{Colors.BOLD}{'=' * 70}{Colors.RESET}\n")

def print_success(text: str):
    """Print success message."""
    print(f"{Colors.GREEN}✓ {text}{Colors.RESET}")

def print_warning(text: str):
    """Print warning message."""
    print(f"{Colors.YELLOW}⚠ {text}{Colors.RESET}")

def print_error(text: str):
    """Print error message."""
    print(f"{Colors.RED}✗ {text}{Colors.RESET}")

def print_info(text: str):
    """Print info message."""
    print(f"{Colors.BLUE}ℹ {text}{Colors.RESET}")

def run_command(command: str, capture_output: bool = True) -> Tuple[bool, str]:
    """
    Run a shell command and return success status and output.

    Args:
        command: Command to run
        capture_output: Whether to capture output

    Returns:
        Tuple of (success, output)
    """
    try:
        if capture_output:
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=30
            )
            return result.returncode == 0, result.stdout.strip()
        else:
            result = subprocess.run(command, shell=True, timeout=30)
            return result.returncode == 0, ""
    except subprocess.TimeoutExpired:
        return False, "Command timed out"
    except Exception as e:
        return False, str(e)

def check_python_version() -> bool:
    """Check if Python version is 3.11 or higher."""
    print_info("Checking Python version...")

    version = sys.version_info
    version_str = f"{version.major}.{version.minor}.{version.micro}"

    if version.major == 3 and version.minor >= 11:
        print_success(f"Python {version_str} (>= 3.11 required)")
        return True
    else:
        print_error(f"Python {version_str} found, but 3.11+ required")
        print_info("Download from: https://www.python.org/downloads/")
        return False

def check_node_version() -> bool:
    """Check if Node.js version is 18 or higher."""
    print_info("Checking Node.js version...")

    success, output = run_command("node --version")

    if not success:
        print_error("Node.js not found")
        print_info("Download from: https://nodejs.org/")
        return False

    try:
        # Parse version (e.g., "v18.17.0" -> 18)
        version = int(output.strip().replace('v', '').split('.')[0])

        if version >= 18:
            print_success(f"Node.js {output} (>= 18 required)")
            return True
        else:
            print_error(f"Node.js {output} found, but v18+ required")
            return False
    except Exception as e:
        print_error(f"Could not parse Node.js version: {e}")
        return False

def check_npm() -> bool:
    """Check if npm is available."""
    print_info("Checking npm...")

    success, output = run_command("npm --version")

    if success:
        print_success(f"npm {output}")
        return True
    else:
        print_error("npm not found (usually bundled with Node.js)")
        return False

def check_git() -> bool:
    """Check if Git is available."""
    print_info("Checking Git...")

    success, output = run_command("git --version")

    if success:
        print_success(f"{output}")
        return True
    else:
        print_error("Git not found")
        print_info("Download from: https://git-scm.com/downloads")
        return False

def check_docker() -> bool:
    """Check if Docker is available and running."""
    print_info("Checking Docker...")

    # Check if docker command exists
    success, output = run_command("docker --version")

    if not success:
        print_warning("Docker not found")
        print_info("Download from: https://docs.docker.com/get-docker/")
        print_info("Docker is optional for local development")
        return False

    print_success(f"{output}")

    # Check if Docker daemon is running
    success, _ = run_command("docker info")

    if success:
        print_success("Docker daemon is running")
        return True
    else:
        print_warning("Docker is installed but not running")
        print_info("Please start Docker Desktop")
        return False

def check_postgresql() -> bool:
    """Check if PostgreSQL is available (Docker or local)."""
    print_info("Checking PostgreSQL...")

    # First check Docker container
    success, output = run_command("docker ps --filter name=ai_moderator_postgres --format {{.Names}}")

    if success and "ai_moderator_postgres" in output:
        print_success("PostgreSQL running in Docker container")
        return True

    # Check if psql is available locally
    success, output = run_command("psql --version")

    if success:
        print_success(f"{output} (local installation)")
        print_info("Configure DATABASE_URL in .env file")
        return True
    else:
        print_warning("PostgreSQL not found")
        print_info("Will use Docker container when available")
        return False

def install_backend_dependencies() -> bool:
    """Install backend Python dependencies."""
    print_info("Installing backend dependencies...")

    backend_dir = Path(__file__).parent.parent / "ai-backend"
    requirements_file = backend_dir / "requirements.txt"

    if not requirements_file.exists():
        print_error(f"requirements.txt not found at {requirements_file}")
        return False

    # Check if virtual environment exists
    venv_dir = backend_dir / "venv"

    if not venv_dir.exists():
        print_info("Creating virtual environment...")
        success, _ = run_command(f"python -m venv {venv_dir}")

        if not success:
            print_error("Failed to create virtual environment")
            return False

        print_success("Virtual environment created")

    # Determine pip command based on OS
    if platform.system() == "Windows":
        pip_cmd = str(venv_dir / "Scripts" / "pip")
    else:
        pip_cmd = str(venv_dir / "bin" / "pip")

    # Install dependencies
    print_info("Installing packages (this may take a few minutes)...")
    success, output = run_command(f"{pip_cmd} install -r {requirements_file}", capture_output=False)

    if success:
        print_success("Backend dependencies installed")
        return True
    else:
        print_error("Failed to install backend dependencies")
        return False

def install_dashboard_dependencies() -> bool:
    """Install dashboard npm dependencies."""
    print_info("Installing dashboard dependencies...")

    dashboard_dir = Path(__file__).parent.parent / "dashboard"
    package_json = dashboard_dir / "package.json"

    if not package_json.exists():
        print_warning(f"package.json not found at {package_json}")
        print_info("Dashboard not set up yet (expected for Week 4+)")
        return True  # Not an error, just not set up yet

    # Check if node_modules exists
    node_modules = dashboard_dir / "node_modules"

    if node_modules.exists():
        print_success("node_modules already exists")
        return True

    # Install dependencies
    print_info("Installing packages (this may take a few minutes)...")
    success, _ = run_command(f"cd {dashboard_dir} && npm install", capture_output=False)

    if success:
        print_success("Dashboard dependencies installed")
        return True
    else:
        print_error("Failed to install dashboard dependencies")
        return False

def create_env_file() -> bool:
    """Create .env file if it doesn't exist."""
    print_info("Checking .env file...")

    backend_dir = Path(__file__).parent.parent / "ai-backend"
    env_file = backend_dir / ".env"
    env_example = backend_dir / ".env.example"

    if env_file.exists():
        print_success(".env file already exists")
        return True

    # Create from example if available
    if env_example.exists():
        print_info("Creating .env from .env.example...")
        shutil.copy(env_example, env_file)
        print_success(".env file created")
        print_warning("Please update .env with your API keys:")
        print_info("  - ANTHROPIC_API_KEY")
        print_info("  - OPENAI_API_KEY")
        print_info("  - DATABASE_URL")
        return True
    else:
        # Create basic .env file
        print_info("Creating basic .env file...")

        env_content = """# AI Moderator - Environment Variables

# Database
DATABASE_URL=postgresql://aimod_user:secure_password_here@localhost:5432/ai_moderator

# Anthropic Claude API
ANTHROPIC_API_KEY=sk-ant-api03-your-key-here

# OpenAI API (for embeddings)
OPENAI_API_KEY=sk-proj-your-key-here

# Application Settings
ENVIRONMENT=development
DEBUG=true
LOG_LEVEL=INFO

# Security
SECRET_KEY=dev-secret-key-change-in-production

# Rate Limiting
RATE_LIMIT_ENABLED=true

# Features
ENABLE_RAG=true
ENABLE_PRE_FILTER=true
ENABLE_METRICS=true
"""

        env_file.write_text(env_content)
        print_success(".env file created")
        print_warning("Please update .env with your API keys!")
        return True

def verify_tools() -> bool:
    """Verify all required tools are installed."""
    print_header("Verifying System Requirements")

    checks = {
        "Python 3.11+": check_python_version(),
        "Node.js 18+": check_node_version(),
        "npm": check_npm(),
        "Git": check_git(),
    }

    optional_checks = {
        "Docker": check_docker(),
        "PostgreSQL": check_postgresql(),
    }

    print("\n")
    print_header("Required Tools Summary")

    all_required_ok = True
    for tool, status in checks.items():
        if status:
            print_success(f"{tool}: OK")
        else:
            print_error(f"{tool}: MISSING")
            all_required_ok = False

    print("\n")
    print_header("Optional Tools Summary")

    for tool, status in optional_checks.items():
        if status:
            print_success(f"{tool}: OK")
        else:
            print_warning(f"{tool}: Not available")

    return all_required_ok

def install_dependencies() -> bool:
    """Install all project dependencies."""
    print_header("Installing Project Dependencies")

    backend_ok = install_backend_dependencies()
    dashboard_ok = install_dashboard_dependencies()
    env_ok = create_env_file()

    return backend_ok and env_ok  # dashboard_ok is optional

def print_next_steps():
    """Print next steps for the user."""
    print_header("Setup Complete!")

    print("Next steps:\n")

    print("1. Configure your API keys in ai-backend/.env:")
    print_info("   - Get Anthropic API key: https://console.anthropic.com/")
    print_info("   - Get OpenAI API key: https://platform.openai.com/api-keys")

    print("\n2. Start PostgreSQL (if using Docker):")
    print_info("   docker-compose up -d postgres")

    print("\n3. Initialize the database:")
    print_info("   psql -U aimod_user -d ai_moderator < scripts/database/schema.sql")

    print("\n4. Start the backend API:")
    if platform.system() == "Windows":
        print_info("   cd ai-backend")
        print_info("   venv\\Scripts\\activate")
        print_info("   python -m uvicorn src.main:app --reload")
    else:
        print_info("   cd ai-backend")
        print_info("   source venv/bin/activate")
        print_info("   python -m uvicorn src.main:app --reload")

    print("\n5. (Optional) Start the dashboard:")
    print_info("   cd dashboard")
    print_info("   npm run dev")

    print("\n6. Or use the automated startup script:")
    if platform.system() == "Windows":
        print_info("   scripts\\start_all_services.bat")
    else:
        print_info("   chmod +x scripts/start_all_services.sh")
        print_info("   ./scripts/start_all_services.sh")

    print("\nFor more information, see:")
    print_info("   - README.md")
    print_info("   - DEPLOYMENT_CHECKLIST.md")
    print_info("   - docs/")

    print("")

def main():
    """Main setup function."""
    print_header("AI Moderator - Environment Setup")

    print("This script will:")
    print("  1. Verify system requirements")
    print("  2. Install Python dependencies")
    print("  3. Install Node.js dependencies (if dashboard exists)")
    print("  4. Create .env file")
    print("  5. Provide next steps")

    print("\nPress Enter to continue or Ctrl+C to cancel...")
    try:
        input()
    except KeyboardInterrupt:
        print("\n\nSetup cancelled.")
        return 1

    # Verify tools
    if not verify_tools():
        print("\n")
        print_error("Some required tools are missing!")
        print_info("Please install missing tools and run this script again.")
        return 1

    # Install dependencies
    if not install_dependencies():
        print("\n")
        print_error("Failed to install dependencies!")
        print_info("Please check the error messages above and try again.")
        return 1

    # Print next steps
    print_next_steps()

    return 0

if __name__ == "__main__":
    sys.exit(main())
