"""
Test script to verify the RAG system is working.
"""
import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from database import engine, check_pgvector_extension
from config import settings
from sqlalchemy import text


async def test_database_connection():
    """Test database connection."""
    print("\n" + "="*80)
    print("🧪 Testing Database Connection")
    print("="*80)
    
    try:
        with engine.connect() as conn:
            result = conn.execute(text("SELECT version();"))
            version = result.scalar()
            print(f"✅ Connected to PostgreSQL")
            print(f"   Version: {version[:50]}...")
        return True
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        return False


async def test_pgvector():
    """Test pgvector extension."""
    print("\n" + "="*80)
    print("🧪 Testing pgvector Extension")
    print("="*80)
    
    if check_pgvector_extension():
        return True
    else:
        print("❌ pgvector extension not installed")
        print("   Run: CREATE EXTENSION vector;")
        return False


async def test_s3_connection():
    """Test S3 connection."""
    print("\n" + "="*80)
    print("🧪 Testing S3 Connection")
    print("="*80)
    
    try:
        from s3_service import s3_service
        
        # Try to list bucket (just to verify credentials)
        response = s3_service.s3_client.head_bucket(
            Bucket=settings.s3_bucket_name
        )
        print(f"✅ Connected to S3 bucket: {settings.s3_bucket_name}")
        return True
    except Exception as e:
        print(f"❌ S3 connection failed: {e}")
        return False


async def test_embedding_provider():
    """Test embedding provider."""
    print("\n" + "="*80)
    print("🧪 Testing Embedding Provider")
    print("="*80)
    
    try:
        from embedding import get_embedding_provider
        
        provider = get_embedding_provider(settings)
        
        # Test embedding generation
        test_text = "This is a test sentence."
        embedding = await provider.embed_one(test_text)
        
        print(f"✅ Embedding provider working")
        print(f"   Model: {settings.embedding_model}")
        print(f"   Dimension: {len(embedding)}")
        print(f"   Sample values: {embedding[:5]}")
        return True
    except Exception as e:
        print(f"❌ Embedding provider failed: {e}")
        return False


async def test_llm_provider():
    """Test LLM provider."""
    print("\n" + "="*80)
    print("🧪 Testing LLM Provider")
    print("="*80)
    
    try:
        from openai import AsyncOpenAI
        
        client = AsyncOpenAI(
            api_key=settings.aiml_api_key,
            base_url=settings.aiml_base_url
        )
        
        response = await client.chat.completions.create(
            model=settings.llm_model,
            messages=[
                {"role": "user", "content": "Say 'test successful' if you can read this."}
            ],
            max_tokens=10
        )
        
        answer = response.choices[0].message.content
        
        print(f"✅ LLM provider working")
        print(f"   Model: {settings.llm_model}")
        print(f"   Response: {answer}")
        return True
    except Exception as e:
        print(f"❌ LLM provider failed: {e}")
        return False


async def test_chunker():
    """Test text chunking."""
    print("\n" + "="*80)
    print("🧪 Testing Text Chunker")
    print("="*80)
    
    try:
        from chunker import chunk_text
        
        test_text = "This is a test document. " * 100
        chunks = chunk_text(
            text=test_text,
            chunk_size=settings.chunk_size,
            overlap=settings.chunk_overlap
        )
        
        print(f"✅ Chunker working")
        print(f"   Input length: {len(test_text)} chars")
        print(f"   Chunks created: {len(chunks)}")
        print(f"   First chunk: {chunks[0][:50]}...")
        return True
    except Exception as e:
        print(f"❌ Chunker failed: {e}")
        return False


async def run_all_tests():
    """Run all tests."""
    print("\n" + "="*80)
    print("🚀 RAG System - Component Tests")
    print("="*80)
    print(f"Environment: {settings.postgres_url[:30]}...")
    
    tests = [
        ("Database Connection", test_database_connection),
        ("pgvector Extension", test_pgvector),
        ("S3 Connection", test_s3_connection),
        ("Embedding Provider", test_embedding_provider),
        ("LLM Provider", test_llm_provider),
        ("Text Chunker", test_chunker),
    ]
    
    results = []
    for name, test_func in tests:
        try:
            result = await test_func()
            results.append((name, result))
        except Exception as e:
            print(f"❌ Test '{name}' crashed: {e}")
            results.append((name, False))
    
    # Summary
    print("\n" + "="*80)
    print("📊 Test Summary")
    print("="*80)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} - {name}")
    
    print("="*80)
    print(f"Results: {passed}/{total} tests passed")
    print("="*80 + "\n")
    
    if passed == total:
        print("🎉 All tests passed! RAG system is ready to use.")
        print("\nNext steps:")
        print("1. Start the server: python main.py")
        print("2. Upload a PDF: curl -X POST http://localhost:8000/upload -F 'file=@test.pdf'")
        print("3. Ask questions: curl -X POST http://localhost:8000/query -d '{\"question\":\"...\"}'")
    else:
        print("⚠️ Some tests failed. Please fix the issues before using the system.")
    
    return passed == total


if __name__ == "__main__":
    success = asyncio.run(run_all_tests())
    sys.exit(0 if success else 1)
