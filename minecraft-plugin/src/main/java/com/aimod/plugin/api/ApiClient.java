package com.aimod.plugin.api;

import com.aimod.plugin.api.models.ModerationRequest;
import com.aimod.plugin.api.models.ModerationResponse;
import com.aimod.plugin.api.models.Player;
import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import okhttp3.*;
import org.json.JSONObject;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.concurrent.TimeUnit;
import java.util.logging.Logger;

/**
 * HTTP client for communicating with the AI Moderator backend API.
 * Uses OkHttp for HTTP requests and Gson for JSON serialization.
 * Includes response caching for improved performance.
 *
 * @author AI Moderator Team
 * @version 1.0.0-SNAPSHOT
 */
public class ApiClient {

    private final String apiKey;
    private final String baseUrl;
    private final OkHttpClient httpClient;
    private final Gson gson;
    private final Logger logger;

    // Response cache for performance optimization (LRU)
    private final Map<String, CachedResponse> responseCache;
    private final long cacheTtl;
    private final int cacheSize;

    // Retry configuration
    private final int retryAttempts;
    private final int retryDelayMs;

    private static final MediaType JSON = MediaType.get("application/json; charset=utf-8");

    /**
     * Creates a new ApiClient instance.
     *
     * @param apiKey The API key for authentication
     * @param baseUrl The base URL of the API (e.g., https://api.aimodbot.com)
     * @param timeoutSeconds Request timeout in seconds
     * @param logger Logger instance for logging
     */
    public ApiClient(String apiKey, String baseUrl, int timeoutSeconds, Logger logger) {
        this(apiKey, baseUrl, timeoutSeconds, logger, 100, 300000L, 3, 1000);
    }

    /**
     * Creates a new ApiClient instance with custom cache and retry settings.
     *
     * @param apiKey The API key for authentication
     * @param baseUrl The base URL of the API
     * @param timeoutSeconds Request timeout in seconds
     * @param logger Logger instance for logging
     * @param cacheSize Maximum number of cached responses
     * @param cacheTtl Cache time-to-live in milliseconds
     * @param retryAttempts Number of retry attempts for failed requests
     * @param retryDelayMs Base delay between retries in milliseconds
     */
    public ApiClient(String apiKey, String baseUrl, int timeoutSeconds, Logger logger,
                     int cacheSize, long cacheTtl, int retryAttempts, int retryDelayMs) {
        this.apiKey = apiKey;
        this.baseUrl = baseUrl.endsWith("/") ? baseUrl.substring(0, baseUrl.length() - 1) : baseUrl;
        this.logger = logger;
        this.cacheSize = cacheSize;
        this.cacheTtl = cacheTtl;
        this.retryAttempts = retryAttempts;
        this.retryDelayMs = retryDelayMs;

        // LRU cache using LinkedHashMap with access order
        final int maxSize = cacheSize;
        this.responseCache = new LinkedHashMap<String, CachedResponse>(cacheSize, 0.75f, true) {
            @Override
            protected boolean removeEldestEntry(Map.Entry<String, CachedResponse> eldest) {
                return size() > maxSize;
            }
        };

        this.gson = new GsonBuilder()
                .setPrettyPrinting()
                .create();

        // Configure HTTP client with optimized settings for performance
        this.httpClient = new OkHttpClient.Builder()
                .connectTimeout(timeoutSeconds, TimeUnit.SECONDS)
                .readTimeout(timeoutSeconds, TimeUnit.SECONDS)
                .writeTimeout(timeoutSeconds, TimeUnit.SECONDS)
                .retryOnConnectionFailure(true)
                // Week 3: Enhanced connection pooling for better performance
                .connectionPool(new ConnectionPool(10, 5, TimeUnit.MINUTES))
                .build();

        logger.info("ApiClient initialized with timeout: " + timeoutSeconds + "s, cache size: " + cacheSize +
                   ", retries: " + retryAttempts);
    }

    /**
     * Sends a message to the API for moderation (without server identifier).
     * For backwards compatibility only.
     *
     * @param playerName The name of the player who sent the message
     * @param playerUuid The UUID of the player
     * @param message The chat message to moderate
     * @return ModerationResponse from the API, or null if request failed
     */
    public ModerationResponse moderateMessage(String playerName, String playerUuid, String message) {
        return moderateMessage(playerName, playerUuid, message, null);
    }

    /**
     * Sends a message to the API for moderation with server identifier.
     *
     * @param playerName The name of the player who sent the message
     * @param playerUuid The UUID of the player
     * @param message The chat message to moderate
     * @param serverIdentifier Optional server identifier for multi-server users
     * @return ModerationResponse from the API, or null if request failed
     */
    public ModerationResponse moderateMessage(String playerName, String playerUuid, String message, String serverIdentifier) {
        Player player = new Player(playerUuid, playerName);
        logger.info("[DEBUG] Created Player object - UUID: " + playerUuid + ", Name: " + playerName);

        ModerationRequest request = new ModerationRequest(message, player, serverIdentifier);
        logger.info("[DEBUG] Created ModerationRequest - Message: " + message.substring(0, Math.min(50, message.length())));
        logger.info("[DEBUG] Request Player: " + (request.getPlayer() != null ? request.getPlayer().toString() : "NULL"));
        logger.info("[DEBUG] Request Timestamp: " + request.getTimestamp());
        logger.info("[DEBUG] Server Identifier: " + serverIdentifier);

        return moderate(request);
    }

    /**
     * Sends a moderation request to the API.
     * Includes response caching and retry logic with exponential backoff.
     *
     * @param request The moderation request object
     * @return ModerationResponse from the API, or null if request failed
     */
    public ModerationResponse moderate(ModerationRequest request) {
        // Generate cache key based on message content
        String cacheKey = generateCacheKey(request.getMessage());

        // Check cache first
        CachedResponse cached = getCachedResponse(cacheKey);
        if (cached != null) {
            logger.fine("Cache hit for message: " + request.getMessage().substring(0, Math.min(20, request.getMessage().length())));
            return cached.response;
        }

        String json = gson.toJson(request);
        logger.fine("[DEBUG] JSON being sent to API: " + json);

        RequestBody body = RequestBody.create(json, JSON);

        Request httpRequest = new Request.Builder()
                .url(baseUrl + "/v1/moderate")
                .addHeader("Authorization", "Bearer " + apiKey)
                .addHeader("Content-Type", "application/json")
                .addHeader("User-Agent", "AIModerator-Plugin/1.0.6")
                .post(body)
                .build();

        // Retry loop with exponential backoff
        Exception lastException = null;
        for (int attempt = 0; attempt <= retryAttempts; attempt++) {
            try {
                if (attempt > 0) {
                    // Exponential backoff: delay * 2^(attempt-1)
                    long delay = retryDelayMs * (1L << (attempt - 1));
                    logger.info("Retry attempt " + attempt + "/" + retryAttempts + " after " + delay + "ms");
                    Thread.sleep(delay);
                }

                try (Response response = httpClient.newCall(httpRequest).execute()) {
                    if (!response.isSuccessful()) {
                        // Special handling for 402 Payment Required (usage limit exceeded) - don't retry
                        if (response.code() == 402) {
                            handleUsageLimitExceeded(response);
                            return null;
                        }

                        // Don't retry on 4xx client errors (except 429)
                        if (response.code() >= 400 && response.code() < 500 && response.code() != 429) {
                            logger.warning("API request failed with status: " + response.code());
                            if (response.body() != null) {
                                logger.warning("Response body: " + response.body().string());
                            }
                            return null;
                        }

                        // Retry on 5xx server errors and 429 (rate limit)
                        logger.warning("API request failed with status: " + response.code() + ", will retry");
                        continue;
                    }

                    if (response.body() == null) {
                        logger.warning("API returned empty response body");
                        return null;
                    }

                    String responseBody = response.body().string();
                    ModerationResponse moderationResponse = gson.fromJson(responseBody, ModerationResponse.class);

                    // Cache the response
                    if (moderationResponse != null) {
                        synchronized (responseCache) {
                            cacheResponse(cacheKey, moderationResponse);
                        }
                    }

                    return moderationResponse;
                }

            } catch (IOException e) {
                lastException = e;
                logger.warning("API request attempt " + (attempt + 1) + " failed: " + e.getMessage());
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
                logger.warning("Retry interrupted");
                return null;
            } catch (Exception e) {
                logger.severe("Unexpected error during API request: " + e.getMessage());
                e.printStackTrace();
                return null;
            }
        }

        // All retries exhausted
        if (lastException != null) {
            logger.warning("All " + retryAttempts + " retry attempts failed: " + lastException.getMessage());
        }
        return null;
    }

    /**
     * Handles 402 Payment Required response (usage limit exceeded).
     */
    private void handleUsageLimitExceeded(Response response) {
        try {
            if (response.body() != null) {
                String errorBody = response.body().string();
                JSONObject errorJson = new JSONObject(errorBody);
                JSONObject detail = errorJson.optJSONObject("detail");

                if (detail != null) {
                    int messagesUsed = detail.optInt("messages_used", 0);
                    int messageLimit = detail.optInt("message_limit", 0);
                    String message = detail.optString("message", "Monthly message limit exceeded");

                    logger.warning("===========================================");
                    logger.warning("USAGE LIMIT EXCEEDED");
                    logger.warning(message);
                    logger.warning("Messages Used: " + messagesUsed + " / " + messageLimit);
                    logger.warning("Please upgrade your plan at: https://dashboard.wardian.gg/subscription");
                    logger.warning("Messages will not be processed until limit resets or plan is upgraded.");
                    logger.warning("===========================================");
                } else {
                    logger.warning("Monthly usage limit exceeded. Please upgrade your plan.");
                }
            }
        } catch (Exception e) {
            logger.warning("Monthly usage limit exceeded (error parsing details): " + e.getMessage());
        }
    }

    /**
     * Generates a cache key for a message using SHA-256.
     *
     * @param message The message to generate a key for
     * @return Cache key (SHA-256 hex string)
     */
    private String generateCacheKey(String message) {
        // Normalize message for caching (lowercase, trim)
        String normalized = message.toLowerCase().trim();
        try {
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            byte[] hash = digest.digest(normalized.getBytes(StandardCharsets.UTF_8));
            StringBuilder hexString = new StringBuilder();
            for (byte b : hash) {
                String hex = Integer.toHexString(0xff & b);
                if (hex.length() == 1) hexString.append('0');
                hexString.append(hex);
            }
            return hexString.toString();
        } catch (NoSuchAlgorithmException e) {
            // Fallback to normalized string if SHA-256 not available
            return normalized;
        }
    }

    /**
     * Gets a cached response if available and not expired.
     *
     * @param cacheKey Cache key
     * @return Cached response or null
     */
    private CachedResponse getCachedResponse(String cacheKey) {
        synchronized (responseCache) {
            CachedResponse cached = responseCache.get(cacheKey);
            if (cached != null) {
                long age = System.currentTimeMillis() - cached.timestamp;
                if (age < cacheTtl) {
                    return cached;
                } else {
                    // Expired, remove from cache
                    responseCache.remove(cacheKey);
                }
            }
            return null;
        }
    }

    /**
     * Caches a moderation response.
     * LRU eviction is handled automatically by the LinkedHashMap.
     *
     * @param cacheKey Cache key
     * @param response Response to cache
     */
    private void cacheResponse(String cacheKey, ModerationResponse response) {
        responseCache.put(cacheKey, new CachedResponse(response, System.currentTimeMillis()));
    }

    /**
     * Clears the response cache.
     */
    public void clearCache() {
        synchronized (responseCache) {
            responseCache.clear();
        }
        logger.info("Response cache cleared");
    }

    /**
     * Validates the API key by making a test request.
     * This is a simplified version for Week 1 - just checks if API is reachable.
     *
     * @return true if the API key appears valid
     */
    public boolean validate() {
        try {
            // For Week 1, we'll do a simple connectivity check
            // In production, there should be a dedicated validation endpoint
            logger.info("API key validation skipped for Week 1 MVP");
            return true;
        } catch (Exception e) {
            logger.warning("API validation failed: " + e.getMessage());
            return false;
        }
    }

    /**
     * Checks if a player is banned by querying the API.
     *
     * @param playerUuid The UUID of the player to check
     * @return JSONObject with ban information, or null if not banned or request failed
     */
    public JSONObject checkPlayerBan(String playerUuid) {
        try {
            Request httpRequest = new Request.Builder()
                    .url(baseUrl + "/api/players/" + playerUuid)
                    .addHeader("Authorization", "Bearer " + apiKey)
                    .addHeader("User-Agent", "AIModerator-Plugin/1.0.6")
                    .get()
                    .build();

            try (Response response = httpClient.newCall(httpRequest).execute()) {
                if (!response.isSuccessful()) {
                    logger.warning("Ban check request failed with status: " + response.code());
                    return null;
                }

                if (response.body() == null) {
                    logger.warning("Ban check returned empty response body");
                    return null;
                }

                String responseBody = response.body().string();
                JSONObject playerData = new JSONObject(responseBody);

                // Check if player is banned
                boolean isBanned = playerData.optBoolean("is_banned", false);

                if (isBanned) {
                    // Extract ban information
                    JSONObject activeBan = playerData.optJSONObject("active_ban");
                    if (activeBan != null) {
                        JSONObject banInfo = new JSONObject();
                        banInfo.put("is_banned", true);
                        banInfo.put("reason", activeBan.optString("reason", "No reason provided"));
                        banInfo.put("duration", activeBan.optString("duration", "Permanent"));
                        banInfo.put("expires_at", activeBan.optString("expires_at", null));
                        banInfo.put("banned_by", activeBan.optString("banned_by", "Server"));
                        return banInfo;
                    } else {
                        // Banned but no active_ban object (shouldn't happen, but handle gracefully)
                        JSONObject banInfo = new JSONObject();
                        banInfo.put("is_banned", true);
                        banInfo.put("reason", "You are banned from this server");
                        banInfo.put("duration", "Permanent");
                        return banInfo;
                    }
                }

                // Player is not banned
                return null;

            }

        } catch (IOException e) {
            logger.warning("Ban check request failed: " + e.getMessage());
            return null;
        } catch (Exception e) {
            logger.severe("Unexpected error during ban check: " + e.getMessage());
            e.printStackTrace();
            return null;
        }
    }

    /**
     * Polls the API for pending moderation actions.
     *
     * @param serverIdentifier Optional server identifier for multi-server setups
     * @param limit Maximum number of actions to retrieve (1-50)
     * @return PollActionsResponse with pending actions, or null if request failed
     */
    public com.aimod.plugin.api.models.PollActionsResponse pollPendingActions(String serverIdentifier, int limit) {
        try {
            // Build URL with query parameters
            String url = baseUrl + "/api/v1/actions/pending?limit=" + Math.min(Math.max(limit, 1), 50);

            Request.Builder requestBuilder = new Request.Builder()
                    .url(url)
                    .addHeader("X-API-Key", apiKey)
                    .addHeader("User-Agent", "AIModerator-Plugin/1.0.7")
                    .get();

            // Add server identifier if provided
            if (serverIdentifier != null && !serverIdentifier.isEmpty()) {
                requestBuilder.addHeader("X-Server-Identifier", serverIdentifier);
            }

            Request httpRequest = requestBuilder.build();

            try (Response response = httpClient.newCall(httpRequest).execute()) {
                if (!response.isSuccessful()) {
                    logger.warning("Action poll request failed with status: " + response.code());
                    if (response.body() != null) {
                        logger.warning("Response body: " + response.body().string());
                    }
                    return null;
                }

                if (response.body() == null) {
                    logger.warning("Action poll returned empty response body");
                    return null;
                }

                String responseBody = response.body().string();
                com.aimod.plugin.api.models.PollActionsResponse pollResponse =
                        gson.fromJson(responseBody, com.aimod.plugin.api.models.PollActionsResponse.class);

                if (pollResponse != null && pollResponse.getCount() > 0) {
                    logger.info("Polled " + pollResponse.getCount() + " pending actions");
                }

                return pollResponse;
            }

        } catch (IOException e) {
            logger.warning("Action poll request failed: " + e.getMessage());
            return null;
        } catch (Exception e) {
            logger.severe("Unexpected error during action poll: " + e.getMessage());
            e.printStackTrace();
            return null;
        }
    }

    /**
     * Acknowledges execution of a pending action.
     *
     * @param actionId The ID of the action to acknowledge
     * @param status "completed" or "failed"
     * @param executionTimeMs Execution time in milliseconds (optional)
     * @param errorMessage Error message if failed (optional)
     * @param errorCode Error code if failed (optional)
     * @param serverIdentifier Server that executed the action (optional)
     * @return true if acknowledgment was successful
     */
    public boolean acknowledgeAction(long actionId, String status, Integer executionTimeMs,
                                      String errorMessage, String errorCode, String serverIdentifier) {
        try {
            // Build request body
            JSONObject requestBody = new JSONObject();
            requestBody.put("status", status);

            if (executionTimeMs != null) {
                requestBody.put("execution_time_ms", executionTimeMs);
            }
            if (errorMessage != null) {
                requestBody.put("error_message", errorMessage);
            }
            if (errorCode != null) {
                requestBody.put("error_code", errorCode);
            }

            // Add execution context
            JSONObject executionContext = new JSONObject();
            executionContext.put("online_players", org.bukkit.Bukkit.getOnlinePlayers().size());
            executionContext.put("timestamp", System.currentTimeMillis());
            requestBody.put("execution_context", executionContext);

            RequestBody body = RequestBody.create(requestBody.toString(), JSON);

            Request.Builder requestBuilder = new Request.Builder()
                    .url(baseUrl + "/api/v1/actions/" + actionId + "/acknowledge")
                    .addHeader("X-API-Key", apiKey)
                    .addHeader("Content-Type", "application/json")
                    .addHeader("User-Agent", "AIModerator-Plugin/1.0.7")
                    .post(body);

            if (serverIdentifier != null && !serverIdentifier.isEmpty()) {
                requestBuilder.addHeader("X-Server-Identifier", serverIdentifier);
            }

            Request httpRequest = requestBuilder.build();

            try (Response response = httpClient.newCall(httpRequest).execute()) {
                if (!response.isSuccessful()) {
                    logger.warning("Action acknowledgment failed with status: " + response.code());
                    if (response.body() != null) {
                        logger.warning("Response body: " + response.body().string());
                    }
                    return false;
                }

                logger.info("Action " + actionId + " acknowledged as " + status);
                return true;
            }

        } catch (IOException e) {
            logger.warning("Action acknowledgment request failed: " + e.getMessage());
            return false;
        } catch (Exception e) {
            logger.severe("Unexpected error during action acknowledgment: " + e.getMessage());
            e.printStackTrace();
            return false;
        }
    }

    /**
     * Shuts down the HTTP client and releases all resources.
     * Should be called when the plugin is disabled.
     */
    public void shutdown() {
        try {
            httpClient.dispatcher().executorService().shutdown();
            httpClient.connectionPool().evictAll();

            // Give connections time to close
            if (httpClient.cache() != null) {
                httpClient.cache().close();
            }

            logger.info("HTTP client shutdown complete");
        } catch (Exception e) {
            logger.warning("Error during HTTP client shutdown: " + e.getMessage());
        }
    }

    /**
     * Gets the configured API base URL.
     *
     * @return The base URL
     */
    public String getBaseUrl() {
        return baseUrl;
    }

    /**
     * Checks if the client is configured (has a valid API key).
     *
     * @return true if API key is set
     */
    public boolean isConfigured() {
        return apiKey != null && !apiKey.isEmpty() && !"your_api_key_here".equals(apiKey);
    }

    /**
     * Gets cache statistics.
     *
     * @return Cache size
     */
    public int getCacheSize() {
        synchronized (responseCache) {
            return responseCache.size();
        }
    }

    /**
     * Gets the underlying OkHttpClient for sharing with other components.
     *
     * @return The OkHttpClient instance
     */
    public OkHttpClient getHttpClient() {
        return httpClient;
    }

    /**
     * Inner class for cached responses.
     */
    private static class CachedResponse {
        final ModerationResponse response;
        final long timestamp;

        CachedResponse(ModerationResponse response, long timestamp) {
            this.response = response;
            this.timestamp = timestamp;
        }
    }
}
