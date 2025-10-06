"""
LLM Manager for coordinating local and cloud language model integrations.
This module implements the core LLM management system that handles Ollama (local)
and Google Gemini (cloud) integrations with intelligent selection logic.
"""

import time
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple, Union
from dataclasses import dataclass
from enum import Enum

import ollama
from google.generativeai import GenerativeModel
import google.generativeai as genai

from amnesia_cero.config.settings import get_settings
from amnesia_cero.utils.exceptions import LLMError, OllamaError, GeminiError
from amnesia_cero.utils.logging import get_logger

logger = get_logger("llm_manager")


class LLMType(Enum):
    """Enumeration of available LLM types."""
    OLLAMA = "ollama"
    GEMINI = "gemini"
    AUTO = "auto"


class QueryComplexity(Enum):
    """Enumeration of query complexity levels."""
    SIMPLE = "simple"
    MODERATE = "moderate"
    COMPLEX = "complex"
    SUMMARY = "summary"


@dataclass
class LLMSelectionCriteria:
    """Criteria for LLM selection."""
    query_complexity: QueryComplexity
    context_size: int
    max_tokens: int
    requires_reasoning: bool = False
    requires_creativity: bool = False
    privacy_sensitive: bool = True
    response_time_priority: bool = True


@dataclass
class LLMResponse:
    """Response from an LLM with metadata."""
    content: str
    llm_type: LLMType
    model_name: str
    response_time: float
    token_count: Optional[int] = None
    finish_reason: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now(timezone.utc)


class LLMManager:
    """
    Manages local and cloud LLM integrations with intelligent selection.
    
    This class coordinates between Ollama (local) and Google Gemini (cloud) LLMs,
    providing intelligent selection based on query complexity, context size,
    privacy requirements, and performance considerations.
    """
    
    def __init__(self):
        """Initialize the LLM manager with both local and cloud clients."""
        self.settings = get_settings()
        
        # Initialize clients
        self.ollama_client = None
        self.gemini_client = None
        
        # Performance tracking
        self.performance_stats = {
            "ollama": {
                "total_requests": 0, 
                "total_time": 0.0, 
                "failures": 0,
                "consecutive_failures": 0,
                "last_success_time": None,
                "avg_response_time": 0.0
            },
            "gemini": {
                "total_requests": 0, 
                "total_time": 0.0, 
                "failures": 0,
                "consecutive_failures": 0,
                "last_success_time": None,
                "avg_response_time": 0.0
            }
        }
        
        # Model configurations
        self.ollama_models = []
        self.gemini_models = ["gemini-2.5-pro"]  # Only use gemini-2.5-pro as specified
        
        # Selection thresholds (dynamic, will be adjusted based on performance)
        # Updated for new model context windows: Gemini 2.5 Pro (250k), Gemma3 27B (128k)
        self.context_size_threshold = 100000  # Tokens - Increased for larger context windows
        self.response_time_threshold = 30.0  # Seconds
        self.max_consecutive_failures = 3  # Trigger fallback after this many failures
        self.performance_window_size = 10  # Number of recent requests to consider for performance
        
        # Fallback triggers (more aggressive for better UX)
        self.fallback_triggers = {
            "high_failure_rate": 0.3,  # 30% failure rate triggers fallback preference
            "slow_response_time": 15.0,  # 15 seconds - triggers fallback preference
            "consecutive_failures": 2  # Number of consecutive failures to trigger temporary disable
        }
        
        # Initialize clients
        self._initialize_ollama()
        self._initialize_gemini()
        
        logger.info("LLMManager initialized")
    
    def _initialize_ollama(self) -> None:
        """Initialize Ollama client and check available models."""
        try:
            self.ollama_client = ollama.Client(host=self.settings.ollama_base_url)
            
            # Test connection and get available models
            models_response = self.ollama_client.list()
            self.ollama_models = [model.model for model in models_response.models] if hasattr(models_response, 'models') else []
            
            if not self.ollama_models:
                logger.warning("No Ollama models found. Local LLM will not be available.")
            else:
                logger.info(f"Ollama initialized with models: {self.ollama_models}")
                
        except Exception as e:
            logger.error(f"Failed to initialize Ollama client: {e}")
            self.ollama_client = None
    
    def _initialize_gemini(self) -> None:
        """Initialize Google Gemini client."""
        try:
            if not self.settings.gemini_api_key:
                logger.warning("No Gemini API key provided. Cloud LLM will not be available.")
                return
            
            # Configure Gemini
            genai.configure(api_key=self.settings.gemini_api_key)
            
            # Test connection with a simple model
            test_model = GenerativeModel('gemini-2.5-pro')
            
            # Simple test to verify API key works
            # Note: We don't actually call the API here to avoid costs during initialization
            self.gemini_client = test_model
            
            logger.info("Gemini client initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize Gemini client: {e}")
            self.gemini_client = None
    
    def is_ollama_available(self) -> bool:
        """Check if Ollama is available and has models."""
        return self.ollama_client is not None and len(self.ollama_models) > 0
    
    def is_gemini_available(self) -> bool:
        """Check if Gemini is available."""
        return self.gemini_client is not None
    
    def get_available_models(self) -> Dict[str, List[str]]:
        """Get available models for each LLM type."""
        return {
            "ollama": self.ollama_models if self.is_ollama_available() else [],
            "gemini": self.gemini_models if self.is_gemini_available() else []
        }
    
    def analyze_query_complexity(self, prompt: str) -> QueryComplexity:
        """
        Analyze the complexity of a query to help with LLM selection.
        
        Args:
            prompt: The input prompt to analyze
            
        Returns:
            QueryComplexity level
        """
        prompt_lower = prompt.lower()
        
        # Keywords that indicate different complexity levels
        summary_keywords = ["summarize", "summary", "recap", "overview", "brief"]
        complex_keywords = ["analyze", "compare", "evaluate", "explain why", "reasoning", "logic"]
        simple_keywords = ["what is", "define", "list", "name", "when", "where", "who"]
        
        # Check for summary requests
        if any(keyword in prompt_lower for keyword in summary_keywords):
            return QueryComplexity.SUMMARY
        
        # Check for complex reasoning
        if any(keyword in prompt_lower for keyword in complex_keywords):
            return QueryComplexity.COMPLEX
        
        # Check for simple queries
        if any(keyword in prompt_lower for keyword in simple_keywords):
            return QueryComplexity.SIMPLE
        
        # Default to moderate for unclear cases
        return QueryComplexity.MODERATE
    
    def select_llm(self, criteria: LLMSelectionCriteria) -> LLMType:
        """
        Select the most appropriate LLM based on given criteria and performance metrics.
        
        Args:
            criteria: Selection criteria including complexity, context size, etc.
            
        Returns:
            Selected LLM type
            
        Raises:
            LLMError: If no suitable LLM is available
        """
        try:
            # Adjust thresholds based on historical performance
            self._adjust_thresholds_based_on_performance()
            
            # Check availability
            ollama_available = self.is_ollama_available()
            gemini_available = self.is_gemini_available()
            
            if not ollama_available and not gemini_available:
                raise LLMError("No LLM services are available")
            
            # Check if we should prefer fallback due to performance issues
            prefer_gemini_over_ollama = ollama_available and gemini_available and self._should_prefer_fallback("ollama")
            prefer_ollama_over_gemini = ollama_available and gemini_available and self._should_prefer_fallback("gemini")
            
            # Prefer Gemini by default for better performance and reliability
            if gemini_available:
                logger.info("Using Gemini for optimal performance")
                return LLMType.GEMINI
            
            # If Ollama is having issues, prefer Gemini for all requests
            if prefer_gemini_over_ollama:
                logger.info("Preferring Gemini due to Ollama performance issues")
                return LLMType.GEMINI
            
            # If Gemini is having issues, prefer Ollama for all requests (except large context)
            if prefer_ollama_over_gemini and criteria.context_size <= self.context_size_threshold:
                logger.info("Preferring Ollama due to Gemini performance issues")
                return LLMType.OLLAMA
            
            # Privacy-sensitive queries prefer local LLM
            if criteria.privacy_sensitive and ollama_available and not prefer_gemini_over_ollama:
                # But still consider other factors
                if criteria.context_size > self.context_size_threshold and gemini_available:
                    logger.info("Large context size overrides privacy preference, using Gemini")
                    return LLMType.GEMINI
                return LLMType.OLLAMA
            
            # Large context sizes prefer Gemini (higher context window)
            if criteria.context_size > self.context_size_threshold and gemini_available:
                return LLMType.GEMINI
            
            # Complex reasoning tasks prefer Gemini (unless it's having performance issues)
            if (criteria.query_complexity in [QueryComplexity.COMPLEX, QueryComplexity.SUMMARY] 
                and gemini_available and not prefer_ollama_over_gemini):
                return LLMType.GEMINI
            
            # Response time priority prefers local LLM (if available and performant)
            if criteria.response_time_priority and ollama_available:
                ollama_stats = self.performance_stats["ollama"]
                if ollama_stats["total_requests"] > 0:
                    avg_time = ollama_stats["avg_response_time"]
                    if avg_time < self.response_time_threshold and not prefer_gemini_over_ollama:
                        return LLMType.OLLAMA
            
            # Default preferences (considering performance)
            if ollama_available and not prefer_gemini_over_ollama:
                return LLMType.OLLAMA
            elif gemini_available:
                return LLMType.GEMINI
            elif ollama_available:  # Fallback to Ollama even if it has issues
                return LLMType.OLLAMA
            else:
                raise LLMError("No suitable LLM available for the given criteria")
                
        except Exception as e:
            error_msg = f"Failed to select LLM: {e}"
            logger.error(error_msg)
            raise LLMError(error_msg) from e
    
    def generate_response_ollama(
        self, 
        prompt: str, 
        model: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: float = 0.7
    ) -> LLMResponse:
        """
        Generate response using Ollama local LLM.
        
        Args:
            prompt: Input prompt
            model: Specific model to use (uses default if None)
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            
        Returns:
            LLMResponse with generated content
            
        Raises:
            OllamaError: If Ollama request fails
        """
        if not self.is_ollama_available():
            raise OllamaError("Ollama is not available")
        
        # Select model
        if model is None:
            # Filter out embedding models and use the configured generation model
            generation_models = [m for m in self.ollama_models if not m.startswith('nomic-embed') and not m.endswith(':latest')]
            if not generation_models:
                generation_models = [m for m in self.ollama_models if 'gemma' in m.lower()]
            if generation_models:
                model = self.settings.ollama_model if self.settings.ollama_model in self.ollama_models else generation_models[0]
            else:
                raise OllamaError(f"No suitable generation models available. Available: {self.ollama_models}")
        elif model not in self.ollama_models:
            raise OllamaError(f"Model {model} not available. Available: {self.ollama_models}")
        
        start_time = time.time()
        
        try:
            # Prepare request options
            options = {
                "temperature": temperature,
            }
            if max_tokens:
                options["num_predict"] = max_tokens
            
            # Make request to Ollama (removed Windows-incompatible timeout)
            response = self.ollama_client.generate(
                model=model,
                prompt=prompt,
                options=options
            )
            
            response_time = time.time() - start_time
            
            # Update performance stats
            self._update_performance_stats("ollama", response_time, True)
            
            # Extract response content
            content = response.get("response", "")
            
            llm_response = LLMResponse(
                content=content,
                llm_type=LLMType.OLLAMA,
                model_name=model,
                response_time=response_time,
                finish_reason=response.get("done_reason"),
                metadata={
                    "total_duration": response.get("total_duration"),
                    "load_duration": response.get("load_duration"),
                    "prompt_eval_count": response.get("prompt_eval_count"),
                    "eval_count": response.get("eval_count")
                }
            )
            
            logger.info(f"Ollama response generated in {response_time:.2f}s using {model}")
            return llm_response
            
        except Exception as e:
            response_time = time.time() - start_time
            self._update_performance_stats("ollama", response_time, False)
            
            error_msg = f"Ollama request failed: {e}"
            logger.error(error_msg)
            raise OllamaError(error_msg) from e
    
    def generate_response_gemini(
        self,
        prompt: str,
        model: str = "gemini-2.5-pro",
        max_tokens: Optional[int] = None,
        temperature: float = 0.7
    ) -> LLMResponse:
        """
        Generate response using Google Gemini API.
        
        Args:
            prompt: Input prompt
            model: Gemini model to use
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            
        Returns:
            LLMResponse with generated content
            
        Raises:
            GeminiError: If Gemini request fails
        """
        if not self.is_gemini_available():
            raise GeminiError("Gemini is not available")
        
        start_time = time.time()
        
        try:
            # Create model instance
            gemini_model = GenerativeModel(model)
            
            # Configure generation parameters (optimized for speed)
            generation_config = {
                "temperature": temperature,
                "max_output_tokens": max_tokens or 1000,  # Limit output for faster responses
                "top_p": 0.8,  # Reduce sampling space for faster generation
                "top_k": 40,   # Limit top-k for faster sampling
            }
            
            # Generate response
            response = gemini_model.generate_content(
                prompt,
                generation_config=generation_config
            )
            
            response_time = time.time() - start_time
            
            # Update performance stats
            self._update_performance_stats("gemini", response_time, True)
            
            # Extract response content
            content = response.text if response.text else ""
            
            llm_response = LLMResponse(
                content=content,
                llm_type=LLMType.GEMINI,
                model_name=model,
                response_time=response_time,
                finish_reason=str(response.candidates[0].finish_reason) if response.candidates else None,
                metadata={
                    "usage_metadata": getattr(response, 'usage_metadata', None),
                    "safety_ratings": [rating.category.name for rating in response.candidates[0].safety_ratings] if response.candidates else []
                }
            )
            
            logger.info(f"Gemini response generated in {response_time:.2f}s using {model}")
            return llm_response
            
        except Exception as e:
            response_time = time.time() - start_time
            self._update_performance_stats("gemini", response_time, False)
            
            error_msg = f"Gemini request failed: {e}"
            logger.error(error_msg)
            raise GeminiError(error_msg) from e
    
    def generate_response(
        self,
        prompt: str,
        llm_type: LLMType = LLMType.AUTO,
        model: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: float = 0.7,
        criteria: Optional[LLMSelectionCriteria] = None
    ) -> LLMResponse:
        """
        Generate response using the specified or automatically selected LLM.
        
        Args:
            prompt: Input prompt
            llm_type: LLM type to use (AUTO for automatic selection)
            model: Specific model to use
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            criteria: Selection criteria for AUTO mode
            
        Returns:
            LLMResponse with generated content
            
        Raises:
            LLMError: If response generation fails
        """
        try:
            # Auto-select LLM if needed
            if llm_type == LLMType.AUTO:
                if criteria is None:
                    # Create default criteria
                    criteria = LLMSelectionCriteria(
                        query_complexity=self.analyze_query_complexity(prompt),
                        context_size=len(prompt) // 4,  # Rough token estimation
                        max_tokens=max_tokens or 2000
                    )
                
                llm_type = self.select_llm(criteria)
                logger.info(f"Auto-selected LLM: {llm_type.value}")
            
            # Generate response with selected LLM
            if llm_type == LLMType.OLLAMA:
                return self.generate_response_ollama(prompt, model, max_tokens, temperature)
            elif llm_type == LLMType.GEMINI:
                return self.generate_response_gemini(prompt, model or "gemini-2.5-pro", max_tokens, temperature)
            else:
                raise LLMError(f"Unsupported LLM type: {llm_type}")
                
        except (OllamaError, GeminiError) as e:
            # Try fallback if primary LLM fails
            logger.warning(f"Primary LLM failed: {e}. Attempting fallback...")
            return self._attempt_fallback(prompt, llm_type, model, max_tokens, temperature)
        
        except Exception as e:
            error_msg = f"Failed to generate response: {e}"
            logger.error(error_msg)
            raise LLMError(error_msg) from e
    
    def _attempt_fallback(
        self,
        prompt: str,
        failed_llm: LLMType,
        model: Optional[str],
        max_tokens: Optional[int],
        temperature: float
    ) -> LLMResponse:
        """
        Attempt fallback to alternative LLM when primary fails.
        
        Args:
            prompt: Input prompt
            failed_llm: The LLM type that failed
            model: Specific model to use
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            
        Returns:
            LLMResponse from fallback LLM
            
        Raises:
            LLMError: If all LLMs fail
        """
        try:
            # Determine fallback LLM
            if failed_llm == LLMType.OLLAMA and self.is_gemini_available():
                logger.info("Falling back to Gemini")
                return self.generate_response_gemini(prompt, "gemini-2.5-pro", max_tokens, temperature)
            elif failed_llm == LLMType.GEMINI and self.is_ollama_available():
                logger.info("Falling back to Ollama")
                return self.generate_response_ollama(prompt, None, max_tokens, temperature)
            else:
                raise LLMError("No fallback LLM available")
                
        except Exception as e:
            error_msg = f"Fallback LLM also failed: {e}"
            logger.error(error_msg)
            raise LLMError(error_msg) from e
    
    def _update_performance_stats(self, llm_type: str, response_time: float, success: bool) -> None:
        """
        Update performance statistics for an LLM.
        
        Args:
            llm_type: Type of LLM ("ollama" or "gemini")
            response_time: Response time in seconds
            success: Whether the request was successful
        """
        stats = self.performance_stats[llm_type]
        
        # Update basic stats
        stats["total_requests"] += 1
        stats["total_time"] += response_time
        
        if success:
            stats["consecutive_failures"] = 0
            stats["last_success_time"] = datetime.now(timezone.utc)
        else:
            stats["failures"] += 1
            stats["consecutive_failures"] += 1
        
        # Update average response time
        if stats["total_requests"] > 0:
            stats["avg_response_time"] = stats["total_time"] / stats["total_requests"]
    
    def _should_prefer_fallback(self, primary_llm: str) -> bool:
        """
        Determine if fallback LLM should be preferred based on performance metrics.
        
        Args:
            primary_llm: Primary LLM type ("ollama" or "gemini")
            
        Returns:
            True if fallback should be preferred
        """
        stats = self.performance_stats[primary_llm]
        
        # Check consecutive failures
        if stats["consecutive_failures"] >= self.fallback_triggers["consecutive_failures"]:
            logger.warning(f"{primary_llm} has {stats['consecutive_failures']} consecutive failures, preferring fallback")
            return True
        
        # Check failure rate (only if we have enough data)
        if stats["total_requests"] >= 5:
            failure_rate = stats["failures"] / stats["total_requests"]
            if failure_rate >= self.fallback_triggers["high_failure_rate"]:
                logger.warning(f"{primary_llm} has high failure rate ({failure_rate:.2%}), preferring fallback")
                return True
        
        # Check average response time
        if stats["avg_response_time"] >= self.fallback_triggers["slow_response_time"]:
            logger.warning(f"{primary_llm} has slow response time ({stats['avg_response_time']:.2f}s), preferring fallback")
            return True
        
        return False
    
    def _adjust_thresholds_based_on_performance(self) -> None:
        """
        Dynamically adjust selection thresholds based on historical performance.
        """
        ollama_stats = self.performance_stats["ollama"]
        gemini_stats = self.performance_stats["gemini"]
        
        # Only adjust if we have enough data
        if ollama_stats["total_requests"] < 5 or gemini_stats["total_requests"] < 5:
            return
        
        # Calculate success rates
        ollama_success_rate = (ollama_stats["total_requests"] - ollama_stats["failures"]) / ollama_stats["total_requests"]
        gemini_success_rate = (gemini_stats["total_requests"] - gemini_stats["failures"]) / gemini_stats["total_requests"]
        
        # Adjust context size threshold based on relative performance
        # Updated ranges for new model capabilities: Gemini 2.5 Pro (250k), Gemma3 27B (128k)
        if ollama_success_rate > gemini_success_rate + 0.1:  # Ollama significantly better
            self.context_size_threshold = min(120000, self.context_size_threshold + 5000)  # Increased max for Gemma3 27B
            logger.info(f"Increased context threshold to {self.context_size_threshold} (Ollama performing better)")
        elif gemini_success_rate > ollama_success_rate + 0.1:  # Gemini significantly better
            self.context_size_threshold = max(50000, self.context_size_threshold - 5000)  # Higher min for better utilization
            logger.info(f"Decreased context threshold to {self.context_size_threshold} (Gemini performing better)")
        
        # Adjust response time threshold based on actual performance
        avg_ollama_time = ollama_stats["avg_response_time"]
        if avg_ollama_time > 0:
            # Set threshold to 1.5x the average Ollama response time, but at least 15 seconds
            new_threshold = max(15.0, avg_ollama_time * 1.5)
            if abs(new_threshold - self.response_time_threshold) > 5.0:  # Only adjust if significant change
                self.response_time_threshold = new_threshold
                logger.info(f"Adjusted response time threshold to {self.response_time_threshold:.1f}s")
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """
        Get performance statistics for all LLMs.
        
        Returns:
            Dictionary with performance statistics
        """
        stats = {}
        
        for llm_type, data in self.performance_stats.items():
            if data["total_requests"] > 0:
                avg_time = data["total_time"] / data["total_requests"]
                success_rate = (data["total_requests"] - data["failures"]) / data["total_requests"]
            else:
                avg_time = 0.0
                success_rate = 0.0
            
            stats[llm_type] = {
                "total_requests": data["total_requests"],
                "total_failures": data["failures"],
                "consecutive_failures": data["consecutive_failures"],
                "average_response_time": avg_time,
                "success_rate": success_rate,
                "last_success_time": data["last_success_time"],
                "available": self.is_ollama_available() if llm_type == "ollama" else self.is_gemini_available(),
                "should_prefer_fallback": self._should_prefer_fallback(llm_type)
            }
        
        return stats
    
    def health_check(self) -> Dict[str, Any]:
        """
        Perform health check on all LLM services.
        
        Returns:
            Health status for each LLM service
        """
        health_status = {}
        
        # Check Ollama
        try:
            if self.ollama_client:
                models = self.ollama_client.list()
                model_list = models.models if hasattr(models, 'models') else []
                health_status["ollama"] = {
                    "status": "healthy",
                    "models_available": len(model_list),
                    "models": [model.model for model in model_list]
                }
            else:
                health_status["ollama"] = {"status": "unavailable", "reason": "Client not initialized"}
        except Exception as e:
            health_status["ollama"] = {"status": "unhealthy", "error": str(e)}
        
        # Check Gemini
        try:
            if self.gemini_client:
                health_status["gemini"] = {
                    "status": "healthy",
                    "models_available": len(self.gemini_models),
                    "models": self.gemini_models
                }
            else:
                health_status["gemini"] = {"status": "unavailable", "reason": "Client not initialized"}
        except Exception as e:
            health_status["gemini"] = {"status": "unhealthy", "error": str(e)}
        
        return health_status