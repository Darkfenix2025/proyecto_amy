"""
Document Analyzer for processing and analyzing document content using LLM models.
Provides summarization, question-answering, and analysis capabilities.
"""

import time
import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timezone
from dataclasses import dataclass

from amnesia_cero.llm.llm_manager import LLMManager, LLMType, LLMSelectionCriteria, QueryComplexity
from amnesia_cero.utils.logging import get_logger
from amnesia_cero.utils.exceptions import DocumentProcessingError

logger = get_logger("document_analyzer")


@dataclass
class AnalysisResult:
    """Result of document analysis operation."""
    success: bool
    result: str
    analysis_type: str
    metadata: Dict[str, Any]
    error: Optional[str] = None
    processing_time: float = 0.0
    llm_used: Optional[str] = None
    timestamp: datetime = None

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now(timezone.utc)


class DocumentAnalyzer:
    """
    Document analyzer that uses LLM models to analyze and summarize document content.

    Provides various analysis capabilities including summarization, question-answering,
    key point extraction, and topic identification.
    """

    def __init__(self, llm_manager: Optional[LLMManager] = None):
        """
        Initialize the document analyzer.

        Args:
            llm_manager: LLM manager instance (creates new one if not provided)
        """
        self.llm_manager = llm_manager or LLMManager()
        # Updated for new model capabilities: Gemini 2.5 Pro (250k tokens ≈ 1M chars), Gemma3 27B (128k tokens ≈ 500k chars)
        self.max_content_length = 500000  # Characters - increased for larger context windows

    def _prepare_content_for_analysis(self, content: str, max_length: Optional[int] = None) -> str:
        """
        Prepare content for analysis by truncating if necessary.

        Args:
            content: Document content
            max_length: Maximum content length (uses default if not provided)

        Returns:
            Prepared content
        """
        if max_length is None:
            max_length = self.max_content_length

        if len(content) > max_length:
            # Truncate content while preserving word boundaries
            truncated = content[:max_length]
            last_space = truncated.rfind(' ')
            if last_space > max_length * 0.8:  # Only use word boundary if it's not too short
                truncated = truncated[:last_space]
            return truncated + "\n\n[Content truncated for analysis...]"
        else:
            return content

    def summarize_document(
        self,
        content: str,
        max_length: Optional[int] = None,
        detail_level: str = "medium",
        llm_type: LLMType = LLMType.AUTO
    ) -> AnalysisResult:
        """
        Generate a summary of the document content.

        Args:
            content: Document content to summarize
            max_length: Maximum summary length in tokens (approximate)
            detail_level: Level of detail ("brief", "medium", "detailed")
            llm_type: LLM type to use for summarization

        Returns:
            AnalysisResult with summary
        """
        start_time = time.time()

        try:
            # Prepare content
            prepared_content = self._prepare_content_for_analysis(content)

            # Create detail-specific prompts
            detail_prompts = {
                "brief": "Provide a brief summary in 2-3 sentences.",
                "medium": "Provide a concise summary highlighting the main points and key information.",
                "detailed": "Provide a comprehensive summary covering all major sections and important details."
            }

            prompt = f"""
Please summarize the following document content:

{prepared_content}

{detail_prompts.get(detail_level, detail_prompts["medium"])}

Summary:"""

            # Create selection criteria for summarization task
            criteria = LLMSelectionCriteria(
                query_complexity=QueryComplexity.SUMMARY,
                context_size=len(prepared_content) // 4,  # Rough token estimation
                max_tokens=max_length or 1000,
                requires_reasoning=False,
                privacy_sensitive=False,  # Summaries are generally not privacy-sensitive
                response_time_priority=True
            )

            # Generate summary
            response = self.llm_manager.generate_response(
                prompt=prompt,
                llm_type=llm_type,
                criteria=criteria,
                temperature=0.3  # Lower temperature for more consistent summaries
            )

            processing_time = time.time() - start_time

            return AnalysisResult(
                success=True,
                result=response.content,
                analysis_type="summary",
                metadata={
                    "detail_level": detail_level,
                    "original_content_length": len(content),
                    "processed_content_length": len(prepared_content),
                    "summary_length": len(response.content)
                },
                processing_time=processing_time,
                llm_used=response.model_name
            )

        except Exception as e:
            processing_time = time.time() - start_time

            return AnalysisResult(
                success=False,
                result="",
                analysis_type="summary",
                metadata={"original_content_length": len(content)},
                error=str(e),
                processing_time=processing_time
            )

    def answer_question(
        self,
        content: str,
        question: str,
        llm_type: LLMType = LLMType.AUTO
    ) -> AnalysisResult:
        """
        Answer a specific question about the document content.

        Args:
            content: Document content
            question: Question to answer
            llm_type: LLM type to use

        Returns:
            AnalysisResult with answer
        """
        start_time = time.time()

        try:
            # Prepare content
            prepared_content = self._prepare_content_for_analysis(content)

            prompt = f"""
Based on the following document content, please answer the question accurately and comprehensively:

Document Content:
{prepared_content}

Question: {question}

Answer:"""

            # Create selection criteria for question-answering
            criteria = LLMSelectionCriteria(
                query_complexity=QueryComplexity.MODERATE,
                context_size=len(prepared_content) // 4,
                max_tokens=1500,
                requires_reasoning=True,
                privacy_sensitive=False,
                response_time_priority=False
            )

            # Generate answer
            response = self.llm_manager.generate_response(
                prompt=prompt,
                llm_type=llm_type,
                criteria=criteria,
                temperature=0.2  # Lower temperature for factual answers
            )

            processing_time = time.time() - start_time

            return AnalysisResult(
                success=True,
                result=response.content,
                analysis_type="question_answering",
                metadata={
                    "question": question,
                    "original_content_length": len(content),
                    "processed_content_length": len(prepared_content),
                    "answer_length": len(response.content)
                },
                processing_time=processing_time,
                llm_used=response.model_name
            )

        except Exception as e:
            processing_time = time.time() - start_time

            return AnalysisResult(
                success=False,
                result="",
                analysis_type="question_answering",
                metadata={"question": question, "original_content_length": len(content)},
                error=str(e),
                processing_time=processing_time
            )

    def extract_key_points(
        self,
        content: str,
        max_points: int = 10,
        llm_type: LLMType = LLMType.AUTO
    ) -> AnalysisResult:
        """
        Extract key points from the document.

        Args:
            content: Document content
            max_points: Maximum number of key points to extract
            llm_type: LLM type to use

        Returns:
            AnalysisResult with key points
        """
        start_time = time.time()

        try:
            # Prepare content
            prepared_content = self._prepare_content_for_analysis(content)

            prompt = f"""
Please extract the {max_points} most important key points from the following document content.
Present each key point as a clear, concise bullet point:

{prepared_content}

Key Points (maximum {max_points}):"""

            # Create selection criteria
            criteria = LLMSelectionCriteria(
                query_complexity=QueryComplexity.MODERATE,
                context_size=len(prepared_content) // 4,
                max_tokens=max_points * 100,  # Estimate tokens for key points
                requires_reasoning=True,
                privacy_sensitive=False,
                response_time_priority=True
            )

            # Generate key points
            response = self.llm_manager.generate_response(
                prompt=prompt,
                llm_type=llm_type,
                criteria=criteria,
                temperature=0.3
            )

            processing_time = time.time() - start_time

            return AnalysisResult(
                success=True,
                result=response.content,
                analysis_type="key_points",
                metadata={
                    "max_points": max_points,
                    "original_content_length": len(content),
                    "processed_content_length": len(prepared_content)
                },
                processing_time=processing_time,
                llm_used=response.model_name
            )

        except Exception as e:
            processing_time = time.time() - start_time

            return AnalysisResult(
                success=False,
                result="",
                analysis_type="key_points",
                metadata={"max_points": max_points, "original_content_length": len(content)},
                error=str(e),
                processing_time=processing_time
            )

    def identify_topics(
        self,
        content: str,
        max_topics: int = 5,
        llm_type: LLMType = LLMType.AUTO
    ) -> AnalysisResult:
        """
        Identify main topics in the document.

        Args:
            content: Document content
            max_topics: Maximum number of topics to identify
            llm_type: LLM type to use

        Returns:
            AnalysisResult with identified topics
        """
        start_time = time.time()

        try:
            # Prepare content
            prepared_content = self._prepare_content_for_analysis(content)

            prompt = f"""
Please identify the {max_topics} main topics or themes in the following document content.
Present each topic as a clear, concise phrase:

{prepared_content}

Main Topics (maximum {max_topics}):"""

            # Create selection criteria
            criteria = LLMSelectionCriteria(
                query_complexity=QueryComplexity.MODERATE,
                context_size=len(prepared_content) // 4,
                max_tokens=max_topics * 50,
                requires_reasoning=True,
                privacy_sensitive=False,
                response_time_priority=True
            )

            # Generate topics
            response = self.llm_manager.generate_response(
                prompt=prompt,
                llm_type=llm_type,
                criteria=criteria,
                temperature=0.4
            )

            processing_time = time.time() - start_time

            return AnalysisResult(
                success=True,
                result=response.content,
                analysis_type="topic_identification",
                metadata={
                    "max_topics": max_topics,
                    "original_content_length": len(content),
                    "processed_content_length": len(prepared_content)
                },
                processing_time=processing_time,
                llm_used=response.model_name
            )

        except Exception as e:
            processing_time = time.time() - start_time

            return AnalysisResult(
                success=False,
                result="",
                analysis_type="topic_identification",
                metadata={"max_topics": max_topics, "original_content_length": len(content)},
                error=str(e),
                processing_time=processing_time
            )

    def analyze_sentiment(
        self,
        content: str,
        llm_type: LLMType = LLMType.AUTO
    ) -> AnalysisResult:
        """
        Analyze the sentiment of the document content.

        Args:
            content: Document content
            llm_type: LLM type to use

        Returns:
            AnalysisResult with sentiment analysis
        """
        start_time = time.time()

        try:
            # Prepare content (use smaller sample for sentiment analysis)
            sample_content = self._prepare_content_for_analysis(content, max_length=5000)

            prompt = f"""
Please analyze the sentiment of the following document content.
Provide a clear assessment of whether the overall tone is positive, negative, neutral, or mixed.
Also identify any specific emotional indicators:

{sample_content}

Sentiment Analysis:"""

            # Create selection criteria
            criteria = LLMSelectionCriteria(
                query_complexity=QueryComplexity.SIMPLE,
                context_size=len(sample_content) // 4,
                max_tokens=500,
                requires_reasoning=False,
                privacy_sensitive=False,
                response_time_priority=True
            )

            # Generate sentiment analysis
            response = self.llm_manager.generate_response(
                prompt=prompt,
                llm_type=llm_type,
                criteria=criteria,
                temperature=0.2
            )

            processing_time = time.time() - start_time

            return AnalysisResult(
                success=True,
                result=response.content,
                analysis_type="sentiment_analysis",
                metadata={
                    "original_content_length": len(content),
                    "sample_content_length": len(sample_content)
                },
                processing_time=processing_time,
                llm_used=response.model_name
            )

        except Exception as e:
            processing_time = time.time() - start_time

            return AnalysisResult(
                success=False,
                result="",
                analysis_type="sentiment_analysis",
                metadata={"original_content_length": len(content)},
                error=str(e),
                processing_time=processing_time
            )