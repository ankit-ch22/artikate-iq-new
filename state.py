from typing import TypedDict, Optional, Any


class IQoreState(TypedDict):
    # ── User context ──────────────────────────────────────────────
    user_id: str
    topic_id: str
    brain_map: Optional[dict]        # Full brain map with dims + scores
    weak_dims: Optional[list]        # Pre-computed weak dimensions

    # ── Content ingestion ─────────────────────────────────────────
    content_type: Optional[str]      # "pdf" | "url" | "video"
    content_source: Optional[str]    # S3 URL or web URL
    pdf_bytes: Optional[bytes]       # Raw PDF bytes (in-memory, not saved)
    pdf_hash: Optional[str]          # MD5 hash for cache invalidation
    chunks: Optional[list]           # Extracted + split text chunks
    topic_profile: Optional[dict]    # Extracted topic concepts/domain

    # ── Chat ──────────────────────────────────────────────────────
    messages: Optional[list]         # Full chat history [{role, content}]
    user_query: Optional[str]        # Latest user message
    intent: Optional[str]            # "CHAT" | "EXPLAIN" | "QUIZ"
    retrieved_context: Optional[str] # RAG output (concatenated chunks)
    response: Optional[str]          # Final assistant response

    # ── Quiz / adaptive learning ──────────────────────────────────
    current_question: Optional[dict] # {id, text, options, dimension}
    user_answer: Optional[str]       # User's submitted answer
    is_correct: Optional[bool]
    score_delta: Optional[float]
    session_questions: Optional[int] # Questions asked this session
    session_correct: Optional[int]   # Correct answers this session
    dim_scores: Optional[dict]       # Updated dim scores after session

    # ── Control / routing ────────────────────────────────────────
    next_action: Optional[str]       # LangGraph conditional routing signal
    error: Optional[str]             # Error message if node fails
    vectorstore_path: Optional[str]  # Resolved persist_dir for vectorstore
