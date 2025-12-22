"""
Pydantic models for API request/response schemas.
"""

from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime


class ChatRequest(BaseModel):
    """Chat message request."""
    session_id: str = Field(..., description="Session UUID")
    question: str = Field(..., min_length=1, max_length=2000, description="User's question")
    mode: str = Field(..., pattern="^(full_book|selected_text)$", description="Chat mode")
    selected_text: Optional[str] = Field(None, description="Selected text (required for selected_text mode)")

    class Config:
        json_schema_extra = {
            "example": {
                "session_id": "123e4567-e89b-12d3-a456-426614174000",
                "question": "What is ROS2?",
                "mode": "full_book",
                "selected_text": None
            }
        }


class Citation(BaseModel):
    """Citation metadata."""
    file: str
    section: str
    url: str


class ChatResponse(BaseModel):
    """Chat message response."""
    message_id: str
    role: str
    content: str
    citations: Optional[List[Citation]] = None
    created_at: str

    class Config:
        json_schema_extra = {
            "example": {
                "message_id": "123e4567-e89b-12d3-a456-426614174001",
                "role": "assistant",
                "content": "ROS2 is a robotics middleware...",
                "citations": [
                    {
                        "file": "docs/module-1-ros2/introduction.md",
                        "section": "Module 1: ROS2 Fundamentals - Introduction",
                        "url": "/module-1-ros2/introduction"
                    }
                ],
                "created_at": "2025-12-21T00:00:00Z"
            }
        }


class SessionCreateResponse(BaseModel):
    """Session creation response."""
    session_id: str
    created_at: str

    class Config:
        json_schema_extra = {
            "example": {
                "session_id": "123e4567-e89b-12d3-a456-426614174000",
                "created_at": "2025-12-21T00:00:00Z"
            }
        }


class MessageHistoryItem(BaseModel):
    """Chat message for history."""
    message_id: str
    role: str
    content: str
    mode: str
    selected_text: Optional[str] = None
    citations: Optional[List[Citation]] = None
    created_at: str


class ChatHistoryResponse(BaseModel):
    """Chat history response."""
    messages: List[MessageHistoryItem]
    total_count: int

    class Config:
        json_schema_extra = {
            "example": {
                "messages": [
                    {
                        "message_id": "123e4567-e89b-12d3-a456-426614174001",
                        "role": "user",
                        "content": "What is ROS2?",
                        "mode": "full_book",
                        "selected_text": None,
                        "citations": None,
                        "created_at": "2025-12-21T00:00:00Z"
                    }
                ],
                "total_count": 1
            }
        }


class ErrorResponse(BaseModel):
    """Error response."""
    code: str
    message: str
    details: Optional[dict] = None

    class Config:
        json_schema_extra = {
            "example": {
                "code": "RATE_LIMIT_EXCEEDED",
                "message": "You have exceeded 30 requests per minute.",
                "details": {}
            }
        }


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    dependencies: dict

    class Config:
        json_schema_extra = {
            "example": {
                "status": "healthy",
                "dependencies": {
                    "qdrant": "connected",
                    "postgres": "connected"
                }
            }
        }
