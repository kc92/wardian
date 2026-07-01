# Maven Installation Guide for Windows

## Prerequisites
- Java 17 is installed (Already verified on your system)
- Windows 10/11
- Administrator access (for setting environment variables)

## Installation Steps

### Option 1: Download from Apache (Recommended)

1. **Download Maven**
   - Visit: https://maven.apache.org/download.cgi
   - Download the latest binary zip archive (e.g., `apache-maven-3.9.6-bin.zip`)
   - Recommended version: Maven 3.6+ (Latest stable: 3.9.6+)

2. **Extract Maven**
   - Extract the zip file to a directory without spaces (e.g., `C:\Program Files\Apache\maven`)
   - Final path should look like: `C:\Program Files\Apache\maven\apache-maven-3.9.6`

3. **Set Environment Variables**

   a. **Set MAVEN_HOME:**
   - Right-click "This PC" or "My Computer" > Properties
   - Click "Advanced system settings"
   - Click "Environment Variables"
   - Under "System variables", click "New"
   - Variable name: `MAVEN_HOME`
   - Variable value: `C:\Program Files\Apache\maven\apache-maven-3.9.6`
   - Click OK

   b. **Add to PATH:**
   - In "System variables", find and select "Path"
   - Click "Edit"
   - Click "New"
   - Add: `%MAVEN_HOME%\bin`
   - Click OK on all windows

4. **Verify Installation**
   - Open a NEW Command Prompt or PowerShell window (important!)
   - Run: `mvn -version`
   - You should see output like:
     ```
     Apache Maven 3.9.6
     Maven home: C:\Program Files\Apache\maven\apache-maven-3.9.6
     Java version: 17.x.x, vendor: ...
     ```

### Option 2: Using Chocolatey (Windows Package Manager)

If you have Chocolatey installed:

```powershell
# Run in Administrator PowerShell
choco install maven
```

Then verify:
```powershell
mvn -version
```

### Option 3: Using Scoop (Alternative Package Manager)

If you have Scoop installed:

```powershell
scoop install maven
```

Then verify:
```powershell
mvn -version
```

## Troubleshooting

### Issue: 'mvn' is not recognized

**Solution:**
- Make sure you opened a NEW terminal window after setting environment variables
- Verify `%MAVEN_HOME%\bin` is in your PATH
- Check that MAVEN_HOME points to the correct directory

### Issue: JAVA_HOME not set

**Solution:**
Maven requires JAVA_HOME to be set. To set it:
1. Find your Java installation (usually `C:\Program Files\Java\jdk-17`)
2. Set environment variable:
   - Variable name: `JAVA_HOME`
   - Variable value: `C:\Program Files\Java\jdk-17` (your actual path)
3. Add to PATH: `%JAVA_HOME%\bin`

### Issue: Maven build fails with "invalid target release: 17"

**Solution:**
- Verify Java 17 is installed: `java -version`
- Ensure JAVA_HOME points to Java 17, not an older version

## Verify Maven is Working

After installation, test Maven with the Minecraft plugin:

```bash
cd "C:\Users\kaine\Downloads\Coding Projects\AI Moderator\minecraft-plugin"
mvn clean compile
```

Expected output:
```
[INFO] BUILD SUCCESS
[INFO] Total time: X.XXX s
[INFO] Finished at: YYYY-MM-DDTHH:MM:SS
```

## Maven Requirements for This Project

- **Minimum Version:** Maven 3.6+
- **Recommended Version:** Maven 3.9.6+
- **Java Version:** Java 17 (Already installed)

## Next Steps

After installing Maven:
1. Verify installation: `mvn -version`
2. Build the Minecraft plugin: `cd minecraft-plugin && mvn clean package`
3. The compiled plugin will be in: `minecraft-plugin/target/ai-moderator-plugin-1.0.0-SNAPSHOT.jar`

## Quick Reference

```bash
# Check Maven version
mvn -version

# Clean and compile
mvn clean compile

# Run tests
mvn test

# Build JAR (with dependencies)
mvn clean package

# Skip tests during build
mvn clean package -DskipTests

# Show dependency tree
mvn dependency:tree

# Update dependencies
mvn clean install -U
```

## Additional Resources

- Maven Official Documentation: https://maven.apache.org/guides/
- Maven in 5 Minutes: https://maven.apache.org/guides/getting-started/maven-in-five-minutes.html
- Maven Download Page: https://maven.apache.org/download.cgi
