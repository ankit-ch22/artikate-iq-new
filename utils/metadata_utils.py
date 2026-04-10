"""
Metadata management for PDF tracking - stores PDF URLs and hashes for cache invalidation.
No permanent PDF storage needed - only metadata.
"""
import os
import json
import hashlib
from typing import Dict, Any, List, Optional
from datetime import datetime


def get_metadata_path(user_id: str, topic_id: str) -> str:
    """Get path to metadata file for a topic."""
    metadata_dir = os.path.join("users", user_id, "topics", topic_id)
    os.makedirs(metadata_dir, exist_ok=True)
    return os.path.join(metadata_dir, "metadata.json")


def load_metadata(user_id: str, topic_id: str) -> Optional[Dict[str, Any]]:
    """Load PDF metadata for a topic."""
    metadata_path = get_metadata_path(user_id, topic_id)
    
    if not os.path.exists(metadata_path):
        return None
    
    try:
        with open(metadata_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"Error loading metadata: {e}")
        return None


def save_metadata(user_id: str, topic_id: str, metadata: Dict[str, Any]) -> bool:
    """Save PDF metadata for a topic."""
    metadata_path = get_metadata_path(user_id, topic_id)
    
    try:
        with open(metadata_path, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2, ensure_ascii=False)
        return True
    except Exception as e:
        print(f"Error saving metadata: {e}")
        return False


def add_pdf_to_metadata(user_id: str, topic_id: str, pdf_url: str, pdf_hash: str) -> Dict[str, Any]:
    """Add a PDF to topic metadata."""
    metadata = load_metadata(user_id, topic_id) or {
        "topic_id": topic_id,
        "user_id": user_id,
        "pdfs": [],
        "created_at": datetime.now().isoformat()
    }
    
    # Check if PDF already exists (by URL)
    existing_index = None
    for i, pdf in enumerate(metadata.get("pdfs", [])):
        if pdf.get("url") == pdf_url:
            existing_index = i
            break
    
    pdf_entry = {
        "url": pdf_url,
        "hash": pdf_hash,
        "added_at": datetime.now().isoformat()
    }
    
    if existing_index is not None:
        # Update existing entry
        metadata["pdfs"][existing_index] = pdf_entry
    else:
        # Add new entry
        metadata["pdfs"].append(pdf_entry)
    
    metadata["updated_at"] = datetime.now().isoformat()
    save_metadata(user_id, topic_id, metadata)
    
    return metadata


def get_pdf_urls(user_id: str, topic_id: str) -> List[str]:
    """Get all PDF URLs for a topic."""
    metadata = load_metadata(user_id, topic_id)
    if not metadata:
        return []
    
    return [pdf.get("url") for pdf in metadata.get("pdfs", []) if pdf.get("url")]


def get_metadata_hash(user_id: str, topic_id: str) -> str:
    """Generate hash from metadata for cache invalidation."""
    metadata = load_metadata(user_id, topic_id)
    if not metadata:
        return ""
    
    # Create hash from all PDF URLs + hashes
    pdfs = metadata.get("pdfs", [])
    if not pdfs:
        return ""
    
    combined = "".join(f"{pdf.get('url', '')}:{pdf.get('hash', '')}" for pdf in sorted(pdfs, key=lambda x: x.get('url', '')))
    return hashlib.md5(combined.encode()).hexdigest()


def remove_pdf_from_metadata(user_id: str, topic_id: str, pdf_url: str) -> bool:
    """Remove a PDF from topic metadata."""
    metadata = load_metadata(user_id, topic_id)
    if not metadata:
        return False
    
    pdfs = metadata.get("pdfs", [])
    metadata["pdfs"] = [pdf for pdf in pdfs if pdf.get("url") != pdf_url]
    metadata["updated_at"] = datetime.now().isoformat()
    
    return save_metadata(user_id, topic_id, metadata)

