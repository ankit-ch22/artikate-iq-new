"""
Brain map nodes — load, analyze, and persist the user's cognitive profile.
"""
import os
import json
import psycopg2
from state import IQoreState
from llm_router import get_llm


def _get_db_conn():
    return psycopg2.connect(
        dbname=os.getenv("DB_NAME", "iqore_ml"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", "postgres"),
        host=os.getenv("DB_HOST", "postgres"),
        port=int(os.getenv("DB_PORT", 5432)),
    )


# ── Node: load brain map ─────────────────────────────────────────

def load_brain_map(state: IQoreState) -> IQoreState:
    """
    Load brain map from PostgreSQL (iqore main DB via env var IQ_DB_*)
    or from local JSON file as fallback.
    """
    user_id = state["user_id"]

    # Try main Node backend DB first (iqore DB)
    try:
        conn = psycopg2.connect(
            dbname=os.getenv("IQ_DB_NAME", "iqore"),
            user=os.getenv("IQ_DB_USER", "postgres"),
            password=os.getenv("IQ_DB_PASSWORD", "postgres"),
            host=os.getenv("IQ_DB_HOST", "iqore_postgres"),
            port=int(os.getenv("IQ_DB_PORT", 5432)),
        )
        with conn.cursor() as cur:
            cur.execute('SELECT "brainMap" FROM users WHERE "userId" = %s', (user_id,))
            row = cur.fetchone()
        conn.close()
        if row and row[0]:
            brain_map = row[0] if isinstance(row[0], dict) else json.loads(row[0])
            return {**state, "brain_map": brain_map, "weak_dims": _get_weak_dims(brain_map)}
    except Exception as e:
        print(f"[load_brain_map] DB fetch failed, trying local fallback: {e}")

    # Fallback: local brain map JSON file
    brain_map_dir = os.path.join("users", user_id, "brain_map")
    if os.path.isdir(brain_map_dir):
        json_files = sorted(
            [os.path.join(brain_map_dir, f) for f in os.listdir(brain_map_dir) if f.endswith(".json")],
            key=os.path.getmtime,
            reverse=True,
        )
        if json_files:
            with open(json_files[0]) as f:
                brain_map = json.load(f)
            return {**state, "brain_map": brain_map, "weak_dims": _get_weak_dims(brain_map)}

    return {**state, "brain_map": None, "weak_dims": []}


def _get_weak_dims(brain_map: dict, threshold: float = 0.5) -> list:
    """Return dimension keys where score < threshold (0-1 scale)."""
    weak = []
    persona_tags = brain_map.get("persona_tags", {})
    for dim, data in persona_tags.items():
        score = data.get("score", 1.0)
        # Normalize: if stored as 0-100, convert
        if score > 1:
            score = score / 100
        if score < threshold:
            weak.append(dim)
    return weak


# ── Node: analyze brain map ──────────────────────────────────────

def analyze_brain_map(state: IQoreState) -> IQoreState:
    """
    Use Claude Sonnet to generate a personalization summary from brain map.
    Result is stored in state for prompt injection downstream.
    """
    brain_map = state.get("brain_map")
    if not brain_map:
        return {**state, "topic_profile": {**(state.get("topic_profile") or {}), "persona_summary": None}}

    # Derive persona summary from scores (rule-based, no LLM required)
    persona_tags = brain_map.get("persona_tags", {})
    scores = {k: (v.get("score", 0) if isinstance(v, dict) else v) for k, v in persona_tags.items()}
    avg = sum(scores.values()) / len(scores) if scores else 50

    if avg >= 85:
        tier = "advanced"
        summary = "This learner excels across all cognitive dimensions. Use expert-level depth, challenge assumptions, and engage as a peer."
    elif avg >= 60:
        tier = "intermediate"
        summary = "This learner has solid foundations. Balance theory with practical examples and build on existing knowledge."
    else:
        tier = "beginner"
        summary = "This learner is building fundamentals. Use simple analogies, define terms clearly, and provide concrete examples."

    weak_dims = sorted(scores, key=lambda k: scores[k])[:2]

    analysis = {
        "difficulty_tier": tier,
        "preferred_style": "example-driven",
        "persona_summary": summary,
        "focus_dims": weak_dims,
    }
    existing_profile = state.get("topic_profile") or {}
    return {**state, "topic_profile": {**existing_profile, **analysis}}


# ── Node: persist updated brain map ─────────────────────────────

def persist_brain_map(state: IQoreState) -> IQoreState:
    """Write updated dim_scores back to the brain map and save to DB."""
    brain_map = state.get("brain_map")
    dim_scores = state.get("dim_scores")
    user_id = state["user_id"]

    if not brain_map or not dim_scores:
        return state

    # Merge updated scores into brain map
    persona_tags = brain_map.get("persona_tags", {})
    for dim, delta in dim_scores.items():
        if dim in persona_tags:
            old_score = persona_tags[dim].get("score", 0)
            persona_tags[dim]["score"] = min(100, max(0, old_score + delta))
    brain_map["persona_tags"] = persona_tags

    # Recalculate total_score
    scores = [v.get("score", 0) for v in persona_tags.values()]
    if scores:
        brain_map["total_score"] = sum(scores) / len(scores)

    # Try saving to main DB
    try:
        conn = psycopg2.connect(
            dbname=os.getenv("IQ_DB_NAME", "iqore"),
            user=os.getenv("IQ_DB_USER", "postgres"),
            password=os.getenv("IQ_DB_PASSWORD", "postgres"),
            host=os.getenv("IQ_DB_HOST", "iqore_postgres"),
            port=int(os.getenv("IQ_DB_PORT", 5432)),
        )
        with conn.cursor() as cur:
            cur.execute(
                'UPDATE users SET "brainMap" = %s WHERE "userId" = %s',
                (json.dumps(brain_map), user_id),
            )
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"[persist_brain_map] DB save failed: {e}")

    # Also save locally as backup
    brain_map_dir = os.path.join("users", user_id, "brain_map")
    os.makedirs(brain_map_dir, exist_ok=True)
    from datetime import datetime
    path = os.path.join(brain_map_dir, f"brain_map_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
    with open(path, "w") as f:
        json.dump(brain_map, f, indent=2)

    return {**state, "brain_map": brain_map}
