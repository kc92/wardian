@echo off
REM ============================================================================
REM AI Moderator - Test Runner Script (Windows)
REM ============================================================================
REM
REM This script runs all backend tests, integration tests, and generates
REM coverage reports for the AI Moderator system.
REM
REM Usage:
REM   scripts\run_all_tests.bat
REM
REM Environment:
REM   Requires Python with pytest installed
REM   Requires Node.js with npm for dashboard tests (optional)
REM
REM Exit Codes:
REM   0 - All tests passed
REM   1 - Some tests failed
REM ============================================================================

setlocal enabledelayedexpansion

REM Colors for output (if supported)
set GREEN=[92m
set RED=[91m
set YELLOW=[93m
set BLUE=[94m
set RESET=[0m

echo.
echo ============================================================================
echo AI MODERATOR - TEST SUITE
echo ============================================================================
echo.

REM Track overall success
set OVERALL_SUCCESS=1
set TESTS_RUN=0
set TESTS_PASSED=0
set TESTS_FAILED=0

REM ============================================================================
REM 1. BACKEND UNIT TESTS
REM ============================================================================

echo.
echo %BLUE%[1/4] Running Backend Unit Tests...%RESET%
echo ----------------------------------------------------------------------------

cd ai-backend

if exist "tests" (
    set /a TESTS_RUN+=1

    REM Run pytest with coverage
    python -m pytest tests/ -v --tb=short --cov=src --cov-report=html --cov-report=term-missing

    if !errorlevel! equ 0 (
        echo %GREEN%✓ Backend unit tests PASSED%RESET%
        set /a TESTS_PASSED+=1
    ) else (
        echo %RED%✗ Backend unit tests FAILED%RESET%
        set OVERALL_SUCCESS=0
        set /a TESTS_FAILED+=1
    )
) else (
    echo %YELLOW%! Backend tests directory not found, skipping...%RESET%
)

cd ..

REM ============================================================================
REM 2. INTEGRATION TESTS
REM ============================================================================

echo.
echo %BLUE%[2/4] Running Integration Tests...%RESET%
echo ----------------------------------------------------------------------------

if exist "integration_tests" (
    set /a TESTS_RUN+=1

    REM Run integration tests
    python -m pytest integration_tests/ -v --tb=short

    if !errorlevel! equ 0 (
        echo %GREEN%✓ Integration tests PASSED%RESET%
        set /a TESTS_PASSED+=1
    ) else (
        echo %RED%✗ Integration tests FAILED%RESET%
        set OVERALL_SUCCESS=0
        set /a TESTS_FAILED+=1
    )
) else (
    echo %YELLOW%! Integration tests directory not found, skipping...%RESET%
)

REM ============================================================================
REM 3. DASHBOARD TESTS (Optional)
REM ============================================================================

echo.
echo %BLUE%[3/4] Running Dashboard Tests...%RESET%
echo ----------------------------------------------------------------------------

cd dashboard

if exist "package.json" (
    REM Check if npm test is configured
    findstr /C:"\"test\"" package.json >nul

    if !errorlevel! equ 0 (
        set /a TESTS_RUN+=1

        REM Run npm test
        call npm test -- --run 2>nul

        if !errorlevel! equ 0 (
            echo %GREEN%✓ Dashboard tests PASSED%RESET%
            set /a TESTS_PASSED+=1
        ) else (
            echo %YELLOW%! Dashboard tests not configured or failed%RESET%
            REM Don't fail overall if dashboard tests fail (optional component)
        )
    ) else (
        echo %YELLOW%! Dashboard tests not configured, skipping...%RESET%
    )
) else (
    echo %YELLOW%! Dashboard not found, skipping...%RESET%
)

cd ..

REM ============================================================================
REM 4. CODE QUALITY CHECKS (Optional)
REM ============================================================================

echo.
echo %BLUE%[4/4] Running Code Quality Checks...%RESET%
echo ----------------------------------------------------------------------------

cd ai-backend

REM Check if ruff is installed
python -c "import ruff" 2>nul
if !errorlevel! equ 0 (
    echo Running ruff linter...
    python -m ruff check src/

    if !errorlevel! equ 0 (
        echo %GREEN%✓ Ruff linting PASSED%RESET%
    ) else (
        echo %YELLOW%! Ruff found some issues (not failing build)%RESET%
    )
) else (
    echo %YELLOW%! Ruff not installed, skipping linting...%RESET%
)

REM Check if mypy is installed
python -c "import mypy" 2>nul
if !errorlevel! equ 0 (
    echo Running mypy type checker...
    python -m mypy src/ --ignore-missing-imports

    if !errorlevel! equ 0 (
        echo %GREEN%✓ Mypy type checking PASSED%RESET%
    ) else (
        echo %YELLOW%! Mypy found some issues (not failing build)%RESET%
    )
) else (
    echo %YELLOW%! Mypy not installed, skipping type checking...%RESET%
)

cd ..

REM ============================================================================
REM SUMMARY
REM ============================================================================

echo.
echo ============================================================================
echo TEST SUMMARY
echo ============================================================================
echo.
echo Tests Run:    !TESTS_RUN!
echo Tests Passed: !TESTS_PASSED!
echo Tests Failed: !TESTS_FAILED!
echo.

if exist "ai-backend\htmlcov\index.html" (
    echo Coverage Report: ai-backend\htmlcov\index.html
    echo.
)

if !OVERALL_SUCCESS! equ 1 (
    echo %GREEN%============================================================================%RESET%
    echo %GREEN%✓ ALL TESTS PASSED%RESET%
    echo %GREEN%============================================================================%RESET%
    exit /b 0
) else (
    echo %RED%============================================================================%RESET%
    echo %RED%✗ SOME TESTS FAILED%RESET%
    echo %RED%============================================================================%RESET%
    exit /b 1
)
