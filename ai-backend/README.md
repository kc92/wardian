# Wardian Backend

FastAPI backend for the Wardian platform - AI-powered game moderation.

## Overview

This is the backend API service for Wardian, providing AI-powered chat moderation for gaming communities. It provides RESTful endpoints for analyzing chat messages, managing manual reviews, and account management.

## Features

- **FastAPI Framework**: Modern, fast Python web framework
- **API Key Authentication**: Secure endpoint access with Bearer token authentication
- **Health Check**: Service status monitoring
- **Mock Moderation**: Simulated AI moderation responses for testing
- **Error Handling**: Structured error responses with proper HTTP status codes
- **CORS Support**: Cross-origin resource sharing for web clients
- **Type Safety**: Full type hints using Pydantic models
- **Testing**: Comprehensive test suite with pytest

## Project Structure

```
ai-backend/
├── src/
│   ├── __init__.py
│   ├── main.py                 # FastAPI application entry point
│   └── api/
│       ├── __init__.py
│       ├── models.py           # Pydantic models for request/response
│       ├── routes.py           # API endpoint handlers
│       ├── auth.py             # Authentication middleware
│       └── errors.py           # Error handling and custom exceptions
├── tests/
│   ├── __init__.py
│   ├── conftest.py             # Pytest fixtures
│   ├── test_health.py          # Health endpoint tests
│   ├── test_auth.py            # Authentication tests
│   └── test_moderate.py        # Moderation endpoint tests
├── pyproject.toml              # Project configuration and dependencies
├── requirements.txt            # Python dependencies
├── .env.example                # Environment variable template
└── README.md                   # This file
```

## Requirements

- Python 3.11 or higher
- pip (Python package manager)

## Installation

1. **Clone the repository** (if not already done):
   ```bash
   cd "C:\Users\kaine\Downloads\Coding Projects\AI Moderator\ai-backend"
   ```

2. **Create a virtual environment**:
   ```bash
   python -m venv venv
   ```

3. **Activate the virtual environment**:
   - Windows:
     ```bash
     venv\Scripts\activate
     ```
   - Linux/Mac:
     ```bash
     source venv/bin/activate
     ```

4. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

5. **Create environment file** (optional):
   ```bash
   cp .env.example .env
   ```

## Running the Application

### Development Server

Run the FastAPI application with auto-reload:

```bash
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

Or use the built-in runner:

```bash
python -m src.main
```

The API will be available at:
- **API**: http://localhost:8000
- **Interactive Docs**: http://localhost:8000/docs
- **Alternative Docs**: http://localhost:8000/redoc

### Production Server

For production deployment:

```bash
uvicorn src.main:app --host 0.0.0.0 --port 8000 --workers 4
```

## API Endpoints

### Health Check

**GET /health**

Check service status (no authentication required).

```bash
curl http://localhost:8000/health
```

Response:
```json
{
  "status": "healthy",
  "timestamp": "2025-10-24T15:00:00Z",
  "version": "0.1.0"
}
```

### Moderation

**POST /v1/moderate**

Analyze a chat message and receive moderation decision (requires authentication).

```bash
curl -X POST http://localhost:8000/v1/moderate \
  -H "Authorization: Bearer sk_test_abc123" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "test message",
    "player": {
      "uuid": "550e8400-e29b-41d4-a716-446655440000",
      "name": "testplayer",
      "time_on_server_minutes": 1440
    },
    "context": {
      "warnings_count": 0,
      "mutes_count": 0,
      "kicks_count": 0
    },
    "timestamp": "2025-10-24T15:00:00Z"
  }'
```

Response:
```json
{
  "action": "warn",
  "category": "toxicity",
  "severity": 7,
  "confidence": 0.85,
  "reasoning": "Message contains potentially toxic content...",
  "message_to_player": "Warning: Your message may violate server rules...",
  "should_cancel_message": true,
  "metadata": {
    "filtered_pre_llm": false,
    "llm_model": "mock-model-v1",
    "processing_time_ms": 150,
    "request_id": "req_abc123xyz"
  }
}
```

## Authentication

All protected endpoints require API key authentication using the Bearer scheme:

```
Authorization: Bearer sk_test_abc123
```

### Valid Test API Keys

For development and testing, the following API keys are valid:

- `sk_test_abc123` - Test key for customer 1 (starter tier)
- `sk_test_xyz789` - Test key for customer 2 (growth tier)
- `sk_live_demo123` - Demo key for customer 3 (starter tier)

## Testing

Run the complete test suite:

```bash
pytest
```

Run with verbose output:

```bash
pytest -v
```

Run specific test file:

```bash
pytest tests/test_health.py
```

Run with coverage:

```bash
pytest --cov=src --cov-report=html
```

### Test Coverage

The test suite includes:
- **test_health.py**: Health check endpoint tests (6 tests)
- **test_auth.py**: API key authentication tests (9 tests)
- **test_moderate.py**: Moderation endpoint tests (14 tests)

All tests should pass before deployment.

## API Documentation

Once the server is running, visit:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

These provide interactive documentation where you can test endpoints directly in your browser.

## Error Handling

The API returns structured error responses:

```json
{
  "error": {
    "code": "invalid_api_key",
    "message": "The provided API key is invalid or has been revoked",
    "type": "authentication_error",
    "request_id": "req_abc123xyz"
  }
}
```

### HTTP Status Codes

- **200 OK**: Successful request
- **400 Bad Request**: Invalid request format or parameters
- **401 Unauthorized**: Missing or invalid API key
- **403 Forbidden**: Valid auth but insufficient permissions
- **429 Too Many Requests**: Rate limit exceeded
- **500 Internal Server Error**: Server-side error

## Development

### Code Quality

Format code with Black:
```bash
black src/ tests/
```

Lint code with Ruff:
```bash
ruff check src/ tests/
```

Type check with mypy:
```bash
mypy src/
```

### Adding New Endpoints

1. Add Pydantic models to `src/api/models.py`
2. Add route handler to `src/api/routes.py`
3. Add tests to `tests/test_*.py`
4. Update this README

## Environment Variables

See `.env.example` for available configuration options:

- `API_HOST`: Host to bind to (default: 0.0.0.0)
- `API_PORT`: Port to listen on (default: 8000)
- `ENVIRONMENT`: Environment name (development/production)
- `LOG_LEVEL`: Logging level (DEBUG/INFO/WARNING/ERROR)
- `CORS_ORIGINS`: Allowed CORS origins (comma-separated)

## Week 1 Implementation Notes

This is the MVP implementation for Week 1. Current features:

- ✅ Project structure and dependencies
- ✅ FastAPI app with CORS and error handling
- ✅ Pydantic models for request/response validation
- ✅ Health check endpoint
- ✅ API key authentication middleware (mock)
- ✅ Mock moderation endpoint (random responses)
- ✅ Comprehensive test suite

### Mock Behavior

The moderation endpoint currently returns random responses:
- 60% chance: `action = "none"` (allow message)
- 30% chance: `action = "warn"` (warn player)
- 10% chance: `action = "mute"` (mute player)

This will be replaced with actual AI integration in Week 2.

## Next Steps (Week 2+)

- [ ] Integrate Anthropic Claude API for real AI moderation
- [ ] Add PostgreSQL database for logging and configuration
- [ ] Implement usage tracking and quotas
- [ ] Add rate limiting middleware
- [ ] Create logs endpoint for moderation history
- [ ] Add configuration management endpoints
- [ ] Implement webhook support

## Support

For questions or issues, please refer to the project documentation in `docs/specifications/`.

## License

MIT License - See LICENSE file for details.
