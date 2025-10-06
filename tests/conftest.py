"""
Pytest configuration and shared fixtures for Amnesia Cero tests.
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock

from amnesia_cero.config.settings import Settings


@pytest.fixture
def temp_dir():
    """Create a temporary directory for tests."""
    temp_path = Path(tempfile.mkdtemp())
    yield temp_path
    shutil.rmtree(temp_path)


@pytest.fixture
def test_settings(temp_dir):
    """Create test settings with temporary directories."""
    return Settings(
        data_dir=temp_dir / "data",
        logs_dir=temp_dir / "logs", 
        chroma_persist_dir=temp_dir / "chroma",
        api_reload=False,
        log_level="DEBUG"
    )


@pytest.fixture
def mock_ollama_client():
    """Mock Ollama client for testing."""
    mock = Mock()
    mock.generate.return_value = {"response": "Test response from Ollama"}
    return mock


@pytest.fixture
def mock_gemini_client():
    """Mock Gemini client for testing."""
    mock = Mock()
    mock.generate_content.return_value.text = "Test response from Gemini"
    return mock


@pytest.fixture
def sample_conversation_data():
    """Sample conversation data for testing."""
    return {
        "id": "conv_123",
        "timestamp": "2024-01-01T10:00:00Z",
        "user_message": "Hello, how are you?",
        "assistant_response": "I'm doing well, thank you for asking!",
        "context_used": ["previous_greeting"],
        "llm_used": "ollama",
        "session_id": "session_456"
    }


@pytest.fixture
def sample_user_profile():
    """Sample user profile data for testing."""
    return {
        "name": "Test User",
        "preferences": {"language": "Spanish", "topic": "technology"},
        "conversation_patterns": ["asks_technical_questions", "prefers_detailed_answers"],
        "topics_of_interest": ["AI", "programming", "science"],
        "communication_style": "formal",
        "last_updated": "2024-01-01T10:00:00Z"
    }


# Performance test fixtures
@pytest.fixture
def performance_test_data():
    """Generate test data for performance tests."""
    return {
        "conversations": [
            {
                "id": f"perf_conv_{i}",
                "user_message": f"Performance test message {i} with detailed content about AI and technology",
                "assistant_response": f"Detailed response {i} covering various aspects of the topic",
                "session_id": f"perf_session_{i % 5}",
                "timestamp": f"2024-01-01T{i%24:02d}:{i%60:02d}:00Z"
            }
            for i in range(100)
        ],
        "queries": [
            "What is artificial intelligence?",
            "Explain machine learning concepts",
            "How does natural language processing work?",
            "Tell me about neural networks",
            "What are the applications of AI?",
            "How do chatbots function?",
            "Explain deep learning basics",
            "What is computer vision?",
            "How does speech recognition work?",
            "What are the ethics of AI?"
        ]
    }


@pytest.fixture
def load_test_sessions():
    """Generate session data for load testing."""
    return [f"load_session_{i}" for i in range(20)]


@pytest.fixture(scope="session")
def performance_metrics():
    """Collect performance metrics during tests."""
    metrics = {
        "response_times": [],
        "memory_usage": [],
        "throughput": [],
        "error_rates": []
    }
    return metrics