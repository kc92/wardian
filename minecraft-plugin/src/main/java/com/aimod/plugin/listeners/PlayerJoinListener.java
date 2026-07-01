package com.aimod.plugin.listeners;

import com.aimod.plugin.AiModeratorPlugin;
import com.aimod.plugin.api.ApiClient;
import com.aimod.plugin.config.ConfigManager;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.player.AsyncPlayerPreLoginEvent;
import org.bukkit.event.player.AsyncPlayerPreLoginEvent.Result;
import org.bukkit.ChatColor;
import org.json.JSONObject;

import java.util.logging.Level;

/**
 * Listens for player pre-login events and checks if they are banned.
 * Prevents banned players from joining the server.
 *
 * @author AI Moderator Team
 * @version 1.1.0
 */
public class PlayerJoinListener implements Listener {

    private final AiModeratorPlugin plugin;
    private final ApiClient apiClient;
    private final ConfigManager configManager;

    /**
     * Constructor for PlayerJoinListener.
     *
     * @param plugin The main plugin instance
     * @param apiClient The API client for checking ban status
     * @param configManager The configuration manager
     */
    public PlayerJoinListener(AiModeratorPlugin plugin, ApiClient apiClient, ConfigManager configManager) {
        this.plugin = plugin;
        this.apiClient = apiClient;
        this.configManager = configManager;
    }

    /**
     * Handles async player pre-login events.
     * Checks if the player is banned and prevents login if they are.
     * This event runs asynchronously so API calls won't block the main thread.
     *
     * @param event The AsyncPlayerPreLoginEvent
     */
    @EventHandler(priority = EventPriority.HIGH)
    public void onAsyncPlayerPreLogin(AsyncPlayerPreLoginEvent event) {
        // Only check bans if plugin is enabled
        if (!configManager.isEnabled()) {
            return;
        }

        String playerUuid = event.getUniqueId().toString();
        String playerName = event.getName();

        try {
            // Call API to check if player is banned (already async, safe to call directly)
            JSONObject banStatus = apiClient.checkPlayerBan(playerUuid);

            if (banStatus != null && banStatus.optBoolean("is_banned", false)) {
                // Player is banned, prevent login
                String reason = banStatus.optString("reason", "You are banned from this server.");
                String duration = banStatus.optString("duration", "Permanent");
                String expiresAt = banStatus.optString("expires_at", null);

                // Format duration for display
                String displayDuration = formatDuration(duration);

                // Build kick message
                StringBuilder kickMessage = new StringBuilder();
                kickMessage.append(ChatColor.RED).append(ChatColor.BOLD).append("You are banned from this server!\n\n");
                kickMessage.append(ChatColor.GRAY).append("Reason: ").append(ChatColor.WHITE).append(reason).append("\n");
                kickMessage.append(ChatColor.GRAY).append("Duration: ").append(ChatColor.WHITE).append(displayDuration).append("\n");

                if (expiresAt != null && !expiresAt.equals("null") && !expiresAt.isEmpty()) {
                    kickMessage.append(ChatColor.GRAY).append("Expires: ").append(ChatColor.WHITE).append(expiresAt).append("\n");
                } else if (duration.equalsIgnoreCase("permanent")) {
                    kickMessage.append(ChatColor.GRAY).append("This ban is ").append(ChatColor.RED).append("permanent").append(ChatColor.GRAY).append(".\n");
                }

                kickMessage.append("\n").append(ChatColor.GRAY).append("Appeal: ").append(ChatColor.WHITE).append("Visit our website or Discord to submit an appeal");

                // Disallow login
                event.disallow(Result.KICK_BANNED, kickMessage.toString());
                plugin.getLogger().info("Prevented banned player from joining: " + playerName + " (UUID: " + playerUuid + ")");
            } else {
                // Player is not banned, allow login
                plugin.getLogger().fine("Player " + playerName + " is not banned, allowing login.");
            }

        } catch (Exception e) {
            // If API check fails, log error but allow player to join (fail-open for availability)
            plugin.getLogger().log(Level.WARNING,
                "Failed to check ban status for player " + playerName + " (UUID: " + playerUuid + "). Allowing login.",
                e);
        }
    }

    /**
     * Formats a duration string for display to players.
     * Converts shorthand (1h, 1d, etc.) to readable format.
     *
     * @param duration The duration string (1h, 6h, 1d, 7d, 30d, permanent)
     * @return Formatted duration string
     */
    private String formatDuration(String duration) {
        if (duration == null || duration.isEmpty()) {
            return "Permanent";
        }

        switch (duration.toLowerCase()) {
            case "1h":
                return "1 Hour";
            case "6h":
                return "6 Hours";
            case "1d":
                return "1 Day";
            case "7d":
                return "7 Days";
            case "30d":
                return "30 Days";
            case "permanent":
                return "Permanent";
            default:
                return duration;  // Return as-is if unknown format
        }
    }
}
