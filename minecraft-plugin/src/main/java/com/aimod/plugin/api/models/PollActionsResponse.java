package com.aimod.plugin.api.models;

import com.google.gson.annotations.SerializedName;
import java.util.List;
import java.util.Map;

/**
 * Response from the action polling endpoint.
 *
 * Contains a list of pending actions to execute along with
 * server information and count.
 *
 * @author AI Moderator Team
 * @version 1.0.7
 */
public class PollActionsResponse {

    @SerializedName("success")
    private boolean success;

    @SerializedName("actions")
    private List<PendingAction> actions;

    @SerializedName("count")
    private int count;

    @SerializedName("server_info")
    private Map<String, Object> serverInfo;

    /**
     * Default constructor for Gson deserialization.
     */
    public PollActionsResponse() {
    }

    /**
     * Checks if the poll was successful.
     *
     * @return true if successful
     */
    public boolean isSuccess() {
        return success;
    }

    /**
     * Gets the list of pending actions.
     *
     * @return List of actions to execute
     */
    public List<PendingAction> getActions() {
        return actions;
    }

    /**
     * Gets the count of actions returned.
     *
     * @return Number of actions
     */
    public int getCount() {
        return count;
    }

    /**
     * Gets server information from the response.
     *
     * @return Server metadata
     */
    public Map<String, Object> getServerInfo() {
        return serverInfo;
    }

    @Override
    public String toString() {
        return String.format(
            "PollActionsResponse{success=%s, count=%d, actions=%s}",
            success, count, actions != null ? actions.size() : 0
        );
    }
}
