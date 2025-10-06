"""
Load testing for concurrent user scenarios and system scalability.
"""

import pytest
import asyncio
import time
import statistics
from concurrent.futures import ThreadPoolExecutor, as_completed
from unittest.mock import Mock, patch
import random

from amnesia_cero.orchestrator.orchestrator import Orchestrator
from amnesia_cero.api.server import create_app
from fastapi.testclient import TestClient


class TestConcurrentUsers:
    """Test system behavior under concurrent user load."""
    
    @pytest.fixture
    def orchestrator(self, test_settings):
        """Create orchestrator for load testing."""
        return Orchestrator(test_settings)
    
    @pytest.fixture
    def app(self, test_settings):
        """Create FastAPI app for load testing."""
        return create_app(test_settings)
    
    @pytest.mark.asyncio
    async def test_concurrent_session_creation(self, orchestrator):
        """Test creating multiple sessions concurrently."""
        num_sessions = 20
        
        start_time = time.time()
        tasks = [orchestrator.start_new_session() for _ in range(num_sessions)]
        session_ids = await asyncio.gather(*tasks)
        creation_time = time.time() - start_time
        
        print(f"Created {num_sessions} sessions in {creation_time:.2f}s")
        assert len(session_ids) == num_sessions
        assert len(set(session_ids)) == num_sessions  # All unique
        assert creation_time < 5.0  # Should be fast
    
    @pytest.mark.asyncio
    async def test_concurrent_message_processing_load(self, orchestrator):
        """Test processing many messages concurrently."""
        with patch.object(orchestrator.llm_manager, 'generate_response') as mock_llm:
            mock_llm.return_value = "Load test response"
            
            # Create sessions
            num_sessions = 10
            sessions = []
            for _ in range(num_sessions):
                session_id = await orchestrator.start_new_session()
                sessions.append(session_id)
            
            # Prepare messages
            messages = [
                "Hello, how are you today?",
                "What can you tell me about artificial intelligence?",
                "Explain machine learning concepts.",
                "How does natural language processing work?",
                "What are the latest trends in technology?",
                "Can you help me understand neural networks?",
                "Tell me about deep learning applications.",
                "What is the future of AI?",
                "How do chatbots work?",
                "Explain computer vision basics."
            ]
            
            # Create message-session pairs
            tasks = []
            for i in range(50):  # 50 total messages
                message = random.choice(messages)
                session_id = random.choice(sessions)
                task = orchestrator.process_message(message, session_id)
                tasks.append(task)
            
            # Process all messages concurrently
            start_time = time.time()
            responses = await asyncio.gather(*tasks, return_exceptions=True)
            processing_time = time.time() - start_time
            
            # Analyze results
            successful_responses = [r for r in responses if not isinstance(r, Exception)]
            failed_responses = [r for r in responses if isinstance(r, Exception)]
            
            print(f"Processed 50 messages in {processing_time:.2f}s")
            print(f"Success rate: {len(successful_responses)}/50 ({len(successful_responses)/50*100:.1f}%)")
            
            assert len(successful_responses) >= 45  # At least 90% success rate
            assert processing_time < 30.0  # Should complete within reasonable time
    
    def test_api_load_testing(self, app):
        """Test API endpoints under load."""
        client = TestClient(app)
        
        def make_api_request(request_id):
            """Make a single API request."""
            try:
                # Start session
                session_response = client.post("/chat/session/new")
                if session_response.status_code != 200:
                    return {"success": False, "error": "Session creation failed"}
                
                session_id = session_response.json()["session_id"]
                
                # Send message
                with patch('amnesia_cero.orchestrator.orchestrator.Orchestrator.process_message') as mock_process:
                    mock_process.return_value = {
                        "response": f"API load test response {request_id}",
                        "session_id": session_id
                    }
                    
                    message_response = client.post("/chat/message", json={
                        "message": f"Load test message {request_id}",
                        "session_id": session_id
                    })
                    
                    if message_response.status_code != 200:
                        return {"success": False, "error": "Message failed"}
                    
                    return {
                        "success": True,
                        "request_id": request_id,
                        "session_id": session_id,
                        "response_time": message_response.elapsed.total_seconds() if hasattr(message_response, 'elapsed') else 0
                    }
            
            except Exception as e:
                return {"success": False, "error": str(e)}
        
        # Run concurrent API requests
        num_requests = 25
        start_time = time.time()
        
        with ThreadPoolExecutor(max_workers=10) as executor:
            futures = [executor.submit(make_api_request, i) for i in range(num_requests)]
            results = [future.result() for future in as_completed(futures)]
        
        total_time = time.time() - start_time
        successful_requests = [r for r in results if r["success"]]
        
        print(f"API load test: {len(successful_requests)}/{num_requests} successful in {total_time:.2f}s")
        
        assert len(successful_requests) >= int(num_requests * 0.9)  # 90% success rate
        assert total_time < 15.0  # Should complete within reasonable time


class TestMemoryLoadTesting:
    """Test memory system under load."""
    
    @pytest.mark.asyncio
    async def test_vector_memory_concurrent_operations(self, test_settings):
        """Test vector memory under concurrent read/write load."""
        from amnesia_cero.memory.vector_memory import VectorMemory
        
        vector_memory = VectorMemory(test_settings)
        
        # Concurrent write operations
        async def store_embedding(i):
            text = f"Load test conversation {i} with various topics and content"
            metadata = {"session_id": f"load_session_{i % 5}", "test_id": i}
            await vector_memory.store_conversation_embedding(text, metadata)
            return i
        
        # Store embeddings concurrently
        start_time = time.time()
        write_tasks = [store_embedding(i) for i in range(30)]
        write_results = await asyncio.gather(*write_tasks)
        write_time = time.time() - start_time
        
        print(f"Concurrent vector writes: {len(write_results)} in {write_time:.2f}s")
        assert len(write_results) == 30
        assert write_time < 60.0  # Should complete within reasonable time
        
        # Concurrent read operations
        async def search_embeddings(query_id):
            query = f"conversation topics test {query_id}"
            results = await vector_memory.retrieve_relevant_conversations(query, top_k=3)
            return len(results)
        
        start_time = time.time()
        read_tasks = [search_embeddings(i) for i in range(20)]
        read_results = await asyncio.gather(*read_tasks)
        read_time = time.time() - start_time
        
        print(f"Concurrent vector searches: {len(read_results)} in {read_time:.2f}s")
        assert len(read_results) == 20
        assert read_time < 10.0  # Searches should be fast
    
    @pytest.mark.asyncio
    async def test_structured_memory_concurrent_updates(self, test_settings):
        """Test structured memory under concurrent update load."""
        from amnesia_cero.memory.structured_memory import StructuredMemory
        
        structured_memory = StructuredMemory(test_settings)
        
        # Concurrent session updates
        async def update_session(session_id):
            session_data = {
                "summary": f"Load test session {session_id} with detailed information",
                "key_topics": [f"topic_{session_id}", "load_testing"],
                "conversation_count": random.randint(5, 20)
            }
            await structured_memory.update_session_summary(f"load_session_{session_id}", session_data)
            return session_id
        
        start_time = time.time()
        update_tasks = [update_session(i) for i in range(40)]
        update_results = await asyncio.gather(*update_tasks)
        update_time = time.time() - start_time
        
        print(f"Concurrent structured memory updates: {len(update_results)} in {update_time:.2f}s")
        assert len(update_results) == 40
        assert update_time < 5.0  # Should be very fast
        
        # Verify data integrity
        for i in range(40):
            summary = await structured_memory.get_session_summary(f"load_session_{i}")
            assert summary is not None
            assert f"Load test session {i}" in summary["summary"]


class TestSystemStressTest:
    """Stress test the entire system."""
    
    @pytest.mark.asyncio
    async def test_extended_conversation_stress(self, orchestrator):
        """Test system under extended conversation load."""
        with patch.object(orchestrator.llm_manager, 'generate_response') as mock_llm:
            mock_llm.return_value = "Stress test response with detailed content"
            
            # Create long-running conversations
            num_sessions = 5
            messages_per_session = 20
            
            sessions = []
            for _ in range(num_sessions):
                session_id = await orchestrator.start_new_session()
                sessions.append(session_id)
            
            # Generate conversation load
            all_tasks = []
            for session_id in sessions:
                for i in range(messages_per_session):
                    message = f"Stress test message {i} with detailed content and context"
                    task = orchestrator.process_message(message, session_id)
                    all_tasks.append(task)
            
            # Process all messages
            start_time = time.time()
            responses = await asyncio.gather(*all_tasks, return_exceptions=True)
            total_time = time.time() - start_time
            
            successful_responses = [r for r in responses if not isinstance(r, Exception)]
            total_messages = num_sessions * messages_per_session
            
            print(f"Stress test: {len(successful_responses)}/{total_messages} messages in {total_time:.2f}s")
            print(f"Average response time: {total_time/total_messages:.3f}s per message")
            
            assert len(successful_responses) >= int(total_messages * 0.95)  # 95% success rate
            assert total_time < 120.0  # Should complete within 2 minutes
    
    @pytest.mark.asyncio
    async def test_memory_growth_handling(self, orchestrator):
        """Test system behavior as memory grows large."""
        memory_manager = orchestrator.memory_manager
        
        # Simulate memory growth
        for i in range(100):
            # Add conversations
            conversation_data = {
                "id": f"stress_conv_{i}",
                "user_message": f"Stress test message {i} with lots of content and context",
                "assistant_response": f"Detailed response {i} with comprehensive information",
                "session_id": f"stress_session_{i % 10}",
                "timestamp": f"2024-01-01T{i%24:02d}:00:00Z"
            }
            await memory_manager.raw.store_conversation(conversation_data)
            
            # Add session summaries
            if i % 10 == 0:
                session_data = {
                    "summary": f"Stress session {i//10} with extensive conversation history",
                    "key_topics": [f"stress_topic_{i}", "performance", "testing"],
                    "conversation_count": 10
                }
                await memory_manager.structured.update_session_summary(f"stress_session_{i//10}", session_data)
        
        # Test retrieval performance with large memory
        start_time = time.time()
        context = await orchestrator.context_injector.build_augmented_prompt(
            "Tell me about our stress testing discussions"
        )
        retrieval_time = time.time() - start_time
        
        print(f"Context retrieval with large memory: {retrieval_time:.3f}s")
        assert retrieval_time < 5.0  # Should still be reasonable
        assert len(context) > 0
        
        # Test memory compression
        start_time = time.time()
        await memory_manager.structured.compress_old_data_to_vectors()
        compression_time = time.time() - start_time
        
        print(f"Memory compression time: {compression_time:.2f}s")
        assert compression_time < 30.0  # Should complete within reasonable time


class TestResourceUtilization:
    """Test resource utilization under load."""
    
    def test_memory_usage_monitoring(self, orchestrator):
        """Monitor memory usage during operations."""
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Simulate memory-intensive operations
        # This would be more comprehensive in a real test
        data = []
        for i in range(1000):
            data.append(f"Memory test data {i} " * 100)
        
        peak_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_growth = peak_memory - initial_memory
        
        print(f"Memory usage: {initial_memory:.1f}MB -> {peak_memory:.1f}MB (+{memory_growth:.1f}MB)")
        
        # Clean up
        del data
        
        # Memory growth should be reasonable
        assert memory_growth < 100  # Less than 100MB growth for test data
    
    @pytest.mark.asyncio
    async def test_response_time_distribution(self, orchestrator):
        """Test response time distribution under load."""
        with patch.object(orchestrator.llm_manager, 'generate_response') as mock_llm:
            # Simulate variable response times
            def variable_response(*args, **kwargs):
                time.sleep(random.uniform(0.1, 0.5))  # 100-500ms
                return "Variable response time test"
            
            mock_llm.side_effect = variable_response
            
            # Collect response times
            response_times = []
            session_id = await orchestrator.start_new_session()
            
            for i in range(20):
                start_time = time.time()
                await orchestrator.process_message(f"Test message {i}", session_id)
                response_time = time.time() - start_time
                response_times.append(response_time)
            
            # Analyze distribution
            avg_time = statistics.mean(response_times)
            median_time = statistics.median(response_times)
            max_time = max(response_times)
            min_time = min(response_times)
            
            print(f"Response time distribution:")
            print(f"  Average: {avg_time:.3f}s")
            print(f"  Median: {median_time:.3f}s")
            print(f"  Range: {min_time:.3f}s - {max_time:.3f}s")
            
            assert avg_time < 1.0  # Average should be reasonable
            assert max_time < 2.0  # No response should be too slow
            assert min_time > 0.05  # Sanity check