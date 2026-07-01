package com.aimod.plugin.api;

import com.aimod.plugin.api.models.ModerationRequest;
import com.aimod.plugin.api.models.ModerationResponse;
import okhttp3.mockwebserver.MockResponse;
import okhttp3.mockwebserver.MockWebServer;
import okhttp3.mockwebserver.RecordedRequest;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.io.IOException;
import java.util.logging.Logger;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Unit tests for ApiClient.
 * Uses MockWebServer to test HTTP client behavior.
 *
 * @author AI Moderator Team
 * @version 1.0.0-SNAPSHOT
 */
public class ApiClientTest {

    private MockWebServer mockServer;
    private ApiClient apiClient;
    private Logger testLogger;

    @BeforeEach
    public void setUp() throws IOException {
        // Start mock web server
        mockServer = new MockWebServer();
        mockServer.start();

        // Create test logger
        testLogger = Logger.getLogger("ApiClientTest");

        // Create API client pointing to mock server
        String baseUrl = mockServer.url("/").toString();
        apiClient = new ApiClient("test_api_key", baseUrl, 2, testLogger);
    }

    @AfterEach
    public void tearDown() throws IOException {
        // Shutdown mock server and API client
        apiClient.shutdown();
        mockServer.shutdown();
    }

    /**
     * Tests successful moderation request with "none" action.
     */
    @Test
    public void testModerateMessage_NoAction() throws InterruptedException {
        // Prepare mock response
        String mockResponseBody = "{"
                + "\"action\":\"none\","
                + "\"severity\":0,"
                + "\"confidence\":0.95,"
                + "\"reasoning\":\"Message is appropriate\","
                + "\"messageToPlayer\":\"\","
                + "\"cancelMessage\":false"
                + "}";

        mockServer.enqueue(new MockResponse()
                .setResponseCode(200)
                .setBody(mockResponseBody)
                .addHeader("Content-Type", "application/json"));

        // Make request
        ModerationResponse response = apiClient.moderateMessage(
                "TestPlayer",
                "uuid-1234",
                "Hello world"
        );

        // Verify response
        assertNotNull(response);
        assertEquals("none", response.getAction());
        assertEquals(0, response.getSeverity());
        assertEquals(0.95, response.getConfidence(), 0.01);
        assertFalse(response.requiresAction());
        assertFalse(response.shouldCancelMessage());

        // Verify request
        RecordedRequest request = mockServer.takeRequest();
        assertEquals("/v1/moderate", request.getPath());
        assertEquals("POST", request.getMethod());
        assertTrue(request.getHeader("Authorization").contains("test_api_key"));
        assertTrue(request.getHeader("Content-Type").contains("application/json"));
    }

    /**
     * Tests moderation request with "warn" action.
     */
    @Test
    public void testModerateMessage_WarnAction() throws InterruptedException {
        // Prepare mock response
        String mockResponseBody = "{"
                + "\"action\":\"warn\","
                + "\"severity\":3,"
                + "\"confidence\":0.85,"
                + "\"reasoning\":\"Mild profanity detected\","
                + "\"messageToPlayer\":\"Please watch your language\","
                + "\"cancelMessage\":true"
                + "}";

        mockServer.enqueue(new MockResponse()
                .setResponseCode(200)
                .setBody(mockResponseBody)
                .addHeader("Content-Type", "application/json"));

        // Make request
        ModerationResponse response = apiClient.moderateMessage(
                "TestPlayer",
                "uuid-1234",
                "What the heck"
        );

        // Verify response
        assertNotNull(response);
        assertEquals("warn", response.getAction());
        assertEquals(3, response.getSeverity());
        assertEquals(0.85, response.getConfidence(), 0.01);
        assertEquals("Mild profanity detected", response.getReasoning());
        assertEquals("Please watch your language", response.getMessageToPlayer());
        assertTrue(response.requiresAction());
        assertTrue(response.shouldCancelMessage());
    }

    /**
     * Tests handling of API error response.
     */
    @Test
    public void testModerateMessage_ApiError() {
        // Enqueue error response
        mockServer.enqueue(new MockResponse()
                .setResponseCode(500)
                .setBody("Internal Server Error"));

        // Make request
        ModerationResponse response = apiClient.moderateMessage(
                "TestPlayer",
                "uuid-1234",
                "Test message"
        );

        // Should return null on error
        assertNull(response);
    }

    /**
     * Tests handling of network timeout.
     */
    @Test
    public void testModerateMessage_Timeout() {
        // Enqueue response with delay longer than timeout
        mockServer.enqueue(new MockResponse()
                .setResponseCode(200)
                .setBody("{\"action\":\"none\"}")
                .setBodyDelay(5, java.util.concurrent.TimeUnit.SECONDS));

        // Make request (should timeout after 2 seconds)
        ModerationResponse response = apiClient.moderateMessage(
                "TestPlayer",
                "uuid-1234",
                "Test message"
        );

        // Should return null on timeout
        assertNull(response);
    }

    /**
     * Tests request body contains correct data.
     */
    @Test
    public void testModerateMessage_RequestBody() throws InterruptedException {
        // Enqueue success response
        mockServer.enqueue(new MockResponse()
                .setResponseCode(200)
                .setBody("{\"action\":\"none\",\"severity\":0,\"confidence\":0.9,\"cancelMessage\":false}"));

        // Make request
        apiClient.moderateMessage("TestPlayer", "uuid-1234", "Hello");

        // Verify request body
        RecordedRequest request = mockServer.takeRequest();
        String requestBody = request.getBody().readUtf8();

        assertTrue(requestBody.contains("\"message\":\"Hello\""));
        assertTrue(requestBody.contains("\"playerName\":\"TestPlayer\""));
        assertTrue(requestBody.contains("\"playerUuid\":\"uuid-1234\""));
        assertTrue(requestBody.contains("\"timestamp\""));
    }

    /**
     * Tests API client configuration.
     */
    @Test
    public void testApiClientConfiguration() {
        assertEquals(mockServer.url("/").toString().replaceAll("/$", ""), apiClient.getBaseUrl());
        assertTrue(apiClient.isConfigured());
    }

    /**
     * Tests unconfigured API client detection.
     */
    @Test
    public void testApiClient_Unconfigured() {
        ApiClient unconfigured = new ApiClient("", mockServer.url("/").toString(), 2, testLogger);
        assertFalse(unconfigured.isConfigured());

        ApiClient placeholder = new ApiClient("your_api_key_here", mockServer.url("/").toString(), 2, testLogger);
        assertFalse(placeholder.isConfigured());

        unconfigured.shutdown();
        placeholder.shutdown();
    }

    /**
     * Tests handling of malformed JSON response.
     */
    @Test
    public void testModerateMessage_MalformedJson() {
        // Enqueue invalid JSON
        mockServer.enqueue(new MockResponse()
                .setResponseCode(200)
                .setBody("{ invalid json }"));

        // Make request
        ModerationResponse response = apiClient.moderateMessage(
                "TestPlayer",
                "uuid-1234",
                "Test"
        );

        // Should handle gracefully
        assertNull(response);
    }
}
