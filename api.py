"""
Artikate iQ — ML Service API (Phase 3)
Thin FastAPI layer that delegates all logic to LangGraph graphs.
"""
from fastapi import FastAPI, HTTPException, Body
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, Any
from datetime import datetime
import json

from graphs.ingestion_graph import ingestion_graph
from graphs.chat_graph import chat_graph
from graphs.learning_graph import start_quiz_graph, answer_quiz_graph

app = FastAPI(
    title="Artikate iQ ML Service",
    description="LangGraph-powered personalized learning API",
    version="3.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Request / Response models ─────────────────────────────────────

class IngestRequest(BaseModel):
    content_source: str          # S3 URL, web URL, or video URL
    user_id: str
    topic_id: str
    content_type: Optional[str] = None   # auto-detected if omitted
    brain_map: Optional[dict] = None


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    user_id: str
    topic_id: str
    messages: list[ChatMessage]  # full history including latest user message
    brain_map: Optional[dict] = None


class QuizStartRequest(BaseModel):
    user_id: str
    topic_id: str


class QuizAnswerRequest(BaseModel):
    user_id: str
    topic_id: str
    user_answer: str
    current_question: dict
    session_questions: int = 0
    session_correct: int = 0
    dim_scores: Optional[dict] = None
    weak_dims: Optional[list] = None
    brain_map: Optional[dict] = None


# ── Health ────────────────────────────────────────────────────────

@app.get("/health")
async def health():
    return {"status": "healthy", "version": "3.0.0", "timestamp": datetime.now().isoformat()}


# ── Cognitive Assessment Analysis ────────────────────────────────

@app.post("/analyze")
async def analyze_responses(questions: list = Body(...)):
    """
    Analyze cognitive test answers and return a brain map.
    Called by Node backend after user completes initial assessment.
    Expects list of {id, dimension, type, question_text, options,
                     correct_answer, user_answer, time_taken_in_seconds}.
    """
    from llm_router import get_llm
    import json as _json

    if not questions:
        raise HTTPException(status_code=400, detail="questions list is required")

    def _extract_id(val) -> str:
        if isinstance(val, dict):
            return str(val.get("id", val.get("content", ""))).strip().lower()
        return str(val or "").strip().lower()

    # Score per 9-dim key (snake_case) using weighted dims field
    # dims: [{"key": "working_memory", "weight": 1}, {"key": "attention_focus", "weight": 0.5}]
    dim_scores: dict = {}
    total_correct = 0

    for q in questions:
        time_taken = q.get("time_taken_in_seconds", 0) or 0
        max_time = q.get("max_time_allowed") or 60

        correct = _extract_id(q.get("correct_answer"))
        answered = _extract_id(q.get("user_answer"))
        is_correct = bool(correct and answered and correct == answered)
        if is_correct:
            total_correct += 1

        # Speed bonus for correct answers (0.7–1.0 multiplier)
        speed_ratio = 1 - min(time_taken / max(max_time, 1), 1) if is_correct else 0
        score_earned = round(0.7 + 0.3 * speed_ratio, 3) if is_correct else 0

        # Use dims array if present, else fall back to primary dimension key
        dims_list = q.get("dims") or []
        if not dims_list:
            # Build a single-entry list from the primary dimension display name
            # Map display name → snake_case key using the same LEGACY_DIM_MAP as Node
            _DISPLAY_TO_KEY = {
                "Analytical Reasoning":    "logical_reasoning",
                "Working Memory":          "working_memory",
                "Processing Speed":        "processing_speed",
                "Attention & Focus":       "attention_focus",
                "Emotional Regulation":    "emotional_resilience",
                "Creativity & Divergence": "creativity_divergence",
                "Metacognition":           "metacognition",
                "Verbal Comprehension":    "verbal_comprehension",
                "Quantitative Aptitude":   "quantitative_aptitude",
            }
            primary_key = _DISPLAY_TO_KEY.get(q.get("dimension", ""), q.get("dimension", "unknown"))
            dims_list = [{"key": primary_key, "weight": 1}]

        for entry in dims_list:
            key = entry.get("key", "")
            weight = float(entry.get("weight", 1))
            if not key:
                continue
            if key not in dim_scores:
                dim_scores[key] = {"marks_obtained": 0.0, "total_marks": 0.0, "total_attempted": 0, "total_time": 0}
            dim_scores[key]["total_marks"] += weight
            dim_scores[key]["total_attempted"] += 1
            dim_scores[key]["total_time"] += time_taken
            dim_scores[key]["marks_obtained"] += score_earned * weight

    total = len(questions)
    total_score = round((total_correct / total) * 100) if total else 0

    # Build persona_tags from computed dim_scores (snake_case keys)
    # Include "value" (0–100 pct) so the frontend radar chart can read it directly
    persona_tags = {
        k: {
            "marks_obtained":  round(v["marks_obtained"], 3),
            "total_marks":     round(v["total_marks"], 3),
            "total_attempted": v["total_attempted"],
            "value":           round(v["marks_obtained"] / max(v["total_marks"], 0.001) * 100, 1),
            "name":            k.replace("_", " ").title(),
        }
        for k, v in dim_scores.items()
    }

    # Strongest / weakest by score percentage
    scores_pct = {
        k: round(v["marks_obtained"] / max(v["total_marks"], 0.001) * 100)
        for k, v in dim_scores.items()
    }
    strongest = max(scores_pct, key=scores_pct.get) if scores_pct else ""
    weakest = min(scores_pct, key=scores_pct.get) if scores_pct else ""

    # Use LLM only for qualitative summary and insights
    summary = ""
    insights = []
    try:
        llm = get_llm("fast")
        dim_summary = _json.dumps({
            k: {"score_pct": scores_pct[k], "avg_time_s": round(v["total_time"] / max(v["total_attempted"], 1), 1)}
            for k, v in dim_scores.items()
        }, indent=2)
        prompt = f"""You are a cognitive assessment expert. A user just completed a test.
Dimension results (score % and average time per question, keys are snake_case dimension names):
{dim_summary}

Return ONLY valid JSON (no markdown) with these exact keys:
{{
  "summary": "<2-3 sentence cognitive profile>",
  "insights": [{{"title": "<short>", "detail": "<one sentence>"}}]
}}"""
        resp = llm.invoke(prompt)
        parsed = _json.loads(resp.content.strip())
        summary = parsed.get("summary", "")
        insights = parsed.get("insights", [])
    except Exception:
        summary = f"Assessment complete. Strongest area: {strongest.replace('_', ' ')}. Area for growth: {weakest.replace('_', ' ')}."
        insights = []

    return {
        "total_score": total_score,
        "total_attempted": total,
        "total_incorrect": total - total_correct,
        "strongest_dimension": strongest,
        "weakest_dimension": weakest,
        "persona_tags": persona_tags,
        "summary": summary,
        "insights": insights,
        "timestamp": datetime.now().isoformat(),
    }


# ── Graph 1: Content Ingestion ────────────────────────────────────

@app.post("/ingest")
async def ingest_content(payload: IngestRequest):
    """
    Ingest a PDF (S3 URL), web URL, or video URL into the topic vectorstore.
    Auto-detects content type.
    """
    initial_state = {
        "user_id": payload.user_id,
        "topic_id": payload.topic_id,
        "content_source": payload.content_source,
        "content_type": payload.content_type,
        "brain_map": payload.brain_map,
        # Initialize all other state keys
        "weak_dims": None, "pdf_bytes": None, "pdf_hash": None,
        "chunks": None, "topic_profile": None, "messages": None,
        "user_query": None, "intent": None, "retrieved_context": None,
        "response": None, "current_question": None, "user_answer": None,
        "is_correct": None, "score_delta": None, "session_questions": 0,
        "session_correct": 0, "dim_scores": None, "next_action": None,
        "error": None, "vectorstore_path": None,
    }

    try:
        result = await ingestion_graph.ainvoke(initial_state)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {e}")

    if result.get("error"):
        raise HTTPException(status_code=400, detail=result["error"])

    return {
        "status": "success",
        "message": "Content ingested and vectorstore updated",
        "content_type": result.get("content_type"),
        "topic_profile": result.get("topic_profile"),
        "vectorstore_path": result.get("vectorstore_path"),
        "timestamp": datetime.now().isoformat(),
    }


# ── Backward-compat alias for Node backend ────────────────────────

@app.post("/upload-pdf-and-brain")
async def upload_pdf_and_brain(payload: Any = Body(...)):
    """
    Legacy endpoint — maps to /ingest.
    Accepts {pdf_url, user_id, topic_id, brain_map}.
    """
    if isinstance(payload, dict):
        pdf_url = payload.get("pdf_url")
        user_id = payload.get("user_id")
        topic_id = payload.get("topic_id")
        brain_map = payload.get("brain_map")
    else:
        raise HTTPException(status_code=400, detail="Invalid payload")

    if not pdf_url or not user_id or not topic_id:
        raise HTTPException(status_code=400, detail="pdf_url, user_id, topic_id are required")

    req = IngestRequest(
        content_source=pdf_url,
        user_id=user_id,
        topic_id=topic_id,
        brain_map=brain_map,
    )
    return await ingest_content(req)


# ── Graph 3: Tutoring Chat ────────────────────────────────────────

@app.post("/chat")
async def chat(payload: ChatRequest):
    """
    Personalized tutoring chat. Sends full message history.
    Returns assistant response.
    """
    messages = [{"role": m.role, "content": m.content} for m in payload.messages]
    user_query = next(
        (m["content"] for m in reversed(messages) if m["role"] == "user"), None
    )
    if not user_query:
        raise HTTPException(status_code=400, detail="No user message found")

    # Load topic profile if available
    import os, json as _json
    topic_profile = None
    profile_path = os.path.join(
        "vectorstores", "users", payload.user_id, "topics", payload.topic_id, "topic_profile.json"
    )
    if os.path.exists(profile_path):
        with open(profile_path) as f:
            topic_profile = _json.load(f)

    initial_state = {
        "user_id": payload.user_id,
        "topic_id": payload.topic_id,
        "messages": messages,
        "user_query": user_query,
        "topic_profile": topic_profile,
        # Unused by chat graph but required by TypedDict
        "brain_map": payload.brain_map, "weak_dims": None, "content_type": None,
        "content_source": None, "pdf_bytes": None, "pdf_hash": None,
        "chunks": None, "intent": None, "retrieved_context": None,
        "response": None, "current_question": None, "user_answer": None,
        "is_correct": None, "score_delta": None, "session_questions": 0,
        "session_correct": 0, "dim_scores": None, "next_action": None,
        "error": None, "vectorstore_path": None,
    }

    try:
        result = await chat_graph.ainvoke(initial_state)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Chat failed: {e}")

    intent = result.get("intent", "EXPLAIN")
    if intent == "QUIZ":
        # Redirect to quiz start
        return {
            "role": "assistant",
            "content": "Sure! Let me start a quiz for you. Use the /quiz/start endpoint.",
            "redirect": "quiz",
            "user_id": payload.user_id,
        }

    return {
        "role": "assistant",
        "content": result.get("response", "I could not generate a response. Please try again."),
        "user_id": payload.user_id,
    }


# ── Graph 2: Adaptive Quiz ────────────────────────────────────────

@app.post("/quiz/start")
async def quiz_start(payload: QuizStartRequest):
    """Start a new quiz session. Returns the first question."""
    initial_state = {
        "user_id": payload.user_id,
        "topic_id": payload.topic_id,
        "session_questions": 0,
        "session_correct": 0,
        "dim_scores": {},
        # Unused
        "brain_map": None, "weak_dims": None, "content_type": None,
        "content_source": None, "pdf_bytes": None, "pdf_hash": None,
        "chunks": None, "topic_profile": None, "messages": None,
        "user_query": None, "intent": None, "retrieved_context": None,
        "response": None, "current_question": None, "user_answer": None,
        "is_correct": None, "score_delta": None, "next_action": None,
        "error": None, "vectorstore_path": None,
    }

    try:
        result = await start_quiz_graph.ainvoke(initial_state)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Quiz start failed: {e}")

    return {
        "status": "question",
        "question": result.get("current_question"),
        "session_questions": result.get("session_questions", 0),
        "session_correct": result.get("session_correct", 0),
        "weak_dims": result.get("weak_dims", []),
        "dim_scores": result.get("dim_scores", {}),
        "brain_map": result.get("brain_map"),
    }


@app.post("/quiz/answer")
async def quiz_answer(payload: QuizAnswerRequest):
    """Submit an answer and get the next question or session summary."""
    initial_state = {
        "user_id": payload.user_id,
        "topic_id": payload.topic_id,
        "user_answer": payload.user_answer,
        "current_question": payload.current_question,
        "session_questions": payload.session_questions,
        "session_correct": payload.session_correct,
        "dim_scores": payload.dim_scores or {},
        "weak_dims": payload.weak_dims or [],
        "brain_map": payload.brain_map,
        # Unused
        "content_type": None, "content_source": None, "pdf_bytes": None,
        "pdf_hash": None, "chunks": None, "topic_profile": None,
        "messages": None, "user_query": None, "intent": None,
        "retrieved_context": None, "response": None, "is_correct": None,
        "score_delta": None, "next_action": None, "error": None,
        "vectorstore_path": None,
    }

    try:
        result = await answer_quiz_graph.ainvoke(initial_state)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Quiz answer failed: {e}")

    next_action = result.get("next_action", "next_question")

    if next_action in ("session_summary", "completion_report"):
        response_data = result.get("response", "{}")
        try:
            summary = json.loads(response_data) if isinstance(response_data, str) else response_data
        except Exception:
            summary = {"summary": response_data}
        return {
            "status": "complete",
            "is_correct": result.get("is_correct"),
            "summary": summary,
            "brain_map_updated": True,
        }

    return {
        "status": "question",
        "is_correct": result.get("is_correct"),
        "explanation": result.get("current_question", {}).get("explanation"),
        "question": result.get("current_question"),
        "session_questions": result.get("session_questions", 0),
        "session_correct": result.get("session_correct", 0),
        "weak_dims": result.get("weak_dims", []),
        "dim_scores": result.get("dim_scores", {}),
        "brain_map": result.get("brain_map"),
    }


# ── Cache / file management (kept for compatibility) ──────────────

@app.get("/cache/status")
async def cache_status():
    return {"status": "LangGraph manages state — no separate cache", "timestamp": datetime.now().isoformat()}


@app.get("/files")
async def list_files():
    """List all ingested vectorstore directories."""
    import os
    base = "vectorstores/users"
    files = []
    if os.path.exists(base):
        for user in os.listdir(base):
            topics_path = os.path.join(base, user, "topics")
            if os.path.isdir(topics_path):
                for topic in os.listdir(topics_path):
                    files.append({"user_id": user, "topic_id": topic})
    return {"files": files, "count": len(files)}


@app.delete("/files")
async def delete_files():
    """Delete all vectorstore data."""
    import shutil, os
    base = "vectorstores/users"
    if os.path.exists(base):
        shutil.rmtree(base)
        os.makedirs(base, exist_ok=True)
    return {"status": "deleted", "timestamp": datetime.now().isoformat()}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8010)
