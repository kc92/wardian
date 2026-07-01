package com.aimod.plugin.actions;

import com.aimod.plugin.AiModeratorPlugin;
import com.aimod.plugin.api.ApiClient;
import com.aimod.plugin.api.models.PendingAction;
import com.aimod.plugin.api.models.PollActionsResponse;
import org.bukkit.BanList;
import org.bukkit.Bukkit;
import org.bukkit.ChatColor;
import org.bukkit.entity.Player;
import org.bukkit.scheduler.BukkitTask;

import java.time.Instant;
import java.time.format.DateTimeParseException;
import java.util.Date;
import java.util.UUID;
import java.util.logging.Logger;

/**
 * Manages polling for pending moderation actions from the API.
 *
 * This class periodically polls the backend API for pending actions
 * (ban, kick, mute, etc.) created by dashboard admins or review queue
 * decisions, and executes them on the game server.
 *
 * <p>Features:</p>
 * <ul>
 *   <li>Polls API every 5 seconds for pending actions</li>
 *   <li>Executes actions asynchronously to avoid blocking main thread</li>
 *   <li>Acknowledges action completion/failure back to API</li>
 *   <li>Handles offline players gracefully</li>
 *   <li>Supports ban, unban, kick, mute, unmute, warn actions</li>
 * </ul>
 *
 * @author AI Moderator Team
 * @version 1.0.7
 */
public class ActionPollingManager {

    private final AiModeratorPlugin plugin;
    private final ApiClient apiClient;
    private final ActionExecutor actionExecutor;
    private final Logger logger;
    private final String serverIdentifier;

    private BukkitTask pollingTask;
    private boolean isRunning;

    private static final int POLL_INTERVAL_SECONDS = 5;
    private static final int POLL_LIMIT = 10;  // Max actions per poll

    /**
     * Creates a new ActionPollingManager.
     *
     * @param plugin The plugin instance
     * @param apiClient The API client for communication
     * @param actionExecutor The action executor for performing actions
     */
    public ActionPollingManager(AiModeratorPlugin plugin, ApiClient apiClient, ActionExecutor actionExecutor) {
        this.plugin = plugin;
        this.apiClient = apiClient;
        this.actionExecutor = actionExecutor;
        this.logger = plugin.getLogger();
        this.isRunning = false;

        // Generate server identifier (can be customized in config later)
        this.serverIdentifier = "minecraft-" + plugin.getServer().getPort();
    }

    /**
     * Starts the action polling task.
     *
     * Schedules a repeating task that polls the API for pending actions
     * every 5 seconds.
     */
    public void start() {
        if (isRunning) {
            logger.warning("ActionPollingManager is already running");
            return;
        }

        logger.info("Starting action polling (interval: " + POLL_INTERVAL_SECONDS + "s)");

        pollingTask = Bukkit.getScheduler().runTaskTimerAsynchronously(
                plugin,
                this::pollAndExecuteActions,
                0L,  // Initial delay (0 = start immediately)
                POLL_INTERVAL_SECONDS * 20L  // Period (20 ticks = 1 second)
        );

        isRunning = true;
        logger.info("Action polling started successfully");
    }

    /**
     * Stops the action polling task.
     */
    public void stop() {
        if (!isRunning) {
            return;
        }

        if (pollingTask != null) {
            pollingTask.cancel();
            pollingTask = null;
        }

        isRunning = false;
        logger.info("Action polling stopped");
    }

    /**
     * Checks if the polling manager is running.
     *
     * @return true if running
     */
    public boolean isRunning() {
        return isRunning;
    }

    /**
     * Main polling method - polls API and executes actions.
     *
     * This method runs asynchronously every 5 seconds.
     */
    private void pollAndExecuteActions() {
        try {
            // Poll for pending actions
            PollActionsResponse response = apiClient.pollPendingActions(serverIdentifier, POLL_LIMIT);

            if (response == null || !response.isSuccess()) {
                // API not reachable or error - fail silently
                return;
            }

            if (response.getActions() == null || response.getActions().isEmpty()) {
                // No pending actions
                return;
            }

            logger.info("Retrieved " + response.getCount() + " pending action(s)");

            // Execute each action
            for (PendingAction action : response.getActions()) {
                executeActionAsync(action);
            }

        } catch (Exception e) {
            logger.severe("Error during action polling: " + e.getMessage());
            e.printStackTrace();
        }
    }

    /**
     * Executes a pending action asynchronously.
     *
     * @param action The action to execute
     */
    private void executeActionAsync(PendingAction action) {
        // Schedule action execution on main thread (Bukkit API requires this)
        Bukkit.getScheduler().runTask(plugin, () -> {
            long startTime = System.currentTimeMillis();

            try {
                logger.info("Executing action " + action.getId() + ": " + action.getActionType() +
                        " on " + action.getPlayerName());

                // Execute based on action type
                boolean success = executeAction(action);

                long executionTime = System.currentTimeMillis() - startTime;

                // Acknowledge to API
                if (success) {
                    apiClient.acknowledgeAction(
                            action.getId(),
                            "completed",
                            (int) executionTime,
                            null,
                            null,
                            serverIdentifier
                    );
                    logger.info("Action " + action.getId() + " completed successfully in " +
                            executionTime + "ms");
                }

            } catch (PlayerOfflineException e) {
                // Player is offline - report failure with specific error code
                long executionTime = System.currentTimeMillis() - startTime;
                apiClient.acknowledgeAction(
                        action.getId(),
                        "failed",
                        (int) executionTime,
                        e.getMessage(),
                        "PLAYER_OFFLINE",
                        serverIdentifier
                );
                logger.warning("Action " + action.getId() + " failed: Player offline");

            } catch (Exception e) {
                // Execution error
                long executionTime = System.currentTimeMillis() - startTime;
                apiClient.acknowledgeAction(
                        action.getId(),
                        "failed",
                        (int) executionTime,
                        e.getMessage(),
                        "EXECUTION_ERROR",
                        serverIdentifier
                );
                logger.severe("Action " + action.getId() + " failed: " + e.getMessage());
                e.printStackTrace();
            }
        });
    }

    /**
     * Executes a specific action.
     *
     * @param action The action to execute
     * @return true if successful
     * @throws PlayerOfflineException if player is offline and action requires online player
     * @throws Exception if execution fails
     */
    private boolean executeAction(PendingAction action) throws Exception {
        String actionType = action.getActionType().toLowerCase();

        switch (actionType) {
            case "ban":
                return executeBan(action);
            case "unban":
                return executeUnban(action);
            case "kick":
                return executeKick(action);
            case "mute":
                return executeMute(action);
            case "unmute":
                return executeUnmute(action);
            case "warn":
                return executeWarn(action);
            default:
                logger.warning("Unknown action type: " + actionType);
                return false;
        }
    }

    /**
     * Executes a ban action.
     *
     * @param action The ban action
     * @return true if successful
     */
    private boolean executeBan(PendingAction action) {
        String playerName = action.getPlayerName();
        String reason = action.getReason();

        // Parse expiration
        Date expiresAt = null;
        if (action.getExpiresAt() != null && !action.getExpiresAt().isEmpty()) {
            try {
                // ISO 8601 parsing - simplified for common formats
                expiresAt = parseISODate(action.getExpiresAt());
            } catch (Exception e) {
                logger.warning("Failed to parse ban expiry date, using permanent ban");
            }
        }

        // Add to ban list
        BanList banList = Bukkit.getBanList(BanList.Type.NAME);
        banList.addBan(playerName, reason, expiresAt, action.getCreatedBy());

        // Kick player if online
        Player player = Bukkit.getPlayerExact(playerName);
        if (player != null && player.isOnline()) {
            String kickMessage = ChatColor.translateAlternateColorCodes('&',
                    "&c&lBanned from Server\n\n" +
                            "&7Reason: &f" + reason + "\n\n" +
                            (expiresAt != null ?
                                    "&7Expires: &f" + expiresAt.toString() :
                                    "&7Duration: &fPermanent") +
                            "\n\n&7Appeal: &fVisit our website or Discord to submit an appeal"
            );
            player.kickPlayer(kickMessage);
        }

        // Broadcast to admins
        broadcastToAdmins("BANNED " + playerName + ": " + reason);

        return true;
    }

    /**
     * Executes an unban action.
     *
     * @param action The unban action
     * @return true if successful
     */
    private boolean executeUnban(PendingAction action) {
        String playerName = action.getPlayerName();

        // Remove from ban list
        BanList banList = Bukkit.getBanList(BanList.Type.NAME);
        banList.pardon(playerName);

        // Broadcast to admins
        broadcastToAdmins("UNBANNED " + playerName + " by " + action.getCreatedBy());

        return true;
    }

    /**
     * Executes a kick action.
     *
     * @param action The kick action
     * @return true if successful
     * @throws PlayerOfflineException if player is offline
     */
    private boolean executeKick(PendingAction action) throws PlayerOfflineException {
        Player player = getOnlinePlayer(action.getPlayerUuid(), action.getPlayerName());

        String kickMessage = ChatColor.translateAlternateColorCodes('&',
                "&c&lKicked from Server\n\n" +
                        "&7Reason: &f" + action.getReason() + "\n\n" +
                        "&7Please review the server rules." +
                        "\n\n&7Appeal: &fContact server staff on Discord"
        );

        player.kickPlayer(kickMessage);

        // Broadcast to admins
        broadcastToAdmins("KICKED " + action.getPlayerName() + ": " + action.getReason());

        return true;
    }

    /**
     * Executes a mute action.
     *
     * Native muting implementation - stores mutes in memory and cancels chat events.
     * For external plugin integration (LiteBans, EssentialsX), modify this method.
     *
     * @param action The mute action
     * @return true if successful
     */
    private boolean executeMute(PendingAction action) {
        String playerName = action.getPlayerName();
        String playerUuid = action.getPlayerUuid();

        // Calculate expiry time
        long expiresAtMillis = 0;
        if (action.getExpiresAt() != null && !action.getExpiresAt().isEmpty()) {
            try {
                Date expiryDate = parseISODate(action.getExpiresAt());
                if (expiryDate != null) {
                    expiresAtMillis = expiryDate.getTime();
                }
            } catch (Exception e) {
                logger.warning("Failed to parse mute expiry, using permanent mute");
            }
        }

        // Add to plugin's mute cache (AiModeratorPlugin should maintain this)
        plugin.getMuteManager().addMute(playerUuid, playerName, action.getReason(), expiresAtMillis);

        // Notify player if online
        Player player = Bukkit.getPlayerExact(playerName);
        if (player != null && player.isOnline()) {
            player.sendMessage(ChatColor.RED + "You have been muted.");
            if (expiresAtMillis > 0) {
                long remainingMinutes = (expiresAtMillis - System.currentTimeMillis()) / 60000;
                player.sendMessage(ChatColor.GRAY + "Duration: " + formatDuration(remainingMinutes) + " remaining");
            } else {
                player.sendMessage(ChatColor.GRAY + "Duration: Permanent");
            }
            player.sendMessage(ChatColor.GRAY + "Reason: " + action.getReason());
        }

        logger.info("Player " + playerName + " muted for: " + action.getReason());

        // Broadcast to admins
        String durationStr = expiresAtMillis > 0 ? action.getDuration() : "permanently";
        broadcastToAdmins("MUTED " + playerName + " " + durationStr + ": " + action.getReason());

        return true;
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
     * Executes an unmute action.
     *
     * Native unmuting implementation - removes mute from memory cache.
     *
     * @param action The unmute action
     * @return true if successful
     */
    private boolean executeUnmute(PendingAction action) {
        String playerName = action.getPlayerName();
        String playerUuid = action.getPlayerUuid();

        // Remove from plugin's mute cache
        plugin.getMuteManager().removeMute(playerUuid);

        // Notify player if online
        Player player = Bukkit.getPlayerExact(playerName);
        if (player != null && player.isOnline()) {
            player.sendMessage(ChatColor.GREEN + "You have been unmuted.");
        }

        logger.info("Player " + playerName + " unmuted");

        // Broadcast to admins
        broadcastToAdmins("UNMUTED " + playerName + " by " + action.getCreatedBy());

        return true;
    }

    /**
     * Executes a warn action.
     *
     * @param action The warn action
     * @return true if successful
     * @throws PlayerOfflineException if player is offline
     */
    private boolean executeWarn(PendingAction action) throws PlayerOfflineException {
        Player player = getOnlinePlayer(action.getPlayerUuid(), action.getPlayerName());

        String reason = action.getReason();
        if (reason == null || reason.isEmpty()) {
            reason = "No reason provided";
        }

        actionExecutor.executeAction(player, "warn", reason);

        // Broadcast to admins
        broadcastToAdmins("WARNED " + action.getPlayerName() + ": " + reason);

        return true;
    }

    /**
     * Gets an online player by UUID or name.
     *
     * @param uuidStr Player UUID string
     * @param playerName Player name
     * @return Online player
     * @throws PlayerOfflineException if player is not online
     */
    private Player getOnlinePlayer(String uuidStr, String playerName) throws PlayerOfflineException {
        Player player = null;

        // Try by UUID first
        if (uuidStr != null && !uuidStr.isEmpty()) {
            try {
                UUID uuid = UUID.fromString(uuidStr);
                player = Bukkit.getPlayer(uuid);
            } catch (IllegalArgumentException e) {
                // Invalid UUID, try by name
            }
        }

        // Fallback to name
        if (player == null) {
            player = Bukkit.getPlayerExact(playerName);
        }

        if (player == null || !player.isOnline()) {
            throw new PlayerOfflineException("Player " + playerName + " is not online");
        }

        return player;
    }

    /**
     * Parses an ISO 8601 date string.
     *
     * @param isoDate ISO date string (e.g., "2024-01-15T10:30:00Z")
     * @return Parsed date, or null if parsing fails
     */
    private Date parseISODate(String isoDate) {
        if (isoDate == null || isoDate.isEmpty()) {
            return null;
        }

        try {
            // Parse ISO 8601 format using java.time.Instant
            Instant instant = Instant.parse(isoDate);
            return Date.from(instant);
        } catch (DateTimeParseException e) {
            logger.warning("Failed to parse ISO date: " + isoDate + " - " + e.getMessage());
            return null;
        }
    }

    /**
     * Broadcasts a message to all online admins.
     *
     * @param message The message to broadcast
     */
    private void broadcastToAdmins(String message) {
        String formatted = ChatColor.GRAY + "[" + ChatColor.YELLOW + "Wardian" + ChatColor.GRAY + "] " + ChatColor.YELLOW + message;
        Bukkit.getServer().getOnlinePlayers().stream()
                .filter(p -> p.hasPermission("aimod.notify"))
                .forEach(admin -> admin.sendMessage(formatted));
    }

    /**
     * Exception thrown when a player is offline but action requires online player.
     */
    public static class PlayerOfflineException extends Exception {
        public PlayerOfflineException(String message) {
            super(message);
        }
    }
}
