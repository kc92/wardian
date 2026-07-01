#!/bin/bash
# Build script for AI Moderator Plugin
# Requires Maven to be installed

echo "========================================"
echo "AI Moderator Plugin Build Script"
echo "========================================"
echo ""

# Check if Maven is installed
if ! command -v mvn &> /dev/null; then
    echo "ERROR: Maven is not installed or not in PATH"
    echo ""
    echo "Please install Maven:"
    echo "  Ubuntu/Debian: sudo apt install maven"
    echo "  macOS: brew install maven"
    echo "  Or download from: https://maven.apache.org/download.cgi"
    echo ""
    exit 1
fi

echo "Maven found!"
echo ""

# Check Java version
echo "Checking Java version..."
java -version
if [ $? -ne 0 ]; then
    echo "ERROR: Java is not installed"
    echo "Please install Java 17 or higher"
    exit 1
fi
echo ""

# Build the plugin
echo "Building plugin..."
echo ""
mvn clean package

if [ $? -eq 0 ]; then
    echo ""
    echo "========================================"
    echo "BUILD SUCCESSFUL!"
    echo "========================================"
    echo ""
    echo "Plugin JAR location:"
    echo "target/ai-moderator-plugin-1.0.0-SNAPSHOT.jar"
    echo ""
    echo "Next steps:"
    echo "1. Copy the JAR file to your server's plugins/ folder"
    echo "2. Edit plugins/AIModerator/config.yml with your API key"
    echo "3. Restart your server"
    echo ""
else
    echo ""
    echo "========================================"
    echo "BUILD FAILED!"
    echo "========================================"
    echo ""
    echo "Check the error messages above for details"
    echo ""
    exit 1
fi
