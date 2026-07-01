@echo off
REM Build script for AI Moderator Plugin
REM Requires Maven to be installed and in PATH

echo ========================================
echo AI Moderator Plugin Build Script
echo ========================================
echo.

REM Check if Maven is installed
where mvn >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: Maven is not installed or not in PATH
    echo.
    echo Please install Maven from: https://maven.apache.org/download.cgi
    echo After installation, add Maven to your PATH environment variable
    echo.
    pause
    exit /b 1
)

echo Maven found!
echo.

REM Check Java version
echo Checking Java version...
java -version
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: Java is not installed
    echo Please install Java 17 or higher
    pause
    exit /b 1
)
echo.

REM Build the plugin
echo Building plugin...
echo.
mvn clean package

if %ERRORLEVEL% EQ 0 (
    echo.
    echo ========================================
    echo BUILD SUCCESSFUL!
    echo ========================================
    echo.
    echo Plugin JAR location:
    echo target\ai-moderator-plugin-1.0.0-SNAPSHOT.jar
    echo.
    echo Next steps:
    echo 1. Copy the JAR file to your server's plugins/ folder
    echo 2. Edit plugins/AIModerator/config.yml with your API key
    echo 3. Restart your server
    echo.
) else (
    echo.
    echo ========================================
    echo BUILD FAILED!
    echo ========================================
    echo.
    echo Check the error messages above for details
    echo.
)

pause
