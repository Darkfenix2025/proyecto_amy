"""
Configuration settings for the Amnesia Cero system.
Manages environment variables, API keys, and system parameters.
"""

import os
from pathlib import Path
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Main configuration class for Amnesia Cero system."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"  # Changed from "forbid" to "ignore"
    )
    
    # API Configuration
    api_host: str = Field(default="localhost")
    api_port: int = Field(default=8000)
    api_reload: bool = Field(default=True)
    
    # LLM Configuration
    ollama_base_url: str = Field(default="http://localhost:11434")
    ollama_model: str = Field(default="gemma3:27b-it-qat")
    ollama_model_small: str = Field(default="gemma3:12b-it-qat")
    ollama_embedding_model: str = Field(default="nomic-embed-text")
    huggingface_embedding_model: str = Field(default="google/embeddinggemma-300m")
    gemini_api_key: Optional[str] = Field(default=None)
    
    # Memory Configuration - Updated for larger context windows
    max_context_tokens: int = Field(default=100000)  # Increased for gemini-2.5-pro (250k) and gemma3:27b-it-qat (128k)
    gemini_max_context_tokens: int = Field(default=250000)  # Gemini 2.5 Pro context window
    ollama_max_context_tokens: int = Field(default=128000)  # Gemma3 27B context window
    vector_search_top_k: int = Field(default=10)  # Increased for better document retrieval
    profile_search_top_k: int = Field(default=5)  # Increased for better profile matching
    
    # Storage Configuration
    data_dir: Path = Field(default=Path("data"))
    logs_dir: Path = Field(default=Path("logs"))
    chroma_persist_dir: Path = Field(default=Path("data/chroma"))
    
    # Session Configuration
    session_timeout_minutes: int = Field(default=60)
    max_conversation_history: int = Field(default=100)
    
    # Performance Configuration
    embedding_batch_size: int = Field(default=10)
    llm_timeout_seconds: int = Field(default=30)
    
    # Security Configuration
    encrypt_sensitive_data: bool = Field(default=True)
    log_level: str = Field(default="INFO")
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Ensure directories exist
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        self.chroma_persist_dir.mkdir(parents=True, exist_ok=True)


# Global settings instance
settings = Settings()


def get_settings() -> Settings:
    """Get the global settings instance."""
    return settings


def update_settings(**kwargs) -> Settings:
    """Update settings with new values."""
    global settings
    settings = Settings(**{**settings.model_dump(), **kwargs})
    return settings