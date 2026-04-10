import os
import shutil
import json
import psycopg2
from psycopg2.extras import RealDictCursor
from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document
from utils.embeddings_utils import get_embedding_model
from config import DB_CONFIG
def insert_user_chat_to_db(content, role="user"):
    """
    Inserts a new user chat into PostgreSQL.
    """
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO user_chats (role, content) VALUES (%s, %s)",
            (role, content)
        )
        conn.commit()
        cur.close()
        conn.close()
    except Exception as e:
        print(":x: Error inserting chat into DB:", e)
def load_chats_and_create_vectorstore_from_db(persist_dir="vectorstores/user_chroma", user_id: str = None):
    """
    Loads chat content from user-specific JSON files and returns a Chroma vectorstore.
    If user_id is provided, loads from users/{user_id}/chat/ directory.
    Otherwise falls back to PostgreSQL (legacy).
    """
    try:
        chat_docs = []
        
        # Use file-based storage if user_id is provided
        if user_id:
            chat_dir = os.path.join("users", user_id, "chat")
            if os.path.isdir(chat_dir):
                json_files = [
                    os.path.join(chat_dir, f)
                    for f in os.listdir(chat_dir)
                    if f.lower().endswith('.json')
                ]
                # Sort by modification time to maintain chronological order
                json_files.sort(key=lambda p: os.path.getmtime(p))
                for file_path in json_files:
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            chat_data = json.load(f)
                            # Extract messages from chat data
                            if isinstance(chat_data, list):
                                for msg in chat_data:
                                    if isinstance(msg, dict) and 'content' in msg:
                                        chat_docs.append(Document(page_content=msg['content']))
                            elif isinstance(chat_data, dict):
                                if 'messages' in chat_data:
                                    for msg in chat_data['messages']:
                                        if isinstance(msg, dict) and 'content' in msg:
                                            chat_docs.append(Document(page_content=msg['content']))
                                elif 'content' in chat_data:
                                    chat_docs.append(Document(page_content=chat_data['content']))
                    except Exception as e:
                        print(f"Error loading chat file {file_path}: {e}")
                        continue
        else:
            # Fallback to PostgreSQL (legacy)
            conn = psycopg2.connect(**DB_CONFIG)
            cur = conn.cursor(cursor_factory=RealDictCursor)
            cur.execute("SELECT content FROM user_chats ORDER BY timestamp ASC")
            chat_rows = cur.fetchall()
            cur.close()
            conn.close()
            chat_docs = [Document(page_content=row["content"]) for row in chat_rows]
        
        if not chat_docs:
            # Return empty vectorstore if no chats found
            embeddings = get_embedding_model()
            vectordb = Chroma(embedding_function=embeddings, persist_directory=persist_dir)
            return vectordb
        
        embeddings = get_embedding_model()
        vectordb = Chroma.from_documents(chat_docs, embeddings, persist_directory=persist_dir)
        return vectordb
    except Exception as e:
        print(":x: Error loading chats:", e)
        return None





















