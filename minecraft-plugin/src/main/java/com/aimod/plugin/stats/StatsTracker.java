package com.aimod.plugin.stats;

import com.aimod.plugin.api.models.ModerationResponse;
import org.bukkit.entity.Player;

import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.AtomicInteger;

/**
 * Tracks moderation statistics for the plugin.
 * Thread-safe implementation using atomic counters.
 *
 * @author AI Moderator Team
 * @version 1.0.0-SNAPSHOT
 */
public class StatsTracker {

    // Global statistics
    private final AtomicInteger totalMessages = new AtomicInteger(0);
    private final AtomicInteger filteredPreLlm = new AtomicInteger(0);
    private final AtomicInteger llmCalls = new AtomicInteger(0);
    private final AtomicInteger actions = new AtomicInteger(0);
    private final Map<String, AtomicInteger> actionCounts = new ConcurrentHashMap<>();

    // Player statistics
    private final Map<UUID, PlayerStats> playerStats = new ConcurrentHashMap<>();

    // Session start time
    private final long sessionStart = System.currentTimeMillis();

    /**
     * Creates a new StatsTracker instance.
     */
    public StatsTracker() {
        // Initialize action counters
        actionCounts.put("warn", new AtomicInteger(0));
        actionCounts.put("mute", new AtomicInteger(0));
        actionCounts.put("kick", new AtomicInteger(0));
        actionCounts.put("ban", new AtomicInteger(0));
    }

    /**
     * Tracks a moderation event.
     *
     * @param player Player who sent the message
     * @param response Moderation response from API
     */
    public void trackMessage(Player player, ModerationResponse response) {
        totalMessages.incrementAndGet();

        // Track pre-filter vs LLM calls
        if (response.getMetadata() != null && response.getMetadata().isFilteredPreLlm()) {
            filteredPreLlm.incrementAndGet();
        } else {
            llmCalls.incrementAndGet();
        }

        // Track actions
        String action = response.getAction();
        if (action != null && !action.equals("none")) {
            actions.incrementAndGet();
            AtomicInteger counter = actionCounts.get(action);
            if (counter != null) {
                counter.incrementAndGet();
            }
        }

        // Track player-specific stats
        PlayerStats stats = playerStats.computeIfAbsent(
            player.getUniqueId(),
            uuid -> new PlayerStats(player.getName())
        );
        stats.trackMessage(response);
    }

    /**
     * Gets the total number of messages processed.
     *
     * @return Total message count
     */
    public int getTotalMessages() {
        return totalMessages.get();
    }

    /**
     * Gets the number of messages filtered by pre-filter (not sent to LLM).
     *
     * @return Pre-filtered message count
     */
    public int getFilteredPreLlm() {
        return filteredPreLlm.get();
    }

    /**
     * Gets the number of messages sent to Claude LLM.
     *
     * @return LLM call count
     */
    public int getLlmCalls() {
        return llmCalls.get();
    }

    /**
     * Calculates the pre-filter effectiveness rate.
     *
     * @return Pre-filter rate as percentage (0-100)
     */
    public double getPreFilterRate() {
        int total = totalMessages.get();
        if (total == 0) {
            return 0.0;
        }
        return (filteredPreLlm.get() * 100.0) / total;
    }

    /**
     * Gets the total number of moderation actions taken.
     *
     * @return Total action count
     */
    public int getActions() {
        return actions.get();
    }

    /**
     * Gets the number of warnings issued.
     *
     * @return Warning count
     */
    public int getWarns() {
        return actionCounts.get("warn").get();
    }

    /**
     * Gets the number of mutes issued.
     *
     * @return Mute count
     */
    public int getMutes() {
        return actionCounts.get("mute").get();
    }

    /**
     * Gets the number of kicks issued.
     *
     * @return Kick count
     */
    public int getKicks() {
        return actionCounts.get("kick").get();
    }

    /**
     * Gets the number of bans issued.
     *
     * @return Ban count
     */
    public int getBans() {
        return actionCounts.get("ban").get();
    }

    /**
     * Gets the plugin uptime in seconds.
     *
     * @return Uptime in seconds
     */
    public long getUptimeSeconds() {
        return (System.currentTimeMillis() - sessionStart) / 1000;
    }

    /**
     * Gets statistics for a specific player.
     *
     * @param uuid Player UUID
     * @return Player statistics, or null if not tracked
     */
    public PlayerStats getPlayerStats(UUID uuid) {
        return playerStats.get(uuid);
    }

    /**
     * Resets all statistics.
     * Used for testing or manual reset.
     */
    public void reset() {
        totalMessages.set(0);
        filteredPreLlm.set(0);
        llmCalls.set(0);
        actions.set(0);
        actionCounts.values().forEach(counter -> counter.set(0));
        playerStats.clear();
    }

    /**
     * Player-specific statistics.
     */
    public static class PlayerStats {
        private final String playerName;
        private final AtomicInteger messages = new AtomicInteger(0);
        private final AtomicInteger violations = new AtomicInteger(0);
        private final Map<String, AtomicInteger> actionCounts = new ConcurrentHashMap<>();

        /**
         * Creates player statistics.
         *
         * @param playerName Player name
         */
        public PlayerStats(String playerName) {
            this.playerName = playerName;
            actionCounts.put("warn", new AtomicInteger(0));
            actionCounts.put("mute", new AtomicInteger(0));
            actionCounts.put("kick", new AtomicInteger(0));
            actionCounts.put("ban", new AtomicInteger(0));
        }

        /**
         * Tracks a message from this player.
         *
         * @param response Moderation response
         */
        public void trackMessage(ModerationResponse response) {
            messages.incrementAndGet();

            String action = response.getAction();
            if (action != null && !action.equals("none")) {
                violations.incrementAndGet();
                AtomicInteger counter = actionCounts.get(action);
                if (counter != null) {
                    counter.incrementAndGet();
                }
            }
        }

        /**
         * Gets total messages sent by this player.
         *
         * @return Message count
         */
        public int getMessages() {
            return messages.get();
        }

        /**
         * Gets total violations by this player.
         *
         * @return Violation count
         */
        public int getViolations() {
            return violations.get();
        }

        /**
         * Gets warnings received by this player.
         *
         * @return Warning count
         */
        public int getWarns() {
            return actionCounts.get("warn").get();
        }

        /**
         * Gets mutes received by this player.
         *
         * @return Mute count
         */
        public int getMutes() {
            return actionCounts.get("mute").get();
        }

        /**
         * Gets kicks received by this player.
         *
         * @return Kick count
         */
        public int getKicks() {
            return actionCounts.get("kick").get();
        }

        /**
         * Gets bans received by this player.
         *
         * @return Ban count
         */
        public int getBans() {
            return actionCounts.get("ban").get();
        }

        /**
         * Gets player name.
         *
         * @return Player name
         */
        public String getPlayerName() {
            return playerName;
        }
    }
}
