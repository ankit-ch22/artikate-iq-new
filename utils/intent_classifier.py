"""
utils/intent_classifier.py
============================
Classifies user messages into one of 6 intents.

EXTENDED: from 2 intents (CHAT / EXPLAIN) to 6 intents.

WHY 6 INTENTS?
    Different intents require different LLM behaviour:
    - Temperature: KNOWLEDGE_QA needs 0.3 (factual), OPEN_ENDED needs 0.8 (creative)
    - Model routing: simple intents → gpt-4o-mini, complex → gpt-4o
    - Prompt structure: REFLECTION needs brain map context, MEMORY_RECALL needs episodic
    - Response style: QUIZ_REQUEST should generate questions, not explanations

THE 6 INTENTS:
    CHAT          — greeting, social, small talk ("hey", "how are you")
    KNOWLEDGE_QA  — explain a topic from the knowledge base ("what is photosynthesis?")
    MEMORY_RECALL — ask about past sessions ("what did we cover last time?", "remind me about...")
    QUIZ_REQUEST  — ask to be tested ("test me on this", "give me 5 questions on...")
    REFLECTION    — self-assessment or progress check ("how am I doing?", "what are my weak areas?")
    OPEN_ENDED    — creative, lateral, opinion questions ("what would happen if...", "what do you think...")

IMPLEMENTATION:
    Two-stage classification:
    1. Rule-based fast path — catches obvious cases instantly (no LLM call)
    2. LLM fallback — handles ambiguous cases with a single cheap gpt-4o-mini call

    The rule-based path handles ~70% of real messages, keeping costs low.
"""

import re
from typing import Optional

from utils.llm_utils import load_llm

# ---------------------------------------------------------------------------
# INTENT CONSTANTS
# ---------------------------------------------------------------------------

INTENT_CHAT          = "CHAT"
INTENT_KNOWLEDGE_QA  = "KNOWLEDGE_QA"
INTENT_MEMORY_RECALL = "MEMORY_RECALL"
INTENT_QUIZ_REQUEST  = "QUIZ_REQUEST"
INTENT_REFLECTION    = "REFLECTION"
INTENT_OPEN_ENDED    = "OPEN_ENDED"

VALID_INTENTS = {
    INTENT_CHAT,
    INTENT_KNOWLEDGE_QA,
    INTENT_MEMORY_RECALL,
    INTENT_QUIZ_REQUEST,
    INTENT_REFLECTION,
    INTENT_OPEN_ENDED,
}

# Default when classification fails
DEFAULT_INTENT = INTENT_KNOWLEDGE_QA


# ---------------------------------------------------------------------------
# RULE-BASED FAST PATH
# ---------------------------------------------------------------------------

# Patterns are checked in order — first match wins.
# Each tuple: (intent, list_of_regex_patterns)
_RULES = [
    (INTENT_CHAT, [
        r"^\s*(hi|hey|hello|sup|yo|howdy|hiya)\b",
        r"^\s*how are you",
        r"^\s*good (morning|afternoon|evening|night)\b",
        r"^\s*what'?s up\b",
        r"^\s*nice to meet you",
        r"^\s*thanks?(\s+you)?[.!]?\s*$",
        r"^\s*thank you[.!]?\s*$",
        r"^\s*ok(ay)?[.!]?\s*$",
        r"^\s*cool[.!]?\s*$",
        r"^\s*bye\b",
    ]),
    (INTENT_MEMORY_RECALL, [
        r"\bwhat did (we|i) (cover|discuss|talk|go over|study|learn)\b",
        r"\bremind me (about|of|what)\b",
        r"\blast (session|time|week|class)\b",
        r"\bprevious(ly)?\b.*(cover|discuss|explain|go over)",
        r"\bwhat('?ve| have) (we|i) (done|covered|studied|learned) (so far|before)\b",
        r"\bdo you remember (when|what|that)\b",
    ]),
    (INTENT_QUIZ_REQUEST, [
        r"\b(test|quiz|examine|assess) me\b",
        r"\bgive me (some |a few |[0-9]+ )?(questions?|mcqs?|problems?|exercises?)\b",
        r"\bask me (about|[0-9]+|some|a question)\b",
        r"\bcan (you|i) (take|do|have) a (quiz|test)\b",
        r"\bpractice (questions?|problems?|exercises?)\b",
        r"\bflash ?cards?\b",
    ]),
    (INTENT_REFLECTION, [
        r"\bhow am i doing\b",
        r"\bwhat('?s| is) my (progress|score|level|performance|weakness|strength)\b",
        r"\bwhere (do|am) i (stand|struggle|need|lack)\b",
        r"\bwhat (are|should i focus on|do i need to improve)\b.*\b(weak|improve|better|focus)\b",
        r"\b(show|tell) me my (brain map|profile|cognitive|score|stats)\b",
        r"\bhow (well|good) (am i|do i know)\b",
        r"\bwhat (are|'re) my (strengths?|weaknesses?|weak areas?|gaps?)\b",
    ]),
    (INTENT_OPEN_ENDED, [
        r"\bwhat (would|could|might) happen if\b",
        r"\bwhat do you think (about|of)\b",
        r"\bdo you (think|believe|agree)\b",
        r"\bin your opinion\b",
        r"\bimagine (if|that)\b",
        r"\bwhat('?s| is) the (best|worst|most|least) (way|thing|reason)\b",
        r"\bwhy (do|does|would|should|did) (you|we|people|anyone)\b",
        r"\bshould (i|we|people|someone)\b",
    ]),
]

# Compiled regex cache
_COMPILED_RULES = [
    (intent, [re.compile(pat, re.IGNORECASE) for pat in patterns])
    for intent, patterns in _RULES
]


def _rule_based_classify(message: str) -> Optional[str]:
    """
    Fast rule-based classifier. Returns intent string or None if no rule matches.
    KNOWLEDGE_QA is the default — if no other rule fires, the LLM decides.
    """
    for intent, compiled_patterns in _COMPILED_RULES:
        for pattern in compiled_patterns:
            if pattern.search(message):
                return intent
    return None


# ---------------------------------------------------------------------------
# LLM FALLBACK CLASSIFIER
# ---------------------------------------------------------------------------

_LLM_PROMPT_TEMPLATE = """Classify this learner message into exactly ONE of these 6 categories.

Message: "{message}"

Categories:
- CHAT          : greeting, thank you, small talk, casual social message
- KNOWLEDGE_QA  : question asking to explain, define, or describe a concept or topic
- MEMORY_RECALL : asking what was covered before, reminders of past sessions
- QUIZ_REQUEST  : asking to be tested, quizzed, or given practice questions
- REFLECTION    : asking about own progress, strengths, weaknesses, or cognitive profile
- OPEN_ENDED    : opinion, creative, hypothetical, or lateral thinking question

Respond with ONLY the category name (one of the 6 above), nothing else."""


def _llm_classify(message: str) -> str:
    """
    LLM-based fallback classifier using gpt-4o-mini (cheap, fast).
    Returns a valid intent string, defaulting to KNOWLEDGE_QA on any failure.
    """
    try:
        # Always use the mini model for classification — it's a simple task
        llm = load_llm("gpt-4o-mini")
        prompt = _LLM_PROMPT_TEMPLATE.format(message=message)
        response = llm.invoke(prompt)
        intent = response.content.strip().upper()

        if intent in VALID_INTENTS:
            return intent

        # Partial match fallback — handle "KNOWLEDGE_QA" vs "KNOWLEDGE" etc.
        for valid in VALID_INTENTS:
            if valid in intent:
                return valid

        return DEFAULT_INTENT

    except Exception as e:
        print(f"[intent_classifier] LLM classification failed: {e}")
        return DEFAULT_INTENT


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def classify_user_intent(user_message: str) -> str:
    """
    Classifies the user message into one of 6 intents.

    Strategy:
        1. Rule-based fast path (no LLM, instant)
        2. LLM fallback (gpt-4o-mini) for ambiguous messages

    Args:
        user_message: The raw user input string.

    Returns:
        One of: CHAT, KNOWLEDGE_QA, MEMORY_RECALL, QUIZ_REQUEST,
                REFLECTION, OPEN_ENDED

    Examples:
        classify_user_intent("hey there")             → "CHAT"
        classify_user_intent("what is photosynthesis?") → "KNOWLEDGE_QA"
        classify_user_intent("what did we cover last time?") → "MEMORY_RECALL"
        classify_user_intent("quiz me on chapter 3")  → "QUIZ_REQUEST"
        classify_user_intent("what are my weak areas?") → "REFLECTION"
        classify_user_intent("what would happen if gravity doubled?") → "OPEN_ENDED"
    """
    if not user_message or not user_message.strip():
        return DEFAULT_INTENT

    # Stage 1: rule-based (free, instant)
    rule_result = _rule_based_classify(user_message.strip())
    if rule_result:
        return rule_result

    # Stage 2: LLM fallback (cheap, ~100ms)
    return _llm_classify(user_message.strip())


def get_temperature_for_intent(intent: str) -> float:
    """
    Returns the recommended LLM temperature for the given intent.

    Lower temperature = more factual/consistent.
    Higher temperature = more creative/varied.

    Used by api.py when making the LLM call.
    """
    return {
        INTENT_CHAT:          0.70,  # conversational, natural
        INTENT_KNOWLEDGE_QA:  0.30,  # factual, grounded in knowledge base
        INTENT_MEMORY_RECALL: 0.40,  # mostly factual, slight warmth
        INTENT_QUIZ_REQUEST:  0.40,  # structured question generation
        INTENT_REFLECTION:    0.50,  # balanced — factual profile + encouraging tone
        INTENT_OPEN_ENDED:    0.80,  # creative, exploratory
    }.get(intent, 0.50)


def get_model_for_intent(intent: str) -> str:
    """
    Routes the intent to the appropriate model tier.

    Simple intents → gpt-4o-mini (cheaper, faster, sufficient).
    Complex intents → gpt-4o (full reasoning, better instruction-following).

    Used by api.py for model selection.
    """
    mini_intents = {INTENT_CHAT, INTENT_MEMORY_RECALL}
    return "gpt-4o-mini" if intent in mini_intents else "gpt-4o"
