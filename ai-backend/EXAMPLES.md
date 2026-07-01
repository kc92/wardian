# API Usage Examples

This file contains example curl commands to test the AI Moderator API endpoints.

## Prerequisites

Make sure the server is running:
```bash
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

## Test Valid API Keys

For Week 1 testing, use one of these API keys:
- `sk_test_abc123`
- `sk_test_xyz789`
- `sk_live_demo123`

---

## 1. Health Check Endpoint

**No authentication required**

```bash
curl http://localhost:8000/health
```

Expected Response:
```json
{
  "status": "healthy",
  "timestamp": "2025-10-24T23:50:00Z",
  "version": "0.1.0"
}
```

---

## 2. Root Endpoint

**No authentication required**

```bash
curl http://localhost:8000/
```

Expected Response:
```json
{
  "name": "AI Moderator API",
  "version": "0.1.0",
  "status": "operational",
  "docs": "/docs",
  "endpoints": {
    "health": "/health",
    "moderation": "/v1/moderate"
  }
}
```

---

## 3. Moderation Endpoint - Minimal Request

**Requires authentication**

```bash
curl -X POST http://localhost:8000/v1/moderate \
  -H "Authorization: Bearer sk_test_abc123" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "hello everyone!",
    "player": {
      "uuid": "550e8400-e29b-41d4-a716-446655440000",
      "name": "steve123"
    },
    "timestamp": "2025-10-24T15:00:00Z"
  }'
```

Expected Response (mock - randomly varies):
```json
{
  "action": "none",
  "category": null,
  "severity": 2,
  "confidence": 0.95,
  "reasoning": "Message appears acceptable. No violations detected.",
  "message_to_player": null,
  "should_cancel_message": false,
  "metadata": {
    "filtered_pre_llm": false,
    "llm_model": "mock-model-v1",
    "processing_time_ms": 123,
    "request_id": "req_abc123xyz"
  }
}
```

---

## 4. Moderation Endpoint - Full Request with Context

**With all optional fields**

```bash
curl -X POST http://localhost:8000/v1/moderate \
  -H "Authorization: Bearer sk_test_abc123" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "this is a test message",
    "player": {
      "uuid": "550e8400-e29b-41d4-a716-446655440000",
      "name": "steve123",
      "time_on_server_minutes": 1440
    },
    "context": {
      "recent_messages": [
        {
          "message": "hey anyone wanna trade?",
          "timestamp": "2025-10-24T14:58:00Z"
        },
        {
          "message": "this game is so hard",
          "timestamp": "2025-10-24T14:59:00Z"
        }
      ],
      "violation_history": [
        {
          "type": "spam",
          "action": "warn",
          "timestamp": "2025-10-20T10:30:00Z"
        }
      ],
      "warnings_count": 1,
      "mutes_count": 0,
      "kicks_count": 0
    },
    "timestamp": "2025-10-24T15:00:00Z",
    "metadata": {
      "server_id": "minecraft-server-1",
      "server_version": "1.20.1"
    }
  }'
```

---

## 5. Error Examples

### Missing API Key

```bash
curl -X POST http://localhost:8000/v1/moderate \
  -H "Content-Type: application/json" \
  -d '{
    "message": "test",
    "player": {"uuid": "test-uuid", "name": "test"},
    "timestamp": "2025-10-24T15:00:00Z"
  }'
```

Expected Response (401):
```json
{
  "error": {
    "code": "missing_api_key",
    "message": "No API key provided. Include in Authorization header.",
    "type": "authentication_error",
    "request_id": "req_xyz789abc"
  }
}
```

### Invalid API Key

```bash
curl -X POST http://localhost:8000/v1/moderate \
  -H "Authorization: Bearer sk_invalid_key" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "test",
    "player": {"uuid": "test-uuid", "name": "test"},
    "timestamp": "2025-10-24T15:00:00Z"
  }'
```

Expected Response (401):
```json
{
  "error": {
    "code": "invalid_api_key",
    "message": "The provided API key is invalid or has been revoked",
    "type": "authentication_error",
    "request_id": "req_xyz789abc"
  }
}
```

### Missing Required Field

```bash
curl -X POST http://localhost:8000/v1/moderate \
  -H "Authorization: Bearer sk_test_abc123" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "test message",
    "timestamp": "2025-10-24T15:00:00Z"
  }'
```

Expected Response (400):
```json
{
  "error": {
    "code": "invalid_request",
    "message": "Invalid request: Field required",
    "type": "validation_error",
    "param": "player",
    "request_id": "req_xyz789abc"
  }
}
```

### Message Too Long

```bash
curl -X POST http://localhost:8000/v1/moderate \
  -H "Authorization: Bearer sk_test_abc123" \
  -H "Content-Type: application/json" \
  -d "{
    \"message\": \"$(python -c 'print("x" * 501)')\",
    \"player\": {\"uuid\": \"550e8400-e29b-41d4-a716-446655440000\", \"name\": \"test\"},
    \"timestamp\": \"2025-10-24T15:00:00Z\"
  }"
```

Expected Response (400):
```json
{
  "error": {
    "code": "invalid_request",
    "message": "Invalid request: String should have at most 500 characters",
    "type": "validation_error",
    "param": "message",
    "request_id": "req_xyz789abc"
  }
}
```

---

## 6. Testing Different Mock Responses

Since the moderation endpoint returns random responses, run it multiple times to see different actions:

```bash
for i in {1..10}; do
  echo "Request $i:"
  curl -s -X POST http://localhost:8000/v1/moderate \
    -H "Authorization: Bearer sk_test_abc123" \
    -H "Content-Type: application/json" \
    -d '{
      "message": "test message",
      "player": {"uuid": "550e8400-e29b-41d4-a716-446655440000", "name": "test"},
      "timestamp": "2025-10-24T15:00:00Z"
    }' | jq '.action, .severity, .confidence'
  echo "---"
done
```

You should see a mix of:
- `"none"` (60% probability)
- `"warn"` (30% probability)
- `"mute"` (10% probability)

---

## 7. Windows PowerShell Examples

If using PowerShell on Windows:

### Health Check
```powershell
Invoke-RestMethod -Uri "http://localhost:8000/health" -Method Get
```

### Moderation Request
```powershell
$headers = @{
    "Authorization" = "Bearer sk_test_abc123"
    "Content-Type" = "application/json"
}

$body = @{
    message = "test message"
    player = @{
        uuid = "550e8400-e29b-41d4-a716-446655440000"
        name = "testplayer"
    }
    timestamp = "2025-10-24T15:00:00Z"
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://localhost:8000/v1/moderate" -Method Post -Headers $headers -Body $body
```

---

## 8. Interactive API Documentation

Open your browser and visit:

- **Swagger UI**: http://localhost:8000/docs
  - Interactive interface to test all endpoints
  - Click "Authorize" and enter: `sk_test_abc123`
  - Try out the endpoints directly in the browser

- **ReDoc**: http://localhost:8000/redoc
  - Alternative documentation view
  - Better for reading API specifications

---

## Notes

- All timestamps should be in ISO 8601 format with 'Z' suffix (UTC)
- The mock moderation endpoint returns random actions for testing
- Request IDs are unique for each request and useful for debugging
- Processing times are simulated (50-200ms added to actual processing time)
