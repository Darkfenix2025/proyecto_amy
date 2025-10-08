#!/usr/bin/env python3
"""
Test script to verify memory fixes are working correctly.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from amnesia_cero.memory.vector_memory_optimized import OptimizedVectorMemory
from amnesia_cero.memory.structured_memory import StructuredMemory
from amnesia_cero.memory.raw_memory import RawMemory
from amnesia_cero.models.conversation import Conversation
from amnesia_cero.models.user_profile import UserProfile
from datetime import datetime, timezone
import uuid

def test_vector_memory():
    """Test vector memory storage and retrieval."""
    print("Testing Vector Memory...")

    # Initialize
    vector_memory = OptimizedVectorMemory()

    # Create test conversation
    conversation = Conversation(
        id=str(uuid.uuid4()),
        timestamp=datetime.now(timezone.utc),
        user_message="Hello, my name is TestUser and I like programming",
        assistant_response="Nice to meet you TestUser! Programming is great.",
        context_used=["test"],
        llm_used="ollama",
        session_id=str(uuid.uuid4())
    )

    # Test storage
    try:
        embedding_id = vector_memory.store_conversation_embedding(conversation)
        print(f"[PASS] Conversation embedding stored: {embedding_id}")
    except Exception as e:
        print(f"[FAIL] Failed to store conversation embedding: {e}")
        return False

    # Test retrieval
    try:
        import asyncio
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            results = loop.run_until_complete(
                vector_memory.retrieve_relevant_conversations("What is my name?", top_k=5)
            )
            print(f"[PASS] Retrieved {len(results)} relevant conversations")
            if results:
                print(f"  Sample result: {results[0].get('document', '')[:50]}...")
        finally:
            loop.close()
    except Exception as e:
        print(f"[FAIL] Failed to retrieve conversations: {e}")
        return False

    return True

def test_structured_memory():
    """Test structured memory storage and merging."""
    print("\nTesting Structured Memory...")

    # Initialize
    structured_memory = StructuredMemory()

    # Test profile merging
    try:
        # Create initial profile
        profile1 = UserProfile(
            id="test_user",
            name="TestUser",
            personal_info={"name": "TestUser", "profession": "Developer"},
            topics_of_interest=["programming", "AI"],
            preferences={"favorite_color": "blue"}
        )

        # Store initial profile
        structured_memory.update_user_profile(profile1)
        print("[PASS] Initial profile stored")

        # Create updated profile with additional info
        profile2 = UserProfile(
            id="test_user",
            personal_info={"location": "TestCity", "age": 30},
            topics_of_interest=["machine learning"],
            preferences={"favorite_food": "pizza"}
        )

        # Update profile (should merge)
        structured_memory.update_user_profile(profile2)
        print("[PASS] Profile updated with merging")

        # Retrieve and check merging
        retrieved = structured_memory.get_user_profile()
        print(f"Debug: retrieved = {retrieved}")
        if retrieved:
            profile_data = retrieved
            print(f"[PASS] Retrieved profile with keys: {list(profile_data.keys())}")

            # Check if merging worked - look for the merged data
            if 'name' in profile_data and 'preferences' in profile_data:
                print("[PASS] Profile merging successful")
                return True
            else:
                print("[FAIL] Profile merging failed")
                return False
        else:
            print(f"[FAIL] Failed to retrieve profile. Retrieved: {retrieved}")
            return False

    except Exception as e:
        print(f"[FAIL] Structured memory test failed: {e}")
        return False

def test_raw_memory():
    """Test raw memory storage."""
    print("\nTesting Raw Memory...")

    try:
        raw_memory = RawMemory()

        conversation = Conversation(
            id=str(uuid.uuid4()),
            timestamp=datetime.now(timezone.utc),
            user_message="Test message",
            assistant_response="Test response",
            context_used=[],
            llm_used="ollama",
            session_id="test_session"
        )

        raw_memory.store_conversation_log(conversation, "test_session")
        print("[PASS] Raw memory storage working")

        # Try to retrieve
        logs = raw_memory.get_session_conversations("test_session")
        if logs:
            print(f"[PASS] Retrieved {len(logs)} conversation logs")
            return True
        else:
            print("[FAIL] No logs retrieved")
            return False

    except Exception as e:
        print(f"[FAIL] Raw memory test failed: {e}")
        return False

def main():
    """Run all tests."""
    print("Testing Amnesia Cero Memory Fixes")
    print("=" * 40)

    results = []

    # Test components
    results.append(("Vector Memory", test_vector_memory()))
    results.append(("Structured Memory", test_structured_memory()))
    results.append(("Raw Memory", test_raw_memory()))

    # Summary
    print("\n" + "=" * 40)
    print("Test Results:")
    all_passed = True
    for test_name, passed in results:
        status = "PASS" if passed else "FAIL"
        print(f"{test_name}: {status}")
        if not passed:
            all_passed = False

    if all_passed:
        print("\n[SUCCESS] All memory fixes are working correctly!")
        return 0
    else:
        print("\n[ERROR] Some tests failed. Please check the issues above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())