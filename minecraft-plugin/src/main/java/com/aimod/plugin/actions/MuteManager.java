package com.aimod.plugin.actions;

import org.bukkit.entity.Player;

import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import java.util.logging.Logger;

/**
 * Manages player mutes in memory with automatic expiration.
 *
 * This class maintains a cache of active mutes and provides
 * methods to check, add, and remove mutes. Mutes automatically
 * expire based on their expiry timestamp.
 *
 * <p>Features:</p>
 * <ul>
 *   <li>Thread-safe mute storage using ConcurrentHashMap</li>
 *   <li>Automatic expiration checking</li>
 *   <li>Supports both temporary and permanent mutes</li>
 *   <li>UUID-based player identification</li>
 * </ul>
 *
 * @author AI Moderator Team
 * @version 1.0.7
 */
public class MuteManager {

    private final Logger logger;
    private final Map<String, MuteEntry> activeMutes;

    /**
     * Represents a mute entry with expiration tracking.
     */
    private static class MuteEntry {
        final String playerName;
        final String reason;
        final long expiresAtMillis;  // 0 = permanent

        MuteEntry(String playerName, String reason, long expiresAtMillis) {
            this.playerName = playerName;
            this.reason = reason;
            this.expiresAtMillis = expiresAtMillis;
        }

        boolean isExpired() {
            return expiresAtMillis > 0 && System.currentTimeMillis() > expiresAtMillis;
        }

        boolean isPermanent() {
            return expiresAtMillis == 0;
        }

        long getRemainingMillis() {
            if (isPermanent()) {
                return Long.MAX_VALUE;
            }
            return Math.max(0, expiresAtMillis - System.currentTimeMillis());
        }
    }

    /**
     * Creates a new MuteManager.
     *
     * @param logger Logger instance for logging mute operations
     */
    public MuteManager(Logger logger) {
        this.logger = logger;
        this.activeMutes = new ConcurrentHashMap<>();
    }

    /**
     * Checks if a player is currently muted.
     *
     * Automatically removes expired mutes during the check.
     *
     * @param playerUuid Player's UUID
     * @return true if player is muted and mute hasn't expired
     */
    public boolean isMuted(String playerUuid) {
        MuteEntry entry = activeMutes.get(playerUuid);

        if (entry == null) {
            return false;
        }

        // Check if expired
        if (entry.isExpired()) {
            // Auto-remove expired mute
            activeMutes.remove(playerUuid);
            logger.info("Auto-removed expired mute for player UUID: " + playerUuid);
            return false;
        }

        return true;
    }

    /**
     * Checks if a player is currently muted (by Player object).
     *
     * @param player The player to check
     * @return true if player is muted
     */
    public boolean isMuted(Player player) {
        return isMuted(player.getUniqueId().toString());
    }

    /**
     * Adds a mute for a player.
     *
     * @param playerUuid Player's UUID
     * @param playerName Player's name
     * @param reason Mute reason
     * @param expiresAtMillis Expiry timestamp in milliseconds (0 = permanent)
     */
    public void addMute(String playerUuid, String playerName, String reason, long expiresAtMillis) {
        MuteEntry entry = new MuteEntry(playerName, reason, expiresAtMillis);
        activeMutes.put(playerUuid, entry);

        if (entry.isPermanent()) {
            logger.info("Added permanent mute for " + playerName + " (" + playerUuid + "): " + reason);
        } else {
            long remainingMinutes = entry.getRemainingMillis() / 60000;
            logger.info("Added mute for " + playerName + " (" + playerUuid + "): " + reason +
                    " (expires in " + remainingMinutes + " minutes)");
        }
    }

    /**
     * Removes a mute for a player.
     *
     * @param playerUuid Player's UUID
     * @return true if mute was removed, false if player wasn't muted
     */
    public boolean removeMute(String playerUuid) {
        MuteEntry removed = activeMutes.remove(playerUuid);

        if (removed != null) {
            logger.info("Removed mute for " + removed.playerName + " (" + playerUuid + ")");
            return true;
        }

        return false;
    }

    /**
     * Gets mute information for a player.
     *
     * @param playerUuid Player's UUID
     * @return Mute reason if muted, null if not muted
     */
    public String getMuteReason(String playerUuid) {
        MuteEntry entry = activeMutes.get(playerUuid);

        if (entry == null || entry.isExpired()) {
            return null;
        }

        return entry.reason;
    }

    /**
     * Gets the remaining duration for a player's mute.
     *
     * @param playerUuid Player's UUID
     * @return Remaining time in milliseconds, 0 if not muted, Long.MAX_VALUE if permanent
     */
    public long getRemainingTime(String playerUuid) {
        MuteEntry entry = activeMutes.get(playerUuid);

        if (entry == null || entry.isExpired()) {
            return 0;
        }

        return entry.getRemainingMillis();
    }

    /**
     * Clears all mutes.
     *
     * Useful for plugin reload or shutdown.
     */
    public void clearAll() {
        int count = activeMutes.size();
        activeMutes.clear();
        logger.info("Cleared " + count + " active mute(s)");
    }

    /**
     * Gets the number of active mutes.
     *
     * Note: This includes expired mutes that haven't been cleaned up yet.
     *
     * @return Count of active mutes
     */
    public int getMuteCount() {
        return activeMutes.size();
    }

    /**
     * Cleans up expired mutes.
     *
     * Should be called periodically (e.g., every 5 minutes) to free memory.
     *
     * @return Number of expired mutes removed
     */
    public int cleanupExpired() {
        int removed = 0;

        // Use Iterator for safe removal during iteration
        java.util.Iterator<Map.Entry<String, MuteEntry>> iterator = activeMutes.entrySet().iterator();
        while (iterator.hasNext()) {
            Map.Entry<String, MuteEntry> entry = iterator.next();
            if (entry.getValue().isExpired()) {
                iterator.remove();  // Safe removal
                removed++;
            }
        }

        if (removed > 0) {
            logger.info("Cleaned up " + removed + " expired mute(s)");
        }

        return removed;
    }
}
