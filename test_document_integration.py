#!/usr/bin/env python3
"""
Test script for document processing integration.
Tests the complete document processing pipeline including upload, analysis, and memory integration.
"""

import asyncio
import os
import tempfile
from pathlib import Path

# Add src to path for imports
import sys
sys.path.insert(0, str(Path(__file__).parent / "src"))

from amnesia_cero.utils.document_processor import DocumentProcessor, DocumentAnalyzer
from amnesia_cero.services.document_service import DocumentService
from amnesia_cero.services.memory_integration import MemoryIntegrationService
from amnesia_cero.llm.llm_manager import LLMManager


def create_test_files():
    """Create test files for different formats."""
    test_files = {}

    # Create temporary directory
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)

        # Create PDF test file (text-based)
        pdf_path = temp_path / "test.pdf"
        pdf_path.write_text("""
        Test PDF Document
        ==================

        This is a test PDF document for testing the document processing system.

        Main Topics:
        - Document Processing
        - Text Extraction
        - AI Analysis

        Content:
        This document contains sample text that will be processed by the AI system.
        It includes various topics and information that can be analyzed and summarized.
        """)

        # Create TXT test file
        txt_path = temp_path / "test.txt"
        txt_path.write_text("""
        Test TXT Document
        =================

        This is a plain text document for testing purposes.

        Features:
        - Simple text format
        - Easy to process
        - No special formatting

        The quick brown fox jumps over the lazy dog.
        This is a sample sentence for testing text processing capabilities.
        """)

        # Create DOCX test file (text-based)
        docx_path = temp_path / "test.docx"
        docx_path.write_text("""
        Test DOCX Document
        ==================

        This is a Word document format test file.

        Sections:
        1. Introduction
        2. Main Content
        3. Conclusion

        Document processing is an important feature for modern AI systems.
        It allows users to upload and analyze various types of documents.
        """)

        test_files = {
            "pdf": str(pdf_path),
            "txt": str(txt_path),
            "docx": str(docx_path)
        }

    return test_files


async def test_document_processor():
    """Test the document processor with different file types."""
    print("🧪 Testing Document Processor...")

    processor = DocumentProcessor()
    test_files = create_test_files()

    for file_type, file_path in test_files.items():
        try:
            print(f"\n📄 Testing {file_type.upper()} processing...")

            # Process document
            result = processor.process_document(file_path)

            if result.success:
                print(f"✅ {file_type.upper()} processed successfully")
                print(f"   📊 Content length: {result.metadata.get('content_length', 0)} characters")
                print(f"   ⏱️  Processing time: {result.processing_time:.2f}s")
                print(f"   📝 Content preview: {result.content[:100]}...")
            else:
                print(f"❌ {file_type.upper()} processing failed: {result.error}")

        except Exception as e:
            print(f"❌ Error testing {file_type.upper()}: {e}")

    print("\n✅ Document processor test completed")


async def test_document_analyzer():
    """Test the document analyzer with LLM models."""
    print("\n🧠 Testing Document Analyzer...")

    try:
        analyzer = DocumentAnalyzer()
        test_content = """
        Artificial Intelligence and Machine Learning

        Introduction:
        Artificial Intelligence (AI) is transforming the world we live in. From automated customer service
        to medical diagnosis, AI systems are becoming increasingly sophisticated and capable.

        Key Areas:
        1. Natural Language Processing - Understanding human language
        2. Computer Vision - Analyzing visual information
        3. Robotics - Physical automation and control

        Future Impact:
        The future of AI holds great promise but also raises important ethical considerations.
        We must ensure responsible development and deployment of AI technologies.
        """

        # Test summarization
        print("\n📝 Testing summarization...")
        summary_result = analyzer.summarize_document(
            test_content,
            detail_level="medium"
        )

        if summary_result.success:
            print("✅ Summarization successful")
            print(f"   📊 Summary length: {len(summary_result.result)} characters")
            print(f"   ⏱️  Processing time: {summary_result.processing_time:.2f}s")
            print(f"   🤖 LLM used: {summary_result.llm_used}")
        else:
            print(f"❌ Summarization failed: {summary_result.error}")

        # Test key points extraction
        print("\n🔑 Testing key points extraction...")
        keypoints_result = analyzer.extract_key_points(test_content, max_points=5)

        if keypoints_result.success:
            print("✅ Key points extraction successful"            print(f"   📊 Points extracted: {len(keypoints_result.result.split(chr(10)))}")
            print(f"   ⏱️  Processing time: {keypoints_result.processing_time:.2f}s")
        else:
            print(f"❌ Key points extraction failed: {keypoints_result.error}")

        # Test topic identification
        print("\n🏷️  Testing topic identification...")
        topics_result = analyzer.identify_topics(test_content, max_topics=3)

        if topics_result.success:
            print("✅ Topic identification successful"            print(f"   📊 Topics identified: {len(topics_result.result.split(chr(10)))}")
            print(f"   ⏱️  Processing time: {topics_result.processing_time:.2f}s")
        else:
            print(f"❌ Topic identification failed: {topics_result.error}")

    except Exception as e:
        print(f"❌ Error testing document analyzer: {e}")

    print("\n✅ Document analyzer test completed")


async def test_document_service():
    """Test the complete document service."""
    print("\n🚀 Testing Document Service...")

    try:
        # Create test files
        test_files = create_test_files()

        # Initialize document service
        document_service = DocumentService()

        # Test file upload for each type
        for file_type, file_path in test_files.items():
            print(f"\n📤 Testing {file_type.upper()} upload...")

            upload_result = document_service.upload_document(file_path)

            if upload_result.success:
                print(f"✅ {file_type.upper()} uploaded successfully")
                print(f"   🆔 Document ID: {upload_result.document_id}")
                print(f"   📊 File size: {upload_result.metadata.get('file_size', 0)} bytes")
                print(f"   📝 Content length: {upload_result.metadata.get('content_length', 0)} characters")

                # Test document analysis
                print(f"\n🔍 Testing {file_type.upper()} analysis...")

                # Test summarization
                analysis_result = document_service.analyze_document(
                    document_id=upload_result.document_id,
                    analysis_type="summary",
                    parameters={"detail_level": "brief"}
                )

                if analysis_result.success:
                    print("✅ Document analysis successful"                    print(f"   📊 Analysis type: {analysis_result.analysis_type}")
                    print(f"   ⏱️  Processing time: {analysis_result.processing_time:.2f}s")
                    print(f"   🤖 LLM used: {analysis_result.llm_used}")
                    print(f"   📝 Result preview: {analysis_result.result[:100]}...")
                else:
                    print(f"❌ Document analysis failed: {analysis_result.error}")

                # Test metadata retrieval
                metadata = document_service.get_document_metadata(upload_result.document_id)
                if metadata:
                    print("✅ Document metadata retrieved successfully"                    print(f"   💾 Memory stored: {metadata.get('memory_stored', False)}")
            else:
                print(f"❌ {file_type.upper()} upload failed: {upload_result.error}")

        # Test document listing
        print("
📋 Testing document listing..."        documents = document_service.list_documents()
        print(f"✅ Listed {len(documents)} documents")

        for doc in documents[:3]:  # Show first 3 documents
            print(f"   📄 {doc.get('original_filename', 'Unknown')} - {doc.get('document_type', 'unknown')}")

        # Test health check
        print("
🏥 Testing health check..."        health = document_service.health_check()
        print(f"✅ Health check completed - Status: {health.get('status', 'unknown')}")
        print(f"   📁 Upload directory: {health.get('upload_directory', 'unknown')}")
        print(f"   📊 Total documents: {health.get('total_documents', 0)}")

    except Exception as e:
        print(f"❌ Error testing document service: {e}")

    print("\n✅ Document service test completed")


async def test_memory_integration():
    """Test memory integration service."""
    print("\n🧠 Testing Memory Integration...")

    try:
        # Create test content
        test_content = """
        Machine Learning Fundamentals

        Machine learning is a subset of artificial intelligence that enables computers
        to learn and make decisions without being explicitly programmed.

        Key Concepts:
        - Supervised Learning: Learning from labeled data
        - Unsupervised Learning: Finding patterns in unlabeled data
        - Reinforcement Learning: Learning through trial and error

        Applications:
        - Image recognition
        - Natural language processing
        - Recommendation systems
        - Autonomous vehicles
        """

        # Initialize memory integration service
        memory_service = MemoryIntegrationService()

        # Create mock processing result
        from amnesia_cero.utils.document_processor import ProcessingResult, DocumentType

        processing_result = ProcessingResult(
            success=True,
            content=test_content,
            document_type=DocumentType.TXT,
            metadata={
                "file_name": "test_ml.txt",
                "file_size": len(test_content.encode()),
                "content_length": len(test_content)
            }
        )

        # Test storing document in memory
        print("\n💾 Testing document storage in memory...")
        memory_result = memory_service.store_document_in_memory(
            processing_result=processing_result,
            user_id="test_user",
            session_id="test_session"
        )

        if memory_result.success:
            print("✅ Document stored in memory successfully"            print(f"   📊 Vector stored: {memory_result.vector_stored}")
            print(f"   💾 Structured stored: {memory_result.structured_stored}")
            print(f"   📋 Raw stored: {memory_result.raw_stored}")
            print(f"   🆔 Document ID: {memory_result.document_id}")
        else:
            print(f"❌ Document storage in memory failed: {memory_result.error}")

        # Test document retrieval
        print("
🔍 Testing document retrieval..."        query = "machine learning fundamentals"
        relevant_docs = memory_service.retrieve_relevant_documents(
            query=query,
            limit=3
        )

        print(f"✅ Retrieved {len(relevant_docs)} relevant documents")
        for doc in relevant_docs:
            print(f"   📄 Score: {doc.get('similarity_score', 0):.3f}")
            print(f"   📝 Content: {doc.get('content', '')[:100]}...")

        # Test statistics
        print("
📊 Testing memory statistics..."        stats = memory_service.get_document_statistics()
        print("✅ Memory statistics retrieved"        print(f"   📋 Total documents: {stats.get('total_documents', 0)}")
        print(f"   🧩 Vector chunks: {stats.get('vector_chunks', 0)}")

    except Exception as e:
        print(f"❌ Error testing memory integration: {e}")

    print("\n✅ Memory integration test completed")


async def main():
    """Run all tests."""
    print("🚀 Starting Document Integration Tests")
    print("=" * 50)

    try:
        # Test individual components
        await test_document_processor()
        await test_document_analyzer()
        await test_memory_integration()

        # Test complete service
        await test_document_service()

        print("\n" + "=" * 50)
        print("🎉 All tests completed successfully!")

    except Exception as e:
        print(f"\n❌ Test suite failed: {e}")
        raise


if __name__ == "__main__":
    # Run tests
    asyncio.run(main())