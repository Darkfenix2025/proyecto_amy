#!/usr/bin/env python3
"""
Simple test script for document processing integration.
Tests the basic functionality of the document processing system.
"""

import asyncio
import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))

from amnesia_cero.utils.document_processor import DocumentProcessor


def test_document_processor():
    """Test the document processor with a simple text file."""
    print("[TEST] Testing Document Processor...")

    try:
        # Create a simple test text file
        test_content = """
        Test Document
        =============

        This is a test document for the document processing system.

        Main Features:
        - Text extraction
        - Content analysis
        - AI-powered summaries

        The system should be able to process PDF, TXT, and DOCX files.
        """

        # Write test file
        with open("test_document.txt", "w", encoding="utf-8") as f:
            f.write(test_content)

        # Initialize processor
        processor = DocumentProcessor()

        # Test file validation
        is_valid, error = processor.validate_file("test_document.txt")
        print(f"[OK] File validation: {'Passed' if is_valid else 'Failed'}")

        if not is_valid:
            print(f"❌ Validation error: {error}")
            return False

        # Test document processing
        result = processor.process_document("test_document.txt")

        if result.success:
            print("[OK] Document processed successfully")
            print(f"   [INFO] Content length: {len(result.content)} characters")
            print(f"   [TIME] Processing time: {result.processing_time:.2f}s")
            print(f"   [TYPE] Document type: {result.document_type.value}")
            print(f"   [PREVIEW] Content preview: {result.content[:100]}...")
        else:
            print(f"[ERROR] Document processing failed: {result.error}")
            return False

        # Clean up
        import os
        os.remove("test_document.txt")

        return True

    except Exception as e:
        print(f"❌ Error testing document processor: {e}")
        return False


def test_supported_formats():
    """Test supported file formats."""
    print("\n[TEST] Testing Supported Formats...")

    try:
        processor = DocumentProcessor()
        formats = processor.get_supported_formats()

        print(f"[OK] Supported formats: {', '.join(formats)}")

        # Test format detection
        test_files = ["test.pdf", "test.txt", "test.docx", "test.jpg"]

        for file in test_files:
            is_supported = processor.is_format_supported(file)
            status = "[OK] Supported" if is_supported else "[ERROR] Not supported"
            print(f"   {file}: {status}")

        return True

    except Exception as e:
        print(f"❌ Error testing supported formats: {e}")
        return False


async def main():
    """Run all tests."""
    print("[START] Starting Simple Document Integration Tests")
    print("=" * 50)

    try:
        # Test basic functionality
        processor_ok = test_document_processor()
        formats_ok = test_supported_formats()

        if processor_ok and formats_ok:
            print("\n" + "=" * 50)
            print("[SUCCESS] All basic tests completed successfully!")
            print("\n[INFO] Next steps:")
            print("   1. Configure your Gemini API key in .env file")
            print("   2. Install Ollama and pull the gemma3:27b-it-qat model")
            print("   3. Run the full system with: python -m amnesia_cero")
            print("   4. Test document upload via the web interface")
        else:
            print("\n[ERROR] Some tests failed. Please check the errors above.")

    except Exception as e:
        print(f"\n[ERROR] Test suite failed: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(main())