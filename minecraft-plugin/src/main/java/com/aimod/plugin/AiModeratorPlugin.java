package com.aimod.plugin;

import com.aimod.plugin.actions.ActionExecutor;
import com.aimod.plugin.actions.ActionPollingManager;
import com.aimod.plugin.actions.MuteManager;
import com.aimod.plugin.api.ApiClient;
import com.aimod.plugin.commands.AiModCommand;
import com.aimod.plugin.config.ConfigManager;
import com.aimod.plugin.listeners.ChatListener;
import com.aimod.plugin.listeners.PlayerJoinListener;
import com.aimod.plugin.metrics.MetricsReporter;
import com.aimod.plugin.stats.StatsTracker;
import com.aimod.plugin.websocket.WebSocketClient;
import okhttp3.Request;
import okhttp3.Response;
import org.bukkit.plugin.java.JavaPlugin;
import org.json.JSONArray;
import org.json.JSONObject;

import java.time.Instant;

/**
 * Main plugin class for AI Moderator.
 * Manages plugin lifecycle, initialization, and component wiring.
 *
 * @author AI Moderator Team
 * @version 1.0.0-SNAPSHOT
 */
public class AiModeratorPlugin extends JavaPlugin {

    private ConfigManager configManager;
    private ApiClient apiClient;
    private ChatListener chatListener;
    private PlayerJoinListener playerJoinListener;
    private StatsTracker statsTracker;
    private MetricsReporter metricsReporter;
    private ActionPollingManager actionPollingManager;
    private MuteManager muteManager;
    private WebSocketClient webSocketClient;
    private String serverIdentifier;  // NEW: For multi-server support

    /**
     * Called when the plugin is enabled.
     * Initializes all components and registers event listeners.
     */
    @Override
    public void onEnable() {
        long startTime = System.currentTimeMillis();

        // Log version identifier
        getLogger().info("========================================");
        getLogger().info("Wardian Plugin v1.0.5 (Ban Fixes)");
        getLogger().info("========================================");

        // Save default configuration if it doesn't exist
        saveDefaultConfig();

        try {
            // Initialize configuration manager
            configManager = new ConfigManager(this);
            getLogger().info("Configuration loaded successfully");

            // Check if plugin is enabled in config
            if (!configManager.isEnabled()) {
                getLogger().warning("Plugin is disabled in config.yml. Set 'api.enabled: true' to enable.");
                getServer().getPluginManager().disablePlugin(this);
                return;
            }

            // Initialize API client
            String apiKey = configManager.getApiKey();
            String apiUrl = configManager.getApiUrl();
            int timeout = configManager.getTimeout();

            if (apiKey == null || apiKey.isEmpty() || "your_api_key_here".equals(apiKey)) {
                getLogger().severe("==================================================");
                getLogger().severe("ERROR: No valid API key configured!");
                getLogger().severe("Please edit plugins/AIModerator/config.yml");
                getLogger().severe("Get your API key from: https://dashboard.aimodbot.com");
                getLogger().severe("==================================================");
                getServer().getPluginManager().disablePlugin(this);
                return;
            }

            // Initialize API client with cache settings from config
            int cacheSize = configManager.getCacheSize();
            long cacheTtl = configManager.getCacheTtl();
            apiClient = new ApiClient(apiKey, apiUrl, timeout, getLogger(), cacheSize, cacheTtl);
            getLogger().info("API client initialized: " + apiUrl);

            // Generate server identifier for multi-server support
            // Format: minecraft-{port}
            int serverPort = getServer().getPort();
            serverIdentifier = "minecraft-" + serverPort;
            getLogger().info("Server identifier: " + serverIdentifier);

            // Initialize stats tracker
            statsTracker = new StatsTracker();
            getLogger().info("Stats tracker initialized");

            // Initialize mute manager
            muteManager = new MuteManager(getLogger());
            getLogger().info("Mute manager initialized");

            // Register event listeners
            chatListener = new ChatListener(this, apiClient, configManager);
            getServer().getPluginManager().registerEvents(chatListener, this);
            getLogger().info("Chat listener registered");

            playerJoinListener = new PlayerJoinListener(this, apiClient, configManager);
            getServer().getPluginManager().registerEvents(playerJoinListener, this);
            getLogger().info("Player join listener registered (ban enforcement enabled)");

            // Register commands
            AiModCommand commandHandler = new AiModCommand(this);
            getCommand("aimod").setExecutor(commandHandler);
            getCommand("aimod").setTabCompleter(commandHandler);
            getLogger().info("Commands registered");

            // Start metrics reporter if enabled
            if (configManager.isMetricsEnabled()) {
                metricsReporter = new MetricsReporter(this);
                int interval = configManager.getMetricsReportInterval() * 20; // Convert seconds to ticks
                metricsReporter.runTaskTimerAsynchronously(this, interval, interval);
                getLogger().info("Metrics reporter started (interval: " + configManager.getMetricsReportInterval() + "s)");
            }

            // Initialize action executor
            ActionExecutor actionExecutor = new ActionExecutor(this);

            // Initialize WebSocket client for real-time actions
            webSocketClient = new WebSocketClient(this, actionExecutor, apiKey, serverIdentifier, apiUrl);
            webSocketClient.connect();
            getLogger().info("WebSocket client initialized (real-time actions enabled)");

            // Initialize and start action polling manager (fallback for WebSocket)
            actionPollingManager = new ActionPollingManager(this, apiClient, actionExecutor);
            actionPollingManager.start();
            getLogger().info("Action polling manager started (fallback for WebSocket)");

            // Schedule mute synchronization task (every 30 seconds)
            scheduleMuteSyncTask();

            long loadTime = System.currentTimeMillis() - startTime;
            getLogger().info("AI Moderator Plugin enabled successfully! (" + loadTime + "ms)");

        } catch (Exception e) {
            getLogger().severe("Failed to initialize plugin: " + e.getMessage());
            e.printStackTrace();
            getServer().getPluginManager().disablePlugin(this);
        }
    }

    /**
     * Called when the plugin is disabled.
     * Performs cleanup and resource release.
     */
    @Override
    public void onDisable() {
        // Stop action polling manager
        if (actionPollingManager != null) {
            try {
                actionPollingManager.stop();
                getLogger().info("Action polling manager stopped");
            } catch (Exception e) {
                getLogger().warning("Error stopping action polling manager: " + e.getMessage());
            }
        }

        // Clear mute manager
        if (muteManager != null) {
            try {
                muteManager.clearAll();
                getLogger().info("Mute manager cleared");
            } catch (Exception e) {
                getLogger().warning("Error clearing mute manager: " + e.getMessage());
            }
        }

        // Stop metrics reporter
        if (metricsReporter != null) {
            try {
                metricsReporter.cancel();
            } catch (Exception e) {
                getLogger().warning("Error stopping metrics reporter: " + e.getMessage());
            }
        }

        // Shutdown WebSocket client
        if (webSocketClient != null) {
            try {
                webSocketClient.shutdown();
                getLogger().info("WebSocket client shutdown complete");
            } catch (Exception e) {
                getLogger().warning("Error shutting down WebSocket client: " + e.getMessage());
            }
        }

        // Shutdown API client and release HTTP resources
        if (apiClient != null) {
            try {
                apiClient.shutdown();
                getLogger().info("API client shutdown complete");
            } catch (Exception e) {
                getLogger().warning("Error during API client shutdown: " + e.getMessage());
            }
        }

        getLogger().info("AI Moderator Plugin disabled");
    }

    /**
     * Gets the configuration manager instance.
     *
     * @return ConfigManager instance
     */
    public ConfigManager getConfigManager() {
        return configManager;
    }

    /**
     * Gets the API client instance.
     *
     * @return ApiClient instance
     */
    public ApiClient getApiClient() {
        return apiClient;
    }

    /**
     * Gets the stats tracker instance.
     *
     * @return StatsTracker instance
     */
    public StatsTracker getStatsTracker() {
        return statsTracker;
    }

    /**
     * Gets the server identifier for multi-server support.
     *
     * @return Server identifier (e.g., "minecraft-25565")
     */
    public String getServerIdentifier() {
        return serverIdentifier;
    }

    /**
     * Gets the mute manager instance.
     *
     * @return MuteManager instance
     */
    public MuteManager getMuteManager() {
        return muteManager;
    }

    /**
     * Reloads the plugin configuration and reinitializes components.
     * Used by the /aimod reload command.
     *
     * @return true if reload was successful, false otherwise
     */
    public boolean reloadPlugin() {
        try {
            reloadConfig();
            configManager = new ConfigManager(this);

            // Reinitialize API client with new configuration
            String apiKey = configManager.getApiKey();
            String apiUrl = configManager.getApiUrl();
            int timeout = configManager.getTimeout();
            int cacheSize = configManager.getCacheSize();
            long cacheTtl = configManager.getCacheTtl();
            int retryAttempts = configManager.getRetryAttempts();
            int retryDelay = configManager.getRetryDelay();

            // Validate API key before replacing client
            if (apiKey == null || apiKey.isEmpty() || "your_api_key_here".equals(apiKey)) {
                getLogger().warning("Invalid API key in configuration. Keeping existing API client.");
                getLogger().warning("Please configure a valid API key in config.yml");
                // Don't replace the API client, but continue with other reloads
            } else {
                // Create new client first, then shutdown old one (atomic swap)
                ApiClient newClient = new ApiClient(apiKey, apiUrl, timeout, getLogger(),
                                                    cacheSize, cacheTtl, retryAttempts, retryDelay);
                ApiClient oldClient = apiClient;
                apiClient = newClient;

                if (oldClient != null) {
                    oldClient.shutdown();
                }
                getLogger().info("API client reinitialized with new configuration");
            }

            // Restart metrics reporter if configuration changed
            if (metricsReporter != null) {
                metricsReporter.cancel();
                metricsReporter = null;
            }

            if (configManager.isMetricsEnabled()) {
                metricsReporter = new MetricsReporter(this, apiClient != null ? apiClient.getHttpClient() : null);
                int interval = configManager.getMetricsReportInterval() * 20;
                metricsReporter.runTaskTimerAsynchronously(this, interval, interval);
            }

            getLogger().info("Configuration reloaded successfully");
            return true;
        } catch (Exception e) {
            getLogger().severe("Failed to reload configuration: " + e.getMessage());
            e.printStackTrace();
            return false;
        }
    }

    /**
     * Schedule periodic mute synchronization with database.
     *
     * Runs every 30 seconds (600 ticks) to ensure mutes are consistent
     * with the database, especially important for:
     * - Plugin restarts (reload mutes from database)
     * - Multi-server setups (mutes made on other servers)
     * - Manual database changes
     */
    private void scheduleMuteSyncTask() {
        Bukkit.getScheduler().runTaskTimerAsynchronously(this, () -> {
            try {
                syncMutesFromDatabase();
            } catch (Exception e) {
                getLogger().warning("Failed to sync mutes from database: " + e.getMessage());
            }
        }, 0L, 600L);  // 0 delay (run immediately), 600 ticks = 30 seconds

        getLogger().info("Mute sync task scheduled (interval: 30 seconds)");
    }

    /**
     * Synchronize active mutes from database API.
     *
     * This method:
     * 1. Fetches all active mutes from the API
     * 2. Updates the MuteManager cache
     * 3. Removes expired mutes
     *
     * This ensures mutes persist across plugin restarts and are
     * synchronized across multiple servers.
     */
    private void syncMutesFromDatabase() {
        try {
            // Construct API URL for active mutes
            String baseUrl = configManager.getApiUrl();
            if (baseUrl.endsWith("/")) {
                baseUrl = baseUrl.substring(0, baseUrl.length() - 1);
            }
            String url = baseUrl + "/api/mutes/active?per_page=1000";

            // Build request
            Request request = new Request.Builder()
                    .url(url)
                    .addHeader("X-API-Key", configManager.getApiKey())
                    .addHeader("User-Agent", "AIModerator-Plugin/1.0.7")
                    .get()
                    .build();

            // Execute request using shared OkHttpClient
            try (Response response = apiClient.getHttpClient().newCall(request).execute()) {
                if (!response.isSuccessful()) {
                    if (configManager.isDebugEnabled()) {
                        getLogger().warning("Mute sync API call failed with status: " + response.code());
                    }
                    return;
                }

                if (response.body() == null) {
                    return;
                }

                String responseBody = response.body().string();
                JSONObject jsonResponse = new JSONObject(responseBody);

                // Get the mutes array
                JSONArray mutes = jsonResponse.optJSONArray("mutes");
                if (mutes == null) {
                    mutes = jsonResponse.optJSONArray("data");
                }

                if (mutes == null || mutes.length() == 0) {
                    getLogger().fine("No active mutes to sync");
                    return;
                }

                int syncedCount = 0;
                for (int i = 0; i < mutes.length(); i++) {
                    JSONObject mute = mutes.getJSONObject(i);

                    String playerUuid = mute.optString("player_uuid", null);
                    String playerName = mute.optString("player_name", "Unknown");
                    String reason = mute.optString("reason", "No reason provided");
                    String expiresAt = mute.optString("expires_at", null);

                    if (playerUuid == null || playerUuid.isEmpty()) {
                        continue;
                    }

                    // Parse expiry time
                    long expiresAtMillis = 0;
                    if (expiresAt != null && !expiresAt.isEmpty() && !expiresAt.equals("null")) {
                        try {
                            Instant instant = Instant.parse(expiresAt);
                            expiresAtMillis = instant.toEpochMilli();
                        } catch (Exception e) {
                            // Use permanent mute if parse fails
                            getLogger().fine("Could not parse mute expiry: " + expiresAt);
                        }
                    }

                    // Add to mute manager
                    muteManager.addMute(playerUuid, playerName, reason, expiresAtMillis);
                    syncedCount++;
                }

                if (syncedCount > 0) {
                    getLogger().info("Synced " + syncedCount + " active mutes from database");
                } else {
                    getLogger().fine("Mute sync completed (no new mutes)");
                }
            }

        } catch (Exception e) {
            getLogger().warning("Error during mute sync: " + e.getMessage());
            if (configManager.isDebugEnabled()) {
                e.printStackTrace();
            }
        }
    }
}
