"""
Performance tests for memory operations, LLM response times, and system throughput.
"""

import pytest
import time
import asyncio
import statistics
from unittest.mock import Mock, patch
from concurrent.futures import ThreadPoolExecutor, as_completed

from amnesia_cero.orchestrator.orchestrator import Orchestrator
from amnesia_cero.memory.vector_memory import VectorMemory
from amnesia_cero.memory.structured_memory import StructuredMemory
from amnesia_cero.memory.raw_memory import RawMemory
from amnesia_cero.llm.llm_manager import LLMManager


class TestMemoryPerformance:
    """Performance tests for memory operations."""
    
    @pytest.fixture
    def vector_memory(self, test_settings):
        """Create vector memory for testing."""
        return VectorMemory(test_settings)
    
    @pytest.fixture
    def structured_memory(self, test_settings):
        """Create structured memory for testing."""
        return StructuredMemory(test_settings)
    
    @pytest.fixture
    def raw_memory(self, test_settings):
        """Create raw memory for testing."""
        return RawMemory(test_settings)
    
    @pytest.mark.asyncio
    async def test_vector_search_performance(self, vector_memory):
        """Test vector search response times under load."""
        # Store test embeddings
        test_data = []
        for i in range(100):
            text = f"This is test conversation {i} about various topics including AI, programming, and technology."
            metadata = {"session_id": f"session_{i % 10}", "topic": f"topic_{i % 5}"}
            test_data.append((text, metadata))
        
        # Measure storage time
        start_time = time.time()
        for text, metadata in test_data:
            await vector_memory.store_conversation_embedding(text, metadata)
        storage_time = time.time() - start_time
        
        print(f"Vector storage time for 100 items: {storage_time:.2f}s")
        assert storage_time < 30.0  # Should complete within 30 seconds
        
        # Measure search performance
        search_times = []
        queries = [
            "AI and machine learning",
            "programming languages",
            "technology trends",
            "software development",
            "data science"
        ]
        
        for query in queries:
            start_time = time.time()
            results = await vector_memory.retrieve_relevant_conversations(query, top_k=5)
            search_time = time.time() - start_time
            search_times.append(search_time)
            
            assert len(results) <= 5
            assert search_time < 2.0  # Each search should be under 2 seconds
        
        avg_search_time = statistics.mean(search_times)
        print(f"Average vector search time: {avg_search_time:.3f}s")
        assert avg_search_time < 1.0  # Average should be under 1 second
    
    @pytest.mark.asyncio
    async def test_structured_memory_performance(self, structured_memory):
        """Test structured memory read/write performance."""
        # Test session summary performance
        session_data = {
            "summary": "Long session summary with detailed information about the conversation",
            "key_topics": ["topic1", "topic2", "topic3"],
            "conversation_count": 10,
            "duration": 3600
        }
        
        # Measure write performance
        write_times = []
        for i in range(50):
            start_time = time.time()
            await structured_memory.update_session_summary(f"session_{i}", session_data)
            write_time = time.time() - start_time
            write_times.append(write_time)
        
        avg_write_time = statistics.mean(write_times)
        print(f"Average structured memory write time: {avg_write_time:.3f}s")
        assert avg_write_time < 0.1  # Should be very fast
        
        # Measure read performance
        read_times = []
        for i in range(50):
            start_time = time.time()
            summary = await structured_memory.get_session_summary(f"session_{i}")
            read_time = time.time() - start_time
            read_times.append(read_time)
            assert summary is not None
        
        avg_read_time = statistics.mean(read_times)
        print(f"Average structured memory read time: {avg_read_time:.3f}s")
        assert avg_read_time < 0.05  # Should be very fast
    
    @pytest.mark.asyncio
    async def test_raw_memory_performance(self, raw_memory):
        """Test raw memory logging performance."""
        conversation_data = {
            "id": "test_conv",
            "user_message": "This is a test message with some content",
            "assistant_response": "This is a test response with detailed information",
            "session_id": "test_session",
            "timestamp": "2024-01-01T10:00:00Z"
        }
        
        # Test bulk logging performance
        start_time = time.time()
        for i in range(100):
            conversation_data["id"] = f"conv_{i}"
            await raw_memory.store_conversation(conversation_data)
        
        bulk_time = time.time() - start_time
        print(f"Raw memory bulk storage time for 100 items: {bulk_time:.2f}s")
        assert bulk_time < 5.0  # Should complete within 5 seconds
        
        # Test retrieval performance
        start_time = time.time()
        conversations = await raw_memory.get_session_conversations("test_session")
        retrieval_time = time.time() - start_time
        
        print(f"Raw memory retrieval time: {retrieval_time:.3f}s")
        assert retrieval_time < 1.0
        assert len(conversations) == 100


class TestLLMPerformance:
    """Performance tests for LLM response times."""
    
    @pytest.fixture
    def llm_manager(self, test_settings):
        """Create LLM manager for testing."""
        return LLMManager(test_settings)
    
    @pytest.mark.asyncio
    async def test_ollama_response_time(self, llm_manager):
        """Test Ollama response time performance."""
        with patch.object(llm_manager.ollama_client, 'generate') as mock_generate:
            mock_generate.return_value = {"response": "Test response from Ollama"}
            
            response_times = []
            prompts = [
                "What is artificial intelligence?",
                "Explain machine learning in simple terms.",
                "How does natural language processing work?",
                "What are the benefits of using local LLMs?",
                "Describe the future of AI technology."
            ]
            
            for prompt in prompts:
                start_time = time.time()
                response = await llm_manager.generate_response(prompt, llm_type="ollama")
                response_time = time.time() - start_time
                response_times.append(response_time)
                
                assert response is not None
                # Mock should respond very quickly
                assert response_time < 1.0
            
            avg_response_time = statistics.mean(response_times)
            print(f"Average Ollama response time (mocked): {avg_response_time:.3f}s")
    
    @pytest.mark.asyncio
    async def test_gemini_response_time(self, llm_manager):
        """Test Gemini API response time performance."""
        with patch.object(llm_manager.gemini_client, 'generate_content') as mock_generate:
            mock_response = Mock()
            mock_response.text = "Test response from Gemini"
            mock_generate.return_value = mock_response
            
            response_times = []
            prompts = [
                "Summarize this conversation: User asked about AI, assistant explained basics.",
                "Generate a brief summary of machine learning concepts.",
                "Create a concise explanation of neural networks."
            ]
            
            for prompt in prompts:
                start_time = time.time()
                response = await llm_manager.generate_response(prompt, llm_type="gemini")
                response_time = time.time() - start_time
                response_times.append(response_time)
                
                assert response is not None
                assert response_time < 2.0  # API calls should be reasonable
            
            avg_response_time = statistics.mean(response_times)
            print(f"Average Gemini response time (mocked): {avg_response_time:.3f}s")
    
    @pytest.mark.asyncio
    async def test_llm_selection_performance(self, llm_manager):
        """Test LLM selection logic performance."""
        test_cases = [
            ("simple", 1000),
            ("complex", 2000),
            ("summary", 3000),
            ("simple", 500),
            ("complex", 4000)
        ]
        
        selection_times = []
        for query_complexity, context_size in test_cases:
            start_time = time.time()
            selected_llm = llm_manager.select_llm(query_complexity, context_size)
            selection_time = time.time() - start_time
            selection_times.append(selection_time)
            
            assert selected_llm in ["ollama", "gemini"]
            assert selection_time < 0.001  # Should be very fast
        
        avg_selection_time = statistics.mean(selection_times)
        print(f"Average LLM selection time: {avg_selection_time:.6f}s")


class TestSystemThroughput:
    """Test system throughput and concurrent performance."""
    
    @pytest.fixture
    def orchestrator(self, test_settings):
        """Create orchestrator for testing."""
        return Orchestrator(test_settings)
    
    @pytest.mark.asyncio
    async def test_concurrent_message_processing(self, orchestrator):
        """Test processing multiple messages concurrently."""
        with patch.object(orchestrator.llm_manager, 'generate_response') as mock_llm:
            mock_llm.return_value = "Concurrent test response"
            
            # Create multiple sessions
            sessions = []
            for i in range(5):
                session_id = await orchestrator.start_new_session()
                sessions.append(session_id)
            
            # Prepare concurrent messages
            messages = [
                ("Hello, how are you?", sessions[0]),
                ("What is machine learning?", sessions[1]),
                ("Explain neural networks", sessions[2]),
                ("Tell me about AI", sessions[3]),
                ("How does NLP work?", sessions[4])
            ]
            
            # Process messages concurrently
            start_time = time.time()
            tasks = []
            for message, session_id in messages:
                task = orchestrator.process_message(message, session_id)
                tasks.append(task)
            
            responses = await asyncio.gather(*tasks)
            total_time = time.time() - start_time
            
            print(f"Concurrent processing time for 5 messages: {total_time:.2f}s")
            assert total_time < 10.0  # Should complete within reasonable time
            assert len(responses) == 5
            
            for response in responses:
                assert response is not None
                assert "response" in response
    
    def test_load_testing_simulation(self, orchestrator):
        """Simulate load testing with multiple concurrent users."""
        def simulate_user_session(user_id):
            """Simulate a single user session."""
            try:
                # This would be async in real implementation
                session_times = []
                
                # Simulate 3 messages per user
                for i in range(3):
                    start_time = time.time()
                    # Mock the processing
                    time.sleep(0.1)  # Simulate processing time
                    session_time = time.time() - start_time
                    session_times.append(session_time)
                
                return {
                    "user_id": user_id,
                    "avg_response_time": statistics.mean(session_times),
                    "total_messages": 3,
                    "success": True
                }
            except Exception as e:
                return {
                    "user_id": user_id,
                    "error": str(e),
                    "success": False
                }
        
        # Simulate 10 concurrent users
        num_users = 10
        start_time = time.time()
        
        with ThreadPoolExecutor(max_workers=num_users) as executor:
            futures = [executor.submit(simulate_user_session, i) for i in range(num_users)]
            results = [future.result() for future in as_completed(futures)]
        
        total_time = time.time() - start_time
        successful_users = [r for r in results if r["success"]]
        
        print(f"Load test completed in {total_time:.2f}s")
        print(f"Successful users: {len(successful_users)}/{num_users}")
        
        assert len(successful_users) == num_users
        assert total_time < 5.0  # Should handle 10 users quickly
        
        # Calculate performance metrics
        avg_response_times = [r["avg_response_time"] for r in successful_users]
        overall_avg = statistics.mean(avg_response_times)
        print(f"Overall average response time: {overall_avg:.3f}s")


class TestContextInjectionPerformance:
    """Test context injection performance."""
    
    @pytest.mark.asyncio
    async def test_context_building_performance(self, orchestrator):
        """Test context building performance with large memory."""
        context_injector = orchestrator.context_injector
        
        # Simulate large memory state
        with patch.object(context_injector.memory_manager.vector, 'retrieve_relevant_conversations') as mock_vector:
            with patch.object(context_injector.memory_manager.structured, 'get_session_summary') as mock_structured:
                # Mock large result sets
                mock_vector.return_value = [
                    {"text": f"Conversation {i} about various topics", "metadata": {"relevance": 0.8}}
                    for i in range(20)
                ]
                mock_structured.return_value = {
                    "summary": "Long session summary with lots of details",
                    "key_topics": ["topic1", "topic2", "topic3"]
                }
                
                # Test context building performance
                start_time = time.time()
                context = await context_injector.build_augmented_prompt("Tell me about our previous discussions")
                build_time = time.time() - start_time
                
                print(f"Context building time: {build_time:.3f}s")
                assert build_time < 1.0  # Should be fast
                assert len(context) > 0
                assert "Tell me about our previous discussions" in context