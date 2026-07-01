package com.aimod.plugin.commands;

import com.aimod.plugin.AiModeratorPlugin;
import com.aimod.plugin.stats.StatsTracker;
import org.bukkit.ChatColor;
import org.bukkit.command.Command;
import org.bukkit.command.CommandExecutor;
import org.bukkit.command.CommandSender;
import org.bukkit.command.TabCompleter;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

/**
 * Command handler for /aimod commands.
 * Provides subcommands for reload, stats, and help.
 *
 * @author AI Moderator Team
 * @version 1.0.0-SNAPSHOT
 */
public class AiModCommand implements CommandExecutor, TabCompleter {

    private final AiModeratorPlugin plugin;

    /**
     * Creates a new AiModCommand instance.
     *
     * @param plugin The plugin instance
     */
    public AiModCommand(AiModeratorPlugin plugin) {
        this.plugin = plugin;
    }

    /**
     * Handles command execution for /aimod.
     *
     * @param sender Command sender
     * @param command Command object
     * @param label Command label used
     * @param args Command arguments
     * @return true if command was handled
     */
    @Override
    public boolean onCommand(CommandSender sender, Command command, String label, String[] args) {
        if (args.length == 0) {
            sendHelp(sender);
            return true;
        }

        String subcommand = args[0].toLowerCase();

        switch (subcommand) {
            case "reload":
                return handleReload(sender);
            case "stats":
                return handleStats(sender);
            case "setup":
                return handleSetup(sender, args);
            case "help":
                sendHelp(sender);
                return true;
            default:
                sender.sendMessage(ChatColor.RED + "Unknown subcommand: " + subcommand);
                sendHelp(sender);
                return false;
        }
    }

    /**
     * Handles the /aimod reload subcommand.
     * Reloads configuration and reinitializes components.
     *
     * @param sender Command sender
     * @return true if successful
     */
    private boolean handleReload(CommandSender sender) {
        // Check permission
        if (!sender.hasPermission("aimod.reload")) {
            sender.sendMessage(ChatColor.RED + "You don't have permission to reload the plugin.");
            return true;
        }

        sender.sendMessage(ChatColor.YELLOW + "Reloading AI Moderator configuration...");

        try {
            // Reload configuration
            plugin.getConfigManager().reload();

            // Reinitialize plugin components
            boolean success = plugin.reloadPlugin();

            if (success) {
                sender.sendMessage(ChatColor.GREEN + "✓ Configuration reloaded successfully!");
                sender.sendMessage(ChatColor.GRAY + "API URL: " + plugin.getConfigManager().getApiUrl());
                sender.sendMessage(ChatColor.GRAY + "Pre-filter: " +
                    (plugin.getConfigManager().isPreFilterEnabled() ? "Enabled" : "Disabled"));
                sender.sendMessage(ChatColor.GRAY + "Metrics: " +
                    (plugin.getConfigManager().isMetricsEnabled() ? "Enabled" : "Disabled"));
            } else {
                sender.sendMessage(ChatColor.RED + "✗ Error reloading configuration. Check console for details.");
            }

        } catch (Exception e) {
            sender.sendMessage(ChatColor.RED + "✗ Failed to reload configuration. Check server console for details.");
            plugin.getLogger().severe("Config reload failed: " + e.getMessage());
            e.printStackTrace();
            return false;
        }

        return true;
    }

    /**
     * Handles the /aimod stats subcommand.
     * Displays moderation statistics.
     *
     * @param sender Command sender
     * @return true if successful
     */
    private boolean handleStats(CommandSender sender) {
        // Check permission
        if (!sender.hasPermission("aimod.stats")) {
            sender.sendMessage(ChatColor.RED + "You don't have permission to view stats.");
            return true;
        }

        StatsTracker stats = plugin.getStatsTracker();
        if (stats == null) {
            sender.sendMessage(ChatColor.RED + "Stats tracking is not enabled.");
            return true;
        }

        // Format uptime
        long uptimeSeconds = stats.getUptimeSeconds();
        String uptime = formatUptime(uptimeSeconds);

        // Display stats header
        sender.sendMessage(ChatColor.GOLD + "=== AI Moderator Statistics ===");
        sender.sendMessage(ChatColor.YELLOW + "Uptime: " + ChatColor.WHITE + uptime);
        sender.sendMessage("");

        // Message statistics
        sender.sendMessage(ChatColor.AQUA + "Messages:");
        sender.sendMessage(ChatColor.GRAY + "  Total: " + ChatColor.WHITE + stats.getTotalMessages());
        sender.sendMessage(ChatColor.GRAY + "  Pre-filtered: " + ChatColor.WHITE +
            stats.getFilteredPreLlm() + ChatColor.GRAY + " (" +
            String.format("%.1f%%", stats.getPreFilterRate()) + ")");
        sender.sendMessage(ChatColor.GRAY + "  AI analyzed: " + ChatColor.WHITE + stats.getLlmCalls());
        sender.sendMessage("");

        // Action statistics
        sender.sendMessage(ChatColor.AQUA + "Actions:");
        sender.sendMessage(ChatColor.GRAY + "  Total: " + ChatColor.WHITE + stats.getActions());
        sender.sendMessage(ChatColor.GRAY + "  Warns: " + ChatColor.YELLOW + stats.getWarns());
        sender.sendMessage(ChatColor.GRAY + "  Mutes: " + ChatColor.GOLD + stats.getMutes());
        sender.sendMessage(ChatColor.GRAY + "  Kicks: " + ChatColor.RED + stats.getKicks());
        sender.sendMessage(ChatColor.GRAY + "  Bans: " + ChatColor.DARK_RED + stats.getBans());

        return true;
    }

    /**
     * Handles the /aimod setup subcommand.
     * Configures the API key without manual file editing.
     *
     * @param sender Command sender
     * @param args Command arguments (args[1] should be the API key)
     * @return true if successful
     */
    private boolean handleSetup(CommandSender sender, String[] args) {
        // Check permission
        if (!sender.hasPermission("aimod.admin")) {
            sender.sendMessage(ChatColor.RED + "You don't have permission to configure the plugin.");
            return true;
        }

        // Check if API key was provided
        if (args.length < 2) {
            sender.sendMessage(ChatColor.RED + "Usage: /aimod setup <api-key>");
            sender.sendMessage(ChatColor.GRAY + "Get your API key from: " + ChatColor.AQUA + "https://app.wardian.gg/api-keys");
            return true;
        }

        String apiKey = args[1];

        // Validate API key format
        if (!apiKey.startsWith("sk_live_") && !apiKey.startsWith("sk_test_")) {
            sender.sendMessage(ChatColor.RED + "Invalid API key format!");
            sender.sendMessage(ChatColor.GRAY + "API keys should start with 'sk_live_' or 'sk_test_'");
            return true;
        }

        sender.sendMessage(ChatColor.YELLOW + "Configuring Wardian with API key...");

        try {
            // Save the API key to config
            boolean success = plugin.getConfigManager().setApiKey(apiKey);

            if (success) {
                sender.sendMessage(ChatColor.GREEN + "✓ API key saved successfully!");
                sender.sendMessage(ChatColor.GRAY + "Key: " + maskApiKey(apiKey));
                sender.sendMessage(ChatColor.YELLOW + "Reloading plugin to apply changes...");

                // Reload the plugin to use the new key
                plugin.reloadPlugin();

                sender.sendMessage(ChatColor.GREEN + "✓ Wardian is now configured and ready!");
                sender.sendMessage(ChatColor.GRAY + "Test by sending a message in chat.");
            } else {
                sender.sendMessage(ChatColor.RED + "✗ Failed to save API key. Check console for errors.");
            }

        } catch (Exception e) {
            sender.sendMessage(ChatColor.RED + "✗ Setup failed. Check server console for details.");
            plugin.getLogger().severe("Setup failed: " + e.getMessage());
            e.printStackTrace();
            return false;
        }

        return true;
    }

    /**
     * Masks an API key for display, showing only first/last few characters.
     *
     * @param apiKey The API key to mask
     * @return Masked API key string
     */
    private String maskApiKey(String apiKey) {
        if (apiKey.length() <= 12) {
            return apiKey.substring(0, 4) + "****";
        }
        String prefix = apiKey.substring(0, 12);
        String suffix = apiKey.substring(apiKey.length() - 4);
        return prefix + "****" + suffix;
    }

    /**
     * Sends help message showing available commands.
     *
     * @param sender Command sender
     */
    private void sendHelp(CommandSender sender) {
        sender.sendMessage(ChatColor.GOLD + "=== AI Moderator Commands ===");
        sender.sendMessage(ChatColor.YELLOW + "/aimod setup <api-key>" + ChatColor.GRAY + " - Configure API key");
        sender.sendMessage(ChatColor.YELLOW + "/aimod reload" + ChatColor.GRAY + " - Reload configuration");
        sender.sendMessage(ChatColor.YELLOW + "/aimod stats" + ChatColor.GRAY + " - Show moderation statistics");
        sender.sendMessage(ChatColor.YELLOW + "/aimod help" + ChatColor.GRAY + " - Show this help message");
    }

    /**
     * Formats uptime duration into a human-readable string.
     *
     * @param seconds Total uptime in seconds
     * @return Formatted uptime string
     */
    private String formatUptime(long seconds) {
        long days = seconds / 86400;
        long hours = (seconds % 86400) / 3600;
        long minutes = (seconds % 3600) / 60;
        long secs = seconds % 60;

        if (days > 0) {
            return String.format("%dd %dh %dm", days, hours, minutes);
        } else if (hours > 0) {
            return String.format("%dh %dm %ds", hours, minutes, secs);
        } else if (minutes > 0) {
            return String.format("%dm %ds", minutes, secs);
        } else {
            return String.format("%ds", secs);
        }
    }

    /**
     * Provides tab completion for /aimod commands.
     *
     * @param sender Command sender
     * @param command Command object
     * @param alias Command alias used
     * @param args Current arguments
     * @return List of completions
     */
    @Override
    public List<String> onTabComplete(CommandSender sender, Command command, String alias, String[] args) {
        List<String> completions = new ArrayList<>();

        if (args.length == 1) {
            // Complete first argument with subcommands
            List<String> subcommands = Arrays.asList("setup", "reload", "stats", "help");
            String partial = args[0].toLowerCase();

            for (String subcommand : subcommands) {
                if (subcommand.startsWith(partial)) {
                    completions.add(subcommand);
                }
            }
        }

        return completions;
    }
}
