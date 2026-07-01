package com.aimod.plugin.websocket;

import com.aimod.plugin.AiModeratorPlugin;
import com.aimod.plugin.actions.ActionExecutor;
import okhttp3.*;
import org.json.JSONObject;

import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.logging.Logger;

/**
 * WebSocket client for real-time action execution from the Wardian dashboard.
 *
 * Connects to the backend WebSocket endpoint to receive instant moderation
 * actions (ban, kick, mute, warn) without polling delay.
 *
 * Features:
 * - Automatic reconnection with exponential backoff
 * - Heartbeat to keep connection alive
 * - Action acknowledgment for reliable delivery
 * - Graceful fallback to polling if WebSocket unavailable
 */
public class WebSocketClient extends WebSocketListener {

    private final AiModeratorPlugin plugin;
    private final ActionExecutor actionExecutor;
    private final Logger logger;
    private final String apiKey;
    private final String serverIdentifier;
    private final String wsUrl;

    private OkHttpClient httpClient;
    private WebSocket webSocket;
    private final AtomicBoolean connected = new AtomicBoolean(false);
    private final AtomicBoolean shouldReconnect = new AtomicBoolean(true);
    private final AtomicInteger reconnectAttempts = new AtomicInteger(0);

    // Reconnection settings
    private static final int MAX_RECONNECT_ATTEMPTS = 10;
    private static final long INITIAL_RECONNECT_DELAY_MS = 1000;  // 1 second
    private static final long MAX_RECONNECT_DELAY_MS = 60000;     // 1 minute

    // Heartbeat settings
    private static final long HEARTBEAT_INTERVAL_MS = 30000;  // 30 seconds
    private int heartbeatTaskId = -1;

    /**
     * Creates a new WebSocket client.
     *
     * @param plugin The main plugin instance
     * @param actionExecutor The action executor for handling received actions
     * @param apiKey The API key for authentication
     * @param serverIdentifier The server identifier for routing
     * @param apiUrl The base API URL (will be converted to WebSocket URL)
     */
    public WebSocketClient(AiModeratorPlugin plugin, ActionExecutor actionExecutor,
                          String apiKey, String serverIdentifier, String apiUrl) {
        this.plugin = plugin;
        this.actionExecutor = actionExecutor;
        this.logger = plugin.getLogger();
        this.apiKey = apiKey;
        this.serverIdentifier = serverIdentifier;

        // Convert HTTP URL to WebSocket URL
        this.wsUrl = buildWebSocketUrl(apiUrl);

        // Create HTTP client with WebSocket support
        this.httpClient = new OkHttpClient.Builder()
                .connectTimeout(30, TimeUnit.SECONDS)
                .readTimeout(0, TimeUnit.MILLISECONDS)  // No timeout for WebSocket
                .writeTimeout(30, TimeUnit.SECONDS)
                .pingInterval(30, TimeUnit.SECONDS)     // OkHttp level ping
                .build();
    }

    /**
     * Converts the API URL to a WebSocket URL.
     */
    private String buildWebSocketUrl(String apiUrl) {
        String wsBase = apiUrl
                .replace("https://", "wss://")
                .replace("http://", "ws://");

        if (wsBase.endsWith("/")) {
            wsBase = wsBase.substring(0, wsBase.length() - 1);
        }

        return wsBase + "/ws/plugin/" + serverIdentifier + "?api_key=" + apiKey;
    }

    /**
     * Connects to the WebSocket server.
     */
    public void connect() {
        if (connected.get()) {
            logger.info("[WebSocket] Already connected");
            return;
        }

        shouldReconnect.set(true);
        reconnectAttempts.set(0);
        doConnect();
    }

    /**
     * Internal connect implementation.
     */
    private void doConnect() {
        logger.info("[WebSocket] Connecting to " + wsUrl.replaceAll("api_key=[^&]+", "api_key=***"));

        Request request = new Request.Builder()
                .url(wsUrl)
                .addHeader("User-Agent", "Wardian-Plugin/1.0.6")
                .build();

        webSocket = httpClient.newWebSocket(request, this);
    }

    /**
     * Disconnects from the WebSocket server.
     */
    public void disconnect() {
        shouldReconnect.set(false);
        connected.set(false);

        // Stop heartbeat task
        stopHeartbeat();

        if (webSocket != null) {
            webSocket.close(1000, "Plugin shutdown");
            webSocket = null;
        }

        logger.info("[WebSocket] Disconnected");
    }

    /**
     * Checks if the WebSocket is connected.
     */
    public boolean isConnected() {
        return connected.get();
    }

    // ========================================================================
    // WebSocketListener Callbacks
    // ========================================================================

    @Override
    public void onOpen(WebSocket webSocket, Response response) {
        connected.set(true);
        reconnectAttempts.set(0);
        logger.info("[WebSocket] Connected successfully");

        // Start heartbeat
        startHeartbeat();

        // Send initial identification
        JSONObject identify = new JSONObject();
        identify.put("type", "identify");
        identify.put("server_identifier", serverIdentifier);
        identify.put("plugin_version", "1.0.6");
        identify.put("game_type", "minecraft");
        webSocket.send(identify.toString());
    }

    @Override
    public void onMessage(WebSocket webSocket, String text) {
        try {
            JSONObject message = new JSONObject(text);
            String type = message.optString("type", "");

            switch (type) {
                case "execute_action":
                    handleExecuteAction(message);
                    break;

                case "pong":
                    // Heartbeat response received
                    if (plugin.getConfigManager().isDebugEnabled()) {
                        logger.info("[WebSocket] Heartbeat acknowledged");
                    }
                    break;

                case "welcome":
                    logger.info("[WebSocket] Server acknowledged connection");
                    break;

                case "error":
                    logger.warning("[WebSocket] Server error: " + message.optString("message", "Unknown"));
                    break;

                default:
                    if (plugin.getConfigManager().isDebugEnabled()) {
                        logger.info("[WebSocket] Unknown message type: " + type);
                    }
            }

        } catch (Exception e) {
            logger.warning("[WebSocket] Error parsing message: " + e.getMessage());
        }
    }

    @Override
    public void onClosing(WebSocket webSocket, int code, String reason) {
        connected.set(false);
        logger.info("[WebSocket] Connection closing: " + code + " - " + reason);
    }

    @Override
    public void onClosed(WebSocket webSocket, int code, String reason) {
        connected.set(false);
        stopHeartbeat();
        logger.info("[WebSocket] Connection closed: " + code + " - " + reason);

        // Attempt reconnection if appropriate
        if (shouldReconnect.get() && code != 1000) {
            scheduleReconnect();
        }
    }

    @Override
    public void onFailure(WebSocket webSocket, Throwable t, Response response) {
        connected.set(false);
        stopHeartbeat();

        String errorMsg = t.getMessage();
        if (response != null) {
            errorMsg += " (HTTP " + response.code() + ")";
        }
        logger.warning("[WebSocket] Connection failed: " + errorMsg);

        // Attempt reconnection
        if (shouldReconnect.get()) {
            scheduleReconnect();
        }
    }

    // ========================================================================
    // Action Handling
    // ========================================================================

    /**
     * Handles an execute_action message from the server.
     */
    private void handleExecuteAction(JSONObject message) {
        int actionId = message.optInt("action_id", -1);
        String actionType = message.optString("action_type", "");
        String playerUuid = message.optString("player_uuid", "");
        String playerName = message.optString("player_name", "");
        String reason = message.optString("reason", "No reason provided");
        String duration = message.optString("duration", null);
        String expiresAt = message.optString("expires_at", null);

        logger.info("[WebSocket] Received action: " + actionType + " for " + playerName + " (" + playerUuid + ")");

        // Execute action on main thread
        plugin.getServer().getScheduler().runTask(plugin, () -> {
            boolean success = false;
            String resultMessage = "";

            try {
                switch (actionType.toLowerCase()) {
                    case "ban":
                        success = actionExecutor.executeBan(playerUuid, playerName, reason, duration, expiresAt);
                        resultMessage = success ? "Player banned" : "Failed to ban player";
                        break;

                    case "kick":
                        success = actionExecutor.executeKick(playerUuid, playerName, reason);
                        resultMessage = success ? "Player kicked" : "Failed to kick player (player may be offline)";
                        break;

                    case "mute":
                        success = actionExecutor.executeMute(playerUuid, playerName, reason, duration, expiresAt);
                        resultMessage = success ? "Player muted" : "Failed to mute player";
                        break;

                    case "warn":
                        success = actionExecutor.executeWarn(playerUuid, playerName, reason);
                        resultMessage = success ? "Player warned" : "Failed to warn player (player may be offline)";
                        break;

                    case "unmute":
                        success = actionExecutor.executeUnmute(playerUuid, playerName);
                        resultMessage = success ? "Player unmuted" : "Failed to unmute player";
                        break;

                    case "unban":
                        success = actionExecutor.executeUnban(playerUuid, playerName);
                        resultMessage = success ? "Player unbanned" : "Failed to unban player";
                        break;

                    default:
                        logger.warning("[WebSocket] Unknown action type: " + actionType);
                        resultMessage = "Unknown action type: " + actionType;
                }

                // Send acknowledgment
                sendActionAck(actionId, success ? "completed" : "failed", resultMessage);

            } catch (Exception e) {
                logger.severe("[WebSocket] Error executing action: " + e.getMessage());
                sendActionAck(actionId, "failed", "Exception: " + e.getMessage());
            }
        });
    }

    /**
     * Sends an action acknowledgment back to the server.
     */
    private void sendActionAck(int actionId, String status, String message) {
        if (!connected.get() || webSocket == null) {
            return;
        }

        JSONObject ack = new JSONObject();
        ack.put("type", "action_ack");
        ack.put("action_id", actionId);
        ack.put("status", status);
        ack.put("message", message);
        ack.put("server_identifier", serverIdentifier);

        webSocket.send(ack.toString());

        if (plugin.getConfigManager().isDebugEnabled()) {
            logger.info("[WebSocket] Sent action ack: " + actionId + " -> " + status);
        }
    }

    // ========================================================================
    // Heartbeat
    // ========================================================================

    /**
     * Starts the heartbeat task.
     */
    private void startHeartbeat() {
        stopHeartbeat();

        heartbeatTaskId = plugin.getServer().getScheduler().runTaskTimerAsynchronously(plugin, () -> {
            if (connected.get() && webSocket != null) {
                JSONObject ping = new JSONObject();
                ping.put("type", "ping");
                ping.put("server_identifier", serverIdentifier);
                webSocket.send(ping.toString());
            }
        }, 600L, 600L).getTaskId();  // 30 seconds in ticks
    }

    /**
     * Stops the heartbeat task.
     */
    private void stopHeartbeat() {
        if (heartbeatTaskId != -1) {
            plugin.getServer().getScheduler().cancelTask(heartbeatTaskId);
            heartbeatTaskId = -1;
        }
    }

    // ========================================================================
    // Reconnection
    // ========================================================================

    /**
     * Schedules a reconnection attempt with exponential backoff.
     */
    private void scheduleReconnect() {
        int attempts = reconnectAttempts.incrementAndGet();

        if (attempts > MAX_RECONNECT_ATTEMPTS) {
            logger.warning("[WebSocket] Max reconnection attempts reached. WebSocket disabled.");
            logger.warning("[WebSocket] Plugin will continue using HTTP polling for actions.");
            shouldReconnect.set(false);
            return;
        }

        // Calculate delay with exponential backoff
        long delay = Math.min(
                INITIAL_RECONNECT_DELAY_MS * (long) Math.pow(2, attempts - 1),
                MAX_RECONNECT_DELAY_MS
        );

        logger.info("[WebSocket] Reconnecting in " + (delay / 1000) + " seconds (attempt " + attempts + "/" + MAX_RECONNECT_ATTEMPTS + ")");

        // Schedule reconnection on Bukkit async thread
        plugin.getServer().getScheduler().runTaskLaterAsynchronously(plugin, this::doConnect, delay / 50);  // Convert ms to ticks
    }

    /**
     * Shuts down the WebSocket client and releases resources.
     */
    public void shutdown() {
        disconnect();

        if (httpClient != null) {
            httpClient.dispatcher().executorService().shutdown();
            httpClient.connectionPool().evictAll();
        }
    }
}
