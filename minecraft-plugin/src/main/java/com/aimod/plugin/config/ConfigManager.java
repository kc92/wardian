package com.aimod.plugin.config;

import com.aimod.plugin.AiModeratorPlugin;
import org.bukkit.configuration.file.FileConfiguration;

/**
 * Manages plugin configuration loading and access.
 * Provides type-safe getters for all configuration values.
 *
 * @author AI Moderator Team
 * @version 1.0.0-SNAPSHOT
 */
public class ConfigManager {

    private final AiModeratorPlugin plugin;
    private final FileConfiguration config;

    /**
     * Creates a new ConfigManager instance.
     *
     * @param plugin The plugin instance
     */
    public ConfigManager(AiModeratorPlugin plugin) {
        this.plugin = plugin;
        this.config = plugin.getConfig();
        validateConfig();
    }

    /**
     * Validates the configuration file.
     * Logs warnings for missing or invalid values.
     */
    private void validateConfig() {
        if (getApiKey() == null || getApiKey().isEmpty()) {
            plugin.getLogger().warning("API key is not configured in config.yml");
        }

        if (getApiUrl() == null || getApiUrl().isEmpty()) {
            plugin.getLogger().warning("API URL is not configured, using default");
        }

        if (getTimeout() <= 0) {
            plugin.getLogger().warning("Invalid timeout value, using default (2 seconds)");
        }
    }

    /**
     * Gets the API key from configuration.
     * Checks environment variable WARDIAN_API_KEY first, then falls back to config file.
     *
     * @return The API key, or empty string if not set
     */
    public String getApiKey() {
        // Check environment variable first
        String envKey = System.getenv("WARDIAN_API_KEY");
        if (envKey != null && !envKey.isEmpty()) {
            return envKey;
        }

        // Check for ${ENV_VAR} syntax in config
        String configKey = config.getString("api.key", "");
        if (configKey.startsWith("${") && configKey.endsWith("}")) {
            String envVarName = configKey.substring(2, configKey.length() - 1);
            String envValue = System.getenv(envVarName);
            if (envValue != null && !envValue.isEmpty()) {
                return envValue;
            }
            plugin.getLogger().warning("Environment variable " + envVarName + " not found");
            return "";
        }

        return configKey;
    }

    /**
     * Sets the API key in configuration and saves to disk.
     *
     * @param apiKey The API key to set
     * @return true if save was successful
     */
    public boolean setApiKey(String apiKey) {
        config.set("api.key", apiKey);
        try {
            plugin.saveConfig();
            plugin.getLogger().info("API key updated in configuration");
            return true;
        } catch (Exception e) {
            plugin.getLogger().severe("Failed to save configuration: " + e.getMessage());
            return false;
        }
    }

    /**
     * Gets the API URL from configuration.
     *
     * @return The API URL, defaults to https://api.aimodbot.com
     */
    public String getApiUrl() {
        return config.getString("api.url", "https://api.aimodbot.com");
    }

    /**
     * Gets the API request timeout in seconds.
     *
     * @return Timeout in seconds, defaults to 2
     */
    public int getTimeout() {
        return config.getInt("api.timeout", 2);
    }

    /**
     * Checks if the plugin is enabled.
     *
     * @return true if enabled, false otherwise
     */
    public boolean isEnabled() {
        return config.getBoolean("api.enabled", true);
    }

    /**
     * Gets the fallback mode when API is unavailable.
     *
     * @return "allow" or "block", defaults to "allow"
     */
    public String getFallbackMode() {
        return config.getString("fallback.mode", "allow");
    }

    /**
     * Checks if API failures should be logged.
     *
     * @return true if failures should be logged
     */
    public boolean shouldLogFailures() {
        return config.getBoolean("fallback.log-failures", true);
    }

    /**
     * Gets the warning message sent to players.
     *
     * @return The warning message
     */
    public String getWarnMessage() {
        return config.getString("actions.warn-message",
            "&cWarning: Your message violated server rules. This is a warning.");
    }

    /**
     * Gets the mute message sent to players.
     *
     * @return The mute message
     */
    public String getMuteMessage() {
        return config.getString("actions.mute-message",
            "&cYou have been muted for violating chat rules.");
    }

    /**
     * Gets the kick message sent to players.
     *
     * @return The kick message
     */
    public String getKickMessage() {
        return config.getString("actions.kick-message",
            "Kicked for chat violations. Please review server rules.");
    }

    /**
     * Checks if admins should be notified of moderation actions.
     *
     * @return true if admins should be notified
     */
    public boolean shouldNotifyAdmins() {
        return config.getBoolean("notifications.notify-admins", true);
    }

    /**
     * Gets the permission node for admin notifications.
     *
     * @return The permission node
     */
    public String getAdminPermission() {
        return config.getString("notifications.admin-permission", "aimod.notify");
    }

    /**
     * Checks if moderation actions should be logged.
     *
     * @return true if actions should be logged
     */
    public boolean shouldLogActions() {
        return config.getBoolean("logging.log-actions", true);
    }

    /**
     * Checks if all messages should be logged (verbose mode).
     *
     * @return true if all messages should be logged
     */
    public boolean shouldLogAllMessages() {
        return config.getBoolean("logging.log-all-messages", false);
    }

    /**
     * Checks if API calls should be logged.
     *
     * @return true if API calls should be logged
     */
    public boolean shouldLogApiCalls() {
        return config.getBoolean("logging.log-api-calls", false);
    }

    /**
     * Gets the underlying FileConfiguration object.
     *
     * @return The FileConfiguration instance
     */
    public FileConfiguration getConfig() {
        return config;
    }

    // ========================================================================
    // WEEK 3: ENHANCED CONFIGURATION OPTIONS
    // ========================================================================

    /**
     * Reloads the configuration from disk.
     * Used by the /aimod reload command.
     */
    public void reload() {
        plugin.reloadConfig();
        // Note: We don't update the config field here because
        // the AiModeratorPlugin will create a new ConfigManager instance
        plugin.getLogger().info("Configuration reloaded from disk");
    }

    // ------------------------------------------------------------------------
    // Retry Configuration
    // ------------------------------------------------------------------------

    /**
     * Gets the number of retry attempts for failed API calls.
     *
     * @return Number of retries, defaults to 3
     */
    public int getRetryAttempts() {
        int attempts = config.getInt("moderation.retryAttempts", 3);
        return Math.max(0, Math.min(attempts, 10));  // Clamp between 0 and 10
    }

    /**
     * Gets the delay between retry attempts in milliseconds.
     *
     * @return Retry delay in ms, defaults to 1000 (1 second)
     */
    public int getRetryDelay() {
        int delay = config.getInt("moderation.retryDelay", 1000);
        return Math.max(100, Math.min(delay, 30000));  // Clamp between 100ms and 30s
    }

    // ------------------------------------------------------------------------
    // Cache Configuration
    // ------------------------------------------------------------------------

    /**
     * Gets the maximum cache size for response caching.
     *
     * @return Cache size, defaults to 100
     */
    public int getCacheSize() {
        int size = config.getInt("moderation.cacheSize", 100);
        return Math.max(1, Math.min(size, 10000));  // Clamp between 1 and 10000
    }

    /**
     * Gets the cache TTL (time to live) in milliseconds.
     *
     * @return Cache TTL in ms, defaults to 300000 (5 minutes)
     */
    public long getCacheTtl() {
        long ttl = config.getLong("moderation.cacheTtl", 300000);
        return Math.max(1000, Math.min(ttl, 3600000));  // Clamp between 1s and 1h
    }

    // ------------------------------------------------------------------------
    // Pre-Filter Configuration
    // ------------------------------------------------------------------------

    /**
     * Checks if pre-filtering is enabled.
     *
     * @return true if pre-filter is enabled
     */
    public boolean isPreFilterEnabled() {
        return config.getBoolean("moderation.preFilter.enabled", true);
    }

    /**
     * Checks if spam detection is enabled in pre-filter.
     *
     * @return true if spam detection is enabled
     */
    public boolean isSpamDetectionEnabled() {
        return config.getBoolean("moderation.preFilter.spamDetection", true);
    }

    /**
     * Checks if caps detection is enabled in pre-filter.
     *
     * @return true if caps detection is enabled
     */
    public boolean isCapsDetectionEnabled() {
        return config.getBoolean("moderation.preFilter.capsDetection", true);
    }

    /**
     * Checks if URL detection is enabled in pre-filter.
     *
     * @return true if URL detection is enabled
     */
    public boolean isUrlDetectionEnabled() {
        return config.getBoolean("moderation.preFilter.urlDetection", true);
    }

    /**
     * Gets the maximum percentage of capital letters allowed.
     *
     * @return Max caps percentage (0-100), defaults to 70
     */
    public int getMaxCapsPercentage() {
        return config.getInt("moderation.preFilter.maxCapsPercentage", 70);
    }

    // ------------------------------------------------------------------------
    // Action Message Configuration
    // ------------------------------------------------------------------------

    /**
     * Gets the ban message sent to players.
     *
     * @return The ban message
     */
    public String getBanMessage() {
        return config.getString("actions.ban-message",
            "Banned for severe rule violations. Contact server staff if you believe this is an error.");
    }

    /**
     * Gets the delay in seconds before executing an action.
     *
     * @return Action delay in seconds, defaults to 3
     */
    public int getActionDelay() {
        return config.getInt("actions.actionDelay", 3);
    }

    // ------------------------------------------------------------------------
    // Metrics Configuration
    // ------------------------------------------------------------------------

    /**
     * Checks if metrics collection is enabled.
     *
     * @return true if metrics are enabled
     */
    public boolean isMetricsEnabled() {
        return config.getBoolean("moderation.metrics.enabled", true);
    }

    /**
     * Gets the metrics report interval in seconds.
     *
     * @return Report interval in seconds, defaults to 300 (5 minutes)
     */
    public int getMetricsReportInterval() {
        return config.getInt("moderation.metrics.reportInterval", 300);
    }

    /**
     * Checks if player statistics should be included in metrics.
     *
     * @return true if player stats should be included
     */
    public boolean includePlayerStats() {
        return config.getBoolean("moderation.metrics.includePlayerStats", true);
    }

    // ------------------------------------------------------------------------
    // Debug Configuration
    // ------------------------------------------------------------------------

    /**
     * Checks if debug mode is enabled.
     *
     * @return true if debug mode is enabled
     */
    public boolean isDebugEnabled() {
        return config.getBoolean("debug.enabled", false);
    }

    /**
     * Checks if API requests should be logged.
     *
     * @return true if requests should be logged
     */
    public boolean shouldLogRequests() {
        return config.getBoolean("debug.logRequests", false);
    }

    /**
     * Checks if API responses should be logged.
     *
     * @return true if responses should be logged
     */
    public boolean shouldLogResponses() {
        return config.getBoolean("debug.logResponses", false);
    }

    /**
     * Checks if timing information should be logged.
     *
     * @return true if timings should be logged
     */
    public boolean shouldLogTimings() {
        return config.getBoolean("debug.logTimings", false);
    }
}
