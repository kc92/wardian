#!/bin/bash
# Wardian Production Preparation Script
# This script prepares the codebase for production deployment

set -e  # Exit on error

echo "🚀 Wardian Production Preparation"
echo "=================================="
echo ""

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${YELLOW}This script will:${NC}"
echo "1. Verify all production configurations exist"
echo "2. Check for any .env files that shouldn't be committed"
echo "3. Build the Minecraft plugin"
echo "4. Run production readiness checks"
echo ""
read -p "Continue? (y/n) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]
then
    exit 1
fi

echo ""
echo -e "${GREEN}Step 1: Checking production configurations...${NC}"

# Check for required production files
required_files=(
    "ai-backend/.env.production.example"
    "ai-backend/railway.toml"
    "dashboard/vercel.json"
)

for file in "${required_files[@]}"; do
    if [ -f "$file" ]; then
        echo "✅ Found: $file"
    else
        echo "❌ Missing: $file"
        exit 1
    fi
done

echo ""
echo -e "${GREEN}Step 2: Checking for sensitive files...${NC}"

# Check for .env files that shouldn't be committed
if git ls-files | grep -E "\.env$|\.env\.local$|\.env\.production$" > /dev/null; then
    echo "⚠️  WARNING: Found .env files in git tracking!"
    git ls-files | grep -E "\.env$|\.env\.local$|\.env\.production$"
    echo "These should be in .gitignore!"
    exit 1
else
    echo "✅ No .env files in git tracking"
fi

echo ""
echo -e "${GREEN}Step 3: Building Minecraft plugin...${NC}"

cd minecraft-plugin
if mvn clean package -DskipTests; then
    echo "✅ Plugin built successfully"
    echo "   JAR location: target/wardian-plugin-1.0.0-SNAPSHOT.jar"
else
    echo "❌ Plugin build failed"
    exit 1
fi
cd ..

echo ""
echo -e "${GREEN}Step 4: Running backend tests...${NC}"

cd ai-backend
if python -m pytest tests/ -v --tb=short; then
    echo "✅ All tests passed"
else
    echo "❌ Tests failed - fix before deploying to production"
    exit 1
fi
cd ..

echo ""
echo -e "${GREEN}✅ Production Preparation Complete!${NC}"
echo ""
echo "Next steps:"
echo "1. Review PRODUCTION_SETUP.md for deployment instructions"
echo "2. Push to Wardian-Deploy repository"
echo "3. Deploy to Railway and Vercel"
echo ""
