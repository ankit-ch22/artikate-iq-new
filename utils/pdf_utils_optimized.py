"""
Optimized PDF processing - processes PDFs directly from bytes/URL without permanent local storage.
Only stores metadata (URL + hash) for cache invalidation and vector store reconstruction.
"""
import os
import json
import hashlib
import tempfile
from io import BytesIO
from typing import List, Dict, Any, Optional
from langchain_community.vectorstores.chroma import Chroma
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from utils.embeddings_utils import get_embedding_model


def load_pdf_from_bytes(pdf_bytes: bytes) -> List[Document]:
    """
    Load PDF documents directly from bytes without saving to disk.
    Uses temporary file (cleaned up automatically).
    """
    # Create temporary file
    with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as temp_file:
        temp_file.write(pdf_bytes)
        temp_path = temp_file.name
    
    try:
        # Load PDF using PyPDFLoader
        loader = PyPDFLoader(temp_path)
        docs = loader.load()
        return docs
    finally:
        # Clean up temporary file
        if os.path.exists(temp_path):
            os.unlink(temp_path)


def load_pdf_from_url(pdf_url: str) -> List[Document]:
    """
    Load PDF documents directly from URL without permanent storage.
    Downloads to memory, processes, then discards.
    """
    import httpx
    
    with httpx.Client(timeout=30, follow_redirects=True) as client:
        response = client.get(pdf_url)
        if response.status_code != 200:
            raise ValueError(f"Failed to download PDF: {response.status_code}")
        
        pdf_bytes = response.content
        return load_pdf_from_bytes(pdf_bytes)


async def create_vectorstore_from_pdf_urls_async(
    pdf_urls: List[str],
    persist_dir: str = "vectorstores/topic_chroma"
) -> Chroma:
    """
    Create vectorstore directly from PDF URLs without storing PDFs locally (async version).
    
    Args:
        pdf_urls: List of PDF URLs to process
        persist_dir: Directory to persist vector store
    
    Returns:
        Chroma vector store instance
    """
    import httpx
    
    all_docs = []
    
    # Process each PDF URL
    async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
        for pdf_url in pdf_urls:
            try:
                # Download PDF
                response = await client.get(pdf_url)
                if response.status_code != 200:
                    print(f"Warning: Failed to download PDF {pdf_url}: status {response.status_code}")
                    continue
                
                pdf_bytes = response.content
                
                # Validate PDF
                content_type = response.headers.get('content-type', '').lower()
                looks_like_pdf = content_type.find('pdf') != -1 or pdf_bytes.startswith(b'%PDF')
                if not looks_like_pdf:
                    print(f"Warning: {pdf_url} is not a valid PDF")
                    continue
                
                # Process PDF from bytes
                docs = load_pdf_from_bytes(pdf_bytes)
                
                # Attach PDF URL to each document's metadata for PDF-level isolation
                for doc in docs:
                    if not hasattr(doc, 'metadata') or doc.metadata is None:
                        doc.metadata = {}
                    doc.metadata["pdf_url"] = pdf_url
                
                all_docs.extend(docs)
                
            except Exception as e:
                print(f"Warning: Failed to process PDF {pdf_url}: {e}")
                continue
    
    if not all_docs:
        raise ValueError("No documents extracted from PDFs")
    
    # Split documents into chunks
    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
    chunks = splitter.split_documents(all_docs)
    
    # Create embeddings and vector store
    embeddings = get_embedding_model()
    vectordb = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory=persist_dir
    )
    vectordb.persist()
    
    return vectordb


def create_vectorstore_from_pdf_urls(
    pdf_urls: List[str],
    persist_dir: str = "vectorstores/topic_chroma",
    metadata_file: Optional[str] = None
) -> Chroma:
    """
    Create vectorstore directly from PDF URLs without storing PDFs locally (sync version).
    Note: For async contexts, use create_vectorstore_from_pdf_urls_async instead.
    
    Args:
        pdf_urls: List of PDF URLs to process
        persist_dir: Directory to persist vector store
        metadata_file: Optional path to store PDF metadata (URL + hash) for cache invalidation
    
    Returns:
        Chroma vector store instance
    """
    all_docs = []
    pdf_metadata = []
    
    # Process each PDF URL
    import httpx
    with httpx.Client(timeout=30.0, follow_redirects=True) as client:
        for pdf_url in pdf_urls:
            try:
                # Download and process PDF
                response = client.get(pdf_url)
                if response.status_code != 200:
                    print(f"Warning: Failed to download PDF {pdf_url}: status {response.status_code}")
                    continue
                
                pdf_bytes = response.content
                
                # Validate PDF
                content_type = response.headers.get('content-type', '').lower()
                looks_like_pdf = content_type.find('pdf') != -1 or pdf_bytes.startswith(b'%PDF')
                if not looks_like_pdf:
                    print(f"Warning: {pdf_url} is not a valid PDF")
                    continue
                
                # Process PDF from bytes
                docs = load_pdf_from_bytes(pdf_bytes)
                
                # Attach PDF URL to each document's metadata for PDF-level isolation
                for doc in docs:
                    if not hasattr(doc, 'metadata') or doc.metadata is None:
                        doc.metadata = {}
                    doc.metadata["pdf_url"] = pdf_url
                
                all_docs.extend(docs)
                
                # Calculate hash for cache invalidation
                pdf_hash = hashlib.md5(pdf_bytes).hexdigest()
                
                # Store metadata
                pdf_metadata.append({
                    "url": pdf_url,
                    "hash": pdf_hash,
                    "pages": len(docs)
                })
            except Exception as e:
                print(f"Warning: Failed to process PDF {pdf_url}: {e}")
                continue
    
    if not all_docs:
        raise ValueError("No documents extracted from PDFs")
    
    # Split documents into chunks
    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
    chunks = splitter.split_documents(all_docs)
    
    # Create embeddings and vector store
    embeddings = get_embedding_model()
    vectordb = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory=persist_dir
    )
    vectordb.persist()
    
    # Save metadata for cache invalidation (optional)
    if metadata_file:
        os.makedirs(os.path.dirname(metadata_file) if os.path.dirname(metadata_file) else ".", exist_ok=True)
        with open(metadata_file, 'w', encoding='utf-8') as f:
            json.dump({
                "pdfs": pdf_metadata,
                "total_pages": sum(m["pages"] for m in pdf_metadata),
                "total_chunks": len(chunks)
            }, f, indent=2)
    
    return vectordb


def create_vectorstore_from_pdf_bytes(
    pdf_data: List[Dict[str, Any]],
    persist_dir: str = "vectorstores/topic_chroma"
) -> Chroma:
    """
    Create vectorstore directly from PDF bytes (already downloaded).
    
    Args:
        pdf_data: List of dicts with 'bytes' and optional 'url' keys
        persist_dir: Directory to persist vector store
    
    Returns:
        Chroma vector store instance
    """
    all_docs = []
    
    # Process each PDF
    for pdf_item in pdf_data:
        pdf_bytes = pdf_item.get('bytes')
        if not pdf_bytes:
            continue
        
        try:
            docs = load_pdf_from_bytes(pdf_bytes)
            
            # Attach PDF URL to each document's metadata if URL is provided
            pdf_url = pdf_item.get('url')
            if pdf_url:
                for doc in docs:
                    if not hasattr(doc, 'metadata') or doc.metadata is None:
                        doc.metadata = {}
                    doc.metadata["pdf_url"] = pdf_url
            
            all_docs.extend(docs)
        except Exception as e:
            print(f"Warning: Failed to process PDF: {e}")
            continue
    
    if not all_docs:
        raise ValueError("No documents extracted from PDFs")
    
    # Split documents into chunks
    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
    chunks = splitter.split_documents(all_docs)
    
    # Create embeddings and vector store
    embeddings = get_embedding_model()
    vectordb = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory=persist_dir
    )
    vectordb.persist()
    
    return vectordb


def load_metadata(pdf_metadata_file: str) -> Optional[Dict[str, Any]]:
    """Load PDF metadata from file."""
    if not os.path.exists(pdf_metadata_file):
        return None
    
    try:
        with open(pdf_metadata_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return None


def check_pdf_changed(pdf_url: str, stored_hash: str) -> bool:
    """Check if PDF has changed by comparing hash."""
    try:
        import httpx
        with httpx.Client(timeout=30, follow_redirects=True) as client:
            response = client.get(pdf_url)
            pdf_bytes = response.content
            current_hash = hashlib.md5(pdf_bytes).hexdigest()
            return current_hash != stored_hash
    except Exception:
        return True  # Assume changed if we can't check

