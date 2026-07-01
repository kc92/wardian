package com.aimod.plugin.actions;

import com.aimod.plugin.AiModeratorPlugin;
import org.bukkit.Server;
import org.bukkit.entity.Player;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import java.util.Arrays;
import java.util.Collection;
import java.util.Collections;
import java.util.logging.Logger;
import java.util.stream.Stream;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

/**
 * Unit tests for the ActionExecutor class.
 * Tests all action types (warn, mute, kick) and error handling.
 *
 * @author AI Moderator Team
 * @version 1.0.0-SNAPSHOT
 */
@ExtendWith(MockitoExtension.class)
@DisplayName("ActionExecutor Tests")
class ActionExecutorTest {

    @Mock
    private AiModeratorPlugin plugin;

    @Mock
    private Player player;

    @Mock
    private Player admin;

    @Mock
    private Server server;

    @Mock
    private Logger logger;

    private ActionExecutor actionExecutor;

    @BeforeEach
    void setUp() {
        // Set up plugin mock
        when(plugin.getLogger()).thenReturn(logger);
        when(plugin.getServer()).thenReturn(server);

        // Set up player mock
        when(player.getName()).thenReturn("TestPlayer");
        when(player.isOnline()).thenReturn(true);

        // Set up admin mock
        when(admin.hasPermission("aimod.notify")).thenReturn(true);

        // Create ActionExecutor instance
        actionExecutor = new ActionExecutor(plugin);
    }

    @Test
    @DisplayName("Constructor should throw exception when plugin is null")
    void testConstructorNullPlugin() {
        assertThrows(IllegalArgumentException.class, () -> {
            new ActionExecutor(null);
        }, "Should throw IllegalArgumentException when plugin is null");
    }

    @Test
    @DisplayName("Constructor should succeed with valid plugin")
    void testConstructorValidPlugin() {
        ActionExecutor executor = new ActionExecutor(plugin);
        assertNotNull(executor, "ActionExecutor should be created successfully");
        assertEquals(plugin, executor.getPlugin(), "Plugin should be set correctly");
    }

    @Test
    @DisplayName("executeAction should throw exception when player is null")
    void testExecuteActionNullPlayer() {
        assertThrows(IllegalArgumentException.class, () -> {
            actionExecutor.executeAction(null, "warn", "Test reasoning");
        }, "Should throw IllegalArgumentException when player is null");
    }

    @Test
    @DisplayName("executeAction should throw exception when action is null")
    void testExecuteActionNullAction() {
        assertThrows(IllegalArgumentException.class, () -> {
            actionExecutor.executeAction(player, null, "Test reasoning");
        }, "Should throw IllegalArgumentException when action is null");
    }

    @Test
    @DisplayName("executeAction should throw exception when reasoning is null")
    void testExecuteActionNullReasoning() {
        assertThrows(IllegalArgumentException.class, () -> {
            actionExecutor.executeAction(player, "warn", null);
        }, "Should throw IllegalArgumentException when reasoning is null");
    }

    @Test
    @DisplayName("executeAction should handle 'none' action without errors")
    void testExecuteActionNone() {
        // Execute none action
        assertDoesNotThrow(() -> {
            actionExecutor.executeAction(player, "none", "No action needed");
        }, "Should not throw exception for 'none' action");

        // Verify no messages sent to player
        verify(player, never()).sendMessage(anyString());
        verify(player, never()).kickPlayer(anyString());
    }

    @Test
    @DisplayName("executeAction should handle case-insensitive action names")
    void testExecuteActionCaseInsensitive() {
        when(server.getOnlinePlayers()).thenReturn(Collections.emptyList());

        // Test various case combinations
        assertDoesNotThrow(() -> {
            actionExecutor.executeAction(player, "WARN", "Test");
            actionExecutor.executeAction(player, "Warn", "Test");
            actionExecutor.executeAction(player, "warn", "Test");
            actionExecutor.executeAction(player, "  WARN  ", "Test"); // With whitespace
        }, "Should handle case-insensitive action names");

        // Verify warn was executed 4 times
        verify(player, times(4)).sendMessage(contains("Warning"));
    }

    @Test
    @DisplayName("Warn action should send message to player")
    void testWarnActionSendsMessage() {
        when(server.getOnlinePlayers()).thenReturn(Collections.emptyList());

        // Execute warn action
        actionExecutor.executeAction(player, "warn", "Inappropriate language");

        // Verify player received warning messages
        verify(player, atLeastOnce()).sendMessage(contains("Warning"));
        verify(player, atLeastOnce()).sendMessage(contains("Inappropriate language"));
    }

    @Test
    @DisplayName("Warn action should log to console")
    void testWarnActionLogsToConsole() {
        when(server.getOnlinePlayers()).thenReturn(Collections.emptyList());

        // Execute warn action
        actionExecutor.executeAction(player, "warn", "Spam detected");

        // Verify console logging
        verify(logger).info(contains("[WARN]"));
        verify(logger).info(contains("TestPlayer"));
        verify(logger).info(contains("Spam detected"));
    }

    @Test
    @DisplayName("Warn action should notify admins")
    void testWarnActionNotifiesAdmins() {
        // Set up admin to receive notifications
        when(server.getOnlinePlayers()).thenReturn((Collection) Arrays.asList(admin));

        // Execute warn action
        actionExecutor.executeAction(player, "warn", "Rule violation");

        // Verify admin was notified
        verify(admin).sendMessage(contains("WARN"));
        verify(admin).sendMessage(contains("TestPlayer"));
        verify(admin).sendMessage(contains("Rule violation"));
    }

    @Test
    @DisplayName("Warn action should not notify players without permission")
    void testWarnActionOnlyNotifiesAdmins() {
        // Create a regular player without admin permission
        Player regularPlayer = mock(Player.class);
        when(regularPlayer.hasPermission("aimod.notify")).thenReturn(false);

        when(server.getOnlinePlayers()).thenReturn((Collection) Arrays.asList(admin, regularPlayer));

        // Execute warn action
        actionExecutor.executeAction(player, "warn", "Test");

        // Verify only admin was notified, not regular player
        verify(admin).sendMessage(anyString());
        verify(regularPlayer, never()).sendMessage(anyString());
    }

    @Test
    @DisplayName("Mute action should send message to player")
    void testMuteActionSendsMessage() {
        when(server.getOnlinePlayers()).thenReturn(Collections.emptyList());

        // Execute mute action
        actionExecutor.executeAction(player, "mute", "Excessive spam");

        // Verify player received notification
        verify(player, atLeastOnce()).sendMessage(contains("flagged"));
    }

    @Test
    @DisplayName("Mute action should log to console with TODO note")
    void testMuteActionLogsToConsole() {
        when(server.getOnlinePlayers()).thenReturn(Collections.emptyList());

        // Execute mute action
        actionExecutor.executeAction(player, "mute", "Harassment");

        // Verify console logging
        verify(logger).warning(contains("[MUTE]"));
        verify(logger).warning(contains("TestPlayer"));
        verify(logger).warning(contains("Harassment"));
        verify(logger).warning(contains("Manual action required"));
    }

    @Test
    @DisplayName("Mute action should notify admins with special message")
    void testMuteActionNotifiesAdmins() {
        when(server.getOnlinePlayers()).thenReturn((Collection) Arrays.asList(admin));

        // Execute mute action
        actionExecutor.executeAction(player, "mute", "Repeated violations");

        // Verify admin was notified with MUTE RECOMMENDED
        verify(admin).sendMessage(contains("MUTE RECOMMENDED"));
        verify(admin).sendMessage(contains("TestPlayer"));
        verify(admin).sendMessage(contains("Repeated violations"));
    }

    @Test
    @DisplayName("Kick action should kick player from server")
    void testKickActionKicksPlayer() {
        when(server.getOnlinePlayers()).thenReturn(Collections.emptyList());

        // Execute kick action
        actionExecutor.executeAction(player, "kick", "Severe violation");

        // Verify player was kicked
        verify(player).kickPlayer(anyString());
    }

    @Test
    @DisplayName("Kick action should include reasoning in kick message")
    void testKickActionIncludesReasoning() {
        when(server.getOnlinePlayers()).thenReturn(Collections.emptyList());

        // Execute kick action
        String reasoning = "Inappropriate behavior";
        actionExecutor.executeAction(player, "kick", reasoning);

        // Verify kick message contains reasoning
        verify(player).kickPlayer(contains(reasoning));
    }

    @Test
    @DisplayName("Kick action should log to console")
    void testKickActionLogsToConsole() {
        when(server.getOnlinePlayers()).thenReturn(Collections.emptyList());

        // Execute kick action
        actionExecutor.executeAction(player, "kick", "Severe spam");

        // Verify console logging
        verify(logger).warning(contains("[KICK]"));
        verify(logger).warning(contains("TestPlayer"));
        verify(logger).warning(contains("Severe spam"));
    }

    @Test
    @DisplayName("Kick action should notify admins")
    void testKickActionNotifiesAdmins() {
        when(server.getOnlinePlayers()).thenReturn((Collection) Arrays.asList(admin));

        // Execute kick action
        actionExecutor.executeAction(player, "kick", "Toxic behavior");

        // Verify admin was notified
        verify(admin).sendMessage(contains("KICK"));
        verify(admin).sendMessage(contains("TestPlayer"));
        verify(admin).sendMessage(contains("Toxic behavior"));
    }

    @Test
    @DisplayName("Unknown action should log warning without crashing")
    void testUnknownActionLogsWarning() {
        when(server.getOnlinePlayers()).thenReturn(Collections.emptyList());

        // Execute unknown action
        assertDoesNotThrow(() -> {
            actionExecutor.executeAction(player, "unknown_action", "Test");
        }, "Should not throw exception for unknown action");

        // Verify warning was logged
        verify(logger).warning(contains("Unknown action type"));
        verify(logger).warning(contains("unknown_action"));
        verify(logger).warning(contains("TestPlayer"));

        // Verify player was not affected
        verify(player, never()).sendMessage(anyString());
        verify(player, never()).kickPlayer(anyString());
    }

    @Test
    @DisplayName("Admin notification should filter by permission correctly")
    void testAdminNotificationPermissionFilter() {
        // Create multiple players with different permissions
        Player admin1 = mock(Player.class);
        when(admin1.hasPermission("aimod.notify")).thenReturn(true);

        Player admin2 = mock(Player.class);
        when(admin2.hasPermission("aimod.notify")).thenReturn(true);

        Player regularPlayer1 = mock(Player.class);
        when(regularPlayer1.hasPermission("aimod.notify")).thenReturn(false);

        Player regularPlayer2 = mock(Player.class);
        when(regularPlayer2.hasPermission("aimod.notify")).thenReturn(false);

        when(server.getOnlinePlayers()).thenReturn(
            (Collection) Arrays.asList(admin1, regularPlayer1, admin2, regularPlayer2)
        );

        // Execute action
        actionExecutor.executeAction(player, "warn", "Test");

        // Verify only admins were notified
        verify(admin1).sendMessage(anyString());
        verify(admin2).sendMessage(anyString());
        verify(regularPlayer1, never()).sendMessage(anyString());
        verify(regularPlayer2, never()).sendMessage(anyString());
    }

    @Test
    @DisplayName("Should handle empty online players list gracefully")
    void testEmptyOnlinePlayersList() {
        when(server.getOnlinePlayers()).thenReturn(Collections.emptyList());

        // Execute action with no online players
        assertDoesNotThrow(() -> {
            actionExecutor.executeAction(player, "warn", "Test");
        }, "Should handle empty online players list without errors");

        // Verify action still executed (player gets message, console logs)
        verify(player, atLeastOnce()).sendMessage(anyString());
        verify(logger).info(anyString());
    }

    @Test
    @DisplayName("Should handle null online players collection gracefully")
    void testNullOnlinePlayersList() {
        when(server.getOnlinePlayers()).thenReturn(null);

        // Execute action - should handle gracefully without NPE
        // Note: This tests defensive programming, though Bukkit shouldn't return null
        assertDoesNotThrow(() -> {
            actionExecutor.executeAction(player, "warn", "Test");
        }, "Should handle null online players without NullPointerException");
    }

    @Test
    @DisplayName("Multiple actions should execute independently")
    void testMultipleActionsExecuteIndependently() {
        when(server.getOnlinePlayers()).thenReturn(Collections.emptyList());

        Player player1 = mock(Player.class);
        when(player1.getName()).thenReturn("Player1");
        when(player1.isOnline()).thenReturn(true);

        Player player2 = mock(Player.class);
        when(player2.getName()).thenReturn("Player2");
        when(player2.isOnline()).thenReturn(true);

        // Execute different actions on different players
        actionExecutor.executeAction(player1, "warn", "Reason 1");
        actionExecutor.executeAction(player2, "kick", "Reason 2");

        // Verify each player got appropriate action
        verify(player1, atLeastOnce()).sendMessage(anyString());
        verify(player2).kickPlayer(anyString());
        verify(player2, never()).sendMessage(anyString()); // Kicked players don't get messages
    }

    @Test
    @DisplayName("getPlugin should return the plugin instance")
    void testGetPlugin() {
        assertEquals(plugin, actionExecutor.getPlugin(),
            "getPlugin should return the plugin instance passed in constructor");
    }
}
