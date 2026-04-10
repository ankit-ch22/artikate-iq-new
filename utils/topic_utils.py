import json
from math import sqrt
from typing import Dict, Any, Optional, List

from langchain_core.documents import Document
from langchain_openai import ChatOpenAI

from config import OPENAI_API_KEY, LLM_MODEL_NAME
from utils.llm_utils import load_llm
from utils.metadata_utils import load_metadata, save_metadata
from utils.pdf_utils_optimized import load_pdf_from_bytes
from utils.embeddings_utils import get_embedding_model


OFF_TOPIC_MESSAGE = (
    "It looks like this request isn’t related to the current topic. If you’re interested in learning more, feel free to create a new topic and upload the relevant knowledge base."
)


_STOP_WORDS = {
    "the",
    "a",
    "an",
    "to",
    "and",
    "or",
    "of",
    "for",
    "with",
    "in",
    "on",
    "at",
    "by",
    "from",
    "is",
    "are",
    "am",
    "was",
    "were",
    "be",
    "been",
    "being",
    "this",
    "that",
    "these",
    "those",
    "it",
    "its",
    "as",
    "about",
    "into",
    "than",
    "then",
    "too",
    "very",
    "so",
    "such",
    "but",
    "if",
    "else",
    "what",
    "which",
    "when",
    "where",
    "how",
    "why",
    "who",
    "whom",
    "whose",
    "do",
    "does",
    "did",
    "doing",
    "have",
    "has",
    "had",
    "having",
    "can",
    "could",
    "should",
    "would",
    "will",
    "shall",
    "may",
    "might",
    "must",
    "i",
    "you",
    "he",
    "she",
    "they",
    "we",
    "me",
    "him",
    "her",
    "them",
    "us",
    "my",
    "your",
    "his",
    "her",
    "their",
    "our",
    "yours",
    "ours",
    "theirs",
    "please",
}


def _extract_text_sample_from_docs(docs: Optional[list[Document]], max_chars: int = 4000) -> str:
    """
    Take a list of LangChain Document objects and build a compact text sample.
    This is used to summarize the PDF topic without sending the full document.
    """
    if not docs:
        return ""

    collected: list[str] = []
    current_len = 0

    for doc in docs:
        chunk = (doc.page_content or "").strip()
        if not chunk:
            continue
        # Stop when we reach the char budget
        if current_len >= max_chars:
            break
        remaining = max_chars - current_len
        if len(chunk) > remaining:
            chunk = chunk[:remaining]
        collected.append(chunk)
        current_len += len(chunk)

    return "\n\n".join(collected)


def _cosine_similarity(vec_a, vec_b) -> float:
    """Compute cosine similarity between two embedding vectors."""
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 0.0
    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = sqrt(sum(a * a for a in vec_a))
    norm_b = sqrt(sum(b * b for b in vec_b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def extract_topic_profile_from_pdf_bytes(pdf_bytes: bytes) -> Optional[Dict[str, Any]]:
    """
    Build a lightweight topic profile (topic, domains, summary) from raw PDF bytes.

    Returns:
        {
            "pdf_topic": str,
            "pdf_domain": list[str],
            "pdf_summary": str
        }
        or None if extraction fails.
    """
    try:
        docs = load_pdf_from_bytes(pdf_bytes)
        text_sample = _extract_text_sample_from_docs(docs)
        if not text_sample:
            return None

        llm = load_llm()
        prompt = f"""
You are an expert content classifier for educational PDFs.

Task:
- Read the following text sample from a PDF.
- Identify:
  1) The MAIN subject/topic in 1–3 words (e.g., "biology", "work and energy").
  2) 2–5 related domains/keywords (short phrases, no long sentences).
  3) A very short summary (2–3 sentences) of what this PDF mainly covers.

Rules:
- Answer in STRICT JSON.
- Keys: "pdf_topic" (string), "pdf_domain" (array of strings), "pdf_summary" (string).
- Do NOT add any extra keys or explanations.

PDF_TEXT:
\"\"\"{text_sample}\"\"\""""

        response = llm.invoke(prompt)
        raw = response.content if hasattr(response, "content") else str(response)

        data = json.loads(raw)
        pdf_topic = str(data.get("pdf_topic", "")).strip()
        pdf_summary = str(data.get("pdf_summary", "")).strip()
        pdf_domain = data.get("pdf_domain", [])
        if not isinstance(pdf_domain, list):
            pdf_domain = []

        if not pdf_topic and not pdf_summary:
            return None

        return {
            "pdf_topic": pdf_topic,
            "pdf_domain": [str(x).strip() for x in pdf_domain if str(x).strip()],
            "pdf_summary": pdf_summary,
        }
    except Exception as e:
        print(f"[topic_utils] Failed to extract topic profile from PDF: {e}")
        return None


def update_topic_metadata_with_profile(user_id: str, topic_id: str, profile: Dict[str, Any]) -> None:
    """
    Merge topic profile fields into the existing metadata.json for this user/topic.
    Safe no-op if metadata file does not exist yet.
    """
    try:
        metadata = load_metadata(user_id, topic_id) or {}

        # Only overwrite if values are present in the profile
        if profile.get("pdf_topic"):
            metadata["pdf_topic"] = profile["pdf_topic"]
        if profile.get("pdf_domain") is not None:
            metadata["pdf_domain"] = profile["pdf_domain"]
        if profile.get("pdf_summary"):
            metadata["pdf_summary"] = profile["pdf_summary"]

        save_metadata(user_id, topic_id, metadata)
    except Exception as e:
        print(f"[topic_utils] Failed to update topic metadata: {e}")


def get_topic_profile(user_id: str, topic_id: str) -> Optional[Dict[str, Any]]:
    """
    Load topic profile (topic/domain/summary) from metadata.json for this user/topic.
    Returns None if not available.
    """
    try:
        metadata = load_metadata(user_id, topic_id)
        if not metadata:
            return None

        pdf_topic = str(metadata.get("pdf_topic", "")).strip()
        pdf_summary = str(metadata.get("pdf_summary", "")).strip()
        pdf_domain = metadata.get("pdf_domain", [])
        if not isinstance(pdf_domain, list):
            pdf_domain = []

        if not pdf_topic and not pdf_summary and not pdf_domain:
            return None

        return {
            "pdf_topic": pdf_topic,
            "pdf_domain": [str(x).strip() for x in pdf_domain if str(x).strip()],
            "pdf_summary": pdf_summary,
        }
    except Exception as e:
        print(f"[topic_utils] Failed to load topic profile: {e}")
        return None


def classify_query_relevance_to_topic(
    user_query: str,
    topic_profile: Dict[str, Any],
    llm=None,
    context: Optional[str] = None,
) -> str:
    """
    Decide if the user query is related to the current PDF topic or not.

    Strong-relatedness rules (to avoid false positives):
    1) Smart token check (stop-word filtered) against retrieved context -> RELATED.
    2) LLM context relevance check (if context exists and is substantial) -> RELATED / NOT_RELATED.
    3) Embedding similarity between query and topic summary is high -> RELATED.
    4) Strict LLM classifier (temperature 0) -> RELATED / NOT_RELATED.

    Default bias: if we are uncertain or classification fails -> NOT_RELATED.

    Returns:
        "RELATED" or "NOT_RELATED"
    """
    try:
        # Tokenize and drop common stop words to avoid false positives like "how", "explain"
        from re import split as _re_split
        raw_tokens: List[str] = [t for t in _re_split(r"\W+", user_query.lower()) if len(t) >= 3]
        tokens = [t for t in raw_tokens if t not in _STOP_WORDS]

        # 1) Smart token check: if any meaningful token appears in context, trust RAG and mark RELATED.
        if context:
            ctx = context.lower()
            for token in tokens:
                if token and token in ctx:
                    return "RELATED"

        # 2) LLM context relevance check (only if context exists and is reasonably long)
        if context and len(context) >= 200:
            try:
                ctx_llm = llm
                if ctx_llm is None:
                    ctx_llm = ChatOpenAI(
                        model_name=LLM_MODEL_NAME,
                        openai_api_key=OPENAI_API_KEY,
                        temperature=0.0,
                        max_tokens=32,
                    )
                context_prompt = f"""
You are checking if retrieved text is relevant to a user query.
Answer ONLY one word: RELEVANT or NOT_RELEVANT.

USER QUERY: "{user_query}"

RETRIEVED TEXT:
\"\"\"{context[:1200]}\"\"\""""
                ctx_response = ctx_llm.invoke(context_prompt)
                ctx_raw = ctx_response.content if hasattr(ctx_response, "content") else str(ctx_response)
                ctx_decision = (ctx_raw or "").strip().upper()
                if ctx_decision.startswith("RELEVANT"):
                    return "RELATED"
            except Exception as ctx_err:
                print(f"[topic_utils] Context relevance LLM check failed: {ctx_err}")

        pdf_topic = topic_profile.get("pdf_topic", "") or ""
        pdf_summary = topic_profile.get("pdf_summary", "") or ""
        pdf_domain = topic_profile.get("pdf_domain", []) or []

        # 2) Embedding similarity between query and topic summary (topic + summary + domains)
        try:
            embeddings = get_embedding_model()
            topic_text_parts = [pdf_topic, pdf_summary] + [str(d) for d in pdf_domain]
            topic_text = " ".join([p for p in topic_text_parts if p]).strip()
            if topic_text:
                query_vec = embeddings.embed_query(user_query)
                topic_vec = embeddings.embed_query(topic_text)
                sim = _cosine_similarity(query_vec, topic_vec)
                # High threshold: only very similar queries are auto-RELATED
                if sim >= 0.80:
                    return "RELATED"
        except Exception as embed_err:
            print(f"[topic_utils] Embedding similarity check failed: {embed_err}")

        # 3) Strict LLM-based relevance classifier (temperature 0, short output)
        if llm is None:
            try:
                llm = ChatOpenAI(
                    model_name=LLM_MODEL_NAME,
                    openai_api_key=OPENAI_API_KEY,
                    temperature=0.0,
                    max_tokens=32,
                )
            except Exception as _:
                llm = load_llm()

        domain_str = ", ".join(pdf_domain) if pdf_domain else ""

        prompt = f"""
You are a strict relevance classifier for educational topics.

PDF TOPIC: "{pdf_topic}"
PDF DOMAINS: "{domain_str}"
PDF SUMMARY: "{pdf_summary}"

USER QUERY: "{user_query}"

Decide if the user query is primarily about the SAME academic subject/domain as the PDF above.

Rules:
- Respond with ONLY one word: RELATED or NOT_RELATED.
- Use NOT_RELATED if the query is about hobbies, sports, daily-life skills, art, finance, or any clearly different domain.
- Use RELATED only when the query clearly fits within the PDF topic/domain.
"""
        response = llm.invoke(prompt)
        raw = response.content if hasattr(response, "content") else str(response)
        decision = (raw or "").strip().upper()

        if decision.startswith("NOT_RELATED"):
            return "NOT_RELATED"
        if decision.startswith("RELATED"):
            return "RELATED"

        # Default: be strict and treat ambiguous output as NOT_RELATED
        return "NOT_RELATED"
    except Exception as e:
        print(f"[topic_utils] Failed to classify query relevance: {e}")
        # On failure, be strict and avoid answering off-topic questions
        return "NOT_RELATED"


def is_query_in_domain(
    user_query: str,
    topic_profile: Dict[str, Any],
    llm=None,
) -> bool:
    """
    Domain permission gate: decides if the query conceptually belongs to the topic domain.
    Does NOT look at PDF context. Strict bias: uncertain -> OUT_OF_DOMAIN.
    """
    try:
        pdf_topic = topic_profile.get("pdf_topic", "") or ""
        pdf_summary = topic_profile.get("pdf_summary", "") or ""
        pdf_domain = topic_profile.get("pdf_domain", []) or []

        # Embedding similarity gate (topic text vs query)
        try:
            embeddings = get_embedding_model()
            topic_text_parts = [pdf_topic, pdf_summary] + [str(d) for d in pdf_domain]
            topic_text = " ".join([p for p in topic_text_parts if p]).strip()
            if topic_text:
                query_vec = embeddings.embed_query(user_query)
                topic_vec = embeddings.embed_query(topic_text)
                sim = _cosine_similarity(query_vec, topic_vec)
                if sim >= 0.80:
                    return True
        except Exception as embed_err:
            print(f"[topic_utils] Domain gate embedding check failed: {embed_err}")

        # Strict LLM classifier (temp 0, short output)
        if llm is None:
            try:
                llm = ChatOpenAI(
                    model_name=LLM_MODEL_NAME,
                    openai_api_key=OPENAI_API_KEY,
                    temperature=0.0,
                    max_tokens=32,
                )
            except Exception:
                llm = load_llm()

        domain_str = ", ".join(pdf_domain) if pdf_domain else ""
        prompt = f"""
You are a strict domain gatekeeper.

TOPIC: "{pdf_topic}"
DOMAINS: "{domain_str}"
SUMMARY: "{pdf_summary}"

USER QUERY: "{user_query}"

Decide if the query belongs to the SAME academic subject/domain as above.
Respond with ONLY one word: IN_DOMAIN or OUT_OF_DOMAIN.
Use OUT_OF_DOMAIN for hobbies, sports, daily-life skills, finance, or any clearly different domain.
"""
        response = llm.invoke(prompt)
        raw = response.content if hasattr(response, "content") else str(response)
        decision = (raw or "").strip().upper()

        if decision.startswith("IN_DOMAIN"):
            return True
        if decision.startswith("OUT_OF_DOMAIN"):
            return False

        return False
    except Exception as e:
        print(f"[topic_utils] Domain gate failed: {e}")
        return False


def generate_domain_fallback_response(
    user_query: str,
    topic_profile: Dict[str, Any],
    llm=None,
) -> str:
    """
    Domain-restricted fallback: answer using general knowledge but stay within topic domain.
    """
    try:
        if llm is None:
            llm = load_llm()

        pdf_topic = topic_profile.get("pdf_topic", "") or "the topic"
        pdf_domain = topic_profile.get("pdf_domain", []) or []
        domain_str = ", ".join(pdf_domain) if pdf_domain else pdf_topic

        prompt = f"""
You are a tutor constrained to this domain: "{pdf_topic}" (domains: {domain_str}).
Provide a concise, student-friendly answer to the query, using general knowledge BUT staying within this domain.
Do NOT drift to other subjects. No MCQs. No headings.

Query: "{user_query}"
"""
        response = llm.invoke(prompt)
        content = response.content if hasattr(response, "content") else str(response)
        return (content or "").strip()
    except Exception as e:
        print(f"[topic_utils] Domain fallback failed: {e}")
        return "I’m unable to answer right now."


