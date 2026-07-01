"""Pydantic models for API request/response validation."""

from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, UUID4


# Player models
class Player(BaseModel):
    """Player information."""

    uuid: str = Field(..., description="Player's unique identifier")
    name: str = Field(..., description="Player's display name")
    time_on_server_minutes: Optional[int] = Field(
        None, description="Minutes player has been on server"
    )


class RecentMessage(BaseModel):
    """Recent message from player."""

    message: str = Field(..., description="The chat message")
    timestamp: str = Field(..., description="When message was sent (ISO 8601)")


class ViolationHistory(BaseModel):
    """Past violation record."""

    type: str = Field(..., description="Type of violation")
    action: str = Field(..., description="Action taken")
    timestamp: str = Field(..., description="When violation occurred (ISO 8601)")


class ModerationContext(BaseModel):
    """Context information for moderation decision."""

    recent_messages: Optional[List[RecentMessage]] = Field(
        None, description="Last 5-10 messages from player"
    )
    violation_history: Optional[List[ViolationHistory]] = Field(
        None, description="Past violations (last 30 days)"
    )
    warnings_count: Optional[int] = Field(0, description="Total warnings received")
    mutes_count: Optional[int] = Field(0, description="Total mutes received")
    kicks_count: Optional[int] = Field(0, description="Total kicks received")


# Request models
class ModerationRequest(BaseModel):
    """Request to moderate a chat message."""

    message: str = Field(..., max_length=500, description="The chat message to analyze")
    player: Player = Field(..., description="Player information")
    context: Optional[ModerationContext] = Field(
        None, description="Context for moderation decision"
    )
    timestamp: str = Field(..., description="When message was sent (ISO 8601)")
    server_identifier: Optional[str] = Field(
        None, max_length=255, description="Optional server identifier from plugin/mod (for multi-server users)"
    )
    metadata: Optional[Dict[str, Any]] = Field(
        None, description="Additional metadata"
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "message": "you're such a noob kys",
                    "player": {
                        "uuid": "550e8400-e29b-41d4-a716-446655440000",
                        "name": "steve123",
                        "time_on_server_minutes": 1440
                    },
                    "context": {
                        "warnings_count": 1,
                        "mutes_count": 0,
                        "kicks_count": 0
                    },
                    "timestamp": "2025-10-24T15:00:00Z"
                }
            ]
        }
    }


# Response models
class ModerationMetadata(BaseModel):
    """Metadata about the moderation process."""

    filtered_pre_llm: bool = Field(..., description="Whether message was filtered before LLM")
    llm_model: Optional[str] = Field(None, description="LLM model used")
    processing_time_ms: int = Field(..., description="Processing time in milliseconds")
    request_id: str = Field(..., description="Unique request identifier")


class ModerationResponse(BaseModel):
    """Response from moderation endpoint."""

    action: str = Field(
        ...,
        description="Action to take: none, warn, mute, kick, ban"
    )
    category: Optional[str] = Field(None, description="Violation category or null")
    severity: int = Field(..., ge=1, le=10, description="Severity scale 1-10")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score 0.0-1.0")
    reasoning: str = Field(..., description="Human-readable explanation")
    message_to_player: Optional[str] = Field(
        None, description="Formatted message to send to player"
    )
    should_cancel_message: bool = Field(
        ..., description="Whether to block the message from chat"
    )
    metadata: ModerationMetadata = Field(..., description="Processing metadata")

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "action": "warn",
                    "category": "harassment_self_harm",
                    "severity": 9,
                    "confidence": 0.95,
                    "reasoning": "Message contains 'kys' which violates rules...",
                    "message_to_player": "Warning: Encouraging self-harm violates server rules.",
                    "should_cancel_message": True,
                    "metadata": {
                        "filtered_pre_llm": False,
                        "llm_model": "claude-3-5-haiku-20241022",
                        "processing_time_ms": 847,
                        "request_id": "req_abc123xyz"
                    }
                }
            ]
        }
    }


# Health check models
class HealthResponse(BaseModel):
    """Health check response."""

    status: str = Field(..., description="Service status")
    timestamp: str = Field(..., description="Current timestamp (ISO 8601)")
    version: str = Field(..., description="API version")


# Error models
class ErrorDetail(BaseModel):
    """Error detail information."""

    code: str = Field(..., description="Error code")
    message: str = Field(..., description="Human-readable error message")
    type: str = Field(..., description="Error type")
    param: Optional[str] = Field(None, description="Parameter that caused the error")
    request_id: Optional[str] = Field(None, description="Request ID for tracking")


class ErrorResponse(BaseModel):
    """Error response wrapper."""

    error: ErrorDetail = Field(..., description="Error details")

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "error": {
                        "code": "invalid_request",
                        "message": "Missing required field: player.uuid",
                        "type": "validation_error",
                        "param": "player.uuid"
                    }
                }
            ]
        }
    }
