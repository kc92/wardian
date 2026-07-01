package com.aimod.plugin.metrics;

import com.aimod.plugin.AiModeratorPlugin;
import com.aimod.plugin.stats.StatsTracker;
import okhttp3.*;
import org.bukkit.scheduler.BukkitRunnable;
import com.google.gson.JsonObject;

import java.io.IOException;

/**
 * Periodically reports plugin metrics to the backend API.
 * Runs asynchronously to avoid blocking the server thread.
 *
 * @author AI Moderator Team
 * @version 1.0.0-SNAPSHOT
 */
public class MetricsReporter extends BukkitRunnable {

    private final AiModeratorPlugin plugin;
    private final OkHttpClient client;
    private final String apiUrl;
    private final String apiKey;

    /**
     * Creates a new MetricsReporter instance.
     *
     * @param plugin The plugin instance
     * @param httpClient Shared OkHttpClient from ApiClient for connection pooling
     */
    public MetricsReporter(AiModeratorPlugin plugin, OkHttpClient httpClient) {
        this.plugin = plugin;
        this.client = httpClient != null ? httpClient : new OkHttpClient();

        // Get API URL and replace /moderate endpoint with /metrics
        String baseUrl = plugin.getConfigManager().getApiUrl();
        if (baseUrl.endsWith("/moderate")) {
            this.apiUrl = baseUrl.replace("/moderate", "/metrics");
        } else if (baseUrl.endsWith("/v1/moderate")) {
            this.apiUrl = baseUrl.replace("/v1/moderate", "/v1/metrics");
        } else {
            // Assume base URL, append /v1/metrics
            this.apiUrl = baseUrl + "/v1/metrics";
        }

        this.apiKey = plugin.getConfigManager().getApiKey();
    }

    /**
     * Creates a new MetricsReporter instance with a new OkHttpClient.
     * Prefer using the constructor that accepts a shared OkHttpClient.
     *
     * @param plugin The plugin instance
     * @deprecated Use {@link #MetricsReporter(AiModeratorPlugin, OkHttpClient)} instead
     */
    @Deprecated
    public MetricsReporter(AiModeratorPlugin plugin) {
        this(plugin, null);
    }

    /**
     * Runs periodically to send metrics to the backend.
     */
    @Override
    public void run() {
        // Check if metrics are enabled
        if (!plugin.getConfigManager().isMetricsEnabled()) {
            return;
        }

        try {
            sendMetrics();
        } catch (Exception e) {
            plugin.getLogger().warning("Failed to send metrics: " + e.getMessage());
            if (plugin.getConfigManager().isDebugEnabled()) {
                e.printStackTrace();
            }
        }
    }

    /**
     * Sends metrics data to the backend API.
     *
     * @throws IOException if the request fails
     */
    @SuppressWarnings("unchecked")
    private void sendMetrics() throws IOException {
        StatsTracker stats = plugin.getStatsTracker();
        if (stats == null) {
            plugin.getLogger().warning("StatsTracker is null, cannot send metrics");
            return;
        }

        // Build metrics JSON payload
        JsonObject metrics = new JsonObject();
        metrics.addProperty("timestamp", System.currentTimeMillis());
        metrics.addProperty("plugin_version", plugin.getDescription().getVersion());
        metrics.addProperty("uptime_seconds", stats.getUptimeSeconds());
        metrics.addProperty("total_messages", stats.getTotalMessages());
        metrics.addProperty("filtered_pre_llm", stats.getFilteredPreLlm());
        metrics.addProperty("llm_calls", stats.getLlmCalls());
        metrics.addProperty("total_actions", stats.getActions());
        metrics.addProperty("warns", stats.getWarns());
        metrics.addProperty("mutes", stats.getMutes());
        metrics.addProperty("kicks", stats.getKicks());
        metrics.addProperty("bans", stats.getBans());

        // Create request body
        RequestBody body = RequestBody.create(
            MediaType.parse("application/json"),
            metrics.toString()
        );

        // Build HTTP request
        Request request = new Request.Builder()
            .url(apiUrl)
            .header("Authorization", "Bearer " + apiKey)
            .header("Content-Type", "application/json")
            .post(body)
            .build();

        // Execute request
        try (Response response = client.newCall(request).execute()) {
            if (response.isSuccessful()) {
                if (plugin.getConfigManager().isDebugEnabled()) {
                    plugin.getLogger().info("Metrics sent successfully to " + apiUrl);
                }
            } else {
                plugin.getLogger().warning("Metrics request failed with code: " + response.code());
                if (plugin.getConfigManager().isDebugEnabled() && response.body() != null) {
                    plugin.getLogger().warning("Response: " + response.body().string());
                }
            }
        }
    }

    /**
     * Cancels the metrics reporter task.
     * Should be called on plugin disable.
     */
    @Override
    public synchronized void cancel() throws IllegalStateException {
        super.cancel();
        plugin.getLogger().info("Metrics reporter stopped");
    }
}
