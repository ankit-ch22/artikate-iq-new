"""
utils/general_utils.py
========================
Brain Map parsing, archetype classification, and prompt enhancement utilities.

REWRITTEN: Now wires the full 9-dimension Brain Map engine.

WHAT THIS FILE DOES:
    - parse_brain_map()              — accepts 9-dim scores, returns structured snapshot
    - classify_archetype_from_map()  — runs classifier + registry, returns archetype result
    - build_enhanced_prompt()        — builds archetype-driven adaptive prompt for LLM
    - build_personalization_instructions() — returns teaching strategy from archetype pack
    - validate_response_quality()    — lightweight heuristic validation (unchanged)
    - clean_llm_response_text()      — text cleanup (unchanged)

WHAT THIS FILE DOES NOT DO:
    - Does not call LLM directly
    - Does not store anything to DB or cache
    - Does not handle HTTP requests
"""

import re
import json
from typing import List, Dict, Any, Tuple, Optional

from brain_map.dimensions import compute_ocs, DIMENSIONS, DEFAULT_DIMENSION_STATE
from brain_map.archetypes.classifier import classify
from brain_map.archetypes.registry import get_pack


# ---------------------------------------------------------------------------
# TEXT CLEANUP (unchanged)
# ---------------------------------------------------------------------------

def clean_llm_response_text(text: str) -> List[str]:
    """
    Clean raw LLM text and return a list of meaningful lines.
    Normalizes whitespace, removes empty lines and boilerplate markers,
    deduplicates consecutive identical lines.
    """
    if not text:
        return []

    lines = [line.strip() for line in text.splitlines()]
    skip_markers = {
        "explanation:", "mcqs:", "questions:", "answer:",
        "**explanation**", "**mcqs**", "**questions**",
    }
    filtered: List[str] = []
    for line in lines:
        if not line:
            continue
        if line.lower() in skip_markers:
            continue
        filtered.append(line)

    deduped: List[str] = []
    prev = None
    for line in filtered:
        if line != prev:
            deduped.append(line)
        prev = line

    return deduped


# ---------------------------------------------------------------------------
# BRAIN MAP PARSING
# ---------------------------------------------------------------------------

def parse_brain_map(brain_map_input: Any, org_type: str = "general") -> Dict[str, Any]:
    """
    Parses a brain map payload into a structured snapshot for the AI pipeline.

    Accepts two payload formats:
        Format A (new 9-dim schema):
            {
                "dimensions": {
                    "logical_reasoning":  { "score": 72.5, "confidence": 0.85, "evidence_count": 12 },
                    ...
                }
            }

        Format B (legacy flat schema from old Node backend):
            {
                "total_score": 45,
                "total_attempted": 15,
                "persona_tags": { "Working Memory": { "marks_obtained": 3, ... }, ... }
            }

    Returns:
        {
            "dimensions":    dict,   9-dim scores and confidence
            "ocs":           float,  Overall Cognitive Score
            "ocs_confidence": float,
            "tier":          str,    Foundational / Developing / Advanced / Elite
            "archetype_key": str,    e.g. "analyst"
            "archetype_name": str,   e.g. "The Analyst"
            "archetype_confidence": float,
            "strategy":      str,    pedagogical strategy from archetype pack
            "weakest_dims":  list,   bottom 2 dimension keys
            "strongest_dims": list,  top 2 dimension keys
        }

    Args:
        brain_map_input: JSON string or dict containing brain map data.
        org_type: org type key for archetype pack selection (default "general").
    """
    # ── Parse raw input ───────────────────────────────────────────────────────
    if isinstance(brain_map_input, str):
        try:
            raw = json.loads(brain_map_input)
        except json.JSONDecodeError:
            raw = {}
    else:
        raw = brain_map_input or {}

    # ── Detect format and extract dimensions ──────────────────────────────────
    if "dimensions" in raw and isinstance(raw["dimensions"], dict):
        dimensions = _normalize_9dim(raw["dimensions"])
    elif "persona_tags" in raw or "total_score" in raw:
        dimensions = _convert_legacy_format(raw)
    else:
        # Unknown format — start from defaults
        dimensions = {dim: DEFAULT_DIMENSION_STATE.copy() for dim in DIMENSIONS}

    # ── Compute OCS ───────────────────────────────────────────────────────────
    ocs_result = compute_ocs(dimensions)

    # ── Classify archetype ────────────────────────────────────────────────────
    pack = get_pack(org_type)
    arch_result = classify(dimensions, pack)

    # Get the pedagogical strategy from the pack
    strategy = pack.get_archetype_strategy(arch_result["archetype_key"])

    # ── Identify weakest and strongest dimensions ──────────────────────────────
    sorted_dims = sorted(dimensions.items(), key=lambda x: x[1].get("score", 50.0))
    weakest_dims  = [d[0] for d in sorted_dims[:2]]
    strongest_dims = [d[0] for d in sorted_dims[-2:]]

    return {
        "dimensions":          dimensions,
        "ocs":                 ocs_result["ocs"],
        "ocs_confidence":      ocs_result["ocs_confidence"],
        "tier":                ocs_result["tier"],
        "archetype_key":       arch_result["archetype_key"],
        "archetype_name":      arch_result["archetype_name"],
        "archetype_confidence": arch_result["confidence"],
        "strategy":            strategy,
        "weakest_dims":        weakest_dims,
        "strongest_dims":      strongest_dims,
    }


def _normalize_9dim(raw_dims: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    """
    Normalises a raw 9-dim dict into the canonical format.
    Fills in any missing dimensions with DEFAULT_DIMENSION_STATE.
    """
    dimensions = {}
    for dim_key in DIMENSIONS:
        raw = raw_dims.get(dim_key, {})
        if isinstance(raw, (int, float)):
            # Bare number — treat as score
            dimensions[dim_key] = {
                "score":          float(raw),
                "confidence":     0.0,
                "evidence_count": 0,
            }
        elif isinstance(raw, dict):
            dimensions[dim_key] = {
                "score":          float(raw.get("score", 50.0)),
                "confidence":     float(raw.get("confidence", 0.0)),
                "evidence_count": int(raw.get("evidence_count", 0)),
            }
        else:
            dimensions[dim_key] = DEFAULT_DIMENSION_STATE.copy()
    return dimensions


def _convert_legacy_format(raw: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    """
    Converts the old 5-dim persona_tags format to the 9-dim schema.

    The legacy format used display names and marks_obtained/total_marks.
    We map what we can and leave unmapped dims at default (50, 0, 0).
    """
    # Old display name → new dimension key
    LEGACY_MAP = {
        "Working Memory":       "working_memory",
        "Analytical Reasoning": "logical_reasoning",
        "Processing Speed":     "processing_speed",
        "Emotional Regulation": "emotional_resilience",
        "Attention & Focus":    "attention_focus",
        # Legacy names that may appear
        "Logical Reasoning":    "logical_reasoning",
        "Emotional Resilience": "emotional_resilience",
    }

    persona_tags = raw.get("persona_tags", {})
    dimensions = {dim: DEFAULT_DIMENSION_STATE.copy() for dim in DIMENSIONS}

    for display_name, data in persona_tags.items():
        dim_key = LEGACY_MAP.get(display_name)
        if not dim_key:
            continue
        if isinstance(data, dict):
            marks     = float(data.get("marks_obtained", 0))
            total     = float(data.get("total_marks", 3))
            score     = (marks / total) * 100 if total > 0 else 50.0
            evidence  = int(data.get("total_attempted", 0))
        else:
            score, evidence = 50.0, 0

        dimensions[dim_key] = {
            "score":          round(score, 2),
            "confidence":     min(1.0, evidence / 50.0),  # rough confidence from evidence
            "evidence_count": evidence,
        }

    return dimensions


# ---------------------------------------------------------------------------
# ARCHETYPE CLASSIFICATION (standalone convenience)
# ---------------------------------------------------------------------------

def classify_archetype_from_map(
    brain_map_dimensions: Dict[str, Dict[str, Any]],
    org_type: str = "general",
) -> Dict[str, Any]:
    """
    Runs the archetype classifier directly on a dimensions dict.

    Args:
        brain_map_dimensions: { dim_key: { score, confidence, ... } }
        org_type: pack selector

    Returns:
        Archetype result dict from classifier.classify()
    """
    pack = get_pack(org_type)
    return classify(brain_map_dimensions, pack)


# ---------------------------------------------------------------------------
# PROMPT ENHANCEMENT
# ---------------------------------------------------------------------------

def build_enhanced_prompt(
    base_prompt: str,
    brain_map_snapshot: Optional[Dict[str, Any]],
    topic: str,
) -> str:
    """
    Wraps the base prompt with archetype-driven cognitive personalization.

    This is the lightweight version used when a full adaptive prompt builder
    (prompt_utils.py) is not invoked — e.g. for simple CHAT intents where
    we still want minimal personalization without the full RAG context.

    Args:
        base_prompt:        The original unmodified prompt.
        brain_map_snapshot: Output of parse_brain_map() — or None for no personalization.
        topic:              Current topic (injected into reminder line).

    Returns:
        Enhanced prompt string with cognitive instructions prepended.
    """
    if not brain_map_snapshot:
        return base_prompt

    instructions = build_personalization_instructions(brain_map_snapshot)

    archetype_name = brain_map_snapshot.get("archetype_name", "Balanced Learner")
    tier           = brain_map_snapshot.get("tier", "Developing")
    ocs            = brain_map_snapshot.get("ocs", 50.0)
    weakest        = brain_map_snapshot.get("weakest_dims", [])
    weakest_labels = [DIMENSIONS[d]["label"] for d in weakest if d in DIMENSIONS]

    return f"""## LEARNER COGNITIVE PROFILE
Archetype: {archetype_name} | Tier: {tier} | OCS: {ocs:.1f}/100
Focus Areas: {", ".join(weakest_labels) if weakest_labels else "None identified yet"}

## TEACHING INSTRUCTIONS
{instructions}

## ORIGINAL PROMPT
{base_prompt}

Maintain accuracy and relevance to the topic: {topic}
"""


def build_personalization_instructions(brain_map_snapshot: Dict[str, Any]) -> str:
    """
    Returns the pedagogical strategy string for the learner's current archetype.

    This string is injected directly into the LLM system prompt — it tells
    Aria HOW to teach this specific learner type.

    Args:
        brain_map_snapshot: Output of parse_brain_map().

    Returns:
        Strategy string from the archetype pack (already written as LLM instructions).
        Falls back to a generic adaptive strategy if no archetype is available.
    """
    strategy = brain_map_snapshot.get("strategy", "")
    if strategy:
        return strategy

    # Generic fallback when Brain Map is too sparse for reliable classification
    tier = brain_map_snapshot.get("tier", "Developing")
    return _generic_strategy_for_tier(tier)


def _generic_strategy_for_tier(tier: str) -> str:
    """
    Fallback teaching strategy when archetype confidence is too low.
    Uses OCS tier as a rough guide.
    """
    if tier == "Foundational":
        return (
            "Use simple vocabulary and step-by-step explanations. "
            "Assume minimal prior knowledge. Provide concrete examples. "
            "Use an encouraging, supportive tone. Keep responses structured with clear sections."
        )
    elif tier == "Advanced" or tier == "Elite":
        return (
            "Be concise and precise. Use technical terminology. "
            "Focus on nuance, edge cases, and deeper mechanisms. "
            "Avoid over-explaining foundational concepts."
        )
    else:  # Developing
        return (
            "Balance clarity with appropriate complexity. "
            "Mix concrete examples with conceptual explanation. "
            "Build on assumed foundational knowledge without skipping steps."
        )


# ---------------------------------------------------------------------------
# RESPONSE QUALITY VALIDATION (lightweight, unchanged from original)
# ---------------------------------------------------------------------------

_NUANCE_CUES     = ["however", "whereas", "in contrast", "trade-off", "edge case", "subtle", "nuance"]
_COMPARISON_CUES = ["compared to", "versus", "vs.", "in contrast", "difference", "distinguish"]


def _detect_topic_type(text: str) -> str:
    t = text.lower()
    has_eq    = bool(re.search(r"[a-zA-Z]\s*=\s*[-+*/^()a-zA-Z0-9]", t))
    has_math  = any(sym in t for sym in ["=", "+", "-", "*", "/", "^"])
    has_units = bool(re.search(r"\b(kg|m|s|ms|km|cm|mm|n|j|w|pa)\b", t))
    many_nums = len(re.findall(r"\d", t)) >= 4
    return "technical" if (has_eq or has_math or has_units or many_nums) else "literary"


def _contains_example(text: str) -> bool:
    return any(k in text.lower() for k in ["example", "e.g.", "for example", "for instance"])


def _contains_equation(text: str) -> bool:
    if re.search(r"[a-zA-Z]\s*=\s*[-+*/^()a-zA-Z0-9]", text):
        return True
    return any(sym in text for sym in ["→", "≈", "±", "∆", "∑", "√", "/s", " N ", " J "])


def _has_technical_features(text: str) -> bool:
    t = text.lower()
    has_ops   = any(sym in t for sym in ["=", "+", "-", "*", "/", "^", "√", "→", "≈", "±"])
    has_nums  = bool(re.search(r"\d", t))
    has_units = bool(re.search(r"\b(kg|m|s|ms|km|cm|mm|n|j|w|pa)\b", t))
    return has_ops or (has_nums and has_units) or _contains_equation(text)


def _appears_structured(text: str) -> bool:
    lines      = [ln.strip() for ln in text.splitlines() if ln.strip()]
    bullet_like = sum(1 for ln in lines if ln[:2] in {"- ", "• ", "* ", "1.", "2.", "3."})
    return bullet_like >= 2 or len(lines) >= 3


def _contains_comparison(text: str) -> bool:
    return any(term in text.lower() for term in _COMPARISON_CUES)


def validate_response_quality(
    response: str,
    brain_map_snapshot: Optional[Dict[str, Any]] = None,
) -> Tuple[bool, str]:
    """
    Validates if the response meets personalization requirements.

    Now accepts brain_map_snapshot (output of parse_brain_map) instead of
    the old cognitive_profile dict. Falls back to tier-based checks.

    If brain_map_snapshot is None, performs basic length validation only.
    """
    if not response or len(response.strip()) < 50:
        return False, "Response too short for meaningful explanation"

    if not brain_map_snapshot:
        return True, "Response meets basic requirements"

    tier  = brain_map_snapshot.get("tier", "Developing")
    words = len(response.split())
    topic_type = _detect_topic_type(response)

    if tier == "Foundational":
        if words < 120:
            return False, "Foundational response should be detailed (≥120 words)"
        if not _appears_structured(response):
            return False, "Foundational response should use clear structure"
        if not _contains_example(response):
            return False, "Foundational response should include a concrete example"
        if topic_type == "technical" and not (_contains_equation(response) or _has_technical_features(response)):
            return False, "Foundational (technical) should include a formula or numeric relation"

    elif tier == "Developing":
        if words < 90:
            return False, "Developing response should be sufficiently detailed (≥90 words)"
        if not (_contains_example(response) or _contains_comparison(response)):
            return False, "Developing response should include an example or comparison"
        if not _appears_structured(response):
            return False, "Developing response should be clearly structured"

    else:  # Advanced / Elite
        if words > 220:
            return False, "Advanced response should be concise (≤220 words)"
        if topic_type == "technical" and not _has_technical_features(response):
            return False, "Advanced (technical) should include technical features"
        if not any(cue in response.lower() for cue in _NUANCE_CUES):
            return False, "Advanced response should include a nuanced insight or contrast"

    return True, "Response meets personalization requirements"
