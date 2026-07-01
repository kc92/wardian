package com.aimod.plugin.actions;

import com.aimod.plugin.AiModeratorPlugin;
import org.bukkit.entity.Player;
import org.bukkit.ChatColor;

/**
 * Executes moderation actions on players based on AI decisions.
 * Handles warn, mute, and kick actions with proper logging and notifications.
 *
 * <p>This class is responsible for:</p>
 * <ul>
 *   <li>Executing moderation actions (warn, mute, kick)</li>
 *   <li>Sending formatted messages to players</li>
 *   <li>Logging actions to the server console</li>
 *   <li>Notifying admins with the aimod.notify permission</li>
 * </ul>
 *
 * <p>Color Codes Used:</p>
 * <ul>
 *   <li>§c (Red) - Warnings and critical messages</li>
 *   <li>§e (Yellow) - Caution and admin notifications</li>
 *   <li>§7 (Gray) - Secondary information</li>
 * </ul>
 *
 * @author AI Moderator Team
 * @version 1.0.0-SNAPSHOT
 */
public class ActionExecutor {

    private final AiModeratorPlugin plugin;
    private static final String MESSAGE_PREFIX = "§7[§eWardian§7]§r ";

    /**
     * Creates a new ActionExecutor instance.
     *
     * @param plugin The plugin instance for logging and server access
     * @throws IllegalArgumentException if plugin is null
     */
    public ActionExecutor(AiModeratorPlugin plugin) {
        if (plugin == null) {
            throw new IllegalArgumentException("Plugin cannot be null");
        }
        this.plugin = plugin;
    }

    /**
     * Executes a moderation action on the specified player.
     *
     * <p>This method delegates to specific action handlers based on the action type.
     * Supported actions include:</p>
     * <ul>
     *   <li>"none" - No action taken</li>
     *   <li>"warn" - Send warning message to player</li>
     *   <li>"mute" - Log mute recommendation (actual muting requires external plugin)</li>
     *   <li>"kick" - Remove player from server</li>
     * </ul>
     *
     * @param player The player to take action on
     * @param action The action to execute (case-insensitive)
     * @param reasoning The AI's reasoning for this action
     * @throws IllegalArgumentException if player, action, or reasoning is null
     */
    public void executeAction(Player player, String action, String reasoning) {
        // Validate parameters
        if (player == null) {
            throw new IllegalArgumentException("Player cannot be null");
        }
        if (action == null) {
            throw new IllegalArgumentException("Action cannot be null");
        }
        if (reasoning == null) {
            throw new IllegalArgumentException("Reasoning cannot be null");
        }

        // Normalize action to lowercase for case-insensitive comparison
        String normalizedAction = action.toLowerCase().trim();

        // Handle each action type
        switch (normalizedAction) {
            case "none":
                // No action needed
                break;

            case "warn":
                executeWarnAction(player, reasoning);
                break;

            case "mute":
                executeMuteAction(player, reasoning);
                break;

            case "kick":
                executeKickAction(player, reasoning);
                break;

            case "ban":
                executeBanAction(player, reasoning);
                break;

            default:
                // Unknown action type - log warning but don't crash
                plugin.getLogger().warning(String.format(
                    "[ActionExecutor] Unknown action type '%s' for player %s. Ignoring.",
                    action, player.getName()
                ));
                break;
        }
    }

    /**
     * Executes a warn action on the player.
     *
     * <p>This method:</p>
     * <ul>
     *   <li>Sends a formatted warning message to the player</li>
     *   <li>Logs the warning to the server console</li>
     *   <li>Notifies all online admins with aimod.notify permission</li>
     * </ul>
     *
     * @param player The player to warn
     * @param reasoning The reason for the warning
     */
    private void executeWarnAction(Player player, String reasoning) {
        // Send warning message to player
        player.sendMessage(MESSAGE_PREFIX + "§cWarning: Your message violated server rules.");
        player.sendMessage(MESSAGE_PREFIX + "§7Reason: " + reasoning);

        // Log to console
        plugin.getLogger().info(String.format(
            "[WARN] Player '%s' has been warned. Reason: %s",
            player.getName(), reasoning
        ));

        // Notify admins
        notifyAdmins(player, "WARN", reasoning);
    }

    /**
     * Executes a mute action on the player.
     *
     * <p>Note: This is a placeholder implementation for Week 1. Actual muting
     * requires integration with a ban management plugin (e.g., LiteBans) which
     * will be implemented in Week 2.</p>
     *
     * <p>Current behavior:</p>
     * <ul>
     *   <li>Logs mute recommendation to console</li>
     *   <li>Sends notification to the player</li>
     *   <li>Notifies admins of the mute recommendation</li>
     * </ul>
     *
     * @param player The player to mute
     * @param reasoning The reason for the mute
     */
    private void executeMuteAction(Player player, String reasoning) {
        // TODO: Week 2 - Integrate with LiteBans or similar plugin
        // For now, log the recommendation and notify admins

        // Send message to player
        player.sendMessage(MESSAGE_PREFIX + "§cYou have been flagged for chat violations.");
        player.sendMessage(MESSAGE_PREFIX + "§7An administrator will review your case.");

        // Log to console - this is what admins will see
        plugin.getLogger().warning(String.format(
            "[MUTE] Mute recommended for player '%s'. Reason: %s",
            player.getName(), reasoning
        ));
        plugin.getLogger().warning(String.format(
            "[MUTE] Manual action required: /mute %s 5m %s",
            player.getName(), reasoning
        ));

        // Notify admins with special mute notification
        notifyAdmins(player, "MUTE RECOMMENDED", reasoning);
    }

    /**
     * Executes a kick action on the player.
     *
     * <p>This method:</p>
     * <ul>
     *   <li>Kicks the player from the server with a formatted message</li>
     *   <li>Logs the kick to the server console</li>
     *   <li>Notifies all online admins (after the player is kicked)</li>
     * </ul>
     *
     * @param player The player to kick
     * @param reasoning The reason for the kick
     */
    private void executeKickAction(Player player, String reasoning) {
        // Log before kicking (player will be offline after)
        plugin.getLogger().warning(String.format(
            "[KICK] Player '%s' has been kicked. Reason: %s",
            player.getName(), reasoning
        ));

        // Notify admins before kicking
        notifyAdmins(player, "KICK", reasoning);

        // Format kick message with color codes
        String kickMessage = ChatColor.translateAlternateColorCodes('&',
            "&c&lKicked for Chat Violations\n\n" +
            "&7Reason: &f" + reasoning + "\n\n" +
            "&7Please review the server rules before rejoining." +
            "\n\n&7Appeal: &fContact server staff on Discord"
        );

        // Kick the player
        player.kickPlayer(kickMessage);
    }

    /**
     * Executes a ban action on the player.
     *
     * <p>This method:</p>
     * <ul>
     *   <li>Bans the player from the server with a formatted message</li>
     *   <li>Logs the ban to the server console</li>
     *   <li>Notifies all online admins (after the player is banned)</li>
     * </ul>
     *
     * @param player The player to ban
     * @param reasoning The reason for the ban
     */
    private void executeBanAction(Player player, String reasoning) {
        // Log before banning (player will be offline after)
        plugin.getLogger().severe(String.format(
            "[BAN] Player '%s' has been banned. Reason: %s",
            player.getName(), reasoning
        ));

        // Notify admins before banning
        notifyAdmins(player, "BAN", reasoning);

        // Format ban message with color codes
        String banMessage = ChatColor.translateAlternateColorCodes('&',
            "&c&lBanned for Severe Rule Violations\n\n" +
            "&7Reason: &f" + reasoning + "\n\n" +
            "&7Appeal: &fVisit our website or Discord to submit an appeal"
        );

        // Ban the player (adds to server ban list)
        plugin.getServer().getBanList(org.bukkit.BanList.Type.NAME)
            .addBan(player.getName(), reasoning, null, null);

        // Kick the player (they're already banned, this just disconnects them)
        player.kickPlayer(banMessage);
    }

    /**
     * Sends a notification to all online players with the aimod.notify permission.
     *
     * <p>Notification format:</p>
     * <pre>
     * [Wardian] ACTION PlayerName: reasoning
     * </pre>
     *
     * <p>Colors used:</p>
     * <ul>
     *   <li>Yellow (§e) - Brackets and action type</li>
     *   <li>Gold (§6) - Player name</li>
     *   <li>Gray (§7) - Separators</li>
     *   <li>White (§f) - Reasoning</li>
     * </ul>
     *
     * @param player The player the action was taken on
     * @param action The action type (e.g., "WARN", "KICK")
     * @param reasoning The reason for the action
     */
    private void notifyAdmins(Player player, String action, String reasoning) {
        // Format: [Wardian] ACTION PlayerName: reasoning
        String notification = String.format(
            "§7[§eWardian§7] §e%s §6%s§7: §f%s",
            action,
            player.getName(),
            reasoning
        );

        // Send to all online players with the notify permission
        plugin.getServer().getOnlinePlayers().stream()
            .filter(p -> p.hasPermission("aimod.notify"))
            .forEach(admin -> admin.sendMessage(notification));
    }

    /**
     * Gets the plugin instance associated with this executor.
     *
     * @return The plugin instance
     */
    public AiModeratorPlugin getPlugin() {
        return plugin;
    }
}
