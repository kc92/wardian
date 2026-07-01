#!/bin/bash

# ============================================================================
# AI Moderator - Railway Deployment Script
# ============================================================================
# This script automates the deployment process to Railway.app
#
# Prerequisites:
# - Railway CLI installed: npm install -g @railway/cli
# - Railway account created and logged in: railway login
# - GitHub repository connected to Railway
#
# Usage:
#   ./scripts/deploy_to_railway.sh [environment]
#
# Arguments:
#   environment: production | staging (default: production)
# ============================================================================

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
ENVIRONMENT="${1:-production}"
PROJECT_NAME="ai-moderator"
SERVICE_NAME="backend"

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}AI Moderator - Railway Deployment${NC}"
echo -e "${BLUE}========================================${NC}"
echo -e "${YELLOW}Environment: ${ENVIRONMENT}${NC}"
echo ""

# ============================================================================
# 1. Pre-Deployment Checks
# ============================================================================

echo -e "${BLUE}[1/10] Running pre-deployment checks...${NC}"

# Check if Railway CLI is installed
if ! command -v railway &> /dev/null; then
    echo -e "${RED}❌ Railway CLI not found${NC}"
    echo "Install with: npm install -g @railway/cli"
    exit 1
fi
echo -e "${GREEN}✓ Railway CLI installed${NC}"

# Check if logged into Railway
if ! railway whoami &> /dev/null; then
    echo -e "${RED}❌ Not logged into Railway${NC}"
    echo "Login with: railway login"
    exit 1
fi
echo -e "${GREEN}✓ Logged into Railway${NC}"

# Check if git repository is clean
if [[ -n $(git status --porcelain) ]]; then
    echo -e "${YELLOW}⚠️  Git repository has uncommitted changes${NC}"
    read -p "Continue anyway? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi
echo -e "${GREEN}✓ Git repository checked${NC}"

# Check if on correct branch
CURRENT_BRANCH=$(git branch --show-current)
if [[ "$ENVIRONMENT" == "production" && "$CURRENT_BRANCH" != "main" ]]; then
    echo -e "${YELLOW}⚠️  Not on main branch (currently on: $CURRENT_BRANCH)${NC}"
    read -p "Deploy from $CURRENT_BRANCH to production? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi
echo -e "${GREEN}✓ Branch: $CURRENT_BRANCH${NC}"

echo ""

# ============================================================================
# 2. Test Suite
# ============================================================================

echo -e "${BLUE}[2/10] Running test suite...${NC}"

cd ai-backend

# Run tests
if pytest tests/ -v --tb=short; then
    echo -e "${GREEN}✓ All tests passed${NC}"
else
    echo -e "${RED}❌ Tests failed${NC}"
    read -p "Deploy anyway? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

cd ..
echo ""

# ============================================================================
# 3. Build Test
# ============================================================================

echo -e "${BLUE}[3/10] Testing Docker build...${NC}"

if docker build -t ai-moderator-test:latest -f ai-backend/Dockerfile.prod ai-backend/ &> /dev/null; then
    echo -e "${GREEN}✓ Docker build successful${NC}"
    docker rmi ai-moderator-test:latest &> /dev/null
else
    echo -e "${RED}❌ Docker build failed${NC}"
    exit 1
fi

echo ""

# ============================================================================
# 4. Railway Project Setup
# ============================================================================

echo -e "${BLUE}[4/10] Setting up Railway project...${NC}"

# Check if project exists, if not create it
if ! railway list | grep -q "$PROJECT_NAME"; then
    echo "Creating new Railway project: $PROJECT_NAME"
    railway init --name "$PROJECT_NAME"
fi

# Link to project
railway link "$PROJECT_NAME"
echo -e "${GREEN}✓ Linked to Railway project: $PROJECT_NAME${NC}"

echo ""

# ============================================================================
# 5. Database Services
# ============================================================================

echo -e "${BLUE}[5/10] Checking database services...${NC}"

# Note: Database plugins must be added manually via Railway dashboard
echo -e "${YELLOW}⚠️  Ensure these services are added in Railway dashboard:${NC}"
echo "   - PostgreSQL (Database plugin)"
echo "   - Redis (Database plugin)"
echo ""
read -p "Have you added PostgreSQL and Redis plugins? (y/n) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo -e "${RED}Please add database services before continuing${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Database services confirmed${NC}"
echo ""

# ============================================================================
# 6. Environment Variables
# ============================================================================

echo -e "${BLUE}[6/10] Configuring environment variables...${NC}"

# Check if environment variables are set
REQUIRED_VARS=(
    "DATABASE_URL"
    "REDIS_URL"
    "ANTHROPIC_API_KEY"
    "OPENAI_API_KEY"
)

echo "Checking required environment variables..."
MISSING_VARS=()

for var in "${REQUIRED_VARS[@]}"; do
    if ! railway variables get "$var" &> /dev/null; then
        MISSING_VARS+=("$var")
    fi
done

if [ ${#MISSING_VARS[@]} -eq 0 ]; then
    echo -e "${GREEN}✓ All required variables set${NC}"
else
    echo -e "${YELLOW}⚠️  Missing variables: ${MISSING_VARS[*]}${NC}"
    echo "Set variables in Railway dashboard or via CLI:"
    for var in "${MISSING_VARS[@]}"; do
        echo "  railway variables set $var=YOUR_VALUE"
    done
    echo ""
    read -p "Continue anyway? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

echo ""

# ============================================================================
# 7. Database Migration
# ============================================================================

echo -e "${BLUE}[7/10] Running database migration...${NC}"

echo "Running migration on Railway..."
if railway run alembic upgrade head; then
    echo -e "${GREEN}✓ Migration successful${NC}"
else
    echo -e "${RED}❌ Migration failed${NC}"
    read -p "Continue anyway? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

echo ""

# ============================================================================
# 8. Deploy
# ============================================================================

echo -e "${BLUE}[8/10] Deploying to Railway...${NC}"

if railway up; then
    echo -e "${GREEN}✓ Deployment initiated${NC}"
else
    echo -e "${RED}❌ Deployment failed${NC}"
    exit 1
fi

echo ""

# ============================================================================
# 9. Health Check
# ============================================================================

echo -e "${BLUE}[9/10] Waiting for deployment...${NC}"

echo "Checking deployment status..."
sleep 10  # Give Railway time to start deployment

# Get deployment URL
DEPLOYMENT_URL=$(railway domain 2>/dev/null || echo "")

if [[ -n "$DEPLOYMENT_URL" ]]; then
    echo -e "${GREEN}✓ Deployment URL: https://$DEPLOYMENT_URL${NC}"

    # Wait for service to be ready
    echo "Waiting for service to be ready..."
    MAX_ATTEMPTS=30
    ATTEMPT=0

    while [ $ATTEMPT -lt $MAX_ATTEMPTS ]; do
        if curl -s -f "https://$DEPLOYMENT_URL/health" > /dev/null 2>&1; then
            echo -e "${GREEN}✓ Service is healthy${NC}"
            break
        fi

        ATTEMPT=$((ATTEMPT + 1))
        echo "Attempt $ATTEMPT/$MAX_ATTEMPTS..."
        sleep 10
    done

    if [ $ATTEMPT -eq $MAX_ATTEMPTS ]; then
        echo -e "${YELLOW}⚠️  Service did not respond in time${NC}"
        echo "Check logs with: railway logs"
    fi
else
    echo -e "${YELLOW}⚠️  Could not determine deployment URL${NC}"
fi

echo ""

# ============================================================================
# 10. Post-Deployment Tasks
# ============================================================================

echo -e "${BLUE}[10/10] Post-deployment tasks...${NC}"

echo ""
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}✓ Deployment Complete!${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""

if [[ -n "$DEPLOYMENT_URL" ]]; then
    echo -e "${BLUE}API URL:${NC} https://$DEPLOYMENT_URL"
    echo -e "${BLUE}Health:${NC} https://$DEPLOYMENT_URL/health"
    echo -e "${BLUE}Docs:${NC} https://$DEPLOYMENT_URL/docs"
fi

echo ""
echo -e "${YELLOW}Next Steps:${NC}"
echo "1. Verify health endpoint: curl https://$DEPLOYMENT_URL/health"
echo "2. Generate production API keys: railway run python scripts/regenerate_api_keys.py"
echo "3. Send API keys to customers (see: scripts/customer_notification_email.md)"
echo "4. Monitor logs: railway logs"
echo "5. Set up monitoring (Sentry, UptimeRobot)"
echo ""
echo -e "${BLUE}Useful Commands:${NC}"
echo "  railway logs               # View logs"
echo "  railway status             # Check deployment status"
echo "  railway variables          # List environment variables"
echo "  railway run <command>      # Run command in production"
echo ""

echo -e "${GREEN}Deployment to ${ENVIRONMENT} completed successfully! 🚀${NC}"
