"""
LLM integration system for Amnesia Cero.

This package provides the LLM management system that handles both local (Ollama)
and cloud (Gemini) language model integrations with intelligent selection logic.
"""

from .llm_manager import LLMManager, LLMResponse, LLMSelectionCriteria

__all__ = ["LLMManager", "LLMResponse", "LLMSelectionCriteria"]