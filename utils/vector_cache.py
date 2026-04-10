import os
import hashlib
import json
import time
from typing import Optional, Dict, Any
from langchain_community.vectorstores.chroma import Chroma
from utils.embeddings_utils import get_embedding_model
from utils.pdf_utils import load_pdfs_and_create_vectorstore
from utils.chat_utils import load_chats_and_create_vectorstore_from_db


class VectorDBCache:
    """
    Singleton class to manage vector database caching with change detection.

    Updated to support topic-scoped vectorstores. Topic vector DBs are cached
    per `topic_id` key, so each topic can have its own isolated vectorstore.
    """
    _instance = None
    _topic_dbs = None  # maps topic_key -> vectordb instance
    _chat_db = None
    _topic_cache_info = None
    _chat_cache_info = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(VectorDBCache, cls).__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not hasattr(self, 'initialized'):
            self.initialized = True
            self._topic_cache_info = {}
            self._topic_dbs = {}
            self._chat_cache_info = {}
            self._chat_dbs = {}  # User-specific chat DBs
    
    def _get_file_hash(self, file_path: str) -> str:
        """Generate hash for a file to detect changes."""
        try:
            with open(file_path, 'rb') as f:
                return hashlib.md5(f.read()).hexdigest()
        except:
            return ""
    
    def _get_pdf_folder_hash(self, pdf_folder: str) -> str:
        """Generate combined hash for all PDFs in folder."""
        if not os.path.exists(pdf_folder):
            return ""
        
        pdf_files = [f for f in os.listdir(pdf_folder) if f.endswith('.pdf')]
        if not pdf_files:
            return ""
        
        # Sort files for consistent hashing
        pdf_files.sort()
        combined_hash = ""
        for file in pdf_files:
            file_path = os.path.join(pdf_folder, file)
            file_hash = self._get_file_hash(file_path)
            combined_hash += file_hash
        
        return hashlib.md5(combined_hash.encode()).hexdigest()
    
    def _get_chat_db_hash(self, user_id: str = None) -> str:
        """Generate hash for chat database content for a specific user."""
        try:
            # If user_id is provided, use file-based chat storage
            if user_id:
                chat_dir = os.path.join("users", user_id, "chat")
                if not os.path.isdir(chat_dir):
                    return ""
                json_files = [
                    os.path.join(chat_dir, f)
                    for f in os.listdir(chat_dir)
                    if f.lower().endswith('.json')
                ]
                if not json_files:
                    return ""
                # Sort by modification time and hash all files
                json_files.sort(key=lambda p: os.path.getmtime(p))
                combined_content = ""
                for file_path in json_files:
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            content = f.read()
                            combined_content += content + str(os.path.getmtime(file_path))
                    except Exception:
                        continue
                return hashlib.md5(combined_content.encode()).hexdigest()
            else:
                # Fallback to database-based approach (legacy)
                import psycopg2
                from psycopg2.extras import RealDictCursor
                from config import DB_CONFIG
                
                conn = psycopg2.connect(**DB_CONFIG)
                cur = conn.cursor(cursor_factory=RealDictCursor)
                cur.execute("SELECT content, timestamp FROM user_chats ORDER BY timestamp ASC")
                chat_rows = cur.fetchall()
                cur.close()
                conn.close()
                
                # Create hash from content and timestamps
                content_str = "".join([row["content"] + str(row["timestamp"]) for row in chat_rows])
                return hashlib.md5(content_str.encode()).hexdigest()
        except Exception as e:
            print(f"Error getting chat DB hash: {e}")
            return ""
    
    def _is_topic_db_valid(self, pdf_folder: str, persist_dir: str, user_id: str = None, topic_id: str = None) -> bool:
        """Check if topic vector database is still valid.
        
        Supports two modes:
        1. Metadata-based (preferred): Uses metadata.json for URL-based PDFs (optimized)
        2. File-based (legacy): Uses PDF folder hash for local PDFs (backward compatibility)
        """
        try:
            # Check if persist directory exists
            if not os.path.exists(persist_dir):
                return False
            
            # Check if chroma.sqlite3 exists
            chroma_file = os.path.join(persist_dir, "chroma.sqlite3")
            if not os.path.exists(chroma_file):
                return False
            
            # Try metadata-based validation first (optimized approach)
            if user_id and topic_id:
                try:
                    from utils.metadata_utils import get_metadata_hash
                    current_hash = get_metadata_hash(user_id, topic_id)
                    if current_hash:  # Metadata exists, use metadata-based validation
                        cache_file = os.path.join(persist_dir, "cache_info.json")
                        if os.path.exists(cache_file):
                            with open(cache_file, 'r') as f:
                                cache_info = json.load(f)
                                return cache_info.get('pdf_hash') == current_hash
                        return False
                except Exception:
                    pass  # Fall through to file-based validation
            
            # Fallback to file-based validation (legacy/backward compatibility)
            # Get current PDF folder hash
            current_hash = self._get_pdf_folder_hash(pdf_folder)
            if not current_hash:
                return False
            
            # Check if cache info exists and matches
            cache_file = os.path.join(persist_dir, "cache_info.json")
            if os.path.exists(cache_file):
                with open(cache_file, 'r') as f:
                    cache_info = json.load(f)
                    return cache_info.get('pdf_hash') == current_hash
            
            return False
        except Exception as e:
            print(f"Error checking topic DB validity: {e}")
            return False
    
    def _is_chat_db_valid(self, persist_dir: str, user_id: str = None) -> bool:
        """Check if chat vector database is still valid for a specific user."""
        try:
            # Check if persist directory exists
            if not os.path.exists(persist_dir):
                return False
            
            # Check if chroma.sqlite3 exists
            chroma_file = os.path.join(persist_dir, "chroma.sqlite3")
            if not os.path.exists(chroma_file):
                return False
            
            # Get current chat DB hash for this user
            current_hash = self._get_chat_db_hash(user_id)
            if not current_hash:
                return False
            
            # Check if cache info exists and matches
            cache_file = os.path.join(persist_dir, "cache_info.json")
            if os.path.exists(cache_file):
                with open(cache_file, 'r') as f:
                    cache_info = json.load(f)
                    return cache_info.get('chat_hash') == current_hash
            
            return False
        except Exception as e:
            print(f"Error checking chat DB validity: {e}")
            return False
    
    def _save_cache_info(self, persist_dir: str, pdf_hash: str = None, chat_hash: str = None):
        """Save cache information for future validation."""
        try:
            cache_file = os.path.join(persist_dir, "cache_info.json")
            cache_info = {}
            
            if os.path.exists(cache_file):
                with open(cache_file, 'r') as f:
                    cache_info = json.load(f)
            
            if pdf_hash:
                cache_info['pdf_hash'] = pdf_hash
            if chat_hash:
                cache_info['chat_hash'] = chat_hash
            
            cache_info['last_updated'] = time.time()
            
            with open(cache_file, 'w') as f:
                json.dump(cache_info, f, indent=2)
        except Exception as e:
            print(f"Error saving cache info: {e}")
    
    def get_topic_db(self, pdf_folder: str = "topic_pdf", persist_dir: str = "vectorstores/topic_chroma", user_id: str = None, topic_id: str = None):
        """Get topic vector database with caching.

        Supports user and topic isolation. The persist_dir should follow the pattern:
        vectorstores/users/{user_id}/topics/{topic_id}/
        We cache vector DB instances per effective persist_dir path.
        """
        try:
            # Use persist_dir as the cache key to allow per-user and per-topic isolation
            cache_key = os.path.abspath(persist_dir)

            if cache_key in self._topic_dbs and self._is_topic_db_valid(pdf_folder, persist_dir, user_id, topic_id):
                print(f"📚 Using cached topic vector database: {cache_key}")
                return self._topic_dbs[cache_key]

            print(f"🔄 Creating/updating topic vector database at {cache_key}...")

            # Create new vector database
            topic_db = load_pdfs_and_create_vectorstore(pdf_folder, persist_dir)

            # Save cache info
            pdf_hash = self._get_pdf_folder_hash(pdf_folder)
            self._save_cache_info(persist_dir, pdf_hash=pdf_hash)

            # Store in cache map
            self._topic_dbs[cache_key] = topic_db

            print("✅ Topic vector database created/updated successfully")
            return topic_db

        except Exception as e:
            print(f"❌ Error getting topic DB: {e}")
            return None
    
    def get_chat_db(self, persist_dir: str = "vectorstores/user_chroma", user_id: str = None):
        """Get chat vector database with caching.
        
        Supports user isolation. The persist_dir should follow the pattern:
        vectorstores/users/{user_id}/chat/
        """
        try:
            # Use persist_dir as cache key for user-specific chat DBs
            cache_key = os.path.abspath(persist_dir)
            
            # Check if we have a valid cached instance for this user
            if cache_key in self._chat_cache_info:
                cached_db = self._chat_cache_info.get(cache_key)
                if cached_db is not None and self._is_chat_db_valid(persist_dir, user_id):
                    print(f"💬 Using cached chat vector database for user: {user_id}")
                    return cached_db
            
            print(f"🔄 Creating/updating chat vector database for user: {user_id}...")
            
            # Create new vector database for this user
            chat_db = load_chats_and_create_vectorstore_from_db(persist_dir, user_id)
            
            # Save cache info
            chat_hash = self._get_chat_db_hash(user_id)
            self._save_cache_info(persist_dir, chat_hash=chat_hash)
            
            # Store in cache
            if not hasattr(self, '_chat_dbs'):
                self._chat_dbs = {}
            self._chat_dbs[cache_key] = chat_db
            self._chat_cache_info[cache_key] = chat_db
            
            print(f"✅ Chat vector database created/updated successfully for user: {user_id}")
            return chat_db
            
        except Exception as e:
            print(f"❌ Error getting chat DB for user {user_id}: {e}")
            return None
    
    def invalidate_topic_cache(self, persist_dir: str = None):
        """Invalidate topic vector database cache.

        If `persist_dir` is provided, invalidate only that entry; otherwise all.
        """
        if persist_dir:
            cache_key = os.path.abspath(persist_dir)
            print(f"🗑️ Invalidating topic vector database cache for {cache_key}...")
            if cache_key in self._topic_dbs:
                del self._topic_dbs[cache_key]
        else:
            print("🗑️ Invalidating all topic vector database caches...")
            self._topic_dbs = {}
        self._topic_cache_info = {}
    
    def invalidate_chat_cache(self, persist_dir: str = None, user_id: str = None):
        """Invalidate chat vector database cache.
        
        If `persist_dir` is provided, invalidate only that entry; otherwise all.
        """
        if persist_dir:
            cache_key = os.path.abspath(persist_dir)
            print(f"🗑️ Invalidating chat vector database cache for user {user_id}...")
            if hasattr(self, '_chat_dbs') and cache_key in self._chat_dbs:
                del self._chat_dbs[cache_key]
            if cache_key in self._chat_cache_info:
                del self._chat_cache_info[cache_key]
        else:
            print("🗑️ Invalidating all chat vector database caches...")
            if hasattr(self, '_chat_dbs'):
                self._chat_dbs = {}
            self._chat_cache_info = {}
            self._chat_db = None
    
    def invalidate_all_cache(self):
        """Invalidate all vector database caches."""
        print("🗑️ Invalidating all vector database caches...")
        self.invalidate_topic_cache()
        self.invalidate_chat_cache()
    
    def get_cache_status(self) -> Dict[str, Any]:
        """Get current cache status."""
        return {
            "topic_db_cached": self._topic_db is not None,
            "chat_db_cached": self._chat_db is not None,
            "topic_cache_info": self._topic_cache_info,
            "chat_cache_info": self._chat_cache_info
        }


# Global cache instance
vector_cache = VectorDBCache()
