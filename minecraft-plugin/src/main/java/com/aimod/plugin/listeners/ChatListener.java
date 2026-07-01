package com.aimod.plugin.listeners;

import com.aimod.plugin.AiModeratorPlugin;
import com.aimod.plugin.actions.ActionExecutor;
import com.aimod.plugin.api.ApiClient;
import com.aimod.plugin.api.models.ModerationResponse;
import com.aimod.plugin.config.ConfigManager;
import org.bukkit.ChatColor;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.player.AsyncPlayerChatEvent;

import java.util.regex.Pattern;

/**
 * Listens to player chat events and sends them to the AI moderation API.
 * Uses synchronous blocking to ensure messages are cancelled before broadcast.
 *
 * Note: AsyncPlayerChatEvent runs on a separate async thread, so blocking
 * the API call here is safe and won't freeze the server.
 *
 * @author AI Moderator Team
 * @version 1.0.2
 */
public class ChatListener implements Listener {

    private final AiModeratorPlugin plugin;
    private final ApiClient apiClient;
    private final ConfigManager config;
    private final ActionExecutor actionExecutor;

    // Pre-filter patterns
    private static final Pattern URL_PATTERN = Pattern.compile(
        "(https?://|www\\.|[a-zA-Z0-9-]+\\.(com|net|org|io|gg|tv|me|co|info|xyz|tk|ml|ga|cf|gq))",
        Pattern.CASE_INSENSITIVE
    );
    private static final Pattern SPAM_PATTERN = Pattern.compile(
        "(.)\\1{4,}|" +                    // Same character 5+ times
        "(\\b\\w+\\b)\\s+\\2\\s+\\2|" +    // Same word 3+ times
        "^[^a-zA-Z]*$"                     // No letters at all (all symbols/numbers)
    );

    /**
     * Creates a new ChatListener instance.
     *
     * @param plugin The plugin instance
     * @param apiClient The API client for making moderation requests
     * @param config The configuration manager
     */
    public ChatListener(AiModeratorPlugin plugin, ApiClient apiClient, ConfigManager config) {
        this.plugin = plugin;
        this.apiClient = apiClient;
        this.config = config;
        this.actionExecutor = new ActionExecutor(plugin);
    }

    /**
     * Handles player chat events.
     * Sends messages to the AI API for moderation and handles responses synchronously.
     *
     * This method blocks until the API responds, but since AsyncPlayerChatEvent
     * runs on a separate async thread, it won't freeze the server.
     *
     * @param event The chat event
     */
    @EventHandler(priority = EventPriority.LOWEST, ignoreCancelled = true)
    public void onPlayerChat(AsyncPlayerChatEvent event) {
        Player player = event.getPlayer();
        String message = event.getMessage();
        String playerName = player.getName();

        // Check if player has bypass permission
        if (player.hasPermission("aimod.bypass")) {
            if (config.shouldLogAllMessages()) {
                plugin.getLogger().info("[BYPASSED] " + playerName + ": " + message);
            }
            return;
        }

        // Check if player is muted
        if (plugin.getMuteManager().isMuted(player)) {
            event.setCancelled(true);
            String muteReason = plugin.getMuteManager().getMuteReason(player.getUniqueId().toString());
            long remainingTime = plugin.getMuteManager().getRemainingTime(player.getUniqueId().toString());

            // Send mute notification to player
            player.sendMessage(ChatColor.RED + "You are muted and cannot chat.");
            if (remainingTime > 0 && remainingTime < Long.MAX_VALUE) {
                long remainingMinutes = remainingTime / 60000;
                player.sendMessage(ChatColor.GRAY + "Time remaining: " + formatDuration(remainingMinutes));
            } else {
                player.sendMessage(ChatColor.GRAY + "Your mute is permanent.");
            }
            if (muteReason != null && !muteReason.isEmpty()) {
                player.sendMessage(ChatColor.GRAY + "Reason: " + muteReason);
            }

            if (config.shouldLogAllMessages()) {
                plugin.getLogger().info("[MUTED] " + playerName + " tried to chat: " + message);
            }
            return;
        }

        // Log message processing start
        if (config.shouldLogAllMessages()) {
            plugin.getLogger().info("[CHAT] " + playerName + ": " + message);
        }

        if (config.isDebugEnabled()) {
            plugin.getLogger().info("Processing message from " + playerName + ": " +
                message.substring(0, Math.min(50, message.length())));
        }

        // Pre-filter check - handle obvious violations without API call
        if (config.isPreFilterEnabled()) {
            String preFilterResult = checkPreFilter(message);
            if (preFilterResult != null) {
                event.setCancelled(true);
                if (config.shouldLogActions()) {
                    plugin.getLogger().info("[PRE-FILTER] " + playerName + " - " + preFilterResult + ": " + message);
                }
                // Execute warn action on main thread
                plugin.getServer().getScheduler().runTask(plugin, () -> {
                    actionExecutor.executeAction(player, "warn", preFilterResult);
                });
                return;
            }
        }

        // Track timing if enabled
        final long startTime = config.shouldLogTimings() ? System.currentTimeMillis() : 0;

        try {
            // Log API request
            if (config.shouldLogRequests()) {
                plugin.getLogger().info("[API REQUEST] Player: " + playerName + ", Message: " + message);
            }

            // Call API synchronously - this blocks until response arrives
            // Since we're on AsyncPlayerChatEvent thread, this is safe
            // Pass server identifier for multi-server support
            ModerationResponse response = apiClient.moderateMessage(
                playerName,
                player.getUniqueId().toString(),
                message,
                plugin.getServerIdentifier()
            );

            // Log timing
            if (config.shouldLogTimings() && startTime > 0) {
                long duration = System.currentTimeMillis() - startTime;
                plugin.getLogger().info("Moderation request completed in " + duration + "ms");
            }

            // Log API response with full details
            if (config.shouldLogResponses() && response != null) {
                plugin.getLogger().info("[API RESPONSE] Action: " + response.getAction() +
                    ", Severity: " + response.getSeverity() +
                    ", Confidence: " + response.getConfidence() +
                    ", ShouldCancel: " + response.shouldCancelMessage() +
                    ", RequiresAction: " + response.requiresAction());
            }

            // Handle the response immediately (event cancellation must happen before handler returns)
            handleModerationResponse(event, player, message, response);

        } catch (Exception e) {
            plugin.getLogger().warning("Error during API call for " + playerName + ": " + e.getMessage());
            if (config.isDebugEnabled()) {
                e.printStackTrace();
            }
            // Handle failure according to fallback mode
            try {
                handleModerationResponse(event, player, message, null);
            } catch (Exception fallbackError) {
                plugin.getLogger().severe("Error in fallback handling for " + playerName + ": " + fallbackError.getMessage());
                if (config.isDebugEnabled()) {
                    fallbackError.printStackTrace();
                }
            }
        }
    }

    /**
     * Handles the moderation response from the API.
     *
     * @param event The original chat event
     * @param player The player who sent the message
     * @param message The original message
     * @param response The API response, or null if the request failed
     */
    private void handleModerationResponse(AsyncPlayerChatEvent event, Player player,
                                          String message, ModerationResponse response) {
        // Handle API failure (null response)
        if (response == null) {
            handleApiFailure(event, player, message);
            return;
        }

        // Track statistics
        if (plugin.getStatsTracker() != null) {
            plugin.getStatsTracker().trackMessage(player, response);
            if (config.isDebugEnabled()) {
                plugin.getLogger().info("Stats updated for " + player.getName());
            }
        }

        // Log the response if action logging is enabled
        if (config.shouldLogActions() && response.requiresAction()) {
            plugin.getLogger().info(String.format(
                "[MODERATION] %s -> Action: %s, Severity: %d, Confidence: %.2f, Reason: %s",
                player.getName(),
                response.getAction(),
                response.getSeverity(),
                response.getConfidence(),
                response.getReasoning()
            ));
        }

        // If no action needed, allow the message
        if (!response.requiresAction() || "none".equals(response.getAction())) {
            if (config.isDebugEnabled()) {
                plugin.getLogger().info("Message from " + player.getName() + " allowed (no action required)");
            }
            return;
        }

        // Cancel the message if required (MUST happen before handler returns)
        plugin.getLogger().info("[CANCELLATION CHECK] shouldCancelMessage=" + response.shouldCancelMessage() +
            " for player " + player.getName());

        if (response.shouldCancelMessage()) {
            plugin.getLogger().info("[CANCELLING MESSAGE] Setting event.setCancelled(true) for " + player.getName());
            event.setCancelled(true);

            // Double-check cancellation status
            plugin.getLogger().info("[CANCELLATION STATUS] Event cancelled=" + event.isCancelled() +
                " for " + player.getName());

            if (config.isDebugEnabled()) {
                plugin.getLogger().info("Message from " + player.getName() + " cancelled");
            }
        } else {
            plugin.getLogger().info("[NOT CANCELLING] Message allowed for " + player.getName());
        }

        // Execute the moderation action on main thread (for Bukkit API calls)
        plugin.getServer().getScheduler().runTask(plugin, () -> {
            executeAction(player, message, response);
        });
    }

    /**
     * Executes the moderation action specified in the response.
     *
     * @param player The player to take action on
     * @param message The original message
     * @param response The moderation response
     */
    private void executeAction(Player player, String message, ModerationResponse response) {
        try {
            if (config.isDebugEnabled()) {
                plugin.getLogger().info("Executing " + response.getAction() + " action for " + player.getName());
            }

            // Get reasoning with null check
            String reasoning = response.getReasoning();
            if (reasoning == null || reasoning.isEmpty()) {
                reasoning = "Chat rule violation";
            }

            // Use ActionExecutor to handle the action
            actionExecutor.executeAction(player, response.getAction(), reasoning);

            if (config.isDebugEnabled()) {
                plugin.getLogger().info("Action completed for " + player.getName());
            }
        } catch (Exception e) {
            // Log the error
            plugin.getLogger().severe(String.format(
                "[ERROR] Failed to execute action '%s' on player '%s': %s",
                response.getAction(), player.getName(), e.getMessage()
            ));

            // Notify the player of the error
            if (player.isOnline()) {
                player.sendMessage(ChatColor.RED + "An error occurred while processing moderation action.");
                player.sendMessage(ChatColor.GRAY + "Please contact an administrator if this persists.");
            }

            // Log stack trace for debugging
            e.printStackTrace();
        }
    }

    /**
     * Handles API failure according to fallback mode.
     */
    private void handleApiFailure(AsyncPlayerChatEvent event, Player player, String message) {
        String fallbackMode = config.getFallbackMode();

        if (config.shouldLogFailures()) {
            plugin.getLogger().warning(String.format(
                "[API FAILURE] Player: %s, Message: %s, Fallback: %s",
                player.getName(), message, fallbackMode
            ));
        }

        if ("block".equals(fallbackMode)) {
            // Block the message as a precaution
            event.setCancelled(true);
            player.sendMessage(ChatColor.YELLOW +
                "Moderation system temporarily unavailable. Message blocked as precaution.");
        }
        // If fallback is "allow", message goes through (no action needed)
    }

    /**
     * Formats duration in minutes to human-readable string.
     *
     * @param minutes Duration in minutes
     * @return Formatted string (e.g., "2h 30m", "3d 5h")
     */
    private String formatDuration(long minutes) {
        if (minutes < 60) {
            return minutes + "m";
        } else if (minutes < 1440) {  // Less than 24 hours
            long hours = minutes / 60;
            long mins = minutes % 60;
            return hours + "h" + (mins > 0 ? " " + mins + "m" : "");
        } else {  // Days
            long days = minutes / 1440;
            long hours = (minutes % 1440) / 60;
            return days + "d" + (hours > 0 ? " " + hours + "h" : "");
        }
    }

    /**
     * Performs pre-filter checks on a message to catch obvious violations
     * without needing to call the API.
     *
     * @param message The message to check
     * @return Violation reason if detected, null if message passes pre-filter
     */
    private String checkPreFilter(String message) {
        // Skip very short messages
        if (message.length() < 3) {
            return null;
        }

        // Check for excessive caps
        if (config.isCapsDetectionEnabled() && message.length() >= 5) {
            int upperCount = 0;
            int letterCount = 0;
            for (char c : message.toCharArray()) {
                if (Character.isLetter(c)) {
                    letterCount++;
                    if (Character.isUpperCase(c)) {
                        upperCount++;
                    }
                }
            }
            if (letterCount > 0) {
                int capsPercentage = (upperCount * 100) / letterCount;
                if (capsPercentage > config.getMaxCapsPercentage()) {
                    return "Excessive use of capital letters";
                }
            }
        }

        // Check for spam patterns
        if (config.isSpamDetectionEnabled()) {
            if (SPAM_PATTERN.matcher(message).find()) {
                return "Message appears to be spam";
            }
        }

        // Check for URLs
        if (config.isUrlDetectionEnabled()) {
            if (URL_PATTERN.matcher(message).find()) {
                return "Links are not allowed in chat";
            }
        }

        return null;
    }
}
