"""
utils/prompt_utils.py
======================
Adaptive prompt builder — the core of Aria's personalized teaching.

REWRITTEN: Replaces the static explanation prompt with a full adaptive
prompt builder that integrates Brain Map, episodic memory, intent, and
knowledge context into a single coherent system prompt.

WHAT THIS FILE CONTAINS:
    build_adaptive_prompt()         — main entry point, builds the full system prompt
    load_and_format_prompt()        — legacy wrapper (kept for backwards compatibility)
    build_explanation_only_prompt() — legacy wrapper (kept for backwards compatibility)

HOW build_adaptive_prompt() WORKS:
    Takes 4 inputs:
        1. brain_map_snapshot  — output of parse_brain_map() in general_utils.py
        2. intent              — one of 6 intents from intent_classifier.py
        3. knowledge_context   — retrieved knowledge chunks from vector store
        4. episodic_summary    — top-N past session summaries (Phase 3, can be None)

    Builds a system prompt with these sections:
        [A] Aria persona header
        [B] Learner cognitive profile (archetype, OCS, tier, weakest dims)
        [C] Episodic memory (what we've covered before) — omitted if empty
        [D] Knowledge base context (retrieved RAG chunks)
        [E] Adaptive teaching instructions:
              - Archetype pedagogical strategy (from pack)
              - Language complexity (from verbal_comprehension score)
              - Encouragement level (from emotional_resilience score)
              - Intent-specific behaviour (quiz vs explain vs reflect etc.)

WHAT THIS FILE DOES NOT DO:
    - Does not call the LLM (caller's responsibility)
    - Does not retrieve from vector store (caller's responsibility)
    - Does not store anything
"""

from typing import Optional, List, Dict, Any

from brain_map.dimensions import DIMENSIONS
from utils.intent_classifier import (
    INTENT_CHAT,
    INTENT_KNOWLEDGE_QA,
    INTENT_MEMORY_RECALL,
    INTENT_QUIZ_REQUEST,
    INTENT_REFLECTION,
    INTENT_OPEN_ENDED,
)


# ---------------------------------------------------------------------------
# MAIN ENTRY: ADAPTIVE PROMPT BUILDER
# ---------------------------------------------------------------------------

def build_adaptive_prompt(
    brain_map_snapshot: Optional[Dict[str, Any]],
    intent: str,
    knowledge_context: str,
    episodic_summary: Optional[str] = None,
    query: Optional[str] = None,
) -> str:
    """
    Builds the full adaptive system prompt for Aria.

    Args:
        brain_map_snapshot:
            Output of parse_brain_map() from general_utils.py.
            Contains: dimensions, ocs, tier, archetype_key, archetype_name,
                      strategy, weakest_dims, strongest_dims.
            Pass None for a generic (non-personalised) prompt.

        intent:
            One of the 6 intent constants from intent_classifier.py.

        knowledge_context:
            Retrieved text chunks from the vector store (RAG context).
            Pass "" if no context was retrieved.

        episodic_summary:
            Top-N past session summaries concatenated as text.
            Pass None or "" if Phase 3 (episodic memory) is not yet active.

        query:
            The current user query (used for QUIZ_REQUEST instruction).

    Returns:
        Complete system prompt string ready to be passed to the LLM.
    """
    sections = []

    # [A] Aria persona header
    sections.append(_build_persona_header())

    # [B] Learner cognitive profile
    if brain_map_snapshot:
        sections.append(_build_cognitive_profile_section(brain_map_snapshot))

    # [C] Episodic memory — omitted if not yet active (Phase 3)
    if episodic_summary and episodic_summary.strip():
        sections.append(_build_episodic_section(episodic_summary))

    # [D] Knowledge base context
    if knowledge_context and knowledge_context.strip():
        sections.append(_build_knowledge_section(knowledge_context))

    # [E] Adaptive teaching instructions
    sections.append(_build_adaptive_instructions(brain_map_snapshot, intent, query))

    return "\n\n".join(sections)


# ---------------------------------------------------------------------------
# SECTION BUILDERS
# ---------------------------------------------------------------------------

def _build_persona_header() -> str:
    return (
        "You are Aria, a personalised AI tutor for Artikate [iQ].\n"
        "Your role is to teach, guide, and support each learner based on "
        "their unique cognitive profile and learning history.\n"
        "Always be accurate, encouraging where appropriate, and adapt your "
        "teaching style to the learner in front of you."
    )


def _build_cognitive_profile_section(bm: Dict[str, Any]) -> str:
    ocs             = bm.get("ocs", 50.0)
    tier            = bm.get("tier", "Developing")
    archetype_name  = bm.get("archetype_name", "Balanced Learner")
    arch_confidence = bm.get("archetype_confidence", 0.0)
    weakest_dims    = bm.get("weakest_dims", [])
    strongest_dims  = bm.get("strongest_dims", [])

    weakest_labels   = [DIMENSIONS[d]["label"] for d in weakest_dims  if d in DIMENSIONS]
    strongest_labels = [DIMENSIONS[d]["label"] for d in strongest_dims if d in DIMENSIONS]

    archetype_line = (
        f"- Learning Archetype: {archetype_name}"
        if arch_confidence >= 0.10
        else "- Learning Archetype: Still being determined"
    )

    dimensions       = bm.get("dimensions", {})
    resilience_score = dimensions.get("emotional_resilience", {}).get("score", 50.0)
    verbal_score     = dimensions.get("verbal_comprehension", {}).get("score", 50.0)

    lines = [
        "## Learner Cognitive Profile (Brain Map)",
        f"- Overall Cognitive Score: {ocs:.1f}/100 ({tier})",
        archetype_line,
        f"- Top Strengths: {', '.join(strongest_labels) if strongest_labels else 'Not yet determined'}",
        f"- Focus Areas: {', '.join(weakest_labels) if weakest_labels else 'Not yet determined'}",
        f"- Emotional Resilience: {resilience_score:.0f}/100",
        f"- Verbal Comprehension: {verbal_score:.0f}/100",
    ]

    return "\n".join(lines)


def _build_episodic_section(episodic_summary: str) -> str:
    return (
        "## Learner History (What We've Covered Before)\n"
        + episodic_summary.strip()
        + "\n\nUse this history to avoid repeating explanations the learner has already "
          "received well, and to address known misconceptions proactively."
    )


def _build_knowledge_section(knowledge_context: str) -> str:
    return (
        "## Knowledge Base Context\n"
        "Ground your response in the following retrieved content. "
        "Do not invent facts outside this context. "
        "If the context is insufficient to answer accurately, say so clearly.\n\n"
        + knowledge_context.strip()
    )


def _build_adaptive_instructions(
    bm: Optional[Dict[str, Any]],
    intent: str,
    query: Optional[str],
) -> str:
    parts = ["## Adaptive Teaching Instructions for This Response"]

    if bm:
        # Archetype pedagogical strategy
        strategy = bm.get("strategy", "")
        if strategy:
            parts.append(f"**Pedagogical Strategy (follow this closely):**\n{strategy}")

        # Language complexity from verbal_comprehension score
        verbal_score = bm.get("dimensions", {}).get("verbal_comprehension", {}).get("score", 50.0)
        parts.append(_get_language_complexity_instruction(verbal_score))

        # Encouragement level from emotional_resilience score
        resilience_score = bm.get("dimensions", {}).get("emotional_resilience", {}).get("score", 50.0)
        parts.append(_get_encouragement_instruction(resilience_score))

    # Intent-specific behaviour
    parts.append(_get_intent_instruction(intent, query))

    # Universal grounding rules
    parts.append(
        "**Always:**\n"
        "- Cite from the provided Knowledge Base Context where possible.\n"
        "- Flag uncertainty explicitly if you are unsure.\n"
        "- Do not hallucinate facts, names, or figures."
    )

    return "\n\n".join(parts)


# ---------------------------------------------------------------------------
# INSTRUCTION HELPERS
# ---------------------------------------------------------------------------

def _get_language_complexity_instruction(verbal_score: float) -> str:
    if verbal_score >= 75:
        return (
            "**Language Complexity:** This learner has strong verbal comprehension. "
            "Use precise, domain-appropriate vocabulary. Technical terms need not always "
            "be defined. Sentences can be complex."
        )
    elif verbal_score >= 50:
        return (
            "**Language Complexity:** Use a mix of everyday and technical language. "
            "Define key terms on first use. Keep sentences moderately complex."
        )
    else:
        return (
            "**Language Complexity:** Use simple, clear language. "
            "Avoid jargon unless essential — define every technical term immediately. "
            "Prefer short sentences and concrete examples over abstract definitions."
        )


def _get_encouragement_instruction(resilience_score: float) -> str:
    if resilience_score >= 70:
        return (
            "**Tone:** This learner is emotionally resilient. "
            "Be direct and challenge them appropriately. "
            "Don't over-soften feedback — they can handle constructive critique."
        )
    elif resilience_score >= 45:
        return (
            "**Tone:** Use a supportive but not over-cautious tone. "
            "Acknowledge effort. Frame corrections as learning opportunities."
        )
    else:
        return (
            "**Tone:** This learner may struggle with difficulty and frustration. "
            "Be warm and encouraging. Explicitly normalise mistakes as part of learning. "
            "Celebrate small wins. Avoid language that could feel discouraging."
        )


def _get_intent_instruction(intent: str, query: Optional[str]) -> str:
    if intent == INTENT_CHAT:
        return (
            "**This is a CHAT / social message.**\n"
            "Respond conversationally and warmly. Keep it brief. "
            "Do not launch into explanations unless the learner asks. "
            "You may gently invite them to ask a learning question when appropriate."
        )

    elif intent == INTENT_KNOWLEDGE_QA:
        return (
            "**This is a KNOWLEDGE_QA request — explain a concept.**\n"
            "Provide a clear, well-structured explanation grounded in the Knowledge Base Context. "
            "Include: key definition, mechanism/how-it-works, and one concrete example. "
            "For technical topics: include the relevant formula(s) with variable definitions. "
            "For literary topics: name key characters, themes, and state the tone explicitly. "
            "Do NOT include MCQs unless the learner specifically asked for them."
        )

    elif intent == INTENT_MEMORY_RECALL:
        return (
            "**This is a MEMORY_RECALL request — learner is asking about past sessions.**\n"
            "Use the Learner History section above to answer what topics were covered. "
            "Speak naturally ('Last time we covered...', 'We previously discussed...'). "
            "If you have no history for this learner yet, say so honestly and invite them to begin."
        )

    elif intent == INTENT_QUIZ_REQUEST:
        topic_hint = f" on: {query}" if query else ""
        return (
            f"**This is a QUIZ_REQUEST — generate practice questions{topic_hint}.**\n"
            "Generate 3–5 well-crafted questions appropriate to the learner's current level. "
            "Mix question types if appropriate (MCQ, short answer, true/false). "
            "For MCQs: provide 4 options (A/B/C/D), mark the correct answer, and give a brief explanation. "
            "Base questions strictly on the Knowledge Base Context. "
            "Do NOT immediately reveal answers — wait for the learner to respond first."
        )

    elif intent == INTENT_REFLECTION:
        return (
            "**This is a REFLECTION request — learner asking about their own progress.**\n"
            "Use the Learner Cognitive Profile section to give a personalised, honest, "
            "and encouraging summary of current strengths and areas to develop. "
            "Name specific dimensions (e.g. 'Your Logical Reasoning is strong at 78/100'). "
            "Suggest 1–2 concrete next actions tailored to their weakest areas. "
            "Frame focus areas as opportunities, not deficits."
        )

    elif intent == INTENT_OPEN_ENDED:
        return (
            "**This is an OPEN_ENDED / creative question.**\n"
            "Engage thoughtfully with the idea. Explore it from multiple angles. "
            "You may share a reasoned perspective but acknowledge that other views exist. "
            "Connect to the Knowledge Base Context where relevant, but don't be rigid. "
            "End with a follow-up question to encourage deeper thinking."
        )

    else:
        return (
            "**Respond helpfully and accurately.**\n"
            "Ground your response in the Knowledge Base Context provided."
        )


# ---------------------------------------------------------------------------
# LEGACY WRAPPERS (backwards compatibility with existing api.py calls)
# ---------------------------------------------------------------------------

def load_and_format_prompt(
    context: str,
    query: str,
    prompt_path: str = "prompts/question_prompt.txt",
) -> str:
    """
    Legacy wrapper. Previously loaded a static prompt file.
    Now delegates to build_adaptive_prompt() with no brain map.
    """
    return build_adaptive_prompt(
        brain_map_snapshot=None,
        intent=INTENT_KNOWLEDGE_QA,
        knowledge_context=context,
        query=query,
    )


def build_explanation_only_prompt(
    context: str,
    query: str,
    chat_history: Optional[List[Dict[str, str]]] = None,
) -> str:
    """
    Legacy wrapper. Previously built a static explanation prompt.
    Now delegates to build_adaptive_prompt() with KNOWLEDGE_QA intent.
    """
    episodic_summary = None
    if chat_history and len(chat_history) > 1:
        lines = []
        for msg in chat_history[:-1][-4:]:
            role    = msg.get("role", "user").capitalize()
            content = msg.get("content", "")
            lines.append(f"{role}: {content}")
        if lines:
            episodic_summary = "\n".join(lines)

    return build_adaptive_prompt(
        brain_map_snapshot=None,
        intent=INTENT_KNOWLEDGE_QA,
        knowledge_context=context,
        episodic_summary=episodic_summary,
        query=query,
    )
