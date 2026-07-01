#!/bin/bash
# ============================================================================
# AI Moderator - Test Runner Script (Linux/Mac)
# ============================================================================
#
# This script runs all backend tests, integration tests, and generates
# coverage reports for the AI Moderator system.
#
# Usage:
#   ./scripts/run_all_tests.sh
#   bash scripts/run_all_tests.sh
#
# Environment:
#   Requires Python with pytest installed
#   Requires Node.js with npm for dashboard tests (optional)
#
# Exit Codes:
#   0 - All tests passed
#   1 - Some tests failed
# ============================================================================

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Track overall success
OVERALL_SUCCESS=0
TESTS_RUN=0
TESTS_PASSED=0
TESTS_FAILED=0

echo ""
echo "============================================================================"
echo "AI MODERATOR - TEST SUITE"
echo "============================================================================"
echo ""

# ============================================================================
# 1. BACKEND UNIT TESTS
# ============================================================================

echo ""
echo -e "${BLUE}[1/4] Running Backend Unit Tests...${NC}"
echo "----------------------------------------------------------------------------"

cd ai-backend

if [ -d "tests" ]; then
    TESTS_RUN=$((TESTS_RUN + 1))

    # Run pytest with coverage
    python -m pytest tests/ -v --tb=short --cov=src --cov-report=html --cov-report=term-missing

    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✓ Backend unit tests PASSED${NC}"
        TESTS_PASSED=$((TESTS_PASSED + 1))
    else
        echo -e "${RED}✗ Backend unit tests FAILED${NC}"
        OVERALL_SUCCESS=1
        TESTS_FAILED=$((TESTS_FAILED + 1))
    fi
else
    echo -e "${YELLOW}! Backend tests directory not found, skipping...${NC}"
fi

cd ..

# ============================================================================
# 2. INTEGRATION TESTS
# ============================================================================

echo ""
echo -e "${BLUE}[2/4] Running Integration Tests...${NC}"
echo "----------------------------------------------------------------------------"

if [ -d "integration_tests" ]; then
    TESTS_RUN=$((TESTS_RUN + 1))

    # Run integration tests
    python -m pytest integration_tests/ -v --tb=short

    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✓ Integration tests PASSED${NC}"
        TESTS_PASSED=$((TESTS_PASSED + 1))
    else
        echo -e "${RED}✗ Integration tests FAILED${NC}"
        OVERALL_SUCCESS=1
        TESTS_FAILED=$((TESTS_FAILED + 1))
    fi
else
    echo -e "${YELLOW}! Integration tests directory not found, skipping...${NC}"
fi

# ============================================================================
# 3. DASHBOARD TESTS (Optional)
# ============================================================================

echo ""
echo -e "${BLUE}[3/4] Running Dashboard Tests...${NC}"
echo "----------------------------------------------------------------------------"

cd dashboard

if [ -f "package.json" ]; then
    # Check if npm test is configured
    if grep -q '"test"' package.json; then
        TESTS_RUN=$((TESTS_RUN + 1))

        # Run npm test
        npm test -- --run 2>/dev/null

        if [ $? -eq 0 ]; then
            echo -e "${GREEN}✓ Dashboard tests PASSED${NC}"
            TESTS_PASSED=$((TESTS_PASSED + 1))
        else
            echo -e "${YELLOW}! Dashboard tests not configured or failed${NC}"
            # Don't fail overall if dashboard tests fail (optional component)
        fi
    else
        echo -e "${YELLOW}! Dashboard tests not configured, skipping...${NC}"
    fi
else
    echo -e "${YELLOW}! Dashboard not found, skipping...${NC}"
fi

cd ..

# ============================================================================
# 4. CODE QUALITY CHECKS (Optional)
# ============================================================================

echo ""
echo -e "${BLUE}[4/4] Running Code Quality Checks...${NC}"
echo "----------------------------------------------------------------------------"

cd ai-backend

# Check if ruff is installed
if python -c "import ruff" 2>/dev/null; then
    echo "Running ruff linter..."
    python -m ruff check src/

    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✓ Ruff linting PASSED${NC}"
    else
        echo -e "${YELLOW}! Ruff found some issues (not failing build)${NC}"
    fi
else
    echo -e "${YELLOW}! Ruff not installed, skipping linting...${NC}"
fi

# Check if mypy is installed
if python -c "import mypy" 2>/dev/null; then
    echo "Running mypy type checker..."
    python -m mypy src/ --ignore-missing-imports

    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✓ Mypy type checking PASSED${NC}"
    else
        echo -e "${YELLOW}! Mypy found some issues (not failing build)${NC}"
    fi
else
    echo -e "${YELLOW}! Mypy not installed, skipping type checking...${NC}"
fi

cd ..

# ============================================================================
# SUMMARY
# ============================================================================

echo ""
echo "============================================================================"
echo "TEST SUMMARY"
echo "============================================================================"
echo ""
echo "Tests Run:    $TESTS_RUN"
echo "Tests Passed: $TESTS_PASSED"
echo "Tests Failed: $TESTS_FAILED"
echo ""

if [ -f "ai-backend/htmlcov/index.html" ]; then
    echo "Coverage Report: ai-backend/htmlcov/index.html"
    echo ""
fi

if [ $OVERALL_SUCCESS -eq 0 ]; then
    echo -e "${GREEN}============================================================================${NC}"
    echo -e "${GREEN}✓ ALL TESTS PASSED${NC}"
    echo -e "${GREEN}============================================================================${NC}"
    exit 0
else
    echo -e "${RED}============================================================================${NC}"
    echo -e "${RED}✗ SOME TESTS FAILED${NC}"
    echo -e "${RED}============================================================================${NC}"
    exit 1
fi
