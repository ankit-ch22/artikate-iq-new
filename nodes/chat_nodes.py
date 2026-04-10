"""
Graph 3 — Tutoring Chat nodes.
"""
import os
import json
from state import IQoreState
from llm_router import get_llm, get_embedding_model


# ── Node: classify intent + domain gate (combined — 1 LLM call) ──

def classify_intent(state: IQoreState) -> IQoreState:
    """
    Combined intent classification + domain check in a single LLM call.
    Replaces separate classify_intent + domain_gate nodes.
    Returns: next_action = retrieve | quiz | off_topic
    """
    query = state.get("user_query", "")
    topic_profile = state.get("topic_profile") or {}
    domain = topic_profile.get("pdf_domain", "")
    topic = topic_profile.get("pdf_topic", "")

    topic_context = f"Learning topic: {topic} ({domain})\n" if (topic or domain) else ""

    llm = get_llm("fast")
    prompt = (
        f"{topic_context}"
        f"Student query: \"{query}\"\n\n"
        "Classify into one of:\n"
        "RETRIEVE — educational question about the topic or any learning subject\n"
        "QUIZ — student explicitly asks to be tested or quizzed\n"
        "OFF_TOPIC — completely non-educational (weather, jokes, personal tasks)\n\n"
        "Reply with ONE word only: RETRIEVE, QUIZ, or OFF_TOPIC"
    )
    try:
        response = llm.invoke(prompt)
        result = response.content.strip().upper()
        if "QUIZ" in result:
            next_action = "quiz"
        elif "OFF" in result:
            next_action = "off_topic"
        else:
            next_action = "retrieve"
    except Exception:
        next_action = "retrieve"  # fail-open: always try to help

    return {**state, "intent": next_action, "next_action": next_action}


# ── Stub: domain_gate kept for import compatibility ───────────────

def domain_gate(state: IQoreState) -> IQoreState:
    """No longer used — logic merged into classify_intent."""
    return {**state, "next_action": "retrieve"}


# ── Node: retrieve context ────────────────────────────────────────

def retrieve_context(state: IQoreState) -> IQoreState:
    """RAG — retrieve relevant chunks from topic vectorstore."""
    from langchain_community.vectorstores import Chroma

    user_id = state["user_id"]
    topic_id = state["topic_id"]
    query = state.get("user_query", "")
    persist_dir = os.path.join("vectorstores", "users", user_id, "topics", topic_id)

    if not os.path.exists(persist_dir):
        return {**state, "retrieved_context": ""}

    try:
        embeddings = get_embedding_model()
        vectorstore = Chroma(persist_directory=persist_dir, embedding_function=embeddings)
        docs = vectorstore.similarity_search(query, k=5)
        context = "\n\n".join(d.page_content for d in docs)
        return {**state, "retrieved_context": context[:4000]}
    except Exception as e:
        print(f"[retrieve_context] Warning: {e}")
        return {**state, "retrieved_context": ""}


# ── Node: generate response ───────────────────────────────────────

def generate_response(state: IQoreState) -> IQoreState:
    """
    Generate personalized tutoring response.
    Uses Claude Sonnet for complex explain, Gemini Flash for casual chat.
    """
    intent = state.get("intent", "EXPLAIN")
    query = state.get("user_query", "")
    context = state.get("retrieved_context", "")
    messages = state.get("messages", [])
    brain_map = state.get("brain_map") or {}
    topic_profile = state.get("topic_profile") or {}

    # Build chat history string (last 10 messages)
    history_str = ""
    recent = messages[-10:] if len(messages) > 10 else messages
    for m in recent[:-1]:  # exclude the current user message
        role = m.get("role", "user")
        content = m.get("content", "")
        history_str += f"{role.capitalize()}: {content}\n"

    if intent == "CHAT":
        llm = get_llm("fast")
        prompt = (
            f"You are a friendly AI tutor. Respond naturally to: \"{query}\"\n"
            f"Recent conversation:\n{history_str}"
        )
    else:
        llm = get_llm("deep_reasoning")
        weak_dims = state.get("weak_dims") or []
        persona_summary = topic_profile.get("persona_summary", "")

        # ── OCS from brain map ────────────────────────────────────────
        ocs = brain_map.get("ocs")
        if ocs is None:
            persona_tags = brain_map.get("persona_tags", {})
            raw_scores = [
                (v.get("score", 0) / 100 if v.get("score", 0) > 1 else v.get("score", 0)) * 100
                for v in persona_tags.values() if isinstance(v, dict)
            ]
            ocs = (sum(raw_scores) / len(raw_scores)) if raw_scores else 50
        ocs = max(0.0, min(100.0, float(ocs)))

        # ── "I don't know" override ───────────────────────────────────
        # If the student signals confusion or complete ignorance, treat them
        # as a beginner for this response regardless of their stored OCS.
        _lost_phrases = (
            "i don't know", "i dont know", "i have no idea", "no idea",
            "i'm lost", "im lost", "i am lost", "i'm confused", "im confused",
            "i am confused", "confused", "not sure", "i'm not sure", "explain from scratch",
            "start from the beginning", "start from scratch", "from the basics",
            "what does that mean", "i don't understand", "i dont understand",
            "don't understand", "dont understand", "make it simple", "simplify",
            "eli5", "explain like i'm 5", "explain like im 5",
        )
        query_lower = query.lower()
        if any(phrase in query_lower for phrase in _lost_phrases):
            ocs = min(ocs, 10.0)  # clamp to near-zero for this response only
            print(f"[generate_response] 'lost' signal detected — clamping OCS to {ocs}")

        # ── Topic familiarity from conversation history ───────────────
        # Count completed exchanges (assistant replies) in this topic session.
        # OCS = cognitive ability (how fast they learn, how deep they can go).
        # Topic familiarity = what they already know about THIS specific topic.
        # These are independent: a high-OCS student uploading a brand-new topic
        # is still a complete beginner on that topic.
        topic_exchanges = sum(1 for m in messages if m.get("role") == "assistant")

        if topic_exchanges == 0:
            familiarity = "complete beginner on this specific topic"
            familiarity_note = "This is their FIRST question on this topic — start from zero topic knowledge, introduce all concepts as if new."
        elif topic_exchanges <= 3:
            familiarity = "just started exploring this topic"
            familiarity_note = "They have asked a few questions — build on what was already discussed but still define new terms."
        elif topic_exchanges <= 8:
            familiarity = "developing familiarity with this topic"
            familiarity_note = "They have some context from earlier in this session — you can reference prior concepts without re-explaining them."
        elif topic_exchanges <= 15:
            familiarity = "reasonably familiar with this topic"
            familiarity_note = "They have covered the basics in this session — skip re-introductions, go straight to the question."
        else:
            familiarity = "well-versed in this topic from this session"
            familiarity_note = "Long session — assume solid topic context, no need to re-establish fundamentals."

        # ── Continuous scaling from OCS ───────────────────────────────
        # OCS controls STYLE (how to teach), not assumed topic knowledge.
        # Temperature: low OCS → safe/simple delivery; high OCS → dense/exploratory
        temperature = round(0.2 + (ocs / 100) * 0.8, 3)   # 0.20 → 1.00

        # Max tokens: low OCS → short; high OCS → full depth allowed
        max_tokens = int(60 + (ocs / 100) * 440)           # 60 → 500

        # Style anchor: controls sentence complexity, density, encouragement
        if ocs < 15:
            style = "one idea per sentence, very short sentences, very encouraging tone"
        elif ocs < 25:
            style = "short simple sentences, plain words, gentle encouraging tone"
        elif ocs < 35:
            style = "clear sentences, everyday language, briefly define any jargon"
        elif ocs < 45:
            style = "standard sentences, introduce subject terms with short definitions"
        elif ocs < 55:
            style = "normal prose, standard terminology, friendly but professional tone"
        elif ocs < 65:
            style = "concise prose, technical terms used freely, peer-level tone"
        elif ocs < 75:
            style = "dense but clear prose, precise language, no hand-holding"
        elif ocs < 85:
            style = "direct and dense, assume strong analytical ability, discuss trade-offs naturally"
        else:
            style = "expert-level discourse, formal where appropriate, intellectually challenging tone"

        print(f"[generate_response] user={state.get('user_id')} ocs={ocs:.1f} exchanges={topic_exchanges} temp={temperature} max_tokens={max_tokens}")

        # Apply per-request overrides via .bind() — does not rebuild the model
        llm = llm.bind(temperature=temperature, max_tokens=max_tokens)

        persona_instruction = (
            f"LEARNER OCS: {round(ocs, 1)}/100 — controls your teaching style\n"
            f"Teaching style: {style}\n"
            f"Topic familiarity: {familiarity} — controls assumed knowledge\n"
            f"{familiarity_note}\n"
            f"Length budget: {max_tokens} tokens maximum — use all of it only if the question genuinely needs it."
        )
        if weak_dims:
            persona_instruction += f"\nWeak cognitive areas — give extra clarity on these: {', '.join(weak_dims)}."

        context_section = f"\nRelevant content from their materials:\n{context}\n" if context else ""

        prompt = (
            f"You are a concise AI tutor. Answer the student's question directly.\n"
            f"{persona_instruction}\n"
            f"{context_section}"
            f"\nConversation history:\n{history_str}"
            f"\nStudent question: {query}\n\n"
            "Answer directly and concisely. Do NOT give a full lecture — match the scope of the question. "
            "If the student wants more detail they will ask."
        )

    try:
        response = llm.invoke(prompt)
        answer = response.content.strip()
    except Exception as e:
        err = str(e)
        print(f"[generate_response] All providers failed: {err}")
        if "RESOURCE_EXHAUSTED" in err or "quota" in err.lower() or "rate" in err.lower():
            answer = "The AI service is currently rate-limited. Please try again in a few minutes."
        elif "timeout" in err.lower():
            answer = "The AI is taking too long to respond right now. Please try again in a moment."
        else:
            answer = "I'm temporarily unavailable. Please try again shortly."

    return {**state, "response": answer}


# ── Node: assess understanding ────────────────────────────────────

def assess_understanding(state: IQoreState) -> IQoreState:
    """
    Skipped for performance — LLM call removed.
    Brain map updates happen via the quiz graph instead.
    """
    return {**state, "next_action": "save_chat"}


# ── Node: save chat history ───────────────────────────────────────

def save_chat_history(state: IQoreState) -> IQoreState:
    """Append this exchange to the user's chat JSON file."""
    user_id = state["user_id"]
    query = state.get("user_query", "")
    response = state.get("response", "")

    chat_dir = os.path.join("users", user_id, "chat")
    os.makedirs(chat_dir, exist_ok=True)

    from datetime import datetime
    entry = {
        "timestamp": datetime.now().isoformat(),
        "topic_id": state.get("topic_id"),
        "user": query,
        "assistant": response,
    }
    log_path = os.path.join(chat_dir, "chat_log.jsonl")
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")

    return state


# ── Routing helpers ───────────────────────────────────────────────

def route_intent(state: IQoreState) -> str:
    # next_action is set by classify_intent (now combined with domain gate)
    next_action = state.get("next_action", "retrieve")
    if next_action == "off_topic":
        return "off_topic"
    if next_action == "quiz":
        return "quiz"
    return "retrieve"


def route_domain(state: IQoreState) -> str:
    return state.get("next_action", "retrieve")


def route_post_response(state: IQoreState) -> str:
    return state.get("next_action", "save_chat")


OFF_TOPIC_RESPONSE = (
    "I'm here to help you learn the topics you've added. "
    "Could you ask something related to your current topic?"
)
