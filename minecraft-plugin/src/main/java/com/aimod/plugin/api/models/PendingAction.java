package com.aimod.plugin.api.models;

import com.google.gson.annotations.SerializedName;
import java.util.Map;

/**
 * Represents a pending moderation action from the API.
 *
 * This class models actions (ban, kick, mute, warn, etc.) that have been
 * created by dashboard admins or review queue decisions and need to be
 * executed by the game server plugin.
 *
 * @author AI Moderator Team
 * @version 1.0.7
 */
public class PendingAction {

    @SerializedName("id")
    private long id;

    @SerializedName("action_type")
    private String actionType;

    @SerializedName("player_uuid")
    private String playerUuid;

    @SerializedName("player_name")
    private String playerName;

    @SerializedName("reason")
    private String reason;

    @SerializedName("duration")
    private String duration;

    @SerializedName("expires_at")
    private String expiresAt;

    @SerializedName("action_params")
    private Map<String, Object> actionParams;

    @SerializedName("priority")
    private int priority;

    @SerializedName("created_at")
    private String createdAt;

    @SerializedName("created_by")
    private String createdBy;

    /**
     * Default constructor for Gson deserialization.
     */
    public PendingAction() {
    }

    /**
     * Gets the unique action ID.
     *
     * @return Action ID
     */
    public long getId() {
        return id;
    }

    /**
     * Gets the action type.
     *
     * @return Action type (ban, unban, kick, mute, unmute, warn)
     */
    public String getActionType() {
        return actionType;
    }

    /**
     * Gets the player UUID.
     *
     * @return Player UUID
     */
    public String getPlayerUuid() {
        return playerUuid;
    }

    /**
     * Gets the player name.
     *
     * @return Player name
     */
    public String getPlayerName() {
        return playerName;
    }

    /**
     * Gets the action reason.
     *
     * @return Reason for this action
     */
    public String getReason() {
        return reason;
    }

    /**
     * Gets the action duration (for temporary actions).
     *
     * @return Duration string (e.g., "1h", "7d", "permanent") or null
     */
    public String getDuration() {
        return duration;
    }

    /**
     * Gets the expiration timestamp (ISO 8601 format).
     *
     * @return Expiration timestamp or null for permanent actions
     */
    public String getExpiresAt() {
        return expiresAt;
    }

    /**
     * Gets additional action parameters.
     *
     * @return Map of additional parameters (e.g., ban_type, ip_address)
     */
    public Map<String, Object> getActionParams() {
        return actionParams;
    }

    /**
     * Gets the action priority (1=highest, 10=lowest).
     *
     * @return Priority level
     */
    public int getPriority() {
        return priority;
    }

    /**
     * Gets the creation timestamp.
     *
     * @return ISO 8601 timestamp
     */
    public String getCreatedAt() {
        return createdAt;
    }

    /**
     * Gets the creator email/name.
     *
     * @return Email of admin who created this action
     */
    public String getCreatedBy() {
        return createdBy;
    }

    @Override
    public String toString() {
        return String.format(
            "PendingAction{id=%d, type='%s', player='%s', reason='%s', priority=%d}",
            id, actionType, playerName, reason, priority
        );
    }
}
