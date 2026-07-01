# AI Moderator Plugin - Quick Start Guide

## For Server Administrators

### Installation (5 minutes)

1. **Build the Plugin**
   ```bash
   cd minecraft-plugin
   mvn clean package
   ```

2. **Install on Server**
   ```bash
   # Copy JAR to plugins folder
   cp target/ai-moderator-plugin-1.0.0-SNAPSHOT.jar /path/to/server/plugins/

   # Start server (creates config)
   # Stop server

   # Edit config
   nano plugins/AIModerator/config.yml
   # Set: api.key: "your_api_key_here"

   # Start server
   ```

3. **Verify**
   - Console shows: "AI Moderator Plugin enabled successfully!"
   - Send chat message
   - Check console for moderation logs

### Essential Configuration

```yaml
api:
  key: "sk_live_YOUR_KEY"     # REQUIRED: Get from dashboard
  url: "https://api.aimodbot.com"
  timeout: 2                   # API timeout in seconds
  enabled: true                # Enable/disable plugin

fallback:
  mode: "allow"                # "allow" or "block" when API fails
```

### Permissions

```
/lp group admin permission set aimod.notify true    # Receive alerts
/lp group trusted permission set aimod.bypass true  # Bypass moderation
```

---

## For Developers

### Project Structure

```
src/main/java/com/aimod/plugin/
├── AiModeratorPlugin.java          # Main class
├── api/
│   ├── ApiClient.java              # HTTP client
│   └── models/                     # Request/Response models
├── config/
│   └── ConfigManager.java          # Config handler
└── listeners/
    └── ChatListener.java           # Chat events
```

### Build Commands

```bash
# Full build with tests
mvn clean package

# Skip tests (faster)
mvn clean package -DskipTests

# Run tests only
mvn test

# Run specific test
mvn test -Dtest=ApiClientTest
```

### Adding Features

1. Create your class in appropriate package
2. Register in `AiModeratorPlugin.onEnable()`
3. Add config options to `config.yml`
4. Add getters to `ConfigManager`
5. Write unit tests
6. Build and test

### API Request Flow

```
Player Chat
    ↓
ChatListener.onPlayerChat()
    ↓ (async)
ApiClient.moderateMessage()
    ↓
POST /v1/moderate
    ↓
ModerationResponse
    ↓ (main thread)
executeAction()
    ↓
Action taken (warn/mute/kick/ban)
```

### Key Classes

**AiModeratorPlugin**
- Entry point
- Component initialization
- Dependency injection

**ChatListener**
- Captures AsyncPlayerChatEvent
- Calls API asynchronously
- Executes actions on main thread

**ApiClient**
- OkHttp HTTP client
- 2-second timeout
- Error handling
- Resource cleanup

**ConfigManager**
- Type-safe config access
- Default values
- Validation

### Testing

```bash
# Run all tests
mvn test

# Test with MockWebServer
# See: src/test/java/com/aimod/plugin/api/ApiClientTest.java

# Integration testing
1. Build plugin
2. Copy to test server
3. Configure API key
4. Test chat events
5. Verify actions
```

### Common Tasks

**Add new config option:**
1. Add to `config.yml` with comment
2. Add getter to `ConfigManager.java`
3. Use in your code via `configManager.getYourOption()`

**Add new moderation action:**
1. Add to `ChatListener.executeAction()` switch statement
2. Implement handler method
3. Add config option for custom message

**Add new API endpoint:**
1. Add method to `ApiClient.java`
2. Create request/response models in `api/models/`
3. Use Gson for serialization

### Debug Mode

Enable verbose logging in `config.yml`:
```yaml
logging:
  log-actions: true          # Log moderation actions
  log-all-messages: true     # Log ALL chat (verbose!)
  log-api-calls: true        # Log API requests/responses
```

### Performance Tips

- API calls are async (non-blocking)
- Connection pooling enabled (5 connections)
- 2-second timeout prevents hanging
- Fallback mode prevents chat disruption

---

## Troubleshooting

### Plugin won't enable
- Check API key in config.yml
- Verify Java 17+: `java -version`
- Check console for errors

### API not responding
- Verify internet connection
- Check API endpoint is reachable
- Increase timeout in config
- Check fallback mode

### Tests failing
- Ensure JUnit 5 is available
- Check Maven dependencies
- Run: `mvn clean test -X` for verbose output

### Build errors
- Clean build: `mvn clean`
- Update dependencies: `mvn dependency:resolve`
- Check Java version: `java -version`

---

## Resources

- **Full Documentation**: README.md
- **Implementation Details**: IMPLEMENTATION_SUMMARY.md
- **API Spec**: docs/specifications/04-plugin-development.md
- **Build Scripts**: build.bat (Windows), build.sh (Linux/Mac)

---

## Quick Commands

```bash
# Build
mvn clean package

# Test
mvn test

# Install
cp target/*.jar /server/plugins/

# View logs
tail -f server.log

# Reload config
/aimod reload
```

---

**Ready to go!** Build, install, configure, and you're live in 5 minutes.
