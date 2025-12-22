"""
Database models for chat sessions and messages (Neon Postgres).
"""

from datetime import datetime
from typing import List, Optional
import uuid
from sqlalchemy import Column, String, Text, DateTime, ForeignKey, JSON, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
import enum

Base = declarative_base()


class MessageRole(enum.Enum):
    """Message role enumeration."""
    USER = "user"
    ASSISTANT = "assistant"


class ChatMode(enum.Enum):
    """Chat mode enumeration."""
    FULL_BOOK = "full_book"
    SELECTED_TEXT = "selected_text"


class ChatSession(Base):
    """Chat session model."""
    __tablename__ = "chat_sessions"

    session_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    last_activity = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    user_identifier = Column(String(255), nullable=True)  # For future user association

    # Relationship
    messages = relationship("ChatMessage", back_populates="session", cascade="all, delete-orphan")

    def to_dict(self):
        """Convert to dictionary."""
        return {
            "session_id": str(self.session_id),
            "created_at": self.created_at.isoformat(),
            "last_activity": self.last_activity.isoformat(),
            "user_identifier": self.user_identifier
        }


class ChatMessage(Base):
    """Chat message model."""
    __tablename__ = "chat_messages"

    message_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(UUID(as_uuid=True), ForeignKey("chat_sessions.session_id"), nullable=False)
    role = Column(SQLEnum(MessageRole), nullable=False)
    content = Column(Text, nullable=False)
    mode = Column(SQLEnum(ChatMode), nullable=False)
    selected_text = Column(Text, nullable=True)  # Only for selected_text mode
    citations = Column(JSON, nullable=True)  # Array of {file, section, url} - only for assistant
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationship
    session = relationship("ChatSession", back_populates="messages")

    def to_dict(self):
        """Convert to dictionary."""
        return {
            "message_id": str(self.message_id),
            "session_id": str(self.session_id),
            "role": self.role.value,
            "content": self.content,
            "mode": self.mode.value,
            "selected_text": self.selected_text,
            "citations": self.citations,
            "created_at": self.created_at.isoformat()
        }
