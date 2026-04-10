from langchain_openai import OpenAIEmbeddings
from config import EMBEDDING_MODEL_NAME




def get_embedding_model():
    return OpenAIEmbeddings(model=EMBEDDING_MODEL_NAME)

def get_combined_context(query, topic_db, chat_db, k=2, pdf_filter=None):
    """
    Retrieve combined context from topic and chat vector stores.
    
    Args:
        query: Search query string
        topic_db: Topic vector database (ChromaDB instance)
        chat_db: Chat vector database (ChromaDB instance)
        k: Number of chunks to retrieve from each database (default: 2)
        pdf_filter: Optional list of PDF URLs to filter by. If provided, only chunks
                   from these PDFs will be retrieved. If None, retrieves from all PDFs.
    
    Returns:
        Combined context string from both databases
    """
    context_chunks = []

    if topic_db is not None:
        # Build search kwargs with optional PDF filtering
        search_kwargs = {"k": k}
        
        # Add PDF filter if provided (enables PDF-level isolation)
        if pdf_filter and isinstance(pdf_filter, list) and len(pdf_filter) > 0:
            # ChromaDB metadata filtering syntax
            search_kwargs["filter"] = {
                "pdf_url": {"$in": pdf_filter}
            }
        
        topic_retriever = topic_db.as_retriever(search_kwargs=search_kwargs)
        topic_docs = topic_retriever.get_relevant_documents(query)
        
        # Debug: Verify PDF URL in retrieved chunks
        if topic_docs:
            chunks_with_pdf_url = sum(1 for doc in topic_docs if hasattr(doc, 'metadata') and doc.metadata and doc.metadata.get("pdf_url"))
            print(f"[DEBUG] Context Retrieval: Retrieved {len(topic_docs)} chunks, {chunks_with_pdf_url} have pdf_url in metadata")
            
            if chunks_with_pdf_url > 0:
                # Show unique PDF URLs found in retrieved chunks
                unique_pdf_urls = set()
                for doc in topic_docs:
                    if hasattr(doc, 'metadata') and doc.metadata and doc.metadata.get("pdf_url"):
                        unique_pdf_urls.add(doc.metadata.get("pdf_url"))
                print(f"[DEBUG] Context Retrieval: Chunks from {len(unique_pdf_urls)} unique PDF(s): {list(unique_pdf_urls)}")
        
        context_chunks.extend(doc.page_content for doc in topic_docs)

    if chat_db is not None:
        chat_retriever = chat_db.as_retriever(search_kwargs={"k": k})
        chat_docs = chat_retriever.get_relevant_documents(query)
        context_chunks.extend(doc.page_content for doc in chat_docs)

    return "\n\n".join(context_chunks)