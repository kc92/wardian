package com.aimod.plugin.api.models;

import java.time.Instant;
import java.time.format.DateTimeFormatter;

/**
 * Represents a moderation request sent to the AI backend API.
 *
 * @author AI Moderator Team
 * @version 1.0.0-SNAPSHOT
 */
public class ModerationRequest {

    private String message;
    private Player player;
    private String timestamp;
    private String serverIdentifier;  // NEW: For multi-server support

    /**
     * Creates a new ModerationRequest.
     */
    public ModerationRequest() {
        this.timestamp = DateTimeFormatter.ISO_INSTANT.format(Instant.now());
    }

    /**
     * Creates a new ModerationRequest with all fields.
     *
     * @param message The chat message to moderate
     * @param player The player information
     */
    public ModerationRequest(String message, Player player) {
        this.message = message;
        this.player = player;
        this.timestamp = DateTimeFormatter.ISO_INSTANT.format(Instant.now());
    }

    /**
     * Creates a new ModerationRequest with server identifier.
     *
     * @param message The chat message to moderate
     * @param player The player information
     * @param serverIdentifier The server identifier for multi-server users
     */
    public ModerationRequest(String message, Player player, String serverIdentifier) {
        this.message = message;
        this.player = player;
        this.serverIdentifier = serverIdentifier;
        this.timestamp = DateTimeFormatter.ISO_INSTANT.format(Instant.now());
    }

    /**
     * Gets the chat message.
     *
     * @return The message
     */
    public String getMessage() {
        return message;
    }

    /**
     * Sets the chat message.
     *
     * @param message The message
     */
    public void setMessage(String message) {
        this.message = message;
    }

    /**
     * Gets the player information.
     *
     * @return The player
     */
    public Player getPlayer() {
        return player;
    }

    /**
     * Sets the player information.
     *
     * @param player The player
     */
    public void setPlayer(Player player) {
        this.player = player;
    }

    /**
     * Gets the timestamp in ISO 8601 format.
     *
     * @return The timestamp string
     */
    public String getTimestamp() {
        return timestamp;
    }

    /**
     * Sets the timestamp in ISO 8601 format.
     *
     * @param timestamp The timestamp string
     */
    public void setTimestamp(String timestamp) {
        this.timestamp = timestamp;
    }

    /**
     * Gets the server identifier.
     *
     * @return The server identifier
     */
    public String getServerIdentifier() {
        return serverIdentifier;
    }

    /**
     * Sets the server identifier.
     *
     * @param serverIdentifier The server identifier
     */
    public void setServerIdentifier(String serverIdentifier) {
        this.serverIdentifier = serverIdentifier;
    }

    @Override
    public String toString() {
        return "ModerationRequest{" +
                "message='" + message + '\'' +
                ", player=" + player +
                ", timestamp='" + timestamp + '\'' +
                ", serverIdentifier='" + serverIdentifier + '\'' +
                '}';
    }
}
