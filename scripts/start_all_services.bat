@echo off
REM ===========================================================================
REM AI Moderator - Service Startup Script (Windows)
REM ===========================================================================
REM This script starts all services required for the AI Moderator system
REM - PostgreSQL (Docker)
REM - Backend API (FastAPI)
REM - Dashboard (React/Vite)
REM ===========================================================================

echo.
echo ========================================================================
echo  AI MODERATOR - SERVICE STARTUP SCRIPT (Windows)
echo ========================================================================
echo.

REM Set color for better visibility
color 0A

REM Check if running as administrator (optional but recommended for Docker)
NET SESSION >nul 2>&1
if %errorLevel% neq 0 (
    echo [WARNING] Not running as administrator. Docker may require elevated privileges.
    echo.
)

REM ===========================================================================
REM STEP 1: Check if Docker is running
REM ===========================================================================
echo [STEP 1/6] Checking Docker status...
echo.

docker info >nul 2>&1
if %errorLevel% neq 0 (
    echo [ERROR] Docker is not running!
    echo Please start Docker Desktop and try again.
    echo.
    pause
    exit /b 1
)

echo [OK] Docker is running
echo.

REM ===========================================================================
REM STEP 2: Start PostgreSQL Container
REM ===========================================================================
echo [STEP 2/6] Starting PostgreSQL container...
echo.

REM Check if container already exists and is running
docker ps --filter "name=ai_moderator_postgres" --format "{{.Names}}" | findstr "ai_moderator_postgres" >nul
if %errorLevel% equ 0 (
    echo [INFO] PostgreSQL container already running
) else (
    REM Check if container exists but is stopped
    docker ps -a --filter "name=ai_moderator_postgres" --format "{{.Names}}" | findstr "ai_moderator_postgres" >nul
    if %errorLevel% equ 0 (
        echo [INFO] Starting existing PostgreSQL container...
        docker start ai_moderator_postgres
    ) else (
        echo [INFO] Creating and starting new PostgreSQL container...
        docker-compose up -d postgres
    )
)

echo.

REM ===========================================================================
REM STEP 3: Wait for PostgreSQL to be ready
REM ===========================================================================
echo [STEP 3/6] Waiting for PostgreSQL to be ready...
echo.

set /a counter=0
:wait_for_postgres
    REM Try to connect to PostgreSQL
    docker exec ai_moderator_postgres pg_isready -U aimod_user >nul 2>&1
    if %errorLevel% equ 0 (
        echo [OK] PostgreSQL is ready
        goto postgres_ready
    )

    set /a counter+=1
    if %counter% geq 30 (
        echo [ERROR] PostgreSQL failed to start after 30 seconds
        echo Please check Docker logs: docker logs ai_moderator_postgres
        pause
        exit /b 1
    )

    echo Waiting for PostgreSQL... (%counter%/30^)
    timeout /t 1 /nobreak >nul
    goto wait_for_postgres

:postgres_ready
echo.

REM ===========================================================================
REM STEP 4: Verify database connection
REM ===========================================================================
echo [STEP 4/6] Verifying database connection...
echo.

REM Test database connection
docker exec ai_moderator_postgres psql -U aimod_user -d ai_moderator -c "SELECT 1;" >nul 2>&1
if %errorLevel% neq 0 (
    echo [ERROR] Cannot connect to database
    echo Please check database credentials in .env file
    pause
    exit /b 1
)

echo [OK] Database connection successful
echo.

REM ===========================================================================
REM STEP 5: Start Backend API
REM ===========================================================================
echo [STEP 5/6] Starting Backend API...
echo.

REM Navigate to backend directory
cd /d "%~dp0\..\ai-backend"

REM Check if virtual environment exists
if not exist "venv\" (
    echo [ERROR] Virtual environment not found!
    echo Please run: python -m venv venv
    echo Then: venv\Scripts\activate
    echo And: pip install -r requirements.txt
    pause
    exit /b 1
)

REM Check if .env file exists
if not exist ".env" (
    echo [WARNING] .env file not found in ai-backend directory
    echo API will run with default configuration
)

REM Start backend in new terminal window
echo [INFO] Starting backend API in new window...
start "AI Moderator - Backend API" cmd /k "venv\Scripts\activate && python -m uvicorn src.main:app --reload --port 8000"

REM Wait a moment for backend to start
echo [INFO] Waiting for backend to initialize...
timeout /t 3 /nobreak >nul
echo.

REM ===========================================================================
REM STEP 6: Start Dashboard
REM ===========================================================================
echo [STEP 6/6] Starting Dashboard...
echo.

REM Navigate to dashboard directory
cd /d "%~dp0\..\dashboard"

REM Check if node_modules exists
if not exist "node_modules\" (
    echo [ERROR] node_modules not found!
    echo Please run: npm install
    pause
    exit /b 1
)

REM Check if dashboard build exists
if not exist "dist\" (
    echo [INFO] No production build found. Running in development mode.
)

REM Start dashboard in new terminal window
echo [INFO] Starting dashboard in new window...
start "AI Moderator - Dashboard" cmd /k "npm run dev"

REM Wait a moment for dashboard to start
echo [INFO] Waiting for dashboard to initialize...
timeout /t 3 /nobreak >nul
echo.

REM ===========================================================================
REM COMPLETION
REM ===========================================================================
echo ========================================================================
echo  ALL SERVICES STARTED SUCCESSFULLY!
echo ========================================================================
echo.
echo Service Status:
echo   - PostgreSQL:  Running on port 5432 (Docker)
echo   - Backend API: Starting on http://localhost:8000
echo   - Dashboard:   Starting on http://localhost:5173
echo.
echo Verification URLs:
echo   - Backend Health:  http://localhost:8000/health
echo   - Backend Docs:    http://localhost:8000/docs
echo   - Dashboard:       http://localhost:5173
echo.
echo Press Ctrl+C in each window to stop services.
echo Press any key to verify service health...
echo.
pause >nul

REM ===========================================================================
REM HEALTH CHECK
REM ===========================================================================
echo.
echo [HEALTH CHECK] Verifying all services...
echo.

REM Check PostgreSQL
docker exec ai_moderator_postgres pg_isready -U aimod_user >nul 2>&1
if %errorLevel% equ 0 (
    echo [OK] PostgreSQL: Healthy
) else (
    echo [ERROR] PostgreSQL: Not responding
)

REM Check Backend API (wait up to 10 seconds)
set /a api_counter=0
:wait_for_api
    curl -s http://localhost:8000/health >nul 2>&1
    if %errorLevel% equ 0 (
        echo [OK] Backend API: Healthy
        goto api_ready
    )

    set /a api_counter+=1
    if %api_counter% geq 10 (
        echo [WARNING] Backend API: Not responding yet (may still be starting)
        goto api_done
    )

    timeout /t 1 /nobreak >nul
    goto wait_for_api

:api_ready
:api_done

REM Check Dashboard (wait up to 10 seconds)
set /a dash_counter=0
:wait_for_dashboard
    curl -s http://localhost:5173 >nul 2>&1
    if %errorLevel% equ 0 (
        echo [OK] Dashboard: Healthy
        goto dashboard_ready
    )

    set /a dash_counter+=1
    if %dash_counter% geq 10 (
        echo [WARNING] Dashboard: Not responding yet (may still be starting)
        goto dashboard_done
    )

    timeout /t 1 /nobreak >nul
    goto wait_for_dashboard

:dashboard_ready
:dashboard_done

echo.
echo ========================================================================
echo  SERVICES RUNNING - Development environment ready!
echo ========================================================================
echo.
echo Next Steps:
echo   1. Open http://localhost:5173 in your browser
echo   2. Login with test API key: sk_test_growth_key_98765432109876543210
echo   3. View API docs at http://localhost:8000/docs
echo.
echo To stop all services:
echo   1. Press Ctrl+C in each terminal window
echo   2. Run: docker-compose down (to stop PostgreSQL)
echo.
echo For troubleshooting, see: DEPLOYMENT_CHECKLIST.md
echo.
pause
