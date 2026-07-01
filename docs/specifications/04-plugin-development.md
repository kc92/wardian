# Plugin Development Guide
## AI Game Moderator - Minecraft Plugin

---

**Document Version:** 1.0.0
**Status:** Draft
**Created:** October 24, 2025
**Target:** Minecraft Spigot/Paper 1.20.x

---

## 1. Overview

### 1.1 Plugin Purpose

The AI Moderator Plugin is a lightweight Bukkit/Spigot plugin that:
- Captures chat events from Minecraft servers
- Communicates with AI backend via HTTPS
- Executes moderation actions in-game
- Provides local pre-filtering for performance
- Handles configuration and error recovery

### 1.2 Architecture

```
Minecraft Server → Plugin (JAR) → Backend API → Claude AI → Response → Plugin → Game Action
```

---

## 2. Project Structure

```
minecraft-plugin/
├── pom.xml
├── src/
│   ├── main/
│   │   ├── java/
│   │   │   └── com/aimod/plugin/
│   │   │       ├── AiModeratorPlugin.java        # Main plugin class
│   │   │       ├── listeners/
│   │   │       │   └── ChatListener.java         # Chat event handler
│   │   │       ├── api/
│   │   │       │   ├── ApiClient.java            # HTTP client
│   │   │       │   ├── models/              # Request/response models
│   │   │       │   └── exceptions/
│   │   │       ├── filter/
│   │   │       │   └── PreFilter.java            # Local filtering
│   │   │       ├── actions/
│   │   │       │   └── ActionExecutor.java       # Execute moderation actions
│   │   │       ├── config/
│   │   │       │   └── ConfigManager.java        # Configuration management
│   │   │       └── utils/
│   │   └── resources/
│   │       ├── plugin.yml                        # Plugin metadata
│   │       └── config.yml                        # Default configuration
│   └── test/
│       └── java/
│           └── com/aimod/plugin/
└── README.md
```

---

## 3. Plugin Implementation

### 3.1 Main Plugin Class

```java
package com.aimod.plugin;

import com.aimod.plugin.api.ApiClient;
import com.aimod.plugin.config.ConfigManager;
import com.aimod.plugin.filter.PreFilter;
import com.aimod.plugin.listeners.ChatListener;
import org.bukkit.plugin.java.JavaPlugin;

public class AiModeratorPlugin extends JavaPlugin {

    private ConfigManager configManager;
    private ApiClient apiClient;
    private PreFilter preFilter;

    @Override
    public void onEnable() {
        // Save default config
        saveDefaultConfig();

        // Initialize components
        configManager = new ConfigManager(this);

        try {
            // Initialize API client
            String apiKey = configManager.getApiKey();
            String apiUrl = configManager.getApiUrl();
            apiClient = new ApiClient(apiKey, apiUrl);

            // Validate API key on startup
            if (!apiClient.validate()) {
                getLogger().severe("Invalid API key! Plugin will be disabled.");
                getLogger().severe("Please configure a valid API key in config.yml");
                getServer().getPluginManager().disablePlugin(this);
                return;
            }

            getLogger().info("API key validated successfully");

            // Initialize pre-filter
            preFilter = new PreFilter(configManager);

            // Register event listeners
            getServer().getPluginManager().registerEvents(
                new ChatListener(this, apiClient, preFilter),
                this
            );

            // Start background tasks
            startUsageReporter();
            startConfigReloader();

            getLogger().info("AI Moderator Plugin enabled successfully!");

        } catch (Exception e) {
            getLogger().severe("Failed to initialize plugin: " + e.getMessage());
            e.printStackTrace();
            getServer().getPluginManager().disablePlugin(this);
        }
    }

    @Override
    public void onDisable() {
        // Cleanup
        if (apiClient != null) {
            apiClient.shutdown();
        }

        getLogger().info("AI Moderator Plugin disabled");
    }

    private void startUsageReporter() {
        // Report usage stats every 5 minutes
        getServer().getScheduler().runTaskTimerAsynchronously(this, () -> {
            try {
                apiClient.reportUsage();
            } catch (Exception e) {
                getLogger().warning("Failed to report usage: " + e.getMessage());
            }
        }, 6000L, 6000L); // 5 minutes = 6000 ticks
    }

    private void startConfigReloader() {
        // Reload config from backend every 5 minutes
        getServer().getScheduler().runTaskTimerAsynchronously(this, () -> {
            try {
                configManager.reloadFromBackend(apiClient);
            } catch (Exception e) {
                getLogger().warning("Failed to reload config: " + e.getMessage());
            }
        }, 6000L, 6000L);
    }

    public ConfigManager getConfigManager() {
        return configManager;
    }

    public ApiClient getApiClient() {
        return apiClient;
    }
}
```

### 3.2 Chat Listener

```java
package com.aimod.plugin.listeners;

import com.aimod.plugin.AiModeratorPlugin;
import com.aimod.plugin.api.ApiClient;
import com.aimod.plugin.api.models.ModerationRequest;
import com.aimod.plugin.api.models.ModerationResponse;
import com.aimod.plugin.filter.PreFilter;
import com.aimod.plugin.filter.FilterResult;
import org.bukkit.ChatColor;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.player.AsyncPlayerChatEvent;

import java.util.concurrent.CompletableFuture;

public class ChatListener implements Listener {

    private final AiModeratorPlugin plugin;
    private final ApiClient apiClient;
    private final PreFilter preFilter;

    public ChatListener(AiModeratorPlugin plugin, ApiClient apiClient, PreFilter preFilter) {
        this.plugin = plugin;
        this.apiClient = apiClient;
        this.preFilter = preFilter;
    }

    @EventHandler(priority = EventPriority.HIGHEST)
    public void onChat(AsyncPlayerChatEvent event) {
        Player player = event.getPlayer();
        String message = event.getMessage();

        // Step 1: Local pre-filter
        FilterResult filterResult = preFilter.check(message, player);

        if (filterResult.shouldBlock()) {
            // Pre-filter caught it - handle immediately
            handleLocalFilter(event, player, message, filterResult);
            return;
        }

        // Step 2: Send to AI backend (async)
        CompletableFuture.supplyAsync(() -> {
            try {
                ModerationRequest request = buildRequest(player, message);
                return apiClient.moderate(request);
            } catch (Exception e) {
                plugin.getLogger().warning("API request failed: " + e.getMessage());
                return null; // Fallback
            }
        }).thenAccept(response -> {
            // Back on main thread for game actions
            plugin.getServer().getScheduler().runTask(plugin, () -> {
                handleApiResponse(event, player, message, response);
            });
        });
    }

    private void handleLocalFilter(AsyncPlayerChatEvent event, Player player,
                                    String message, FilterResult result) {
        event.setCancelled(true);

        switch (result.getAction()) {
            case WARN:
                player.sendMessage(ChatColor.RED + "Warning: " + result.getReason());
                notifyAdmins(player, message, "WARN", result.getReason());
                break;
            case MUTE:
                executeCommand("mute " + player.getName() + " 5m " + result.getReason());
                player.sendMessage(ChatColor.RED + "You have been muted for: " + result.getReason());
                break;
            case KICK:
                player.kickPlayer(ChatColor.RED + "Kicked: " + result.getReason());
                break;
        }

        plugin.getLogger().info(String.format(
            "Pre-filter action: %s -> %s (reason: %s)",
            player.getName(), result.getAction(), result.getReason()
        ));
    }

    private void handleApiResponse(AsyncPlayerChatEvent event, Player player,
                                    String message, ModerationResponse response) {
        if (response == null) {
            // API failure - use fallback behavior
            handleApiFallback(event, player, message);
            return;
        }

        String action = response.getAction();

        if ("none".equals(action)) {
            // No action needed - allow message
            return;
        }

        // Cancel message if action required
        if (response.shouldCancelMessage()) {
            event.setCancelled(true);
        }

        // Execute action
        switch (action) {
            case "warn":
                player.sendMessage(ChatColor.RED + response.getMessageToPlayer());
                notifyAdmins(player, message, "WARN", response.getReasoning());
                break;

            case "mute":
                executeCommand("mute " + player.getName() + " 5m " + response.getReasoning());
                player.sendMessage(ChatColor.RED + response.getMessageToPlayer());
                notifyAdmins(player, message, "MUTE", response.getReasoning());
                break;

            case "kick":
                plugin.getServer().getScheduler().runTask(plugin, () -> {
                    player.kickPlayer(ChatColor.RED + response.getMessageToPlayer());
                });
                notifyAdmins(player, message, "KICK", response.getReasoning());
                break;

            case "ban":
                executeCommand("ban " + player.getName() + " " + response.getReasoning());
                notifyAdmins(player, message, "BAN", response.getReasoning());
                break;
        }

        plugin.getLogger().info(String.format(
            "AI action: %s -> %s (severity: %d, confidence: %.2f)",
            player.getName(), action, response.getSeverity(), response.getConfidence()
        ));
    }

    private void handleApiFallback(AsyncPlayerChatEvent event, Player player, String message) {
        String fallbackBehavior = plugin.getConfigManager().getFallbackBehavior();

        if ("block".equals(fallbackBehavior)) {
            event.setCancelled(true);
            player.sendMessage(ChatColor.YELLOW + "Moderation system temporarily unavailable. Message blocked as precaution.");
        } else {
            // "allow" - let message through, log warning
            plugin.getLogger().warning(String.format(
                "API unavailable - allowing message from %s: %s",
                player.getName(), message
            ));
        }

        notifyAdmins(player, message, "API_FAILURE", "Backend API unavailable");
    }

    private ModerationRequest buildRequest(Player player, String message) {
        // Build request with context
        return ModerationRequest.builder()
            .message(message)
            .playerUuid(player.getUniqueId().toString())
            .playerName(player.getName())
            .timestamp(java.time.Instant.now())
            .context(buildContext(player))
            .build();
    }

    private void notifyAdmins(Player player, String message, String action, String reason) {
        plugin.getServer().getOnlinePlayers().stream()
            .filter(p -> p.hasPermission("aimod.notify"))
            .forEach(admin -> {
                admin.sendMessage(String.format(
                    "%s[AI-Mod] %s %s%s%s: %s",
                    ChatColor.YELLOW,
                    action,
                    ChatColor.GOLD,
                    player.getName(),
                    ChatColor.YELLOW,
                    reason
                ));
            });
    }

    private void executeCommand(String command) {
        plugin.getServer().dispatchCommand(
            plugin.getServer().getConsoleSender(),
            command
        );
    }
}
```

### 3.3 API Client

```java
package com.aimod.plugin.api;

import com.aimod.plugin.api.models.*;
import com.google.gson.Gson;
import okhttp3.*;

import java.io.IOException;
import java.util.concurrent.TimeUnit;

public class ApiClient {

    private final String apiKey;
    private final String baseUrl;
    private final OkHttpClient httpClient;
    private final Gson gson;

    private static final MediaType JSON = MediaType.get("application/json; charset=utf-8");

    public ApiClient(String apiKey, String baseUrl) {
        this.apiKey = apiKey;
        this.baseUrl = baseUrl;
        this.gson = new Gson();

        this.httpClient = new OkHttpClient.Builder()
            .connectTimeout(5, TimeUnit.SECONDS)
            .readTimeout(10, TimeUnit.SECONDS)
            .writeTimeout(5, TimeUnit.SECONDS)
            .retryOnConnectionFailure(true)
            .build();
    }

    public boolean validate() {
        try {
            Request request = new Request.Builder()
                .url(baseUrl + "/v1/account")
                .addHeader("Authorization", "Bearer " + apiKey)
                .get()
                .build();

            try (Response response = httpClient.newCall(request).execute()) {
                return response.isSuccessful();
            }
        } catch (IOException e) {
            return false;
        }
    }

    public ModerationResponse moderate(ModerationRequest request) throws IOException {
        String json = gson.toJson(request);

        RequestBody body = RequestBody.create(json, JSON);

        Request httpRequest = new Request.Builder()
            .url(baseUrl + "/v1/moderate")
            .addHeader("Authorization", "Bearer " + apiKey)
            .addHeader("Content-Type", "application/json")
            .post(body)
            .build();

        try (Response response = httpClient.newCall(httpRequest).execute()) {
            if (!response.isSuccessful()) {
                throw new IOException("API returned status: " + response.code());
            }

            String responseBody = response.body().string();
            return gson.fromJson(responseBody, ModerationResponse.class);
        }
    }

    public void shutdown() {
        httpClient.dispatcher().executorService().shutdown();
        httpClient.connectionPool().evictAll();
    }
}
```

---

## 4. Configuration

### 4.1 plugin.yml

```yaml
name: AIModerator
version: 1.0.0
main: com.aimod.plugin.AiModeratorPlugin
api-version: 1.20
author: AI Moderator Team
description: AI-powered chat moderation

permissions:
  aimod.notify:
    description: Receive moderation notifications
    default: op
  aimod.bypass:
    description: Bypass AI moderation (use with caution!)
    default: false
  aimod.reload:
    description: Reload configuration
    default: op

commands:
  aimod:
    description: AI Moderator commands
    usage: /aimod <reload|status|stats>
    permission: aimod.reload
```

### 4.2 config.yml

```yaml
# AI Moderator Configuration

api:
  # Your API key from https://dashboard.aimodbot.com
  key: "sk_live_your_api_key_here"

  # API endpoint (don't change unless instructed)
  url: "https://api.aimodbot.com"

  # Request timeout (seconds)
  timeout: 5

  # Retry attempts on failure
  retry_attempts: 3

prefilter:
  # Enable local pre-filtering (recommended)
  enabled: true

  # Custom blocked words (in addition to AI analysis)
  blocked_words:
    - "exampleword1"
    - "exampleword2"

  # Spam detection
  spam_threshold_messages: 5  # messages within window
  spam_window_seconds: 10

  # Caps detection
  caps_threshold_percent: 80  # % of message that's caps
  caps_min_length: 10         # minimum message length to check

fallback:
  # What to do if API is unreachable
  # Options: "allow" (let message through) or "block" (cancel message)
  on_api_error: "allow"

actions:
  # Messages sent to players
  warn_message: "&c⚠ Warning: Your message violated server rules. This is a warning."
  mute_message: "&cYou have been muted for violating chat rules."
  kick_message: "Kicked for chat violations."

notifications:
  # Notify online admins of moderation actions
  notify_admins: true

  # Permission node for who receives notifications
  admin_permission: "aimod.notify"

logging:
  # Log all moderation actions to console
  log_actions: true

  # Log all messages (even allowed ones) - verbose
  log_all_messages: false
```

---

## 5. Build & Deployment

### 5.1 Maven Configuration

```xml
<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0"
         xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
         xsi:schemaLocation="http://maven.apache.org/POM/4.0.0
         http://maven.apache.org/xsd/maven-4.0.0.xsd">
    <modelVersion>4.0.0</modelVersion>

    <groupId>com.aimod</groupId>
    <artifactId>ai-moderator-plugin</artifactId>
    <version>1.0.0</version>
    <packaging>jar</packaging>

    <properties>
        <java.version>17</java.version>
        <project.build.sourceEncoding>UTF-8</project.build.sourceEncoding>
    </properties>

    <repositories>
        <repository>
            <id>spigot-repo</id>
            <url>https://hub.spigotmc.org/nexus/content/repositories/snapshots/</url>
        </repository>
    </repositories>

    <dependencies>
        <!-- Spigot API -->
        <dependency>
            <groupId>org.spigotmc</groupId>
            <artifactId>spigot-api</artifactId>
            <version>1.20.1-R0.1-SNAPSHOT</version>
            <scope>provided</scope>
        </dependency>

        <!-- OkHttp for API calls -->
        <dependency>
            <groupId>com.squareup.okhttp3</groupId>
            <artifactId>okhttp</artifactId>
            <version>4.12.0</version>
        </dependency>

        <!-- Gson for JSON -->
        <dependency>
            <groupId>com.google.code.gson</groupId>
            <artifactId>gson</artifactId>
            <version>2.10.1</version>
        </dependency>

        <!-- JUnit for testing -->
        <dependency>
            <groupId>org.junit.jupiter</groupId>
            <artifactId>junit-jupiter</artifactId>
            <version>5.10.0</version>
            <scope>test</scope>
        </dependency>
    </dependencies>

    <build>
        <plugins>
            <plugin>
                <groupId>org.apache.maven.plugins</groupId>
                <artifactId>maven-compiler-plugin</artifactId>
                <version>3.11.0</version>
                <configuration>
                    <source>17</source>
                    <target>17</target>
                </configuration>
            </plugin>

            <!-- Shade plugin to include dependencies -->
            <plugin>
                <groupId>org.apache.maven.plugins</groupId>
                <artifactId>maven-shade-plugin</artifactId>
                <version>3.5.0</version>
                <executions>
                    <execution>
                        <phase>package</phase>
                        <goals>
                            <goal>shade</goal>
                        </goals>
                        <configuration>
                            <relocations>
                                <!-- Relocate OkHttp to avoid conflicts -->
                                <relocation>
                                    <pattern>okhttp3</pattern>
                                    <shadedPattern>com.aimod.libs.okhttp3</shadedPattern>
                                </relocation>
                                <!-- Relocate Gson -->
                                <relocation>
                                    <pattern>com.google.gson</pattern>
                                    <shadedPattern>com.aimod.libs.gson</shadedPattern>
                                </relocation>
                            </relocations>
                        </configuration>
                    </execution>
                </executions>
            </plugin>
        </plugins>
    </build>
</project>
```

### 5.2 Build Commands

```bash
# Clean and build
mvn clean package

# Skip tests (faster)
mvn clean package -DskipTests

# Output: target/ai-moderator-plugin-1.0.0.jar
```

### 5.3 Installation

1. Stop Minecraft server
2. Copy JAR to `plugins/` folder
3. Start server (generates default config.yml)
4. Stop server
5. Edit `plugins/AIModerator/config.yml` with your API key
6. Start server

---

## 6. Testing Strategy

### 6.1 Unit Tests

```java
@Test
public void testPreFilterSpam() {
    PreFilter filter = new PreFilter(config);

    String spamMessage = "aaaaaaaaaaaaaaaaaaa";  // Repeated chars
    FilterResult result = filter.check(spamMessage, mockPlayer);

    assertTrue(result.shouldBlock());
    assertEquals(FilterAction.MUTE, result.getAction());
}

@Test
public void testApiClientRetry() {
    ApiClient client = new ApiClient(apiKey, mockUrl);

    // Simulate API failure, then success
    mockServer.enqueue(new MockResponse().setResponseCode(500));
    mockServer.enqueue(new MockResponse().setBody(validResponse));

    ModerationResponse response = client.moderate(request);
    assertNotNull(response);
}
```

### 6.2 Integration Testing

Test on local Minecraft server:
```bash
# Start test server
cd test-server
java -jar spigot-1.20.1.jar

# Install plugin
cp ../target/ai-moderator-plugin-1.0.0.jar plugins/

# Test scenarios
# - Normal chat
# - Toxic messages
# - Spam
# - API timeout
# - Configuration reload
```

---

**END OF DOCUMENT**

This plugin guide provides the foundation for building a production-ready Minecraft moderation plugin with proper error handling, async operations, and extensibility.
