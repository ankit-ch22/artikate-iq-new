"""
brain_map/archetypes/classifier.py
====================================
Classifies a learner's Brain Map into the best-matching archetype.

HOW THE MATCHING FORMULA WORKS:
---------------------------------
For each archetype, we compute a match_score based on how well the learner's
dimension profile fits the archetype's signature pattern.

The core idea: an archetype is defined by RELATIVE strengths and weaknesses
within the learner's own profile — not by absolute score thresholds.

Formula:
    match_score =
        Σ weight[dim] × (learner_score[dim] - learner_avg)   ← for HIGH dims
      + Σ weight[dim] × (learner_avg - learner_score[dim])   ← for LOW dims

WHY RELATIVE (not absolute)?
    A learner with all scores at 70 has no meaningful archetype pattern.
    A learner with Logic=85, Verbal=45, others=65 clearly tends toward "Analyst".
    We measure deviation from the learner's OWN average, not from a fixed threshold.
    This works correctly at all ability levels.

SELECTION RULES:
    1. Compute match_score for every non-balanced archetype.
    2. Pick the archetype with the highest match_score.
    3. Accept the match only if:
       - match_score > MIN_MATCH_SCORE (10.0) — meaningful contrast exists
       - the primary high dim exceeds min_score_gate (usually 65.0) — real strength
    4. If no archetype passes → return "balanced".

CONFIDENCE:
    Reflects how decisive the classification is:
    - How far the winner's score is above the runner-up
    - Penalised when overall Brain Map confidence is low (new learner, sparse data)

WHAT THIS FILE DOES NOT DO:
    - Does not define archetypes (see packs/)
    - Does not store results (caller's responsibility)
    - Does not talk to any database or HTTP layer
"""

from typing import Dict, Any
from brain_map.archetypes.base import ArchetypePack, ArchetypeSignature


# ---------------------------------------------------------------------------
# CONSTANTS
# ---------------------------------------------------------------------------

# Minimum match_score for a non-balanced archetype to be accepted.
MIN_MATCH_SCORE: float = 10.0

# If gap between winner and runner-up is below this, confidence is penalised.
CLOSE_RACE_THRESHOLD: float = 5.0

# All 9 dimension keys — must match dimensions.py DIMENSIONS exactly.
_ALL_DIMENSIONS = [
    "logical_reasoning",
    "attention_focus",
    "working_memory",
    "verbal_comprehension",
    "quantitative_aptitude",
    "metacognition",
    "emotional_resilience",
    "processing_speed",
    "creativity_divergence",
]


# ---------------------------------------------------------------------------
# MAIN CLASSIFIER
# ---------------------------------------------------------------------------

def classify(
    brain_map_dimensions: Dict[str, Dict[str, Any]],
    pack: ArchetypePack,
) -> Dict[str, Any]:
    """
    Classifies a learner's Brain Map into the best-matching archetype from the pack.

    Args:
        brain_map_dimensions:
            { dimension_key: { "score": float, "confidence": float, ... } }
            Must contain all 9 dimensions. Missing dims default to score=50.

        pack:
            An ArchetypePack instance (e.g. GeneralPack()).

    Returns:
        {
            "archetype_key":  str,    e.g. "analyst"
            "archetype_name": str,    e.g. "The Analyst"
            "match_score":    float,  how strongly the pattern matched
            "confidence":     float,  0.0–1.0
            "runner_up":      str,    second-best archetype key
            "scores":         dict,   all archetype match scores (debug)
            "learner_avg":    float,  learner's average across all dims
        }
    """
    archetypes = pack.get_archetypes()

    # Step 1: Extract learner scores (default 50 for missing dims)
    learner_scores: Dict[str, float] = {
        dim: float(brain_map_dimensions.get(dim, {}).get("score", 50.0))
        for dim in _ALL_DIMENSIONS
    }

    # Step 2: Learner's own average — used for relative deviation
    learner_avg = sum(learner_scores.values()) / len(learner_scores)

    # Step 3: Average Brain Map data confidence (penalises new learners)
    avg_bm_confidence = sum(
        float(brain_map_dimensions.get(dim, {}).get("confidence", 0.0))
        for dim in _ALL_DIMENSIONS
    ) / len(_ALL_DIMENSIONS)

    # Step 4: Score every archetype
    archetype_scores: Dict[str, float] = {}
    for arch_key, signature in archetypes.items():
        if arch_key == "balanced":
            archetype_scores[arch_key] = 0.0
            continue
        archetype_scores[arch_key] = _compute_match_score(
            learner_scores, learner_avg, signature
        )

    # Step 5: Find winner and runner-up
    ranked = sorted(
        [(k, v) for k, v in archetype_scores.items() if k != "balanced"],
        key=lambda x: x[1],
        reverse=True,
    )
    winner_key, winner_score = ranked[0] if ranked else ("balanced", 0.0)
    runner_up_key, runner_up_score = ranked[1] if len(ranked) > 1 else ("balanced", 0.0)

    # Step 6: Apply acceptance gates
    winner_signature = archetypes.get(winner_key)
    accepted = _passes_gates(winner_score, winner_signature, learner_scores)

    if not accepted:
        final_key = "balanced"
        final_score = 0.0
    else:
        final_key = winner_key
        final_score = winner_score

    # Step 7: Compute confidence
    confidence = _compute_confidence(
        winner_score=final_score,
        runner_up_score=runner_up_score if final_key != "balanced" else 0.0,
        avg_bm_confidence=avg_bm_confidence,
        accepted=accepted,
    )

    final_signature = archetypes[final_key]

    return {
        "archetype_key":  final_key,
        "archetype_name": final_signature.name,
        "match_score":    round(final_score, 2),
        "confidence":     round(confidence, 3),
        "runner_up":      runner_up_key,
        "scores":         {k: round(v, 2) for k, v in archetype_scores.items()},
        "learner_avg":    round(learner_avg, 2),
    }


def classify_from_snapshot(
    brain_map_snapshot: Dict[str, Any],
    pack: ArchetypePack,
) -> Dict[str, Any]:
    """
    Convenience wrapper — accepts the full brain map snapshot dict
    (as returned by compute_ocs or stored in Redis/PostgreSQL).

    The snapshot may contain extra fields (ocs, tier, etc.) — only
    the "dimensions" key is used.

    Args:
        brain_map_snapshot: { "dimensions": { ... }, "ocs": ..., ... }
        pack: ArchetypePack instance

    Returns:
        Same as classify().
    """
    dimensions = brain_map_snapshot.get("dimensions", {})
    return classify(dimensions, pack)


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _compute_match_score(
    learner_scores: Dict[str, float],
    learner_avg: float,
    signature: ArchetypeSignature,
) -> float:
    """
    Relative pattern match score for one archetype.

    HIGH dims: reward positive deviation above learner's own average.
    LOW  dims: reward negative deviation below learner's own average.
    """
    score = 0.0
    for dim in signature.high_dims:
        w = signature.weights.get(dim, 1.0)
        score += w * (learner_scores.get(dim, 50.0) - learner_avg)
    for dim in signature.low_dims:
        w = signature.weights.get(dim, 1.0)
        score += w * (learner_avg - learner_scores.get(dim, 50.0))
    return score


def _passes_gates(
    winner_score: float,
    winner_signature: ArchetypeSignature,
    learner_scores: Dict[str, float],
) -> bool:
    """
    Gate 1: match_score must exceed MIN_MATCH_SCORE (10.0).
    Gate 2: primary high dim must exceed signature.min_score_gate (default 65).
    """
    if winner_score < MIN_MATCH_SCORE:
        return False
    if winner_signature and winner_signature.high_dims:
        primary_dim = winner_signature.high_dims[0]
        if learner_scores.get(primary_dim, 50.0) < winner_signature.min_score_gate:
            return False
    return True


def _compute_confidence(
    winner_score: float,
    runner_up_score: float,
    avg_bm_confidence: float,
    accepted: bool,
) -> float:
    """
    Confidence = f(gap between winner and runner-up, data confidence of Brain Map).

    - Large gap + mature learner → high confidence
    - Close race or new learner  → low confidence
    - Balanced fallback          → 0.30 (uncertain by definition)
    """
    if not accepted:
        return 0.30

    gap = max(0.0, winner_score - runner_up_score)

    # gap/15: a gap of 15+ is decisive in practice (realistic match scores 0-40).
    # Old denominator of 30 made even strong classifications look uncertain.
    gap_confidence = min(1.0, gap / 15.0)

    if gap < CLOSE_RACE_THRESHOLD:
        gap_confidence *= 0.70

    # Floor raised from 0.40 → 0.60 so early-session data (low avg_bm_confidence)
    # doesn't suppress a clearly detected pattern after the first quiz.
    # Full formula: 0.60 base + up to 0.40 from accumulated Brain Map confidence.
    data_weight = 0.60 + (0.40 * avg_bm_confidence)
    return max(0.0, min(1.0, gap_confidence * data_weight))
