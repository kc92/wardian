#!/bin/bash
# ===========================================================================
# AI Moderator - Service Startup Script (Linux/Mac)
# ===========================================================================
# This script starts all services required for the AI Moderator system
# - PostgreSQL (Docker)
# - Backend API (FastAPI)
# - Dashboard (React/Vite)
# ===========================================================================

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[OK]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_header() {
    echo ""
    echo "========================================================================"
    echo "  $1"
    echo "========================================================================"
    echo ""
}

# ===========================================================================
# SCRIPT START
# ===========================================================================
print_header "AI MODERATOR - SERVICE STARTUP SCRIPT (Linux/Mac)"

# Get script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# ===========================================================================
# STEP 1: Check if Docker is running
# ===========================================================================
print_info "STEP 1/6: Checking Docker status..."
echo ""

if ! command -v docker &> /dev/null; then
    print_error "Docker is not installed!"
    echo "Please install Docker and try again."
    echo "Visit: https://docs.docker.com/get-docker/"
    exit 1
fi

if ! docker info &> /dev/null; then
    print_error "Docker is not running!"
    echo "Please start Docker and try again."
    exit 1
fi

print_success "Docker is running"
echo ""

# ===========================================================================
# STEP 2: Start PostgreSQL Container
# ===========================================================================
print_info "STEP 2/6: Starting PostgreSQL container..."
echo ""

# Check if container already exists and is running
if docker ps --filter "name=ai_moderator_postgres" --format "{{.Names}}" | grep -q "ai_moderator_postgres"; then
    print_info "PostgreSQL container already running"
else
    # Check if container exists but is stopped
    if docker ps -a --filter "name=ai_moderator_postgres" --format "{{.Names}}" | grep -q "ai_moderator_postgres"; then
        print_info "Starting existing PostgreSQL container..."
        docker start ai_moderator_postgres
    else
        print_info "Creating and starting new PostgreSQL container..."
        cd "$PROJECT_ROOT"
        docker-compose up -d postgres
    fi
fi

echo ""

# ===========================================================================
# STEP 3: Wait for PostgreSQL to be ready
# ===========================================================================
print_info "STEP 3/6: Waiting for PostgreSQL to be ready..."
echo ""

counter=0
max_wait=30

while [ $counter -lt $max_wait ]; do
    if docker exec ai_moderator_postgres pg_isready -U aimod_user &> /dev/null; then
        print_success "PostgreSQL is ready"
        break
    fi

    counter=$((counter + 1))
    if [ $counter -eq $max_wait ]; then
        print_error "PostgreSQL failed to start after $max_wait seconds"
        echo "Please check Docker logs: docker logs ai_moderator_postgres"
        exit 1
    fi

    echo "Waiting for PostgreSQL... ($counter/$max_wait)"
    sleep 1
done

echo ""

# ===========================================================================
# STEP 4: Verify database connection
# ===========================================================================
print_info "STEP 4/6: Verifying database connection..."
echo ""

if ! docker exec ai_moderator_postgres psql -U aimod_user -d ai_moderator -c "SELECT 1;" &> /dev/null; then
    print_error "Cannot connect to database"
    echo "Please check database credentials in .env file"
    exit 1
fi

print_success "Database connection successful"
echo ""

# ===========================================================================
# STEP 5: Start Backend API
# ===========================================================================
print_info "STEP 5/6: Starting Backend API..."
echo ""

cd "$PROJECT_ROOT/ai-backend"

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    print_error "Virtual environment not found!"
    echo "Please run:"
    echo "  python -m venv venv"
    echo "  source venv/bin/activate"
    echo "  pip install -r requirements.txt"
    exit 1
fi

# Check if .env file exists
if [ ! -f ".env" ]; then
    print_warning ".env file not found in ai-backend directory"
    echo "API will run with default configuration"
fi

# Detect OS for terminal command
if [[ "$OSTYPE" == "darwin"* ]]; then
    # macOS
    print_info "Starting backend API in new Terminal window..."
    osascript -e 'tell application "Terminal" to do script "cd \"'$PROJECT_ROOT'/ai-backend\" && source venv/bin/activate && python -m uvicorn src.main:app --reload --port 8000"'
elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
    # Linux
    print_info "Starting backend API in new terminal window..."
    if command -v gnome-terminal &> /dev/null; then
        gnome-terminal -- bash -c "cd '$PROJECT_ROOT/ai-backend' && source venv/bin/activate && python -m uvicorn src.main:app --reload --port 8000; exec bash"
    elif command -v xterm &> /dev/null; then
        xterm -e "cd '$PROJECT_ROOT/ai-backend' && source venv/bin/activate && python -m uvicorn src.main:app --reload --port 8000; bash" &
    else
        print_warning "No suitable terminal emulator found"
        print_info "Starting backend in background..."
        cd "$PROJECT_ROOT/ai-backend"
        source venv/bin/activate
        nohup python -m uvicorn src.main:app --reload --port 8000 > backend.log 2>&1 &
        echo "Backend logs: ai-backend/backend.log"
    fi
else
    print_warning "Unknown OS: $OSTYPE"
    print_info "Starting backend in background..."
    cd "$PROJECT_ROOT/ai-backend"
    source venv/bin/activate
    nohup python -m uvicorn src.main:app --reload --port 8000 > backend.log 2>&1 &
    echo "Backend logs: ai-backend/backend.log"
fi

print_info "Waiting for backend to initialize..."
sleep 3
echo ""

# ===========================================================================
# STEP 6: Start Dashboard
# ===========================================================================
print_info "STEP 6/6: Starting Dashboard..."
echo ""

cd "$PROJECT_ROOT/dashboard"

# Check if node_modules exists
if [ ! -d "node_modules" ]; then
    print_error "node_modules not found!"
    echo "Please run: npm install"
    exit 1
fi

# Check if dashboard build exists
if [ ! -d "dist" ]; then
    print_info "No production build found. Running in development mode."
fi

# Detect OS for terminal command
if [[ "$OSTYPE" == "darwin"* ]]; then
    # macOS
    print_info "Starting dashboard in new Terminal window..."
    osascript -e 'tell application "Terminal" to do script "cd \"'$PROJECT_ROOT'/dashboard\" && npm run dev"'
elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
    # Linux
    print_info "Starting dashboard in new terminal window..."
    if command -v gnome-terminal &> /dev/null; then
        gnome-terminal -- bash -c "cd '$PROJECT_ROOT/dashboard' && npm run dev; exec bash"
    elif command -v xterm &> /dev/null; then
        xterm -e "cd '$PROJECT_ROOT/dashboard' && npm run dev; bash" &
    else
        print_warning "No suitable terminal emulator found"
        print_info "Starting dashboard in background..."
        cd "$PROJECT_ROOT/dashboard"
        nohup npm run dev > dashboard.log 2>&1 &
        echo "Dashboard logs: dashboard/dashboard.log"
    fi
else
    print_warning "Unknown OS: $OSTYPE"
    print_info "Starting dashboard in background..."
    cd "$PROJECT_ROOT/dashboard"
    nohup npm run dev > dashboard.log 2>&1 &
    echo "Dashboard logs: dashboard/dashboard.log"
fi

print_info "Waiting for dashboard to initialize..."
sleep 3
echo ""

# ===========================================================================
# COMPLETION
# ===========================================================================
print_header "ALL SERVICES STARTED SUCCESSFULLY!"

echo "Service Status:"
echo "  - PostgreSQL:  Running on port 5432 (Docker)"
echo "  - Backend API: Starting on http://localhost:8000"
echo "  - Dashboard:   Starting on http://localhost:5173"
echo ""
echo "Verification URLs:"
echo "  - Backend Health:  http://localhost:8000/health"
echo "  - Backend Docs:    http://localhost:8000/docs"
echo "  - Dashboard:       http://localhost:5173"
echo ""
echo "Press Ctrl+C in each window to stop services."
echo ""

# ===========================================================================
# HEALTH CHECK
# ===========================================================================
echo ""
print_info "HEALTH CHECK: Verifying all services..."
echo ""

# Check PostgreSQL
if docker exec ai_moderator_postgres pg_isready -U aimod_user &> /dev/null; then
    print_success "PostgreSQL: Healthy"
else
    print_error "PostgreSQL: Not responding"
fi

# Check Backend API (wait up to 10 seconds)
counter=0
max_wait=10

while [ $counter -lt $max_wait ]; do
    if curl -s http://localhost:8000/health &> /dev/null; then
        print_success "Backend API: Healthy"
        break
    fi

    counter=$((counter + 1))
    if [ $counter -eq $max_wait ]; then
        print_warning "Backend API: Not responding yet (may still be starting)"
        break
    fi

    sleep 1
done

# Check Dashboard (wait up to 10 seconds)
counter=0
max_wait=10

while [ $counter -lt $max_wait ]; do
    if curl -s http://localhost:5173 &> /dev/null; then
        print_success "Dashboard: Healthy"
        break
    fi

    counter=$((counter + 1))
    if [ $counter -eq $max_wait ]; then
        print_warning "Dashboard: Not responding yet (may still be starting)"
        break
    fi

    sleep 1
done

echo ""
print_header "SERVICES RUNNING - Development environment ready!"

echo "Next Steps:"
echo "  1. Open http://localhost:5173 in your browser"
echo "  2. Login with test API key: sk_test_growth_key_98765432109876543210"
echo "  3. View API docs at http://localhost:8000/docs"
echo ""
echo "To stop all services:"
echo "  1. Press Ctrl+C in each terminal window"
echo "  2. Run: docker-compose down (to stop PostgreSQL)"
echo ""
echo "For troubleshooting, see: DEPLOYMENT_CHECKLIST.md"
echo ""
