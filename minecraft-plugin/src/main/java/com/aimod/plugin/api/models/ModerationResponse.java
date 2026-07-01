package com.aimod.plugin.api.models;

import com.google.gson.annotations.SerializedName;

/**
 * Represents a moderation response received from the AI backend API.
 *
 * @author AI Moderator Team
 * @version 1.0.0-SNAPSHOT
 */
public class ModerationResponse {

    private String action;
    private int severity;
    private double confidence;
    private String reasoning;
    private String messageToPlayer;
    @SerializedName("should_cancel_message")
    private boolean cancelMessage;
    private Metadata metadata;

    /**
     * Creates a new ModerationResponse.
     */
    public ModerationResponse() {
        this.action = "none";
        this.severity = 0;
        this.confidence = 0.0;
        this.cancelMessage = false;
        this.metadata = new Metadata();
    }

    /**
     * Gets the moderation action to take.
     * Possible values: "none", "warn", "mute", "kick", "ban"
     *
     * @return The action
     */
    public String getAction() {
        return action;
    }

    /**
     * Sets the moderation action.
     *
     * @param action The action
     */
    public void setAction(String action) {
        this.action = action;
    }

    /**
     * Gets the severity level (0-10).
     *
     * @return The severity level
     */
    public int getSeverity() {
        return severity;
    }

    /**
     * Sets the severity level.
     *
     * @param severity The severity level (0-10)
     */
    public void setSeverity(int severity) {
        this.severity = severity;
    }

    /**
     * Gets the AI's confidence in this decision (0.0-1.0).
     *
     * @return The confidence score
     */
    public double getConfidence() {
        return confidence;
    }

    /**
     * Sets the confidence score.
     *
     * @param confidence The confidence score (0.0-1.0)
     */
    public void setConfidence(double confidence) {
        this.confidence = confidence;
    }

    /**
     * Gets the AI's reasoning for the decision.
     *
     * @return The reasoning text
     */
    public String getReasoning() {
        return reasoning;
    }

    /**
     * Sets the reasoning.
     *
     * @param reasoning The reasoning text
     */
    public void setReasoning(String reasoning) {
        this.reasoning = reasoning;
    }

    /**
     * Gets the message to send to the player.
     *
     * @return The message for the player
     */
    public String getMessageToPlayer() {
        return messageToPlayer;
    }

    /**
     * Sets the message to send to the player.
     *
     * @param messageToPlayer The message for the player
     */
    public void setMessageToPlayer(String messageToPlayer) {
        this.messageToPlayer = messageToPlayer;
    }

    /**
     * Checks if the original chat message should be cancelled.
     *
     * @return true if message should be cancelled
     */
    public boolean shouldCancelMessage() {
        return cancelMessage;
    }

    /**
     * Sets whether to cancel the original message.
     *
     * @param cancelMessage true to cancel the message
     */
    public void setCancelMessage(boolean cancelMessage) {
        this.cancelMessage = cancelMessage;
    }

    /**
     * Checks if this response requires any action.
     *
     * @return true if action is not "none"
     */
    public boolean requiresAction() {
        return !"none".equals(action);
    }

    /**
     * Gets the metadata for this response.
     *
     * @return The metadata
     */
    public Metadata getMetadata() {
        return metadata;
    }

    /**
     * Sets the metadata.
     *
     * @param metadata The metadata
     */
    public void setMetadata(Metadata metadata) {
        this.metadata = metadata;
    }

    @Override
    public String toString() {
        return "ModerationResponse{" +
                "action='" + action + '\'' +
                ", severity=" + severity +
                ", confidence=" + confidence +
                ", reasoning='" + reasoning + '\'' +
                ", messageToPlayer='" + messageToPlayer + '\'' +
                ", cancelMessage=" + cancelMessage +
                ", metadata=" + metadata +
                '}';
    }

    /**
     * Metadata about the moderation response.
     */
    public static class Metadata {
        private boolean filteredPreLlm;
        private long processingTimeMs;
        private double costUsd;

        /**
         * Creates new metadata.
         */
        public Metadata() {
            this.filteredPreLlm = false;
            this.processingTimeMs = 0;
            this.costUsd = 0.0;
        }

        /**
         * Checks if message was filtered by pre-filter (not sent to LLM).
         *
         * @return true if filtered pre-LLM
         */
        public boolean isFilteredPreLlm() {
            return filteredPreLlm;
        }

        /**
         * Sets whether message was filtered pre-LLM.
         *
         * @param filteredPreLlm true if filtered pre-LLM
         */
        public void setFilteredPreLlm(boolean filteredPreLlm) {
            this.filteredPreLlm = filteredPreLlm;
        }

        /**
         * Gets the processing time in milliseconds.
         *
         * @return Processing time in ms
         */
        public long getProcessingTimeMs() {
            return processingTimeMs;
        }

        /**
         * Sets the processing time.
         *
         * @param processingTimeMs Processing time in ms
         */
        public void setProcessingTimeMs(long processingTimeMs) {
            this.processingTimeMs = processingTimeMs;
        }

        /**
         * Gets the cost in USD.
         *
         * @return Cost in USD
         */
        public double getCostUsd() {
            return costUsd;
        }

        /**
         * Sets the cost in USD.
         *
         * @param costUsd Cost in USD
         */
        public void setCostUsd(double costUsd) {
            this.costUsd = costUsd;
        }

        @Override
        public String toString() {
            return "Metadata{" +
                    "filteredPreLlm=" + filteredPreLlm +
                    ", processingTimeMs=" + processingTimeMs +
                    ", costUsd=" + costUsd +
                    '}';
        }
    }
}
