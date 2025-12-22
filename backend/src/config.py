"""
Configuration module for RAG Chatbot backend.
Loads environment variables and provides typed configuration objects.
"""

from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Optional
import os


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Embedding Provider Configuration (OpenAI or Cohere)
    openai_api_key: Optional[str] = Field(default=None, alias="OPENAI_API_KEY")
    cohere_api_key: Optional[str] = Field(default=None, alias="COHERE_API_KEY")
    embedding_model: str = Field(default="embed-english-v3.0", alias="EMBEDDING_MODEL")
    embedding_provider: str = Field(default="cohere", alias="EMBEDDING_PROVIDER")  # "openai" or "cohere"

    # Qdrant Configuration
    qdrant_url: str = Field(..., alias="QDRANT_URL")
    qdrant_api_key: str = Field(..., alias="QDRANT_API_KEY")
    qdrant_collection_name: str = Field(default="book_content", alias="QDRANT_COLLECTION_NAME")

    # Neon Postgres Configuration
    neon_database_url: str = Field(..., alias="NEON_DATABASE_URL")

    # Session Configuration
    session_secret_key: str = Field(..., alias="SESSION_SECRET_KEY")

    # Logging
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    # Ingestion Configuration
    docs_directory: str = Field(default="../docs", alias="DOCS_DIRECTORY")
    chunk_size: int = Field(default=512, alias="CHUNK_SIZE")
    chunk_overlap: int = Field(default=50, alias="CHUNK_OVERLAP")

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Global settings instance
_settings: Optional[Settings] = None


def get_settings() -> Settings:
    """
    Get or create the global settings instance.

    Returns:
        Settings: The application settings
    """
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


def reload_settings() -> Settings:
    """
    Force reload settings from environment.
    Useful for testing.

    Returns:
        Settings: The reloaded settings
    """
    global _settings
    _settings = Settings()
    return _settings
