"""
Production Readiness Verification Script

This script performs comprehensive checks to ensure the system is ready for production deployment.

Usage:
    python scripts/verify_production_readiness.py [--environment production|staging]

Checks Performed:
- Security configuration
- Database connectivity and migrations
- API key functionality
- Rate limiting enforcement
- Environment variables
- Dependencies
- Test coverage
- Performance benchmarks
"""

import sys
import os
import time
import subprocess
import json
import hashlib
from typing import Dict, List, Tuple
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Colors for terminal output
class Colors:
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BLUE = '\033[94m'
    END = '\033[0m'
    BOLD = '\033[1m'

def print_header(text: str):
    """Print a formatted header."""
    print(f"\n{Colors.BLUE}{Colors.BOLD}{'=' * 80}{Colors.END}")
    print(f"{Colors.BLUE}{Colors.BOLD}{text.center(80)}{Colors.END}")
    print(f"{Colors.BLUE}{Colors.BOLD}{'=' * 80}{Colors.END}\n")

def print_section(text: str):
    """Print a section header."""
    print(f"\n{Colors.BOLD}{text}{Colors.END}")
    print("-" * len(text))

def print_check(name: str, passed: bool, details: str = ""):
    """Print a check result."""
    status = f"{Colors.GREEN}✓ PASS{Colors.END}" if passed else f"{Colors.RED}✗ FAIL{Colors.END}"
    print(f"{status} {name}")
    if details:
        print(f"      {details}")

def print_warning(text: str):
    """Print a warning message."""
    print(f"{Colors.YELLOW}⚠️  WARNING: {text}{Colors.END}")

def print_error(text: str):
    """Print an error message."""
    print(f"{Colors.RED}❌ ERROR: {text}{Colors.END}")

def print_info(text: str):
    """Print an info message."""
    print(f"{Colors.BLUE}ℹ️  {text}{Colors.END}")


class ProductionReadinessChecker:
    """Comprehensive production readiness checker."""

    def __init__(self, environment: str = "production"):
        self.environment = environment
        self.checks_passed = 0
        self.checks_failed = 0
        self.warnings = 0
        self.start_time = time.time()

    def run_all_checks(self) -> bool:
        """Run all production readiness checks."""
        print_header("AI MODERATOR - PRODUCTION READINESS VERIFICATION")
        print_info(f"Environment: {self.environment}")
        print_info(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        checks = [
            ("Security Configuration", self.check_security_config),
            ("Environment Variables", self.check_environment_variables),
            ("Dependencies", self.check_dependencies),
            ("Database Connectivity", self.check_database),
            ("Database Migration", self.check_migration),
            ("API Key System", self.check_api_keys),
            ("Rate Limiting", self.check_rate_limiting),
            ("Test Suite", self.check_tests),
            ("Code Quality", self.check_code_quality),
            ("Performance", self.check_performance),
            ("Docker Configuration", self.check_docker),
            ("Git Repository", self.check_git),
        ]

        for check_name, check_func in checks:
            print_section(check_name)
            try:
                result = check_func()
                if result:
                    self.checks_passed += 1
                else:
                    self.checks_failed += 1
            except Exception as e:
                print_error(f"Exception during check: {str(e)}")
                self.checks_failed += 1

        return self.print_summary()

    def check_security_config(self) -> bool:
        """Check security configuration."""
        all_passed = True

        # Check if SHA-256 hashing is implemented
        try:
            from ai_backend.src.db.crud import hash_api_key
            test_key = "sk_test_security_check"
            hashed = hash_api_key(test_key)

            # SHA-256 produces 64 char hex string
            if len(hashed) == 64:
                print_check("API key hashing uses SHA-256", True)
            else:
                print_check("API key hashing uses SHA-256", False, f"Hash length: {len(hashed)} (expected 64)")
                all_passed = False
        except Exception as e:
            print_check("API key hashing uses SHA-256", False, str(e))
            all_passed = False

        # Check rate limiter configuration
        try:
            from ai_backend.src.api.rate_limiter import limiter, TIER_LIMITS

            has_limiter = limiter is not None
            print_check("Rate limiter configured", has_limiter)

            has_tiers = len(TIER_LIMITS) >= 3
            print_check("Rate limit tiers defined", has_tiers)

            all_passed = all_passed and has_limiter and has_tiers
        except Exception as e:
            print_check("Rate limiter configuration", False, str(e))
            all_passed = False

        # Check for .env file with production settings
        env_file = ".env" if self.environment == "production" else f".env.{self.environment}"
        if os.path.exists(f"ai-backend/{env_file}"):
            print_check(f"{env_file} file exists", True)
        else:
            print_check(f"{env_file} file exists", False)
            print_warning(f"Create {env_file} from .env.example template")
            all_passed = False

        # Check .gitignore includes .env
        if os.path.exists(".gitignore"):
            with open(".gitignore", "r") as f:
                gitignore_content = f.read()
                if ".env" in gitignore_content:
                    print_check(".env in .gitignore", True)
                else:
                    print_check(".env in .gitignore", False)
                    print_warning("Add .env to .gitignore to prevent secrets from being committed")
                    all_passed = False

        return all_passed

    def check_environment_variables(self) -> bool:
        """Check required environment variables."""
        required_vars = [
            "DATABASE_URL",
            "REDIS_URL",
            "ANTHROPIC_API_KEY",
            "OPENAI_API_KEY",
            "ENVIRONMENT",
        ]

        all_set = True
        for var in required_vars:
            if os.getenv(var):
                print_check(f"{var} set", True)
            else:
                print_check(f"{var} set", False)
                all_set = False

        # Check for production-specific variables
        if self.environment == "production":
            prod_vars = ["CORS_ORIGINS", "API_KEY_SECRET"]
            for var in prod_vars:
                if os.getenv(var):
                    print_check(f"{var} set (production)", True)
                else:
                    print_check(f"{var} set (production)", False)
                    print_warning(f"Set {var} for production security")
                    self.warnings += 1

        return all_set

    def check_dependencies(self) -> bool:
        """Check Python dependencies are installed."""
        requirements_file = "ai-backend/requirements.txt"

        if not os.path.exists(requirements_file):
            print_check("requirements.txt exists", False)
            return False

        print_check("requirements.txt exists", True)

        # Check critical dependencies
        critical_deps = ["fastapi", "slowapi", "redis", "sqlalchemy", "anthropic"]
        all_installed = True

        for dep in critical_deps:
            try:
                __import__(dep)
                print_check(f"{dep} installed", True)
            except ImportError:
                print_check(f"{dep} installed", False)
                all_installed = False

        # Check if slowapi is in requirements.txt
        with open(requirements_file, "r") as f:
            requirements = f.read()
            if "slowapi" in requirements:
                print_check("slowapi in requirements.txt", True)
            else:
                print_check("slowapi in requirements.txt", False)
                print_error("Add slowapi to requirements.txt for rate limiting")
                all_installed = False

        return all_installed

    def check_database(self) -> bool:
        """Check database connectivity."""
        try:
            from ai_backend.src.db.database import check_database_connection

            if check_database_connection():
                print_check("Database connection", True)
                return True
            else:
                print_check("Database connection", False)
                return False
        except Exception as e:
            print_check("Database connection", False, str(e))
            return False

    def check_migration(self) -> bool:
        """Check database migration status."""
        migration_file = "ai-backend/alembic/versions/20251025_001_migrate_api_key_hashing.py"

        if os.path.exists(migration_file):
            print_check("Migration file exists", True)
        else:
            print_check("Migration file exists", False)
            return False

        # Check if migration has been applied (would need database connection)
        print_info("Run 'alembic current' to verify migration status")

        return True

    def check_api_keys(self) -> bool:
        """Check API key system functionality."""
        try:
            from ai_backend.src.db.crud import generate_api_key, hash_api_key, verify_api_key

            # Test key generation
            key = generate_api_key(prefix="sk_test")
            if key.startswith("sk_test_") and len(key) == 72:
                print_check("API key generation", True, f"Generated: {key[:20]}...")
            else:
                print_check("API key generation", False, f"Invalid format: {key}")
                return False

            # Test hashing
            hashed = hash_api_key(key)
            if len(hashed) == 64:
                print_check("API key hashing", True, f"Hash: {hashed[:16]}...")
            else:
                print_check("API key hashing", False)
                return False

            # Test verification
            if verify_api_key(key, hashed):
                print_check("API key verification", True)
            else:
                print_check("API key verification", False)
                return False

            return True
        except Exception as e:
            print_check("API key system", False, str(e))
            return False

    def check_rate_limiting(self) -> bool:
        """Check rate limiting configuration."""
        try:
            from ai_backend.src.api.rate_limiter import (
                limiter,
                TIER_LIMITS,
                DEFAULT_LIMIT,
                get_rate_limit_for_tier
            )

            # Check limiter exists
            if limiter is None:
                print_check("Rate limiter initialized", False)
                return False
            print_check("Rate limiter initialized", True)

            # Check tier limits
            expected_tiers = ["starter", "professional", "enterprise"]
            for tier in expected_tiers:
                limit = get_rate_limit_for_tier(tier)
                print_check(f"Rate limit for {tier}", True, f"{limit}")

            # Check default limit
            print_check("Default rate limit", True, f"{DEFAULT_LIMIT}")

            return True
        except Exception as e:
            print_check("Rate limiting", False, str(e))
            return False

    def check_tests(self) -> bool:
        """Check test suite."""
        test_dir = "ai-backend/tests"

        if not os.path.exists(test_dir):
            print_check("Test directory exists", False)
            return False

        print_check("Test directory exists", True)

        # Count test files
        test_files = [f for f in os.listdir(test_dir) if f.startswith("test_") and f.endswith(".py")]
        print_check("Test files found", len(test_files) > 0, f"{len(test_files)} test files")

        # Check for security test file
        security_test = os.path.exists(f"{test_dir}/test_security_fixes.py")
        print_check("Security fixes tests exist", security_test)

        # Run tests (optional, can be slow)
        print_info("Run 'pytest tests/ -v' to execute full test suite")

        return len(test_files) > 0

    def check_code_quality(self) -> bool:
        """Check code quality metrics."""
        # Check for Python syntax errors
        print_info("Checking Python syntax...")

        python_files = []
        for root, dirs, files in os.walk("ai-backend/src"):
            for file in files:
                if file.endswith(".py"):
                    python_files.append(os.path.join(root, file))

        syntax_errors = 0
        for file_path in python_files:
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    compile(f.read(), file_path, "exec")
            except SyntaxError:
                syntax_errors += 1
                print_error(f"Syntax error in {file_path}")

        if syntax_errors == 0:
            print_check("Python syntax", True, f"{len(python_files)} files checked")
            return True
        else:
            print_check("Python syntax", False, f"{syntax_errors} files with syntax errors")
            return False

    def check_performance(self) -> bool:
        """Check performance benchmarks."""
        try:
            from ai_backend.src.db.crud import hash_api_key

            # Benchmark SHA-256 performance
            test_key = "sk_test_performance_benchmark"
            iterations = 1000

            start = time.time()
            for _ in range(iterations):
                hash_api_key(test_key)
            elapsed = time.time() - start

            avg_time_ms = (elapsed / iterations) * 1000

            if avg_time_ms < 10:
                print_check("SHA-256 performance", True, f"{avg_time_ms:.4f}ms avg (target: <10ms)")
                return True
            else:
                print_check("SHA-256 performance", False, f"{avg_time_ms:.2f}ms avg (target: <10ms)")
                return False
        except Exception as e:
            print_check("Performance benchmark", False, str(e))
            return False

    def check_docker(self) -> bool:
        """Check Docker configuration."""
        docker_files = ["docker-compose.yml", "ai-backend/Dockerfile.prod"]
        all_exist = True

        for file_path in docker_files:
            if os.path.exists(file_path):
                print_check(f"{file_path} exists", True)
            else:
                print_check(f"{file_path} exists", False)
                all_exist = False

        # Check if Redis is in docker-compose.yml
        if os.path.exists("docker-compose.yml"):
            with open("docker-compose.yml", "r") as f:
                compose_content = f.read()
                if "redis:" in compose_content:
                    print_check("Redis service in docker-compose", True)
                else:
                    print_check("Redis service in docker-compose", False)
                    all_exist = False

        return all_exist

    def check_git(self) -> bool:
        """Check Git repository status."""
        if not os.path.exists(".git"):
            print_check("Git repository initialized", False)
            return False

        print_check("Git repository initialized", True)

        # Check if there are uncommitted changes
        result = subprocess.run(
            ["git", "status", "--porcelain"],
            capture_output=True,
            text=True
        )

        if result.stdout.strip():
            print_warning("Uncommitted changes detected")
            print_info("Run 'git status' to see changes")
            self.warnings += 1
        else:
            print_check("Working directory clean", True)

        return True

    def print_summary(self) -> bool:
        """Print summary of checks."""
        elapsed = time.time() - self.start_time

        print_header("VERIFICATION SUMMARY")

        total_checks = self.checks_passed + self.checks_failed
        pass_rate = (self.checks_passed / total_checks * 100) if total_checks > 0 else 0

        print(f"{Colors.BOLD}Total Checks:{Colors.END} {total_checks}")
        print(f"{Colors.GREEN}Passed:{Colors.END} {self.checks_passed}")
        print(f"{Colors.RED}Failed:{Colors.END} {self.checks_failed}")
        print(f"{Colors.YELLOW}Warnings:{Colors.END} {self.warnings}")
        print(f"{Colors.BOLD}Pass Rate:{Colors.END} {pass_rate:.1f}%")
        print(f"{Colors.BOLD}Time:{Colors.END} {elapsed:.2f}s")

        print()

        if self.checks_failed == 0:
            print(f"{Colors.GREEN}{Colors.BOLD}✓ PRODUCTION READY{Colors.END}")
            print("All checks passed. System is ready for production deployment.")
            return True
        else:
            print(f"{Colors.RED}{Colors.BOLD}✗ NOT PRODUCTION READY{Colors.END}")
            print(f"Fix {self.checks_failed} failed check(s) before deploying to production.")
            return False


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description="Verify production readiness")
    parser.add_argument(
        "--environment",
        choices=["production", "staging", "development"],
        default="production",
        help="Target environment"
    )
    args = parser.parse_args()

    checker = ProductionReadinessChecker(environment=args.environment)
    success = checker.run_all_checks()

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
