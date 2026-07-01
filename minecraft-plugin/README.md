# AI Moderator Plugin - Minecraft Spigot/Paper

AI-powered chat moderation plugin for Minecraft servers. This plugin captures chat messages, sends them to an AI backend for analysis, and automatically takes moderation actions.

## Features

- Real-time chat message moderation using AI
- Asynchronous API calls (non-blocking)
- Configurable moderation actions (warn, mute, kick, ban)
- Fallback mode for API failures
- Admin notifications for moderation actions
- Bypass permission for trusted players
- Comprehensive logging options

## Requirements

- **Minecraft Server**: Spigot or Paper 1.20.x
- **Java**: Java 17 or higher
- **Maven**: Apache Maven 3.6+ (for building)
- **API Key**: Get from https://dashboard.aimodbot.com

## Project Structure

```
minecraft-plugin/
├── pom.xml                          # Maven build configuration
├── README.md                        # This file
├── src/
│   ├── main/
│   │   ├── java/
│   │   │   └── com/aimod/plugin/
│   │   │       ├── AiModeratorPlugin.java          # Main plugin class
│   │   │       ├── api/
│   │   │       │   ├── ApiClient.java              # HTTP client for API
│   │   │       │   └── models/
│   │   │       │       ├── ModerationRequest.java  # Request model
│   │   │       │       └── ModerationResponse.java # Response model
│   │   │       ├── config/
│   │   │       │   └── ConfigManager.java          # Configuration handler
│   │   │       └── listeners/
│   │   │           └── ChatListener.java           # Chat event listener
│   │   └── resources/
│   │       ├── plugin.yml           # Plugin metadata
│   │       └── config.yml           # Default configuration
│   └── test/
│       └── java/
│           └── com/aimod/plugin/
│               ├── api/
│               │   └── ApiClientTest.java          # API client tests
│               └── config/
│                   └── ConfigManagerTest.java      # Config tests
└── target/                          # Build output (created by Maven)
    └── ai-moderator-plugin-1.0.0-SNAPSHOT.jar
```

## Building the Plugin

### Prerequisites

1. **Install Java 17**:
   - Download from: https://adoptium.net/
   - Verify: `java -version`

2. **Install Maven**:
   - Download from: https://maven.apache.org/download.cgi
   - Add to PATH
   - Verify: `mvn -version`

### Build Commands

```bash
# Navigate to plugin directory
cd minecraft-plugin

# Clean and build (with tests)
mvn clean package

# Build without tests (faster)
mvn clean package -DskipTests

# Run tests only
mvn test
```

### Build Output

After successful build, you'll find:
- `target/ai-moderator-plugin-1.0.0-SNAPSHOT.jar` - The plugin JAR file

## Installation

### Step 1: Install Plugin

1. Stop your Minecraft server
2. Copy `ai-moderator-plugin-1.0.0-SNAPSHOT.jar` to your server's `plugins/` folder
3. Start the server

The plugin will create a default configuration file at `plugins/AIModerator/config.yml`

### Step 2: Configure API Key

1. Stop the server
2. Edit `plugins/AIModerator/config.yml`
3. Replace `your_api_key_here` with your actual API key from https://dashboard.aimodbot.com
4. Save the file
5. Start the server

Example configuration:
```yaml
api:
  key: "sk_live_your_actual_api_key_here"
  url: "https://api.aimodbot.com"
  timeout: 2
  enabled: true
```

### Step 3: Verify Installation

1. Join your server
2. Check console for: `AI Moderator Plugin enabled successfully!`
3. Send a test chat message
4. Check console for moderation logs

## Configuration

### config.yml Reference

```yaml
api:
  # Your API key (REQUIRED)
  key: "your_api_key_here"

  # API endpoint (don't change)
  url: "https://api.aimodbot.com"

  # Request timeout in seconds
  timeout: 2

  # Enable/disable plugin
  enabled: true

fallback:
  # What to do when API fails
  # "allow" = let messages through
  # "block" = block all messages
  mode: "allow"

  # Log API failures
  log-failures: true

actions:
  # Custom messages for players
  warn-message: "&cWarning: Your message violated server rules."
  mute-message: "&cYou have been muted for violating chat rules."
  kick-message: "Kicked for chat violations."

notifications:
  # Notify admins of moderation actions
  notify-admins: true
  admin-permission: "aimod.notify"

logging:
  # Log all moderation actions
  log-actions: true

  # Log ALL chat messages (very verbose)
  log-all-messages: false

  # Log API request/response details
  log-api-calls: false
```

## Permissions

| Permission | Description | Default |
|------------|-------------|---------|
| `aimod.notify` | Receive moderation notifications | OP |
| `aimod.bypass` | Bypass AI moderation (use with caution!) | false |
| `aimod.reload` | Reload configuration | OP |
| `aimod.admin` | Full admin access | OP |

### Setting Permissions

**LuckPerms:**
```
/lp group admin permission set aimod.notify true
/lp user PlayerName permission set aimod.bypass true
```

**PermissionsEx:**
```
/pex group admin add aimod.notify
/pex user PlayerName add aimod.bypass
```

## Commands

| Command | Description | Permission |
|---------|-------------|------------|
| `/aimod reload` | Reload configuration | `aimod.reload` |
| `/aimod status` | Show plugin status | `aimod.reload` |
| `/aimod stats` | Show moderation stats | `aimod.reload` |

**Aliases:** `/aimoderator`, `/aim`

## How It Works

1. **Player sends chat message**
2. **ChatListener captures event** (on async thread)
3. **Check bypass permission** - if player has `aimod.bypass`, message is allowed
4. **Send to API** - message sent to AI backend for analysis
5. **API responds** with action: none, warn, mute, kick, or ban
6. **Execute action** - plugin takes appropriate action on main thread
7. **Notify admins** - players with `aimod.notify` permission are notified
8. **Log action** - if enabled, action is logged to console

### Async Operation

The plugin uses asynchronous HTTP requests to avoid blocking the server thread:
- Chat events are already async (`AsyncPlayerChatEvent`)
- API calls run in separate thread
- Actions are executed on main thread using scheduler

This ensures zero impact on server performance.

## Troubleshooting

### Plugin won't enable

**Check:**
1. API key is configured correctly
2. Java version is 17 or higher: `java -version`
3. Server is Spigot/Paper 1.20.x
4. Check console for error messages

### API requests failing

**Check:**
1. API key is valid
2. Server has internet connection
3. Firewall allows HTTPS outbound connections
4. API endpoint is reachable
5. Check `fallback.mode` in config

### Messages not being moderated

**Check:**
1. Plugin is enabled: `/plugins` should show AIModerator in green
2. `api.enabled: true` in config.yml
3. Player doesn't have `aimod.bypass` permission
4. Check console logs with `logging.log-all-messages: true`

### Performance issues

**Solutions:**
1. Increase `api.timeout` if requests are timing out
2. Ensure server has adequate internet bandwidth
3. Check API status at https://status.aimodbot.com
4. Review server console for errors

## Development

### Running Tests

```bash
# Run all tests
mvn test

# Run specific test class
mvn test -Dtest=ApiClientTest

# Run with verbose output
mvn test -X
```

### Test Coverage

- **ApiClientTest**: Tests HTTP client with MockWebServer
  - Success responses
  - Error handling
  - Timeout handling
  - Request validation

- **ConfigManagerTest**: Tests configuration loading
  - Default values
  - Validation
  - Path resolution

### Adding New Features

1. Create feature branch
2. Implement changes
3. Add unit tests
4. Build and test: `mvn clean package`
5. Test on development server
6. Submit pull request

## Dependencies

The plugin bundles these dependencies:
- **OkHttp 4.12.0** - HTTP client
- **Gson 2.10.1** - JSON parsing
- **Spigot API 1.20.4** - Minecraft API (provided)

Dependencies are shaded (relocated) to avoid conflicts with other plugins.

## API Integration

### Request Format

```json
{
  "message": "Player chat message",
  "playerUuid": "uuid-string",
  "playerName": "PlayerName",
  "timestamp": 1234567890
}
```

### Response Format

```json
{
  "action": "warn",
  "severity": 3,
  "confidence": 0.85,
  "reasoning": "Mild profanity detected",
  "messageToPlayer": "Please watch your language",
  "cancelMessage": true
}
```

### Actions

- **none** - Allow message
- **warn** - Send warning to player
- **mute** - Mute player (requires mute plugin)
- **kick** - Kick player from server
- **ban** - Ban player from server

## Support

- **Documentation**: https://docs.aimodbot.com
- **API Dashboard**: https://dashboard.aimodbot.com
- **Status Page**: https://status.aimodbot.com
- **Discord**: https://discord.gg/aimodbot

## License

Copyright (c) 2025 AI Moderator Team. All rights reserved.

## Version History

### 1.0.0-SNAPSHOT (Week 1 MVP)
- Initial release
- Chat message capture
- AI API integration
- Basic moderation actions
- Configuration system
- Permission system
- Async operation
- Unit tests

## Roadmap

- Pre-filtering for common patterns
- Advanced action executor
- Rate limiting
- Metrics and analytics
- Multi-language support
- Discord integration
- Web dashboard
