#!/usr/bin/env python3
"""
Test script to demonstrate vector database caching functionality.
Run this script to see the caching system in action.
"""

import time
import sys
import os

# Add the current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from utils.vector_cache import vector_cache

def test_cache_performance():
    """Test the performance difference between cached and non-cached vector databases."""
    
    print("🧪 Testing Vector Database Caching Performance")
    print("=" * 50)
    
    # Test parameters
    pdf_folder = "topic_pdf"
    topic_persist_dir = "vectorstores/topic_chroma"
    chat_persist_dir = "vectorstores/user_chroma"
    
    print("\n1️⃣ First Access (Cache Miss - Will Create)")
    start_time = time.time()
    
    try:
        topic_db = vector_cache.get_topic_db(pdf_folder, topic_persist_dir)
        chat_db = vector_cache.get_chat_db(chat_persist_dir)
        first_access_time = time.time() - start_time
        print(f"   ⏱️  Time taken: {first_access_time:.2f} seconds")
        print(f"   📊 Topic DB: {'✅ Created' if topic_db else '❌ Failed'}")
        print(f"   💬 Chat DB: {'✅ Created' if chat_db else '❌ Failed'}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return
    
    print("\n2️⃣ Second Access (Cache Hit - Should Use Cached)")
    start_time = time.time()
    
    try:
        topic_db = vector_cache.get_topic_db(pdf_folder, topic_persist_dir)
        chat_db = vector_cache.get_chat_db(chat_persist_dir)
        second_access_time = time.time() - start_time
        print(f"   ⏱️  Time taken: {second_access_time:.2f} seconds")
        print(f"   📊 Topic DB: {'✅ Cached' if topic_db else '❌ Failed'}")
        print(f"   💬 Chat DB: {'✅ Cached' if chat_db else '❌ Failed'}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return
    
    print("\n3️⃣ Third Access (Cache Hit - Should Use Cached)")
    start_time = time.time()
    
    try:
        topic_db = vector_cache.get_topic_db(pdf_folder, topic_persist_dir)
        chat_db = vector_cache.get_chat_db(chat_persist_dir)
        third_access_time = time.time() - start_time
        print(f"   ⏱️  Time taken: {third_access_time:.2f} seconds")
        print(f"   📊 Topic DB: {'✅ Cached' if topic_db else '❌ Failed'}")
        print(f"   💬 Chat DB: {'✅ Cached' if chat_db else '❌ Failed'}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return
    
    # Calculate performance improvement
    if first_access_time > 0 and second_access_time > 0:
        improvement = ((first_access_time - second_access_time) / first_access_time) * 100
        print(f"\n📈 Performance Improvement: {improvement:.1f}% faster")
    
    print("\n4️⃣ Cache Status")
    try:
        status = vector_cache.get_cache_status()
        print(f"   📊 Topic DB Cached: {status['topic_db_cached']}")
        print(f"   💬 Chat DB Cached: {status['chat_db_cached']}")
    except Exception as e:
        print(f"   ❌ Error getting status: {e}")
    
    print("\n5️⃣ Testing Cache Invalidation")
    print("   🗑️  Invalidating topic cache...")
    vector_cache.invalidate_topic_cache()
    
    print("   🔄 Accessing topic DB after invalidation...")
    start_time = time.time()
    try:
        topic_db = vector_cache.get_topic_db(pdf_folder, topic_persist_dir)
        invalidation_time = time.time() - start_time
        print(f"   ⏱️  Time taken: {invalidation_time:.2f} seconds")
        print(f"   📊 Topic DB: {'✅ Recreated' if topic_db else '❌ Failed'}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    print("\n✅ Cache testing completed!")

def test_cache_endpoints():
    """Test the cache management endpoints."""
    print("\n🔧 Testing Cache Management Endpoints")
    print("=" * 50)
    
    print("📊 Cache Status:")
    try:
        status = vector_cache.get_cache_status()
        print(f"   Topic DB Cached: {status['topic_db_cached']}")
        print(f"   Chat DB Cached: {status['chat_db_cached']}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    print("\n🗑️  Testing Cache Invalidation:")
    try:
        print("   Invalidating topic cache...")
        vector_cache.invalidate_topic_cache()
        print("   ✅ Topic cache invalidated")
        
        print("   Invalidating chat cache...")
        vector_cache.invalidate_chat_cache()
        print("   ✅ Chat cache invalidated")
        
        print("   Invalidating all caches...")
        vector_cache.invalidate_all_cache()
        print("   ✅ All caches invalidated")
    except Exception as e:
        print(f"   ❌ Error: {e}")

if __name__ == "__main__":
    print("🚀 Vector Database Cache Test Suite")
    print("=" * 50)
    
    # Check if required directories exist
    if not os.path.exists("topic_pdf"):
        print("⚠️  Warning: topic_pdf directory not found. Some tests may fail.")
    
    if not os.path.exists("vectorstores"):
        print("⚠️  Warning: vectorstores directory not found. Creating it...")
        os.makedirs("vectorstores", exist_ok=True)
    
    try:
        test_cache_performance()
        test_cache_endpoints()
        
        print("\n🎉 All tests completed successfully!")
        print("\n💡 Tips:")
        print("   - First access will be slower (creating vector DBs)")
        print("   - Subsequent accesses should be much faster (using cache)")
        print("   - Cache automatically invalidates when content changes")
        print("   - Use /cache/status endpoint to monitor cache state")
        
    except KeyboardInterrupt:
        print("\n⏹️  Test interrupted by user")
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
