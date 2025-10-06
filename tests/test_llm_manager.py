"""
Tests for LLM Manager system.
"""

import pytest
import time
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timezone

from amnesia_cero.llm.llm_manager import (
    LLMManager, LLMResponse, LLMSelectionCriteria, 
    LLMType, QueryComplexity
)
from amnesia_cero.utils.exceptions import LLMError, OllamaError, GeminiError


class TestLLMManager:
    """Tests for LLMManager class."""
    
    @pytest.fixture
    def mock_ollama_client(self):
        """Mock Ollama client for testing."""
        mock_client = Mock()
        
        # Mock list method for available models
        mock_client.list.return_value = {
            "models": [
                {"name": "gemma2:27b-instruct-q4_0"},
                {"name": "gemma2:9b-instruct-q4_0"}
            ]
        }
        
        # Mock generate method
        mock_client.generate.return_value = {
            "response": "This is a test response from Ollama",
            "done": True,
            "done_reason": "stop",
            "total_duration": 1000000000,  # 1 second in nanoseconds
            "load_duration": 100000000,
            "prompt_eval_count": 10,
            "eval_count": 20
        }
        
        return mock_client
    
    @pytest.fixture
    def mock_gemini_model(self):
        """Mock Gemini model for testing."""
        mock_model = Mock()
        
        # Mock response object
        mock_response = Mock()
        mock_response.text = "This is a test response from Gemini"
        mock_response.candidates = [Mock()]
        mock_response.candidates[0].finish_reason = "STOP"
        mock_response.candidates[0].safety_ratings = []
        mock_response.usage_metadata = {"prompt_token_count": 10, "candidates_token_count": 15}
        
        mock_model.generate_content.return_value = mock_response
        
        return mock_model
    
    @pytest.fixture
    def llm_manager(self, mock_ollama_client, mock_gemini_model):
        """Create LLMManager instance with mocked dependencies."""
        with patch('amnesia_cero.llm.llm_manager.ollama.Client', return_value=mock_ollama_client):
            with patch('amnesia_cero.llm.llm_manager.GenerativeModel', return_value=mock_gemini_model):
                with patch('amnesia_cero.llm.llm_manager.genai.configure'):
                    with patch('amnesia_cero.llm.llm_manager.get_settings') as mock_settings:
                        # Mock settings to have a Gemini API key
                        mock_settings.return_value.gemini_api_key = "test_api_key"
                        mock_settings.return_value.ollama_base_url = "http://localhost:11434"
                        
                        manager = LLMManager()
                        # Manually set the mocked clients
                        manager.ollama_client = mock_ollama_client
                        manager.gemini_client = mock_gemini_model
                        return manager
    
    def test_llm_manager_initialization(self, llm_manager):
        """Test LLMManager initialization."""
        assert llm_manager.ollama_client is not None
        assert llm_manager.gemini_client is not None
        assert len(llm_manager.ollama_models) == 2
        assert "gemma2:27b-instruct-q4_0" in llm_manager.ollama_models
        assert "gemini-1.5-flash" in llm_manager.gemini_models
    
    def test_is_ollama_available(self, llm_manager):
        """Test Ollama availability check."""
        assert llm_manager.is_ollama_available() is True
        
        # Test when Ollama is not available
        llm_manager.ollama_client = None
        assert llm_manager.is_ollama_available() is False
        
        # Test when no models are available
        llm_manager.ollama_client = Mock()
        llm_manager.ollama_models = []
        assert llm_manager.is_ollama_available() is False
    
    def test_is_gemini_available(self, llm_manager):
        """Test Gemini availability check."""
        assert llm_manager.is_gemini_available() is True
        
        # Test when Gemini is not available
        llm_manager.gemini_client = None
        assert llm_manager.is_gemini_available() is False
    
    def test_get_available_models(self, llm_manager):
        """Test getting available models."""
        models = llm_manager.get_available_models()
        
        assert "ollama" in models
        assert "gemini" in models
        assert len(models["ollama"]) == 2
        assert len(models["gemini"]) > 0
        assert "gemma2:27b-instruct-q4_0" in models["ollama"]
        assert "gemini-1.5-flash" in models["gemini"]
    
    def test_analyze_query_complexity(self, llm_manager):
        """Test query complexity analysis."""
        # Test simple queries
        assert llm_manager.analyze_query_complexity("What is Python?") == QueryComplexity.SIMPLE
        assert llm_manager.analyze_query_complexity("Define machine learning") == QueryComplexity.SIMPLE
        assert llm_manager.analyze_query_complexity("List the benefits") == QueryComplexity.SIMPLE
        
        # Test complex queries
        assert llm_manager.analyze_query_complexity("Analyze the differences between") == QueryComplexity.COMPLEX
        assert llm_manager.analyze_query_complexity("Compare and evaluate") == QueryComplexity.COMPLEX
        assert llm_manager.analyze_query_complexity("Explain why this happens") == QueryComplexity.COMPLEX
        
        # Test summary queries
        assert llm_manager.analyze_query_complexity("Summarize this document") == QueryComplexity.SUMMARY
        assert llm_manager.analyze_query_complexity("Give me an overview") == QueryComplexity.SUMMARY
        
        # Test moderate queries (default)
        assert llm_manager.analyze_query_complexity("How do I implement this?") == QueryComplexity.MODERATE
    
    def test_select_llm_privacy_sensitive(self, llm_manager):
        """Test LLM selection for privacy-sensitive queries."""
        criteria = LLMSelectionCriteria(
            query_complexity=QueryComplexity.SIMPLE,
            context_size=1000,
            max_tokens=500,
            privacy_sensitive=True
        )
        
        selected = llm_manager.select_llm(criteria)
        assert selected == LLMType.OLLAMA
    
    def test_select_llm_large_context(self, llm_manager):
        """Test LLM selection for large context size."""
        criteria = LLMSelectionCriteria(
            query_complexity=QueryComplexity.SIMPLE,
            context_size=10000,  # Exceeds threshold
            max_tokens=500,
            privacy_sensitive=True
        )
        
        selected = llm_manager.select_llm(criteria)
        assert selected == LLMType.GEMINI  # Large context overrides privacy
    
    def test_select_llm_complex_query(self, llm_manager):
        """Test LLM selection for complex queries."""
        criteria = LLMSelectionCriteria(
            query_complexity=QueryComplexity.COMPLEX,
            context_size=1000,
            max_tokens=500,
            privacy_sensitive=False
        )
        
        selected = llm_manager.select_llm(criteria)
        assert selected == LLMType.GEMINI
    
    def test_select_llm_summary_query(self, llm_manager):
        """Test LLM selection for summary queries."""
        criteria = LLMSelectionCriteria(
            query_complexity=QueryComplexity.SUMMARY,
            context_size=1000,
            max_tokens=500,
            privacy_sensitive=False
        )
        
        selected = llm_manager.select_llm(criteria)
        assert selected == LLMType.GEMINI
    
    def test_select_llm_no_services_available(self, llm_manager):
        """Test LLM selection when no services are available."""
        llm_manager.ollama_client = None
        llm_manager.gemini_client = None
        
        criteria = LLMSelectionCriteria(
            query_complexity=QueryComplexity.SIMPLE,
            context_size=1000,
            max_tokens=500
        )
        
        with pytest.raises(LLMError):
            llm_manager.select_llm(criteria)
    
    def test_generate_response_ollama(self, llm_manager):
        """Test generating response with Ollama."""
        prompt = "What is machine learning?"
        
        response = llm_manager.generate_response_ollama(prompt)
        
        assert isinstance(response, LLMResponse)
        assert response.content == "This is a test response from Ollama"
        assert response.llm_type == LLMType.OLLAMA
        assert response.model_name == "gemma2:27b-instruct-q4_0"
        assert response.response_time > 0
        assert response.finish_reason == "stop"
        assert "total_duration" in response.metadata
    
    def test_generate_response_ollama_with_options(self, llm_manager):
        """Test generating response with Ollama using custom options."""
        prompt = "What is machine learning?"
        
        response = llm_manager.generate_response_ollama(
            prompt,
            model="gemma2:9b-instruct-q4_0",
            max_tokens=100,
            temperature=0.5
        )
        
        assert response.model_name == "gemma2:9b-instruct-q4_0"
        
        # Verify the options were passed correctly
        llm_manager.ollama_client.generate.assert_called_with(
            model="gemma2:9b-instruct-q4_0",
            prompt=prompt,
            options={"temperature": 0.5, "num_predict": 100}
        )
    
    def test_generate_response_ollama_unavailable(self, llm_manager):
        """Test Ollama response generation when service is unavailable."""
        llm_manager.ollama_client = None
        
        with pytest.raises(OllamaError):
            llm_manager.generate_response_ollama("Test prompt")
    
    def test_generate_response_ollama_invalid_model(self, llm_manager):
        """Test Ollama response generation with invalid model."""
        with pytest.raises(OllamaError):
            llm_manager.generate_response_ollama("Test prompt", model="nonexistent-model")
    
    def test_generate_response_gemini(self, llm_manager, mock_gemini_model):
        """Test generating response with Gemini."""
        prompt = "What is machine learning?"
        
        # Mock the GenerativeModel creation in the method
        with patch('amnesia_cero.llm.llm_manager.GenerativeModel', return_value=mock_gemini_model):
            response = llm_manager.generate_response_gemini(prompt)
        
        assert isinstance(response, LLMResponse)
        assert response.content == "This is a test response from Gemini"
        assert response.llm_type == LLMType.GEMINI
        assert response.model_name == "gemini-1.5-flash"
        assert response.response_time > 0
        assert response.finish_reason == "STOP"
        assert "usage_metadata" in response.metadata
    
    def test_generate_response_gemini_with_options(self, llm_manager, mock_gemini_model):
        """Test generating response with Gemini using custom options."""
        prompt = "What is machine learning?"
        
        # Mock the GenerativeModel creation in the method
        with patch('amnesia_cero.llm.llm_manager.GenerativeModel', return_value=mock_gemini_model):
            response = llm_manager.generate_response_gemini(
                prompt,
                model="gemini-1.5-pro",
                max_tokens=200,
                temperature=0.3
            )
        
        assert response.model_name == "gemini-1.5-pro"
    
    def test_generate_response_gemini_unavailable(self, llm_manager):
        """Test Gemini response generation when service is unavailable."""
        llm_manager.gemini_client = None
        
        with pytest.raises(GeminiError):
            llm_manager.generate_response_gemini("Test prompt")
    
    def test_generate_response_auto_selection(self, llm_manager):
        """Test automatic LLM selection and response generation."""
        prompt = "What is Python?"  # Simple query should select Ollama
        
        response = llm_manager.generate_response(prompt, llm_type=LLMType.AUTO)
        
        assert isinstance(response, LLMResponse)
        assert response.llm_type == LLMType.OLLAMA  # Should select Ollama for simple, privacy-sensitive query
    
    def test_generate_response_with_criteria(self, llm_manager, mock_gemini_model):
        """Test response generation with custom selection criteria."""
        prompt = "Analyze this complex problem"
        criteria = LLMSelectionCriteria(
            query_complexity=QueryComplexity.COMPLEX,
            context_size=1000,
            max_tokens=500,
            privacy_sensitive=False
        )
        
        # Mock the GenerativeModel creation for Gemini calls
        with patch('amnesia_cero.llm.llm_manager.GenerativeModel', return_value=mock_gemini_model):
            response = llm_manager.generate_response(
                prompt, 
                llm_type=LLMType.AUTO, 
                criteria=criteria
            )
        
        assert isinstance(response, LLMResponse)
        assert response.llm_type == LLMType.GEMINI  # Should select Gemini for complex query
    
    def test_generate_response_specific_llm(self, llm_manager, mock_gemini_model):
        """Test response generation with specific LLM selection."""
        prompt = "Test prompt"
        
        # Test Ollama
        response_ollama = llm_manager.generate_response(prompt, llm_type=LLMType.OLLAMA)
        assert response_ollama.llm_type == LLMType.OLLAMA
        
        # Test Gemini
        with patch('amnesia_cero.llm.llm_manager.GenerativeModel', return_value=mock_gemini_model):
            response_gemini = llm_manager.generate_response(prompt, llm_type=LLMType.GEMINI)
            assert response_gemini.llm_type == LLMType.GEMINI
    
    def test_fallback_mechanism(self, llm_manager, mock_gemini_model):
        """Test fallback mechanism when primary LLM fails."""
        # Make Ollama fail
        llm_manager.ollama_client.generate.side_effect = Exception("Ollama failed")
        
        prompt = "Test prompt"
        
        # Should fallback to Gemini
        with patch('amnesia_cero.llm.llm_manager.GenerativeModel', return_value=mock_gemini_model):
            response = llm_manager.generate_response(prompt, llm_type=LLMType.OLLAMA)
            assert response.llm_type == LLMType.GEMINI
    
    def test_fallback_all_fail(self, llm_manager):
        """Test when all LLMs fail."""
        # Make both LLMs fail
        llm_manager.ollama_client.generate.side_effect = Exception("Ollama failed")
        llm_manager.gemini_client.generate_content.side_effect = Exception("Gemini failed")
        
        with pytest.raises(LLMError):
            llm_manager.generate_response("Test prompt", llm_type=LLMType.OLLAMA)
    
    def test_performance_stats_tracking(self, llm_manager, mock_gemini_model):
        """Test performance statistics tracking."""
        # Reset performance stats to ensure clean state
        llm_manager.performance_stats = {
            "ollama": {
                "total_requests": 0, "total_time": 0.0, "failures": 0,
                "consecutive_failures": 0, "last_success_time": None, "avg_response_time": 0.0
            },
            "gemini": {
                "total_requests": 0, "total_time": 0.0, "failures": 0,
                "consecutive_failures": 0, "last_success_time": None, "avg_response_time": 0.0
            }
        }
        
        # Initial stats should be zero
        stats = llm_manager.get_performance_stats()
        assert stats["ollama"]["total_requests"] == 0
        assert stats["gemini"]["total_requests"] == 0
        
        # Generate some responses
        llm_manager.generate_response("Test 1", llm_type=LLMType.OLLAMA)
        
        with patch('amnesia_cero.llm.llm_manager.GenerativeModel', return_value=mock_gemini_model):
            llm_manager.generate_response("Test 2", llm_type=LLMType.GEMINI)
        
        # Check updated stats
        stats = llm_manager.get_performance_stats()
        assert stats["ollama"]["total_requests"] == 1
        assert stats["gemini"]["total_requests"] == 1
        assert stats["ollama"]["average_response_time"] > 0
        assert stats["gemini"]["average_response_time"] > 0
        assert stats["ollama"]["success_rate"] == 1.0
        assert stats["gemini"]["success_rate"] == 1.0
    
    def test_performance_stats_with_failures(self, llm_manager, mock_gemini_model):
        """Test performance statistics with failures."""
        # Reset performance stats to ensure clean state
        llm_manager.performance_stats = {
            "ollama": {
                "total_requests": 0, "total_time": 0.0, "failures": 0,
                "consecutive_failures": 0, "last_success_time": None, "avg_response_time": 0.0
            },
            "gemini": {
                "total_requests": 0, "total_time": 0.0, "failures": 0,
                "consecutive_failures": 0, "last_success_time": None, "avg_response_time": 0.0
            }
        }
        
        # Make Ollama fail once
        llm_manager.ollama_client.generate.side_effect = [
            Exception("First failure"),
            llm_manager.ollama_client.generate.return_value  # Second call succeeds
        ]
        
        # First call should fail and fallback to Gemini
        with patch('amnesia_cero.llm.llm_manager.GenerativeModel', return_value=mock_gemini_model):
            llm_manager.generate_response("Test 1", llm_type=LLMType.OLLAMA)
        
        # Reset side effect for second call
        llm_manager.ollama_client.generate.side_effect = None
        llm_manager.generate_response("Test 2", llm_type=LLMType.OLLAMA)
        
        stats = llm_manager.get_performance_stats()
        assert stats["ollama"]["total_failures"] == 1
        assert stats["ollama"]["success_rate"] < 1.0
    
    def test_health_check(self, llm_manager):
        """Test health check functionality."""
        health = llm_manager.health_check()
        
        assert "ollama" in health
        assert "gemini" in health
        assert health["ollama"]["status"] == "healthy"
        assert health["gemini"]["status"] == "healthy"
        assert health["ollama"]["models_available"] == 2
        assert len(health["ollama"]["models"]) == 2
    
    def test_health_check_with_failures(self, llm_manager):
        """Test health check when services are unhealthy."""
        # Make Ollama list fail
        llm_manager.ollama_client.list.side_effect = Exception("Connection failed")
        
        health = llm_manager.health_check()
        
        assert health["ollama"]["status"] == "unhealthy"
        assert "error" in health["ollama"]
        assert health["gemini"]["status"] == "healthy"  # Should still be healthy
    
    def test_llm_response_dataclass(self):
        """Test LLMResponse dataclass functionality."""
        response = LLMResponse(
            content="Test response",
            llm_type=LLMType.OLLAMA,
            model_name="test-model",
            response_time=1.5,
            token_count=50,
            finish_reason="stop"
        )
        
        assert response.content == "Test response"
        assert response.llm_type == LLMType.OLLAMA
        assert response.model_name == "test-model"
        assert response.response_time == 1.5
        assert response.token_count == 50
        assert response.finish_reason == "stop"
        assert isinstance(response.timestamp, datetime)
    
    def test_llm_selection_criteria_dataclass(self):
        """Test LLMSelectionCriteria dataclass functionality."""
        criteria = LLMSelectionCriteria(
            query_complexity=QueryComplexity.COMPLEX,
            context_size=5000,
            max_tokens=1000,
            requires_reasoning=True,
            requires_creativity=False,
            privacy_sensitive=True,
            response_time_priority=False
        )
        
        assert criteria.query_complexity == QueryComplexity.COMPLEX
        assert criteria.context_size == 5000
        assert criteria.max_tokens == 1000
        assert criteria.requires_reasoning is True
        assert criteria.requires_creativity is False
        assert criteria.privacy_sensitive is True
        assert criteria.response_time_priority is False
    
    def test_unsupported_llm_type(self, llm_manager):
        """Test handling of unsupported LLM type."""
        # This should not happen in normal usage, but test for robustness
        with pytest.raises(LLMError):
            llm_manager.generate_response("Test", llm_type="unsupported_type")
    
    def test_enhanced_performance_monitoring(self, llm_manager, mock_gemini_model):
        """Test enhanced performance monitoring features."""
        # Reset performance stats to ensure clean state
        llm_manager.performance_stats = {
            "ollama": {
                "total_requests": 0, "total_time": 0.0, "failures": 0,
                "consecutive_failures": 0, "last_success_time": None, "avg_response_time": 0.0
            },
            "gemini": {
                "total_requests": 0, "total_time": 0.0, "failures": 0,
                "consecutive_failures": 0, "last_success_time": None, "avg_response_time": 0.0
            }
        }
        
        # Generate successful response
        llm_manager.generate_response("Test 1", llm_type=LLMType.OLLAMA)
        
        stats = llm_manager.get_performance_stats()
        assert stats["ollama"]["consecutive_failures"] == 0
        assert stats["ollama"]["last_success_time"] is not None
        assert stats["ollama"]["should_prefer_fallback"] is False
    
    def test_fallback_preference_due_to_consecutive_failures(self, llm_manager, mock_gemini_model):
        """Test fallback preference triggered by consecutive failures."""
        # Reset performance stats
        llm_manager.performance_stats["ollama"]["consecutive_failures"] = 3
        
        # Should prefer fallback
        assert llm_manager._should_prefer_fallback("ollama") is True
        
        # Selection should prefer Gemini due to Ollama failures
        criteria = LLMSelectionCriteria(
            query_complexity=QueryComplexity.SIMPLE,
            context_size=1000,
            max_tokens=500,
            privacy_sensitive=True  # Normally would prefer Ollama
        )
        
        selected = llm_manager.select_llm(criteria)
        assert selected == LLMType.GEMINI  # Should override privacy preference
    
    def test_fallback_preference_due_to_high_failure_rate(self, llm_manager):
        """Test fallback preference triggered by high failure rate."""
        # Set up high failure rate
        llm_manager.performance_stats["ollama"]["total_requests"] = 10
        llm_manager.performance_stats["ollama"]["failures"] = 6  # 60% failure rate
        
        # Should prefer fallback
        assert llm_manager._should_prefer_fallback("ollama") is True
    
    def test_fallback_preference_due_to_slow_response(self, llm_manager):
        """Test fallback preference triggered by slow response times."""
        # Set up slow average response time
        llm_manager.performance_stats["ollama"]["avg_response_time"] = 50.0  # 50 seconds
        
        # Should prefer fallback
        assert llm_manager._should_prefer_fallback("ollama") is True
    
    def test_dynamic_threshold_adjustment(self, llm_manager):
        """Test dynamic threshold adjustment based on performance."""
        # Set up performance data showing Ollama is better
        llm_manager.performance_stats["ollama"]["total_requests"] = 10
        llm_manager.performance_stats["ollama"]["failures"] = 1  # 90% success rate
        llm_manager.performance_stats["gemini"]["total_requests"] = 10
        llm_manager.performance_stats["gemini"]["failures"] = 3  # 70% success rate
        
        original_threshold = llm_manager.context_size_threshold
        
        # Trigger threshold adjustment
        llm_manager._adjust_thresholds_based_on_performance()
        
        # Should increase threshold since Ollama is performing better
        assert llm_manager.context_size_threshold >= original_threshold
    
    def test_performance_stats_with_enhanced_metrics(self, llm_manager):
        """Test enhanced performance statistics."""
        # Reset and set up specific performance data
        llm_manager.performance_stats["ollama"]["consecutive_failures"] = 2
        llm_manager.performance_stats["ollama"]["last_success_time"] = datetime.now(timezone.utc)
        
        stats = llm_manager.get_performance_stats()
        
        assert "consecutive_failures" in stats["ollama"]
        assert "last_success_time" in stats["ollama"]
        assert "should_prefer_fallback" in stats["ollama"]
        assert stats["ollama"]["consecutive_failures"] == 2
    
    def test_initialization_failures(self):
        """Test LLMManager initialization with various failures."""
        # Test Ollama initialization failure
        with patch('amnesia_cero.llm.llm_manager.ollama.Client') as mock_ollama:
            mock_ollama.side_effect = Exception("Ollama connection failed")
            with patch('amnesia_cero.llm.llm_manager.genai.configure'):
                manager = LLMManager()
                assert manager.ollama_client is None
                assert not manager.is_ollama_available()
        
        # Test Gemini initialization failure (no API key)
        with patch('amnesia_cero.llm.llm_manager.get_settings') as mock_settings:
            mock_settings.return_value.gemini_api_key = None
            with patch('amnesia_cero.llm.llm_manager.ollama.Client') as mock_ollama:
                mock_ollama.return_value.list.return_value = {"models": []}
                manager = LLMManager()
                assert manager.gemini_client is None
                assert not manager.is_gemini_available()