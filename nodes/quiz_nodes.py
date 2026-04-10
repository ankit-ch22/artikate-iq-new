"""
Graph 2 — Adaptive Learning (Quiz) nodes.
"""
import os
import json
from state import IQoreState
from llm_router import get_llm


# ── Node: identify weak dimensions ───────────────────────────────

def identify_weak_dims(state: IQoreState) -> IQoreState:
    """Already set by load_brain_map. Just ensure session counters are initialized."""
    return {
        **state,
        "session_questions": state.get("session_questions") or 0,
        "session_correct": state.get("session_correct") or 0,
        "dim_scores": state.get("dim_scores") or {},
    }


# ── Node: generate question ───────────────────────────────────────

def generate_question(state: IQoreState) -> IQoreState:
    """Generate a personalized MCQ for the weakest dimension."""
    weak_dims = state.get("weak_dims") or []
    brain_map = state.get("brain_map") or {}
    topic_id = state.get("topic_id", "general")

    # Pick the weakest dimension
    target_dim = weak_dims[0] if weak_dims else "general"

    # Try to get context from vectorstore
    context = ""
    user_id = state.get("user_id", "")
    persist_dir = os.path.join("vectorstores", "users", user_id, "topics", topic_id)
    if os.path.exists(persist_dir):
        try:
            from langchain_community.vectorstores import Chroma
            from llm_router import get_embedding_model
            vs = Chroma(persist_directory=persist_dir, embedding_function=get_embedding_model())
            docs = vs.similarity_search(target_dim, k=3)
            context = "\n".join(d.page_content for d in docs)[:2000]
        except Exception as e:
            print(f"[generate_question] Vectorstore fetch failed: {e}")

    difficulty = brain_map.get("persona_tags", {}).get(target_dim, {}).get("score", 50)
    difficulty_label = "easy" if difficulty < 40 else "medium" if difficulty < 70 else "hard"

    llm = get_llm("deep_reasoning")
    prompt = (
        f"Generate a {difficulty_label} multiple-choice question about '{target_dim}' "
        f"for a student learning '{topic_id}'.\n"
        f"{'Use this context: ' + context if context else ''}\n\n"
        "Return JSON:\n"
        '{"question": "...", "options": ["A) ...", "B) ...", "C) ...", "D) ..."], '
        '"correct": "A", "explanation": "...", "dimension": "' + target_dim + '"}'
    )
    try:
        import re
        response = llm.invoke(prompt)
        json_match = re.search(r"\{.*\}", response.content, re.DOTALL)
        if json_match:
            question = json.loads(json_match.group())
            return {**state, "current_question": question, "next_action": "present"}
    except Exception as e:
        print(f"[generate_question] Error: {e}")

    # Fallback question
    fallback = {
        "question": f"What is a key concept in {target_dim}?",
        "options": ["A) Option 1", "B) Option 2", "C) Option 3", "D) Option 4"],
        "correct": "A",
        "explanation": "Please review your learning material.",
        "dimension": target_dim,
    }
    return {**state, "current_question": fallback, "next_action": "present"}


# ── Node: evaluate answer ─────────────────────────────────────────

def evaluate_answer(state: IQoreState) -> IQoreState:
    """
    Check if user_answer is correct. Update session counters and dim_scores.
    Uses Claude Sonnet for nuanced evaluation (handles partial/paraphrased answers).
    """
    question = state.get("current_question", {})
    user_answer = (state.get("user_answer") or "").strip().upper()
    correct = question.get("correct", "").strip().upper()
    dimension = question.get("dimension", "general")

    # Simple letter match first
    is_correct = user_answer == correct or user_answer.startswith(correct)

    # If not a simple letter, use LLM to evaluate
    if not is_correct and len(user_answer) > 2:
        llm = get_llm("deep_reasoning")
        prompt = (
            f"Question: {question.get('question')}\n"
            f"Correct answer: {correct}) {question.get('options', [correct])[ord(correct) - ord('A')]}\n"
            f"Student answer: {user_answer}\n\n"
            "Is the student's answer essentially correct? Reply YES or NO only."
        )
        try:
            resp = llm.invoke(prompt)
            is_correct = "YES" in resp.content.upper()
        except Exception:
            pass

    # Update scores
    score_delta = 5.0 if is_correct else -2.0
    dim_scores = state.get("dim_scores") or {}
    dim_scores[dimension] = dim_scores.get(dimension, 0) + score_delta

    session_questions = (state.get("session_questions") or 0) + 1
    session_correct = (state.get("session_correct") or 0) + (1 if is_correct else 0)

    # Move answered dim to end of weak_dims list (rotate)
    weak_dims = list(state.get("weak_dims") or [])
    if dimension in weak_dims:
        weak_dims.remove(dimension)
        if not is_correct:
            weak_dims.append(dimension)  # Keep at end if still struggling

    return {
        **state,
        "is_correct": is_correct,
        "score_delta": score_delta,
        "dim_scores": dim_scores,
        "session_questions": session_questions,
        "session_correct": session_correct,
        "weak_dims": weak_dims,
    }


# ── Node: decide next action ──────────────────────────────────────

def decide_next(state: IQoreState) -> IQoreState:
    """Route: continue quiz | pick next dim | end session."""
    session_questions = state.get("session_questions", 0)
    session_correct = state.get("session_correct", 0)
    weak_dims = state.get("weak_dims") or []

    max_questions = int(os.getenv("QUIZ_MAX_QUESTIONS", 10))

    if session_questions >= max_questions:
        return {**state, "next_action": "session_summary"}
    if not weak_dims:
        return {**state, "next_action": "completion_report"}
    return {**state, "next_action": "next_question"}


# ── Node: session summary ─────────────────────────────────────────

def generate_session_summary(state: IQoreState) -> IQoreState:
    """Generate end-of-session summary using Claude Sonnet."""
    session_questions = state.get("session_questions", 0)
    session_correct = state.get("session_correct", 0)
    dim_scores = state.get("dim_scores") or {}
    brain_map = state.get("brain_map") or {}

    accuracy = round((session_correct / session_questions * 100) if session_questions else 0, 1)

    llm = get_llm("deep_reasoning")
    prompt = (
        f"Session results:\n"
        f"- Questions: {session_questions}, Correct: {session_correct} ({accuracy}%)\n"
        f"- Score changes: {json.dumps(dim_scores)}\n\n"
        "Write a brief (3-4 sentence) encouraging session summary for the student. "
        "Mention what they did well and what to focus on next."
    )
    try:
        response = llm.invoke(prompt)
        summary = response.content.strip()
    except Exception:
        summary = (
            f"Session complete! You answered {session_correct}/{session_questions} correctly ({accuracy}%). "
            "Keep practicing to strengthen your weaker areas."
        )

    response_obj = {
        "summary": summary,
        "score": accuracy,
        "questions": session_questions,
        "correct": session_correct,
        "dim_changes": dim_scores,
    }
    return {**state, "response": json.dumps(response_obj), "next_action": "persist_brain_map"}


# ── Routing helpers ───────────────────────────────────────────────

def route_quiz(state: IQoreState) -> str:
    return state.get("next_action", "next_question")
