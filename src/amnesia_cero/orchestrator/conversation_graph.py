"""
LangGraph StatefulGraph implementation for conversation flow management.
This module implements the conversation workflow using LangGraph's StatefulGraph
to manage the complete conversation lifecycle including context retrieval,
LLM selection, response generation, and memory updates.
"""

import uuid
import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, TypedDict, Annotated
from dataclasses import asdict

from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage

from amnesia_cero.memory.vector_memory_optimized import OptimizedVectorMemory as VectorMemory
from amnesia_cero.memory.structured_memory import StructuredMemory
from amnesia_cero.memory.raw_memory import RawMemory
from amnesia_cero.context.context_injector_optimized import OptimizedContextInjector as ContextInjector
from amnesia_cero.llm.llm_manager import LLMManager, LLMSelectionCriteria, QueryComplexity, LLMType
from amnesia_cero.models.conversation import Conversation, Session
from amnesia_cero.models.user_profile import UserProfile
from amnesia_cero.utils.logging import get_logger
from amnesia_cero.utils.exceptions import ConversationError

logger = get_logger("conversation_graph")


class ConversationState(TypedDict):
    """State structure for the conversation graph."""
    # Input/Output
    messages: Annotated[List[BaseMessage], add_messages]
    user_message: str
    assistant_response: str
    
    # Session and user context
    session_id: str
    user_id: Optional[str]
    
    # Context and memory
    retrieved_context: Dict[str, Any]
    augmented_prompt: str
    context_tokens: int
    
    # Query analysis
    query_complexity: str
    query_type: str
    requires_enhanced_context: bool
    
    # LLM selection and response
    selected_llm: str
    llm_selection_criteria: Dict[str, Any]
    response_metadata: Dict[str, Any]
    
    # Response validation
    response_quality_score: float
    response_validated: bool
    regeneration_count: int
    
    # Memory updates
    conversation_stored: bool
    profile_updated: bool
    session_summarized: bool
    
    # State persistence
    state_checkpoint: Dict[str, Any]
    conversation_turn: int
    
    # Error handling
    error: Optional[str]
    retry_count: int


class ConversationGraph:
    """
    LangGraph StatefulGraph implementation for managing conversation workflows.
    
    This class orchestrates the complete conversation flow including:
    - Context retrieval from memory systems
    - LLM selection based on query complexity
    - Response generation with appropriate LLM
    - Memory updates and profile learning
    """
    
    def __init__(
        self,
        vector_memory: VectorMemory,
        structured_memory: StructuredMemory,
        raw_memory: RawMemory,
        context_injector: ContextInjector,
        llm_manager: LLMManager
    ):
        """
        Initialize the conversation graph with required components.
        
        Args:
            vector_memory: Vector memory system for semantic search
            structured_memory: Structured memory for summaries and profiles
            raw_memory: Raw memory for conversation logs
            context_injector: Context injection protocol manager
            llm_manager: LLM management system
        """
        self.vector_memory = vector_memory
        self.structured_memory = structured_memory
        self.raw_memory = raw_memory
        self.context_injector = context_injector
        self.llm_manager = llm_manager
        
        # Build the state graph
        self.graph = self._build_graph()
        
        logger.info("ConversationGraph initialized")
    
    def _build_graph(self) -> StateGraph:
        """
        Build the LangGraph StatefulGraph for conversation flow with advanced routing.
        
        Returns:
            Configured StateGraph instance
        """
        # Create the state graph
        workflow = StateGraph(ConversationState)
        
        # Add nodes for each step in the conversation flow
        workflow.add_node("initialize_conversation", self._initialize_conversation)
        workflow.add_node("retrieve_context", self._retrieve_context)
        workflow.add_node("analyze_query_complexity", self._analyze_query_complexity)
        workflow.add_node("select_llm", self._select_llm)
        workflow.add_node("generate_response", self._generate_response)
        workflow.add_node("validate_response", self._validate_response)
        workflow.add_node("update_memories", self._update_memories)
        workflow.add_node("handle_error", self._handle_error)
        workflow.add_node("handle_complex_query", self._handle_complex_query)
        workflow.add_node("handle_simple_query", self._handle_simple_query)
        
        # Define the conversation flow
        workflow.set_entry_point("initialize_conversation")
        
        # Initial flow
        workflow.add_edge("initialize_conversation", "retrieve_context")
        
        # Conditional routing based on context retrieval success
        workflow.add_conditional_edges(
            "retrieve_context",
            self._should_handle_error,
            {
                "error": "handle_error",
                "continue": "analyze_query_complexity"
            }
        )
        
        # Route based on query complexity analysis
        workflow.add_conditional_edges(
            "analyze_query_complexity",
            self._route_by_complexity,
            {
                "simple": "handle_simple_query",
                "complex": "handle_complex_query",
                "moderate": "select_llm",
                "summary": "handle_complex_query"
            }
        )
        
        # Simple query handling (fast path)
        workflow.add_edge("handle_simple_query", "select_llm")
        
        # Complex query handling (enhanced context)
        workflow.add_edge("handle_complex_query", "select_llm")
        
        # LLM selection and response generation
        workflow.add_edge("select_llm", "generate_response")
        
        # Response validation and retry logic
        workflow.add_conditional_edges(
            "generate_response",
            self._should_retry_or_error,
            {
                "retry": "select_llm",
                "error": "handle_error",
                "continue": "validate_response"
            }
        )
        
        # Response validation routing
        workflow.add_conditional_edges(
            "validate_response",
            self._should_regenerate_response,
            {
                "regenerate": "select_llm",
                "continue": "update_memories",
                "error": "handle_error"
            }
        )
        
        # Memory updates
        workflow.add_conditional_edges(
            "update_memories",
            self._should_handle_memory_error,
            {
                "error": "handle_error",
                "continue": END
            }
        )
        
        workflow.add_edge("handle_error", END)
        
        return workflow.compile()
    
    def _initialize_conversation(self, state: ConversationState) -> ConversationState:
        """
        Initialize conversation state and extract user message.
        
        Args:
            state: Current conversation state
            
        Returns:
            Updated state with initialized values
        """
        try:
            # Extract user message from the latest message
            if state["messages"]:
                latest_message = state["messages"][-1]
                if isinstance(latest_message, HumanMessage):
                    state["user_message"] = latest_message.content
                else:
                    raise ConversationError("Latest message is not from user")
            else:
                raise ConversationError("No messages provided")
            
            # Initialize session if not provided
            if not state.get("session_id"):
                state["session_id"] = str(uuid.uuid4())
            
            # Initialize other state values
            state["retrieved_context"] = {}
            state["augmented_prompt"] = ""
            state["context_tokens"] = 0
            state["query_complexity"] = ""
            state["query_type"] = ""
            state["requires_enhanced_context"] = False
            state["response_quality_score"] = 0.0
            state["response_validated"] = False
            state["regeneration_count"] = 0
            state["conversation_stored"] = False
            state["profile_updated"] = False
            state["session_summarized"] = False
            state["state_checkpoint"] = {}
            state["conversation_turn"] = self._get_conversation_turn(state["session_id"])
            state["error"] = None
            state["retry_count"] = 0
            
            # Save initial state checkpoint
            self._save_state_checkpoint(state)
            
            logger.info(f"Initialized conversation for session {state['session_id']}")
            return state
            
        except Exception as e:
            logger.error(f"Failed to initialize conversation: {e}")
            state["error"] = f"Initialization failed: {e}"
            return state
    
    def _retrieve_context(self, state: ConversationState) -> ConversationState:
        """
        Retrieve relevant context from memory systems.
        
        Args:
            state: Current conversation state
            
        Returns:
            Updated state with retrieved context
        """
        try:
            user_message = state["user_message"]
            session_id = state["session_id"]
            
            # Use context injector to build augmented prompt
            try:
                # For now, use a simplified synchronous approach to get context
                # Get recent conversations from the session
                recent_conversations = []
                try:
                    if hasattr(self, 'raw_memory') and self.raw_memory:
                        recent_conversations = self.raw_memory.get_session_conversations(session_id)[-3:]  # Last 3 conversations
                    elif hasattr(self, 'orchestrator') and self.orchestrator and self.orchestrator.raw_memory:
                        recent_conversations = self.orchestrator.raw_memory.get_session_conversations(session_id)[-3:]
                except Exception as mem_error:
                    logger.debug(f"Could not retrieve recent conversations: {mem_error}")
                
                # Build context from multiple sources
                context_parts = []
                context_sources = []
                
                # 1. Add user profile information (structured + vectorial)
                try:
                    # Get structured profile (use consistent global_user ID)
                    user_profile = self.structured_memory.get_user_profile("global_user")
                    profile_info = []
                    
                    if user_profile and user_profile.get('profile'):
                        profile_data = user_profile['profile']
                        
                        if 'personal_info' in profile_data:
                            personal = profile_data['personal_info']
                            if 'name' in personal:
                                profile_info.append(f"User's name: {personal['name']}")
                            if 'profession' in personal:
                                profile_info.append(f"Profession: {personal['profession']}")
                            if 'location' in personal:
                                profile_info.append(f"Location: {personal['location']}")
                            if 'age' in personal:
                                profile_info.append(f"Age: {personal['age']}")
                        
                        if 'topics_of_interest' in profile_data:
                            topics = profile_data['topics_of_interest']
                            if topics:
                                profile_info.append(f"Interests: {', '.join(topics)}")
                        
                        if 'preferences' in profile_data:
                            prefs = profile_data['preferences']
                            pref_items = [f"{k}: {v}" for k, v in prefs.items()]
                            if pref_items:
                                profile_info.append(f"Preferences: {', '.join(pref_items)}")
                        
                        if 'communication_style' in profile_data:
                            style = profile_data['communication_style']
                            profile_info.append(f"Communication style: {style}")
                    
                    # Get relevant profile embeddings based on current message
                    try:
                        relevant_profile = self.vector_memory.retrieve_relevant_profile_info(
                            query=user_message,
                            user_id="global_user",
                            top_k=3
                        )
                        
                        if relevant_profile:
                            for profile_item in relevant_profile:
                                if isinstance(profile_item, dict) and 'text' in profile_item:
                                    profile_info.append(profile_item['text'])
                                elif isinstance(profile_item, str):
                                    profile_info.append(profile_item)
                    except Exception as vector_error:
                        logger.debug(f"Could not retrieve vectorial profile: {vector_error}")
                    
                    if profile_info:
                        context_parts.append("What I know about you:")
                        # Deduplicate and limit profile info to avoid token overflow
                        unique_profile_info = list(dict.fromkeys(profile_info))[:8]  # Max 8 items
                        context_parts.extend(unique_profile_info)
                        context_sources.append("user_profile")
                        
                except Exception as profile_error:
                    logger.debug(f"Could not retrieve user profile: {profile_error}")
                
                # 2. Add recent conversation history
                if recent_conversations:
                    context_parts.append("\nRecent conversation context:")
                    for conv in recent_conversations[-2:]:  # Only last 2 to save tokens
                        user_msg = conv.get('user_message', '')
                        assistant_msg = conv.get('assistant_response', '')
                        if user_msg and assistant_msg:
                            # Truncate long messages to save tokens
                            user_msg_short = user_msg[:200] + "..." if len(user_msg) > 200 else user_msg
                            assistant_msg_short = assistant_msg[:200] + "..." if len(assistant_msg) > 200 else assistant_msg
                            context_parts.append(f"User: {user_msg_short}")
                            context_parts.append(f"Assistant: {assistant_msg_short}")
                    context_sources.append("session_history")
                
                # 3. Add session summary if available
                try:
                    session_summary = self.structured_memory.get_session_summary(session_id)
                    if session_summary and session_summary.get('summary'):
                        context_parts.append(f"\nSession Summary: {session_summary['summary']}")
                        context_sources.append("session_summary")
                except Exception as summary_error:
                    logger.debug(f"Could not retrieve session summary: {summary_error}")
                
                # Build final prompt with system instructions
                if context_parts:
                    context_text = "\n".join(context_parts)
                    
                    # Add system instructions for using the context (optimized for speed)
                    system_instruction = """You are Amnesia Cero, an AI with perfect memory. Use the user information above to personalize responses. Be concise and helpful."""
                    
                    augmented_prompt = f"{system_instruction}\n\n{context_text}\n\nCurrent user message: {user_message}"
                    context_tokens = self.context_injector.estimate_token_count(context_text + system_instruction)
                    context_info = {"total_tokens": context_tokens, "sources": context_sources}
                    logger.info(f"Context injection completed with {context_tokens} tokens from {', '.join(context_sources)}")
                else:
                    # Even without context, remind the AI of its memory capabilities (concise)
                    system_instruction = """You are Amnesia Cero, an AI with perfect memory. You learn and remember everything for future conversations."""
                    
                    augmented_prompt = f"{system_instruction}\n\nCurrent user message: {user_message}"
                    context_tokens = self.context_injector.estimate_token_count(system_instruction)
                    context_info = {"total_tokens": context_tokens, "sources": ["system_instruction"]}
                    logger.info("No user context available, using system instruction only")
                    
            except Exception as context_error:
                logger.warning(f"Context injection failed, using original message: {context_error}")
                augmented_prompt = user_message
                context_info = {"total_tokens": 0, "sources": []}
            
            state["augmented_prompt"] = augmented_prompt
            state["retrieved_context"] = context_info
            state["context_tokens"] = context_info.get("total_tokens", 0)
            
            logger.info(f"Retrieved context with {state['context_tokens']} tokens")
            return state
            
        except Exception as e:
            logger.error(f"Failed to retrieve context: {e}")
            state["error"] = f"Context retrieval failed: {e}"
            return state
    
    def _analyze_query_complexity(self, state: ConversationState) -> ConversationState:
        """
        Analyze query complexity and determine routing strategy.
        
        Args:
            state: Current conversation state
            
        Returns:
            Updated state with complexity analysis
        """
        try:
            user_message = state["user_message"]
            
            # Analyze query complexity
            query_complexity = self.llm_manager.analyze_query_complexity(user_message)
            state["query_complexity"] = query_complexity.value
            
            # Determine query type
            query_type = self._determine_query_type(user_message)
            state["query_type"] = query_type
            
            # Determine if enhanced context is needed
            state["requires_enhanced_context"] = self._requires_enhanced_context(
                query_complexity, query_type, state["context_tokens"]
            )
            
            # Create state checkpoint for potential rollback
            state["state_checkpoint"] = {
                "query_complexity": state["query_complexity"],
                "query_type": state["query_type"],
                "context_tokens": state["context_tokens"]
            }
            
            logger.info(f"Query analysis: complexity={query_complexity.value}, type={query_type}")
            return state
            
        except Exception as e:
            logger.error(f"Failed to analyze query complexity: {e}")
            state["error"] = f"Query analysis failed: {e}"
            return state
    
    def _determine_query_type(self, user_message: str) -> str:
        """
        Determine the type of query for specialized handling.
        
        Args:
            user_message: User's input message
            
        Returns:
            Query type classification
        """
        message_lower = user_message.lower()
        
        # Question types
        if any(word in message_lower for word in ["what", "how", "why", "when", "where", "who"]):
            return "question"
        
        # Request types
        if any(word in message_lower for word in ["please", "can you", "could you", "help me"]):
            return "request"
        
        # Task types
        if any(word in message_lower for word in ["create", "generate", "write", "make", "build"]):
            return "task"
        
        # Analysis types
        if any(word in message_lower for word in ["analyze", "compare", "evaluate", "explain"]):
            return "analysis"
        
        # Conversation types
        if any(word in message_lower for word in ["hello", "hi", "thanks", "goodbye"]):
            return "conversation"
        
        return "general"
    
    def _requires_enhanced_context(self, complexity: QueryComplexity, query_type: str, context_tokens: int) -> bool:
        """
        Determine if enhanced context retrieval is needed.
        
        Args:
            complexity: Query complexity level
            query_type: Type of query
            context_tokens: Current context token count
            
        Returns:
            True if enhanced context is needed
        """
        # Complex queries always need enhanced context
        if complexity in [QueryComplexity.COMPLEX, QueryComplexity.SUMMARY]:
            return True
        
        # Analysis and task queries benefit from enhanced context
        if query_type in ["analysis", "task"]:
            return True
        
        # If we have very little context, enhance it
        if context_tokens < 100:
            return True
        
        return False
    
    def _handle_simple_query(self, state: ConversationState) -> ConversationState:
        """
        Handle simple queries with optimized processing.
        
        Args:
            state: Current conversation state
            
        Returns:
            Updated state for simple query processing
        """
        try:
            # For simple queries, we can use a more direct approach
            # Prefer local LLM for speed and privacy
            state["llm_selection_criteria"] = {
                "query_complexity": state["query_complexity"],
                "context_size": state["context_tokens"],
                "prefer_local": True,
                "fast_response": True
            }
            
            logger.info("Configured for simple query processing")
            return state
            
        except Exception as e:
            logger.error(f"Failed to handle simple query: {e}")
            state["error"] = f"Simple query handling failed: {e}"
            return state
    
    def _handle_complex_query(self, state: ConversationState) -> ConversationState:
        """
        Handle complex queries with enhanced processing.
        
        Args:
            state: Current conversation state
            
        Returns:
            Updated state for complex query processing
        """
        try:
            # For complex queries, enhance context if needed
            if state["requires_enhanced_context"]:
                # Retrieve additional context
                enhanced_context = self._retrieve_enhanced_context(
                    state["user_message"], 
                    state["session_id"]
                )
                
                # Update context information
                state["retrieved_context"].update(enhanced_context)
                state["context_tokens"] += enhanced_context.get("additional_tokens", 0)
                
                # Rebuild augmented prompt with enhanced context
                enhanced_prompt = self._build_enhanced_prompt(
                    state["user_message"],
                    state["retrieved_context"]
                )
                state["augmented_prompt"] = enhanced_prompt
            
            # Configure for complex query processing
            state["llm_selection_criteria"] = {
                "query_complexity": state["query_complexity"],
                "context_size": state["context_tokens"],
                "prefer_cloud": True,  # Cloud LLMs often better for complex reasoning
                "enhanced_processing": True
            }
            
            logger.info("Configured for complex query processing")
            return state
            
        except Exception as e:
            logger.error(f"Failed to handle complex query: {e}")
            state["error"] = f"Complex query handling failed: {e}"
            return state
    
    def _retrieve_enhanced_context(self, user_message: str, session_id: str) -> Dict[str, Any]:
        """
        Retrieve enhanced context for complex queries.
        
        Args:
            user_message: User's input message
            session_id: Session identifier
            
        Returns:
            Enhanced context information
        """
        try:
            # Retrieve more conversation history
            extended_conversations = self.vector_memory.retrieve_relevant_conversations(
                query=user_message,
                top_k=10  # More context for complex queries
            )
            
            # Get broader profile information
            extended_profile = self.vector_memory.retrieve_relevant_profile_info(
                query=user_message,
                top_k=5
            )
            
            # Calculate additional tokens
            additional_tokens = len(str(extended_conversations)) // 4 + len(str(extended_profile)) // 4
            
            return {
                "extended_conversations": extended_conversations,
                "extended_profile": extended_profile,
                "additional_tokens": additional_tokens
            }
            
        except Exception as e:
            logger.error(f"Failed to retrieve enhanced context: {e}")
            return {"additional_tokens": 0}
    
    def _build_enhanced_prompt(self, user_message: str, context: Dict[str, Any]) -> str:
        """
        Build enhanced prompt with additional context.
        
        Args:
            user_message: User's input message
            context: Retrieved context information
            
        Returns:
            Enhanced prompt string
        """
        # This is a simplified implementation
        # In practice, this would use the context injector with enhanced parameters
        base_prompt = context.get("augmented_prompt", user_message)
        
        # Add extended context if available
        if "extended_conversations" in context:
            base_prompt += f"\n\nAdditional Context: {context['extended_conversations']}"
        
        if "extended_profile" in context:
            base_prompt += f"\n\nUser Profile: {context['extended_profile']}"
        
        return base_prompt
    
    def _select_llm(self, state: ConversationState) -> ConversationState:
        """
        Select appropriate LLM based on query complexity and context.
        
        Args:
            state: Current conversation state
            
        Returns:
            Updated state with LLM selection
        """
        try:
            user_message = state["user_message"]
            context_tokens = state["context_tokens"]
            
            # Analyze query complexity
            query_complexity = self.llm_manager.analyze_query_complexity(user_message)
            
            # Create selection criteria
            criteria = LLMSelectionCriteria(
                query_complexity=query_complexity,
                context_size=context_tokens,
                max_tokens=2000,  # Default max tokens
                privacy_sensitive=True,  # Default to privacy-sensitive
                response_time_priority=True
            )
            
            # Select LLM
            selected_llm = self.llm_manager.select_llm(criteria)
            
            state["selected_llm"] = selected_llm.value
            state["llm_selection_criteria"] = {
                "query_complexity": query_complexity.value,
                "context_size": context_tokens,
                "selected_llm": selected_llm.value
            }
            
            logger.info(f"Selected LLM: {selected_llm.value} for {query_complexity.value} query")
            return state
            
        except Exception as e:
            logger.error(f"Failed to select LLM: {e}")
            state["error"] = f"LLM selection failed: {e}"
            return state
    
    def _generate_response(self, state: ConversationState) -> ConversationState:
        """
        Generate response using selected LLM.
        
        Args:
            state: Current conversation state
            
        Returns:
            Updated state with generated response
        """
        try:
            augmented_prompt = state["augmented_prompt"]
            selected_llm = LLMType(state["selected_llm"])
            
            # Generate response
            llm_response = self.llm_manager.generate_response(
                prompt=augmented_prompt,
                llm_type=selected_llm,
                temperature=0.7
            )
            
            state["assistant_response"] = llm_response.content
            state["response_metadata"] = {
                "llm_type": llm_response.llm_type.value,
                "model_name": llm_response.model_name,
                "response_time": llm_response.response_time,
                "token_count": llm_response.token_count,
                "finish_reason": llm_response.finish_reason
            }
            
            # Add AI message to conversation
            ai_message = AIMessage(content=llm_response.content)
            state["messages"].append(ai_message)
            
            logger.info(f"Generated response using {llm_response.llm_type.value} in {llm_response.response_time:.2f}s")
            return state
            
        except Exception as e:
            logger.error(f"Failed to generate response: {e}")
            state["error"] = f"Response generation failed: {e}"
            state["retry_count"] = state.get("retry_count", 0) + 1
            return state
    
    def _validate_response(self, state: ConversationState) -> ConversationState:
        """
        Validate the generated response quality.
        
        Args:
            state: Current conversation state
            
        Returns:
            Updated state with validation results
        """
        try:
            response = state["assistant_response"]
            user_message = state["user_message"]
            
            # Calculate response quality score
            quality_score = self._calculate_response_quality(response, user_message)
            state["response_quality_score"] = quality_score
            
            # Determine if response is acceptable
            min_quality_threshold = 0.5  # Configurable threshold
            state["response_validated"] = quality_score >= min_quality_threshold
            
            if not state["response_validated"]:
                state["regeneration_count"] = state.get("regeneration_count", 0) + 1
                logger.warning(f"Response quality below threshold: {quality_score:.2f}")
            else:
                logger.info(f"Response validated with quality score: {quality_score:.2f}")
            
            return state
            
        except Exception as e:
            logger.error(f"Failed to validate response: {e}")
            state["error"] = f"Response validation failed: {e}"
            return state
    
    def _calculate_response_quality(self, response: str, user_message: str) -> float:
        """
        Calculate response quality score based on various metrics.
        
        Args:
            response: Generated response
            user_message: Original user message
            
        Returns:
            Quality score between 0.0 and 1.0
        """
        score = 0.0
        
        # Basic length check (not too short, not too long)
        if 10 <= len(response) <= 2000:
            score += 0.4
        elif len(response) > 5:
            score += 0.2
        
        # Check for coherence (simple heuristics)
        if response.strip() and not response.startswith("I apologize"):
            score += 0.3
        
        # Check for relevance (keyword overlap)
        user_words = set(user_message.lower().split())
        response_words = set(response.lower().split())
        if user_words & response_words:  # Has common words
            score += 0.1
        
        # Check for completeness (ends with proper punctuation)
        if response.strip().endswith(('.', '!', '?')):
            score += 0.1
        
        # Check for helpfulness indicators
        helpful_indicators = ["here", "you can", "try", "consider", "example", "is", "are", "the"]
        if any(indicator in response.lower() for indicator in helpful_indicators):
            score += 0.1
        
        return min(score, 1.0)
    
    def _update_memories(self, state: ConversationState) -> ConversationState:
        """
        Update memory systems with conversation data.
        
        Args:
            state: Current conversation state
            
        Returns:
            Updated state with memory update status
        """
        try:
            # Create conversation object
            conversation = Conversation(
                id=str(uuid.uuid4()),
                timestamp=datetime.now(timezone.utc),
                user_message=state["user_message"],
                assistant_response=state["assistant_response"],
                context_used=list(state["retrieved_context"].keys()),
                llm_used=state["selected_llm"],
                session_id=state["session_id"],
                user_id=state.get("user_id"),
                metadata=state["response_metadata"]
            )
            
            # Store in raw memory
            self.raw_memory.store_conversation_log(conversation, state["session_id"])
            
            # Store conversation embedding in vector memory (skip if embedding fails)
            try:
                self.vector_memory.store_conversation_embedding(
                    conversation=conversation,
                    text_override=f"{conversation.user_message} {conversation.assistant_response}"
                )
                logger.info("Conversation embedding stored successfully")
            except Exception as embedding_error:
                logger.warning(f"Failed to store embedding (non-critical): {embedding_error}")
                # Continue without embeddings for now
            
            state["conversation_stored"] = True
            
            # Check if we need to compress memory (every 10k tokens approximately)
            self._check_and_compress_memory(state["session_id"])
            
            # Always update global user profile for persistent learning
            user_id = "global_user"  # Use a consistent global user ID
            
            # Extract profile information from conversation
            profile_updates = self._extract_profile_updates(conversation)
            if profile_updates:
                try:
                    # Update structured memory (JSON profile)
                    # First get existing profile or create new one
                    try:
                        existing_profile_data = self.structured_memory.get_user_profile(user_id)
                        if existing_profile_data and existing_profile_data.get('profile'):
                            # Merge with existing profile
                            current_profile = existing_profile_data['profile']
                            for key, value in profile_updates.items():
                                if key in current_profile:
                                    if isinstance(current_profile[key], dict) and isinstance(value, dict):
                                        current_profile[key].update(value)
                                    elif isinstance(current_profile[key], list) and isinstance(value, list):
                                        # Merge lists, avoiding duplicates
                                        current_profile[key] = list(set(current_profile[key] + value))
                                    else:
                                        current_profile[key] = value
                                else:
                                    current_profile[key] = value
                        else:
                            current_profile = profile_updates
                    except:
                        current_profile = profile_updates
                    
                    # Create UserProfile object (simplified - we'll store directly in JSON)
                    # For now, just update the JSON directly
                    self._update_profile_json_directly(user_id, current_profile)
                    
                    # Also store profile updates as embeddings for semantic search
                    self._store_profile_embeddings(profile_updates, conversation)
                    
                    state["profile_updated"] = True
                    logger.info(f"Global profile updated with: {list(profile_updates.keys())}")
                except Exception as profile_error:
                    logger.warning(f"Failed to update profile: {profile_error}")
                    state["profile_updated"] = False
            else:
                # Even if no explicit profile updates, learn communication patterns
                self._learn_communication_patterns(conversation)
                state["profile_updated"] = True
            
            # Update session summary (background task simulation)
            self._update_session_summary(state["session_id"], conversation)
            state["session_summarized"] = True
            
            logger.info(f"Updated memories for conversation {conversation.id}")
            return state
            
        except Exception as e:
            logger.error(f"Failed to update memories: {e}")
            state["error"] = f"Memory update failed: {e}"
            return state
    
    def _handle_error(self, state: ConversationState) -> ConversationState:
        """
        Handle errors in the conversation flow.
        
        Args:
            state: Current conversation state with error
            
        Returns:
            Updated state with error handling
        """
        error_message = state.get("error", "Unknown error occurred")
        logger.error(f"Handling conversation error: {error_message}")
        
        # Create error response
        state["assistant_response"] = (
            "I apologize, but I encountered an error while processing your request. "
            "Please try again or rephrase your question."
        )
        
        # Add error message to conversation
        ai_message = AIMessage(content=state["assistant_response"])
        state["messages"].append(ai_message)
        
        return state
    
    def _should_handle_error(self, state: ConversationState) -> str:
        """
        Determine if error handling is needed after context retrieval.
        
        Args:
            state: Current conversation state
            
        Returns:
            "error" if error handling needed, "continue" otherwise
        """
        return "error" if state.get("error") else "continue"
    
    def _route_by_complexity(self, state: ConversationState) -> str:
        """
        Route conversation based on query complexity analysis.
        
        Args:
            state: Current conversation state
            
        Returns:
            Route destination based on complexity
        """
        complexity = state.get("query_complexity", "moderate")
        
        if complexity == "simple":
            return "simple"
        elif complexity in ["complex", "summary"]:
            return "complex"
        else:
            return "moderate"
    
    def _should_regenerate_response(self, state: ConversationState) -> str:
        """
        Determine if response should be regenerated based on validation.
        
        Args:
            state: Current conversation state
            
        Returns:
            "regenerate", "continue", or "error" based on validation
        """
        if state.get("error"):
            return "error"
        
        if not state.get("response_validated", True):
            regeneration_count = state.get("regeneration_count", 0)
            if regeneration_count < 2:  # Allow up to 2 regenerations
                logger.info(f"Regenerating response (attempt {regeneration_count + 1})")
                return "regenerate"
            else:
                logger.warning("Max regenerations reached, proceeding with current response")
                return "continue"
        
        return "continue"
    
    def _should_handle_memory_error(self, state: ConversationState) -> str:
        """
        Determine if memory update errors should be handled.
        
        Args:
            state: Current conversation state
            
        Returns:
            "error" if memory error handling needed, "continue" otherwise
        """
        return "error" if state.get("error") else "continue"
    
    def _should_retry_or_error(self, state: ConversationState) -> str:
        """
        Determine if retry is needed after response generation failure.
        
        Args:
            state: Current conversation state
            
        Returns:
            "retry", "error", or "continue" based on state
        """
        if not state.get("error"):
            return "continue"
        
        retry_count = state.get("retry_count", 0)
        if retry_count < 2:  # Allow up to 2 retries
            logger.info(f"Retrying response generation (attempt {retry_count + 1})")
            state["error"] = None  # Clear error for retry
            return "retry"
        else:
            logger.error("Max retries reached, handling error")
            return "error"
    
    def _extract_profile_updates(self, conversation: Conversation) -> Dict[str, Any]:
        """
        Extract user profile updates from conversation using intelligent pattern matching.
        
        Args:
            conversation: Conversation object to analyze
            
        Returns:
            Dictionary of profile updates
        """
        import re
        
        updates = {}
        user_message = conversation.user_message
        user_message_lower = user_message.lower()
        
        # Extract personal information
        personal_info = {}
        
        # Extract names (patterns like "mi nombre es X", "soy X", "me llamo X")
        name_patterns = [
            r"mi nombre es ([A-Za-z\s]+)",
            r"me llamo ([A-Za-z\s]+)",
            r"soy ([A-Za-z\s]+)(?:\s+y\s|,|\.|$)",
            r"my name is ([A-Za-z\s]+)",
            r"i'm ([A-Za-z\s]+)(?:\s+and\s|,|\.|$)",
            r"i am ([A-Za-z\s]+)(?:\s+and\s|,|\.|$)"
        ]
        
        for pattern in name_patterns:
            match = re.search(pattern, user_message_lower)
            if match:
                name = match.group(1).strip().title()
                if len(name.split()) <= 3 and not any(word in name.lower() for word in ['un', 'una', 'el', 'la', 'muy', 'bastante']):
                    personal_info["name"] = name
                    break
        
        # Extract profession/job
        job_patterns = [
            r"trabajo como ([^,.]+)",
            r"soy ([^,.]*(?:ingeniero|desarrollador|programador|doctor|profesor|estudiante|analista|consultor|diseñador)[^,.]*)",
            r"work as (?:a |an )?([^,.]+)",
            r"i'm (?:a |an )?([^,.]*(?:engineer|developer|programmer|doctor|teacher|student|analyst|consultant|designer)[^,.]*)"
        ]
        
        for pattern in job_patterns:
            match = re.search(pattern, user_message_lower)
            if match:
                job = match.group(1).strip()
                if len(job.split()) <= 5:
                    personal_info["profession"] = job
                    break
        
        # Extract location
        location_patterns = [
            r"vivo en ([A-Za-z\s]+)",
            r"soy de ([A-Za-z\s]+)",
            r"en ([A-Za-z]+(?:\s+[A-Za-z]+)?)\s*[,.]",
            r"live in ([A-Za-z\s]+)",
            r"from ([A-Za-z\s]+)"
        ]
        
        for pattern in location_patterns:
            match = re.search(pattern, user_message_lower)
            if match:
                location = match.group(1).strip().title()
                if len(location.split()) <= 3:
                    personal_info["location"] = location
                    break
        
        # Extract age
        age_patterns = [
            r"tengo (\d+) años",
            r"i'm (\d+) years old",
            r"i am (\d+) years old"
        ]
        
        for pattern in age_patterns:
            match = re.search(pattern, user_message_lower)
            if match:
                age = int(match.group(1))
                if 10 <= age <= 120:  # Reasonable age range
                    personal_info["age"] = age
                    break
        
        if personal_info:
            updates["personal_info"] = personal_info
        
        # Extract topics of interest (enhanced)
        topics = []
        topic_keywords = {
            "programming": ["python", "javascript", "java", "c++", "programming", "code", "coding", "desarrollo", "programación"],
            "artificial_intelligence": ["machine learning", "ai", "ml", "deep learning", "neural networks", "inteligencia artificial", "ia"],
            "data_science": ["data", "analysis", "statistics", "analytics", "datos", "análisis", "estadística"],
            "web_development": ["web", "html", "css", "react", "angular", "vue", "frontend", "backend"],
            "mobile_development": ["android", "ios", "mobile", "app", "aplicación móvil"],
            "gaming": ["games", "gaming", "videojuegos", "juegos"],
            "music": ["music", "música", "guitar", "piano", "singing", "cantar"],
            "sports": ["football", "soccer", "basketball", "tennis", "deporte", "fútbol"],
            "travel": ["travel", "viaje", "tourism", "turismo", "countries", "países"],
            "cooking": ["cooking", "cocina", "recipe", "receta", "food", "comida"],
            "reading": ["books", "libros", "reading", "lectura", "novel", "novela"]
        }
        
        for topic, keywords in topic_keywords.items():
            if any(keyword in user_message_lower for keyword in keywords):
                topics.append(topic)
        
        if topics:
            updates["topics_of_interest"] = topics
        
        # Extract preferences
        preferences = {}
        
        # Color preferences
        color_patterns = [
            r"mi color favorito es (?:el )?([a-z]+)",
            r"me gusta el color ([a-z]+)",
            r"my favorite color is ([a-z]+)",
            r"i like ([a-z]+) color"
        ]
        
        for pattern in color_patterns:
            match = re.search(pattern, user_message_lower)
            if match:
                color = match.group(1).strip()
                preferences["favorite_color"] = color
                break
        
        if preferences:
            updates["preferences"] = preferences
        
        # Extract communication patterns
        word_count = len(user_message.split())
        if word_count > 30:
            updates["communication_style"] = "detailed"
        elif word_count > 15:
            updates["communication_style"] = "moderate"
        elif word_count < 5:
            updates["communication_style"] = "concise"
        
        # Extract language preference
        if any(word in user_message_lower for word in ["hola", "gracias", "por favor", "soy", "tengo"]):
            updates["preferred_language"] = "spanish"
        elif any(word in user_message_lower for word in ["hello", "thanks", "please", "i am", "i have"]):
            updates["preferred_language"] = "english"
        
        return updates
    
    def _check_and_compress_memory(self, session_id: str) -> None:
        """
        Check if memory needs compression and perform it if necessary.
        
        Args:
            session_id: Current session ID
        """
        try:
            # Get current session conversations
            conversations = self.raw_memory.get_session_conversations(session_id)
            
            # Estimate total tokens in session
            total_tokens = 0
            for conv in conversations:
                user_msg = conv.get('user_message', '')
                assistant_msg = conv.get('assistant_response', '')
                total_tokens += self.context_injector.estimate_token_count(user_msg + assistant_msg)
            
            # Compression threshold: 10k tokens
            COMPRESSION_THRESHOLD = 10000
            
            if total_tokens > COMPRESSION_THRESHOLD:
                logger.info(f"Session {session_id} has {total_tokens} tokens, triggering compression")
                
                # Keep only the last 3 conversations in raw form for immediate context
                recent_conversations = conversations[-3:]
                older_conversations = conversations[:-3]
                
                if older_conversations:
                    # Compress older conversations into summary
                    summary_text = self._create_conversation_summary(older_conversations)
                    
                    # Store summary in structured memory
                    self.structured_memory.update_session_summary(
                        session_id=session_id,
                        summary=summary_text,
                        conversation_count=len(older_conversations)
                    )
                    
                    # Store compressed conversations as embeddings
                    for conv in older_conversations:
                        try:
                            conversation_obj = Conversation(
                                id=conv.get('conversation_id', ''),
                                timestamp=datetime.fromisoformat(conv.get('timestamp', datetime.now().isoformat())),
                                user_message=conv.get('user_message', ''),
                                assistant_response=conv.get('assistant_response', ''),
                                context_used=conv.get('context_used', []),
                                llm_used=conv.get('llm_used', ''),
                                session_id=session_id
                            )
                            
                            self.vector_memory.store_conversation_embedding(
                                conversation=conversation_obj,
                                text_override=f"{conversation_obj.user_message} {conversation_obj.assistant_response}"
                            )
                        except Exception as embed_error:
                            logger.warning(f"Failed to store embedding for compressed conversation: {embed_error}")
                    
                    logger.info(f"Compressed {len(older_conversations)} conversations into summary and embeddings")
                
        except Exception as e:
            logger.error(f"Failed to compress memory for session {session_id}: {e}")
    
    def _create_conversation_summary(self, conversations: List[Dict[str, Any]]) -> str:
        """
        Create a summary of multiple conversations.
        
        Args:
            conversations: List of conversation dictionaries
            
        Returns:
            Summary text
        """
        try:
            # Simple summarization - in production, could use LLM for better summaries
            topics = set()
            key_points = []
            
            for conv in conversations:
                user_msg = conv.get('user_message', '').lower()
                assistant_msg = conv.get('assistant_response', '').lower()
                
                # Extract topics mentioned
                if 'python' in user_msg or 'programming' in user_msg:
                    topics.add('programming')
                if 'machine learning' in user_msg or 'ai' in user_msg:
                    topics.add('AI/ML')
                if 'data' in user_msg:
                    topics.add('data science')
                
                # Extract key information shared by user
                if any(phrase in user_msg for phrase in ['mi nombre', 'me llamo', 'soy']):
                    key_points.append('User shared personal information')
                if any(phrase in user_msg for phrase in ['trabajo', 'profession', 'job']):
                    key_points.append('User discussed their work')
                if any(phrase in user_msg for phrase in ['me gusta', 'i like', 'prefer']):
                    key_points.append('User shared preferences')
            
            summary_parts = []
            if topics:
                summary_parts.append(f"Topics discussed: {', '.join(topics)}")
            if key_points:
                summary_parts.append(f"Key interactions: {', '.join(set(key_points))}")
            
            summary_parts.append(f"Total conversations: {len(conversations)}")
            
            return "; ".join(summary_parts)
            
        except Exception as e:
            logger.error(f"Failed to create conversation summary: {e}")
            return f"Summary of {len(conversations)} conversations (summary generation failed)"
    
    def _store_profile_embeddings(self, profile_updates: Dict[str, Any], conversation: Conversation) -> None:
        """
        Store profile updates as embeddings for semantic retrieval.
        
        Args:
            profile_updates: Dictionary of profile updates
            conversation: The conversation that generated these updates
        """
        try:
            # Create text representations of profile updates for embedding
            profile_texts = []
            
            if "personal_info" in profile_updates:
                personal = profile_updates["personal_info"]
                for key, value in personal.items():
                    profile_texts.append(f"User's {key}: {value}")
            
            if "topics_of_interest" in profile_updates:
                topics = profile_updates["topics_of_interest"]
                profile_texts.append(f"User is interested in: {', '.join(topics)}")
            
            if "preferences" in profile_updates:
                prefs = profile_updates["preferences"]
                for key, value in prefs.items():
                    profile_texts.append(f"User prefers {key}: {value}")
            
            if "communication_style" in profile_updates:
                style = profile_updates["communication_style"]
                profile_texts.append(f"User's communication style: {style}")
            
            if "preferred_language" in profile_updates:
                lang = profile_updates["preferred_language"]
                profile_texts.append(f"User's preferred language: {lang}")
            
            # Store each profile aspect as a separate embedding
            for profile_text in profile_texts:
                try:
                    self.vector_memory.store_profile_text_embedding(
                        profile_text=profile_text,
                        user_id="global_user",
                        metadata={
                            "source": "conversation_learning",
                            "conversation_id": conversation.id,
                            "timestamp": conversation.timestamp.isoformat(),
                            "session_id": conversation.session_id
                        }
                    )
                except Exception as embed_error:
                    logger.warning(f"Failed to store profile embedding: {embed_error}")
            
            logger.debug(f"Stored {len(profile_texts)} profile embeddings")
            
        except Exception as e:
            logger.error(f"Failed to store profile embeddings: {e}")
    
    def _learn_communication_patterns(self, conversation: Conversation) -> None:
        """
        Learn communication patterns even when no explicit profile updates are found.
        
        Args:
            conversation: The conversation to analyze
        """
        try:
            user_message = conversation.user_message
            assistant_response = conversation.assistant_response
            
            # Analyze conversation patterns
            patterns = []
            
            # Message length patterns
            word_count = len(user_message.split())
            if word_count > 50:
                patterns.append("User tends to write detailed messages")
            elif word_count < 10:
                patterns.append("User tends to write concise messages")
            
            # Question patterns
            if "?" in user_message:
                patterns.append("User asks questions frequently")
            
            # Politeness patterns
            polite_words = ["please", "thank you", "thanks", "por favor", "gracias"]
            if any(word in user_message.lower() for word in polite_words):
                patterns.append("User is polite in communication")
            
            # Technical language patterns
            tech_words = ["code", "programming", "algorithm", "data", "system", "api", "database"]
            if any(word in user_message.lower() for word in tech_words):
                patterns.append("User uses technical language")
            
            # Time patterns (could be expanded with actual time analysis)
            patterns.append(f"User active at {conversation.timestamp.strftime('%H:%M')}")
            
            # Store patterns as embeddings
            for pattern in patterns:
                try:
                    self.vector_memory.store_profile_text_embedding(
                        profile_text=f"Communication pattern: {pattern}",
                        user_id="global_user",
                        metadata={
                            "source": "pattern_learning",
                            "conversation_id": conversation.id,
                            "timestamp": conversation.timestamp.isoformat(),
                            "type": "communication_pattern"
                        }
                    )
                except Exception as embed_error:
                    logger.warning(f"Failed to store pattern embedding: {embed_error}")
            
            logger.debug(f"Learned {len(patterns)} communication patterns")
            
        except Exception as e:
            logger.error(f"Failed to learn communication patterns: {e}")
    
    def _update_profile_json_directly(self, user_id: str, profile_data: Dict[str, Any]) -> None:
        """
        Update profile JSON directly (temporary solution).

        Args:
            user_id: User identifier
            profile_data: Profile data to merge into existing profile
        """
        try:
            # Get the structured memory profile path
            profile_path = self.structured_memory.user_profile_path

            # Read existing data
            try:
                with open(profile_path, 'r', encoding='utf-8') as f:
                    existing_data = json.load(f)
            except (FileNotFoundError, json.JSONDecodeError):
                existing_data = {
                    "metadata": {
                        "created_at": datetime.now(timezone.utc).isoformat(),
                        "last_updated": datetime.now(timezone.utc).isoformat(),
                        "version": "1.0"
                    },
                    "profile": {}
                }

            # Get existing profile or create empty dict
            existing_profile = existing_data.get("profile", {})

            # Merge profile data properly
            for key, value in profile_data.items():
                if key in existing_profile:
                    # Handle different data types for merging
                    if isinstance(existing_profile[key], dict) and isinstance(value, dict):
                        # Merge dictionaries (e.g., personal_info)
                        existing_profile[key].update(value)
                    elif isinstance(existing_profile[key], list) and isinstance(value, list):
                        # Merge lists without duplicates (e.g., topics_of_interest)
                        existing_profile[key] = list(set(existing_profile[key] + value))
                    else:
                        # For other types, update with new value
                        existing_profile[key] = value
                else:
                    # New key, add it
                    existing_profile[key] = value

            # Update the data structure
            existing_data["profile"] = existing_profile
            existing_data["metadata"]["last_updated"] = datetime.now(timezone.utc).isoformat()

            # Write back to file
            with open(profile_path, 'w', encoding='utf-8') as f:
                json.dump(existing_data, f, indent=2, ensure_ascii=False)

            logger.debug(f"Profile JSON merged and updated for user {user_id}")

        except Exception as e:
            logger.error(f"Failed to update profile JSON directly: {e}")
    
    def _update_session_summary(self, session_id: str, conversation: Conversation) -> None:
        """
        Update session summary with new conversation.
        
        Args:
            session_id: Session identifier
            conversation: New conversation to include in summary
        """
        try:
            # Get existing session summary
            existing_summary = self.structured_memory.get_session_summary(session_id)
            
            # Create or update summary
            if existing_summary:
                # Update existing summary (simplified implementation)
                summary_data = {
                    "session_id": session_id,
                    "last_updated": datetime.now(timezone.utc).isoformat(),
                    "conversation_count": existing_summary.get("conversation_count", 0) + 1,
                    "topics_discussed": existing_summary.get("topics_discussed", []),
                    "last_conversation": {
                        "user_message": conversation.user_message,
                        "assistant_response": conversation.assistant_response,
                        "timestamp": conversation.timestamp.isoformat()
                    }
                }
            else:
                # Create new summary
                summary_data = {
                    "session_id": session_id,
                    "created": datetime.now(timezone.utc).isoformat(),
                    "last_updated": datetime.now(timezone.utc).isoformat(),
                    "conversation_count": 1,
                    "topics_discussed": [],
                    "last_conversation": {
                        "user_message": conversation.user_message,
                        "assistant_response": conversation.assistant_response,
                        "timestamp": conversation.timestamp.isoformat()
                    }
                }
            
            # Create Session object and store updated summary
            session_obj = Session(
                id=session_id,
                start_time=datetime.fromisoformat(summary_data["created"].replace('Z', '+00:00')) if "created" in summary_data else datetime.now(timezone.utc),
                conversation_count=summary_data["conversation_count"],
                summary=f"Session with {summary_data['conversation_count']} conversations",
                key_topics=summary_data.get("topics_discussed", [])
            )
            self.structured_memory.update_session_summary(session_obj)
            
        except Exception as e:
            logger.error(f"Failed to update session summary: {e}")
    
    def _get_conversation_turn(self, session_id: str) -> int:
        """
        Get the current conversation turn number for the session.
        
        Args:
            session_id: Session identifier
            
        Returns:
            Current turn number
        """
        try:
            # Get session summary to determine turn count
            session_summary = self.structured_memory.get_session_summary(session_id)
            if session_summary:
                return session_summary.get("conversation_count", 0) + 1
            else:
                return 1
        except Exception as e:
            logger.error(f"Failed to get conversation turn: {e}")
            return 1
    
    def _save_state_checkpoint(self, state: ConversationState) -> None:
        """
        Save state checkpoint for potential recovery.
        
        Args:
            state: Current conversation state
        """
        try:
            checkpoint_data = {
                "session_id": state["session_id"],
                "conversation_turn": state["conversation_turn"],
                "user_message": state["user_message"],
                "query_complexity": state.get("query_complexity", ""),
                "context_tokens": state["context_tokens"],
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
            
            # Store checkpoint in structured memory
            checkpoint_key = f"checkpoint_{state['session_id']}_{state['conversation_turn']}"
            self.structured_memory.store_data(checkpoint_key, checkpoint_data)
            
            logger.debug(f"Saved state checkpoint for session {state['session_id']}")
            
        except Exception as e:
            logger.error(f"Failed to save state checkpoint: {e}")
    
    def _restore_state_checkpoint(self, session_id: str, turn: int) -> Optional[Dict[str, Any]]:
        """
        Restore state from checkpoint.
        
        Args:
            session_id: Session identifier
            turn: Conversation turn number
            
        Returns:
            Restored state data or None if not found
        """
        try:
            checkpoint_key = f"checkpoint_{session_id}_{turn}"
            checkpoint_data = self.structured_memory.get_data(checkpoint_key)
            
            if checkpoint_data:
                logger.info(f"Restored state checkpoint for session {session_id}, turn {turn}")
                return checkpoint_data
            else:
                logger.debug(f"No checkpoint found for session {session_id}, turn {turn} (normal for new sessions)")
                return None
                
        except Exception as e:
            logger.error(f"Failed to restore state checkpoint: {e}")
            return None
    
    def _update_state_persistence(self, state: ConversationState) -> None:
        """
        Update persistent state information.
        
        Args:
            state: Current conversation state
        """
        try:
            # Update conversation turn counter
            state["conversation_turn"] += 1
            
            # Save updated checkpoint
            self._save_state_checkpoint(state)
            
            # Clean up old checkpoints (keep last 5 turns)
            self._cleanup_old_checkpoints(state["session_id"], state["conversation_turn"])
            
        except Exception as e:
            logger.error(f"Failed to update state persistence: {e}")
    
    def _cleanup_old_checkpoints(self, session_id: str, current_turn: int) -> None:
        """
        Clean up old state checkpoints to prevent storage bloat.
        
        Args:
            session_id: Session identifier
            current_turn: Current conversation turn
        """
        try:
            # Keep only the last 5 checkpoints
            turns_to_keep = 5
            if current_turn > turns_to_keep:
                old_turn = current_turn - turns_to_keep
                old_checkpoint_key = f"checkpoint_{session_id}_{old_turn}"
                self.structured_memory.delete_data(old_checkpoint_key)
                logger.debug(f"Cleaned up old checkpoint: {old_checkpoint_key}")
                
        except Exception as e:
            logger.error(f"Failed to cleanup old checkpoints: {e}")
    
    def get_session_state(self, session_id: str) -> Dict[str, Any]:
        """
        Get current session state information.
        
        Args:
            session_id: Session identifier
            
        Returns:
            Session state information
        """
        try:
            # Get session summary
            session_summary = self.structured_memory.get_session_summary(session_id)
            
            # Get latest checkpoint
            current_turn = session_summary.get("conversation_count", 0) if session_summary else 0
            latest_checkpoint = self._restore_state_checkpoint(session_id, current_turn)
            
            return {
                "session_id": session_id,
                "current_turn": current_turn,
                "session_summary": session_summary,
                "latest_checkpoint": latest_checkpoint,
                "active": True
            }
            
        except Exception as e:
            logger.error(f"Failed to get session state: {e}")
            return {"session_id": session_id, "active": False, "error": str(e)}
    
    def process_conversation(
        self,
        user_message: str,
        session_id: Optional[str] = None,
        user_id: Optional[str] = None,
        messages: Optional[List[BaseMessage]] = None
    ) -> Dict[str, Any]:
        """
        Process a complete conversation through the state graph.
        
        Args:
            user_message: User's input message
            session_id: Optional session identifier
            user_id: Optional user identifier
            messages: Optional existing message history
            
        Returns:
            Dictionary containing the conversation result
        """
        try:
            # Prepare initial state
            initial_state = ConversationState(
                messages=messages or [HumanMessage(content=user_message)],
                user_message="",
                assistant_response="",
                session_id=session_id or str(uuid.uuid4()),
                user_id=user_id,
                retrieved_context={},
                augmented_prompt="",
                context_tokens=0,
                query_complexity="",
                query_type="",
                requires_enhanced_context=False,
                selected_llm="",
                llm_selection_criteria={},
                response_metadata={},
                response_quality_score=0.0,
                response_validated=False,
                regeneration_count=0,
                conversation_stored=False,
                profile_updated=False,
                session_summarized=False,
                state_checkpoint={},
                conversation_turn=1,
                error=None,
                retry_count=0
            )
            
            # Execute the graph
            final_state = self.graph.invoke(initial_state)
            
            # Update state persistence
            self._update_state_persistence(final_state)
            
            # Return result
            return {
                "success": not bool(final_state.get("error")),
                "assistant_response": final_state.get("assistant_response", ""),
                "session_id": final_state.get("session_id"),
                "conversation_turn": final_state.get("conversation_turn", 1),
                "query_complexity": final_state.get("query_complexity", ""),
                "query_type": final_state.get("query_type", ""),
                "selected_llm": final_state.get("selected_llm"),
                "context_tokens": final_state.get("context_tokens", 0),
                "response_quality_score": final_state.get("response_quality_score", 0.0),
                "response_validated": final_state.get("response_validated", True),
                "regeneration_count": final_state.get("regeneration_count", 0),
                "response_metadata": final_state.get("response_metadata", {}),
                "error": final_state.get("error"),
                "messages": final_state.get("messages", [])
            }
            
        except Exception as e:
            logger.error(f"Failed to process conversation: {e}")
            return {
                "success": False,
                "assistant_response": "I apologize, but I encountered an error while processing your request.",
                "error": str(e),
                "session_id": session_id,
                "messages": messages or []
            }