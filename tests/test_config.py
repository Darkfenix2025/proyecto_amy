"""
Tests for configuration management.
"""

import pytest
from pathlib import Path
import tempfile
import os

from amnesia_cero.config.settings import Settings, get_settings, update_settings


def test_default_settings():
    """Test that default settings are loaded correctly."""
    settings = Settings()
    
    assert settings.api_host == "localhost"
    assert settings.api_port == 8000
    assert settings.ollama_base_url == "http://localhost:11434"
    assert settings.max_context_tokens == 4000
    assert settings.vector_search_top_k == 5


def test_settings_with_env_vars(monkeypatch):
    """Test that environment variables override defaults."""
    monkeypatch.setenv("API_HOST", "0.0.0.0")
    monkeypatch.setenv("API_PORT", "9000")
    monkeypatch.setenv("MAX_CONTEXT_TOKENS", "8000")
    
    settings = Settings()
    
    assert settings.api_host == "0.0.0.0"
    assert settings.api_port == 9000
    assert settings.max_context_tokens == 8000


def test_directory_creation(temp_dir):
    """Test that required directories are created."""
    settings = Settings(
        data_dir=temp_dir / "test_data",
        logs_dir=temp_dir / "test_logs",
        chroma_persist_dir=temp_dir / "test_chroma"
    )
    
    assert settings.data_dir.exists()
    assert settings.logs_dir.exists()
    assert settings.chroma_persist_dir.exists()


def test_get_settings():
    """Test the global settings getter."""
    settings = get_settings()
    assert isinstance(settings, Settings)


def test_update_settings():
    """Test updating global settings."""
    original_host = get_settings().api_host
    
    updated_settings = update_settings(api_host="updated_host")
    
    assert updated_settings.api_host == "updated_host"
    assert get_settings().api_host == "updated_host"
    
    # Reset for other tests
    update_settings(api_host=original_host)


def test_settings_validation():
    """Test that settings validation works correctly."""
    # Test valid settings
    settings = Settings(api_port=8080)
    assert settings.api_port == 8080
    
    # Test that paths are converted to Path objects
    settings = Settings(data_dir="test_path")
    assert isinstance(settings.data_dir, Path)


def test_optional_gemini_key():
    """Test that Gemini API key is optional."""
    settings = Settings()
    assert settings.gemini_api_key is None
    
    settings = Settings(gemini_api_key="test_key")
    assert settings.gemini_api_key == "test_key"