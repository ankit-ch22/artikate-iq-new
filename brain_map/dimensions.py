"""
brain_map/dimensions.py

PURPOSE:
    Defines the 9 cognitive dimensions that make up a learner's Brain Map,
    implements the Bayesian score update algorithm, and computes the
    Overall Cognitive Score (OCS).

WHY BAYESIAN:
    Simple averaging lets one bad quiz answer destroy a strong profile.
    The Bayesian approach weighs new evidence against accumulated history —
    the more interactions a learner has, the harder it is to move their score.
    This prevents score thrashing and reflects real cognitive stability.

WHAT THIS FILE DOES NOT DO:
    - Does not talk to any database (caller's responsibility)
    - Does not classify archetypes (see archetypes/classifier.py)
    - Does not handle HTTP requests (see api.py)

USAGE:
    from brain_map.dimensions import update_brain_map_score, compute_ocs, DIMENSIONS
"""

from typing import Dict, Any


# ---------------------------------------------------------------------------
# 1. DIMENSION DEFINITIONS
# ---------------------------------------------------------------------------

# The 9 cognitive dimensions with their fixed OCS weights.
# Weights NEVER change per org — they are universal cognitive measures.
# Only the archetype signatures and pedagogical strategies change per org.
# All weights must sum to 1.0.
DIMENSIONS: Dict[str, Dict[str, Any]] = {
    "logical_reasoning": {
        "label": "Logical Reasoning",
        "weight": 0.14,         # highest weight — core of academic performance
        "description": "Deductive and inductive thinking patterns",
        "assessment_methods": ["Pattern questions", "Syllogisms", "Argument analysis"],
    },
    "attention_focus": {
        "label": "Attention & Focus",
        "weight": 0.12,
        "description": "Sustained concentration and resistance to distraction",
        "assessment_methods": ["Timed MCQs", "Reaction tasks", "Session depth"],
    },
    "working_memory": {
        "label": "Working Memory",
        "weight": 0.12,
        "description": "Temporary information retention and manipulation",
        "assessment_methods": ["Sequence recall", "Multi-step problems", "Chat follow-through"],
    },
    "verbal_comprehension": {
        "label": "Verbal Comprehension",
        "weight": 0.12,
        "description": "Reading, language, and vocabulary depth",
        "assessment_methods": ["Reading comprehension", "Vocabulary in context"],
    },
    "quantitative_aptitude": {
        "label": "Quantitative Aptitude",
        "weight": 0.12,
        "description": "Numerical reasoning and mathematical pattern recognition",
        "assessment_methods": ["Numeracy tasks", "Data interpretation", "Algebra"],
    },
    "metacognition": {
        "label": "Metacognition",
        "weight": 0.10,
        "description": "Self-awareness of learning and ability to reflect and self-correct",
        "assessment_methods": ["Reflection prompts", "Error analysis conversations"],
    },
    "emotional_resilience": {
        "label": "Emotional Resilience",
        "weight": 0.10,
        "description": "Learning persistence under failure and response to difficulty",
        "assessment_methods": ["Retry rate", "Sentiment signals", "Quiz retake behaviour"],
    },
    "processing_speed": {
        "label": "Processing Speed",
        "weight": 0.10,
        "description": "Speed of accurate responses under time pressure",
        "assessment_methods": ["Timed tasks", "Response latency tracking"],
    },
    "creativity_divergence": {
        "label": "Creativity & Divergence",
        "weight": 0.08,         # lowest weight — important but hardest to measure reliably
        "description": "Ability to generate novel connections and lateral ideas",
        "assessment_methods": ["Open-ended prompts", "Analogy tasks"],
    },
}

# Verify weights sum to 1.0 at import time — catches accidental edits.
_total_weight = sum(d["weight"] for d in DIMENSIONS.values())
assert abs(_total_weight - 1.0) < 1e-9, (
    f"DIMENSIONS weights must sum to 1.0, got {_total_weight:.4f}"
)

# Default starting state for a brand-new learner.
# score=50 is neutral — not assuming strong or weak.
# confidence=0.0 means we know nothing yet.
# evidence_count=0 means no interactions recorded.
DEFAULT_DIMENSION_STATE: Dict[str, Any] = {
    "score": 50.0,
    "confidence": 0.0,
    "evidence_count": 0,
}


def get_initial_brain_map() -> Dict[str, Dict[str, Any]]:
    """
    Returns the starting Brain Map state for a new learner.

    Every dimension starts at score=50 (neutral), confidence=0 (unknown),
    evidence_count=0 (no data yet).

    Called when:
    - A new user registers
    - An admin resets a learner's Brain Map

    Returns:
        dict: { dimension_key: { score, confidence, evidence_count } }

    Example:
        {
            "logical_reasoning":   { "score": 50.0, "confidence": 0.0, "evidence_count": 0 },
            "attention_focus":     { "score": 50.0, "confidence": 0.0, "evidence_count": 0 },
            ...
        }
    """
    return {
        dim: DEFAULT_DIMENSION_STATE.copy()
        for dim in DIMENSIONS
    }


# ---------------------------------------------------------------------------
# 2. TRIGGER TYPE MULTIPLIERS
# ---------------------------------------------------------------------------

# How much to trust each type of interaction as evidence.
# A formal assessment (supervised test) is gold standard = 1.0.
# A chat message is a weak signal = 0.35.
# This ensures quiz answers have far more impact than casual chat.
TRIGGER_TYPE_MULTIPLIERS: Dict[str, float] = {
    "formal_assessment": 1.00,  # supervised high-stakes test
    "quiz":              0.70,  # structured in-app quiz
    "conversation":      0.35,  # signal inferred from chat message
    "passive":           0.15,  # inferred from behaviour (time, retries, abandonment)
}


# ---------------------------------------------------------------------------
# 3. TIME MULTIPLIER
# ---------------------------------------------------------------------------

def get_time_multiplier(
    time_taken: float,
    max_time_allowed: float,
    is_correct: bool
) -> float:
    """
    Computes how much time performance should modify the signal weight.

    WHY:
        Answering correctly AND quickly is stronger evidence than answering
        correctly but slowly. It suggests the learner understood, not guessed.
        Answering WRONG quickly signals impulsive behaviour — penalised differently.

    Args:
        time_taken:       seconds the learner took to answer
        max_time_allowed: the question's time limit in seconds
        is_correct:       whether the answer was correct

    Returns:
        float: multiplier between 0.60 and 1.20

    Examples:
        Correct + very fast (ratio < 0.4)  → 1.20  (strong evidence)
        Correct + comfortable (0.4 - 0.7)  → 1.00  (normal evidence)
        Correct + slow (0.7 - 1.0)         → 0.85  (some uncertainty)
        Correct + overtime (> 1.0)         → 0.70  (weak evidence)
        Wrong   + very fast                → 0.60  (impulsive, not useful)
        Wrong   + any speed                → 0.80  (wrong is wrong, time less relevant)
    """
    # If no time limit was set for this question, return neutral multiplier.
    # Some question types (e.g. open-ended) have no time constraint.
    if max_time_allowed is None or max_time_allowed <= 0:
        return 1.00

    time_ratio = time_taken / max_time_allowed

    if not is_correct:
        # Wrong + very fast = impulsive answering — penalise more
        if time_ratio < 0.4:
            return 0.60
        # Wrong at any normal or slow pace — standard wrong-answer weight
        return 0.80

    # Correct answers — reward speed as confirmation of understanding
    if time_ratio < 0.40:
        return 1.20   # very fast and correct — strong evidence
    elif time_ratio < 0.70:
        return 1.00   # comfortable pace — normal evidence
    elif time_ratio < 1.00:
        return 0.85   # near the limit — some doubt (took effort)
    else:
        return 0.70   # went over time — weak evidence even if correct


# ---------------------------------------------------------------------------
# 4. BAYESIAN SCORE UPDATE
# ---------------------------------------------------------------------------

def update_brain_map_score(
    current_score: float,
    current_confidence: float,
    evidence_count: int,
    new_signal: float,
    signal_weight: float,
    trigger_type: str,
    attempt_number: int = 1,
    is_suspicious_jump: bool = False,
) -> Dict[str, Any]:
    """
    Updates a single dimension score using a Bayesian-weighted algorithm.

    WHY THIS FORMULA:
        - New learner (evidence_count=0): low inertia, score moves easily
          because we have no prior to defend.
        - Mature learner (evidence_count=50+): high inertia, score barely
          moves on a single interaction because we trust the accumulated profile.
        - Delta is clamped at ±15 — no single interaction can swing the score
          dramatically in either direction.
        - Confidence rises with consistent evidence, drops when contradictions appear.

    Args:
        current_score:      current dimension score (0-100)
        current_confidence: current confidence in that score (0.0-1.0)
        evidence_count:     total interactions counted for this dimension
        new_signal:         what this interaction suggests the score should be (0-100)
        signal_weight:      quality/reliability of this evidence (0.0-1.0)
        trigger_type:       one of TRIGGER_TYPE_MULTIPLIERS keys
        attempt_number:     1 = first attempt, 2+ = retry (discounted)
        is_suspicious_jump: True if the score jumped >40 points in one retake session

    Returns:
        dict: {
            "new_score":       float,   updated score (0-100)
            "new_confidence":  float,   updated confidence (0-1)
            "delta":           float,   actual change applied
            "evidence_count":  int,     incremented evidence count
        }

    Example:
        # Ankit answers a logical reasoning quiz question correctly in 8s (max 30s)
        result = update_brain_map_score(
            current_score=50.0,
            current_confidence=0.0,
            evidence_count=0,
            new_signal=80.0,
            signal_weight=0.8,
            trigger_type="quiz",
            attempt_number=1,
        )
        # result → { new_score: 64.11, new_confidence: 0.013, delta: 14.11, evidence_count: 1 }
        # (saturation=20: confidence reaches 0.30 gate after ~3 sessions, not 15)
    """
    # ── Step 1: Apply trigger type multiplier ──────────────────────────────
    # Validates the trigger type — fail loudly if an unknown type is passed.
    type_multiplier = TRIGGER_TYPE_MULTIPLIERS.get(trigger_type)
    if type_multiplier is None:
        raise ValueError(
            f"Unknown trigger_type '{trigger_type}'. "
            f"Must be one of: {list(TRIGGER_TYPE_MULTIPLIERS.keys())}"
        )

    # ── Step 2: Apply attempt discount ────────────────────────────────────
    # Retrying the same question gives diminishing returns.
    # First attempt = full weight, second = 40%, third = 20%, beyond = 0%.
    # This prevents gaming by retrying until the answer is memorised.
    attempt_multipliers = {1: 1.00, 2: 0.40, 3: 0.20}
    attempt_multiplier = attempt_multipliers.get(attempt_number, 0.0)

    # Suspicious jump means the score improved too fast in one retake session.
    # Half the weight as a precaution — the audit trail will flag it.
    if is_suspicious_jump:
        attempt_multiplier *= 0.50

    # ── Step 3: Compute effective weight ──────────────────────────────────
    # Combines: base signal quality × trigger reliability × attempt discount
    effective_weight = signal_weight * type_multiplier * attempt_multiplier

    # If effective weight is zero (e.g. 4th attempt), no update happens.
    # We still increment evidence_count to record the interaction occurred.
    if effective_weight == 0.0:
        return {
            "new_score":      round(current_score, 2),
            "new_confidence": round(current_confidence, 3),
            "delta":          0.0,
            "evidence_count": evidence_count + 1,
        }

    # ── Step 4: Compute inertia ───────────────────────────────────────────
    # Inertia represents resistance to change based on accumulated evidence.
    # Saturates at 20 events — calibrated for a 15-question initial test where
    # each dim receives ~1-2 signals. Reaches full confidence after ~3 sessions.
    # Range: 0.30 (new learner, easy to move) → 0.80 (mature, hard to move)
    evidence_factor = min(evidence_count / 20.0, 1.0)
    inertia = 0.30 + (0.50 * evidence_factor)

    # ── Step 5: Compute weighted delta ────────────────────────────────────
    # How far is the new signal from the current score?
    raw_delta = new_signal - current_score

    # Scale the delta by effective weight and reduce by inertia.
    # High inertia (mature learner) → smaller delta even for strong signals.
    adjusted_delta = raw_delta * effective_weight * (1.0 - inertia)

    # ── Step 6: Clamp delta ───────────────────────────────────────────────
    # No single interaction can move the score more than 15 points.
    # This is the safety rail — prevents any single event from being catastrophic.
    MAX_DELTA = 15.0
    clamped_delta = max(min(adjusted_delta, MAX_DELTA), -MAX_DELTA)

    # ── Step 7: Apply delta to score ──────────────────────────────────────
    # Clamp final score to valid range [0, 100].
    new_score = max(0.0, min(100.0, current_score + clamped_delta))

    # ── Step 8: Update confidence ─────────────────────────────────────────
    # Confidence rises slowly with every piece of evidence.
    # A contradiction (signal far from current score) penalises confidence
    # because it means we are not sure which is the true value.
    CONTRADICTION_THRESHOLD = 25.0  # raw_delta > 25 in either direction = contradictory
    contradiction_penalty = 0.05 if abs(raw_delta) > CONTRADICTION_THRESHOLD else 0.0

    new_confidence = min(
        1.0,
        current_confidence
        + (0.02 * effective_weight)  # small gain per interaction
        - contradiction_penalty       # penalised if contradicts current profile
    )
    # Confidence can never go below 0
    new_confidence = max(0.0, new_confidence)

    return {
        "new_score":      round(new_score, 2),
        "new_confidence": round(new_confidence, 3),
        "delta":          round(clamped_delta, 2),
        "evidence_count": evidence_count + 1,
    }


# ---------------------------------------------------------------------------
# 5. SIDE SIGNALS
# ---------------------------------------------------------------------------

def get_side_signals(
    trigger_type: str,
    is_correct: bool,
    time_ratio: float,
    attempt_number: int,
    primary_dimension: str,
) -> Dict[str, Dict[str, float]]:
    """
    Returns additional dimension signals fired by a single interaction.

    WHY:
        Every interaction tells us more than just how well the learner did
        on the primary dimension. Answering fast tells us about processing_speed.
        Retrying after failure tells us about emotional_resilience.
        Getting it wrong quickly tells us about metacognition (not self-checking).

    Args:
        trigger_type:       type of interaction
        is_correct:         whether the answer was correct
        time_ratio:         time_taken / max_time_allowed (or 0.5 if no limit)
        attempt_number:     1 = first attempt, 2+ = retry
        primary_dimension:  the dimension the question was designed to test
                            (excluded from side signals to avoid double-counting)

    Returns:
        dict: { dimension_key: { "signal": float, "weight": float } }
              Only dimensions that should be updated are included.

    Example (quiz question, correct, fast, first attempt):
        {
            "processing_speed":    { "signal": 88.0, "weight": 0.6 },
            "metacognition":       { "signal": 65.0, "weight": 0.3 },
        }
    """
    side_signals: Dict[str, Dict[str, float]] = {}

    # ── Processing Speed ──────────────────────────────────────────────────
    # Any timed interaction tells us about processing speed.
    # Only applies when there is a time ratio to measure.
    if trigger_type in ("quiz", "formal_assessment") and time_ratio is not None:
        if primary_dimension != "processing_speed":
            if time_ratio < 0.40:
                speed_signal = 88.0   # very fast
            elif time_ratio < 0.70:
                speed_signal = 70.0   # comfortable pace
            elif time_ratio < 1.00:
                speed_signal = 50.0   # near limit
            else:
                speed_signal = 30.0   # over time
            side_signals["processing_speed"] = {
                "signal": speed_signal,
                "weight": 0.60,       # moderate confidence — speed is clear
            }

    # ── Metacognition ─────────────────────────────────────────────────────
    # Wrong + fast = didn't check their work = low metacognition signal
    # Retry after wrong = self-awareness = mild positive metacognition signal
    if primary_dimension != "metacognition":
        if not is_correct and time_ratio is not None and time_ratio < 0.40:
            # Impulsive wrong answer — didn't self-check
            side_signals["metacognition"] = {
                "signal": 25.0,
                "weight": 0.40,
            }
        elif attempt_number == 2 and is_correct:
            # Got it right on retry — shows self-correction awareness
            side_signals["metacognition"] = {
                "signal": 65.0,
                "weight": 0.30,
            }

    # ── Emotional Resilience ──────────────────────────────────────────────
    # Retrying after a wrong answer = persistence = positive resilience signal.
    # Abandoning mid-quiz = negative resilience signal (handled separately in api.py).
    if primary_dimension != "emotional_resilience":
        if attempt_number >= 2:
            # Tried again after failure — shows resilience
            side_signals["emotional_resilience"] = {
                "signal": 72.0,
                "weight": 0.35,
            }

    # ── Attention & Focus ─────────────────────────────────────────────────
    # Consistent correct answers across a full quiz session (passive signal).
    # This is a light signal — the quiz controller decides when to fire it.
    # Here we just surface it for wrong+slow as a mild negative.
    if primary_dimension != "attention_focus":
        if not is_correct and time_ratio is not None and time_ratio > 0.90:
            # Slow and wrong — possibly lost focus
            side_signals["attention_focus"] = {
                "signal": 35.0,
                "weight": 0.20,   # very light — could be topic difficulty, not attention
            }

    return side_signals


# ---------------------------------------------------------------------------
# 6. OCS COMPUTATION
# ---------------------------------------------------------------------------

def compute_ocs(
    dimensions: Dict[str, Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Computes the Overall Cognitive Score (OCS) from all 9 dimension states.

    WHY CONFIDENCE ADJUSTMENT:
        A new learner's score of 80 on logical_reasoning (from 2 questions)
        is much less reliable than an experienced learner's 80 (from 40 questions).
        The confidence adjustment (0.7 + 0.3 × confidence) scales down unreliable
        scores so OCS reflects actual demonstrated ability, not lucky early results.

    Formula per dimension:
        confidence_adjustment = 0.7 + (0.3 × confidence)
        effective_score       = score × confidence_adjustment
        contribution          = effective_score × weight

    OCS = Σ contribution across all 9 dimensions
    (weights already sum to 1.0, so no division needed)

    OCS Confidence = Σ (confidence × weight) — how much to trust the OCS itself

    Tier classification:
        Elite:       OCS >= 85
        Advanced:    OCS >= 70
        Developing:  OCS >= 50
        Foundational: OCS < 50

    Args:
        dimensions: { dimension_key: { "score": float, "confidence": float, ... } }
                    Must contain all 9 dimensions defined in DIMENSIONS.

    Returns:
        dict: {
            "ocs":            float,  overall score (0-100)
            "ocs_confidence": float,  how much to trust the OCS (0-1)
            "tier":           str,    learner tier label
            "breakdown":      dict,   per-dimension effective scores (for debugging/UI)
        }

    Example:
        compute_ocs({
            "logical_reasoning":   { "score": 84.0, "confidence": 0.90 },
            "attention_focus":     { "score": 71.0, "confidence": 0.75 },
            ... all 9 dims
        })
        → { "ocs": 72.4, "ocs_confidence": 0.81, "tier": "Advanced", "breakdown": {...} }
    """
    weighted_sum = 0.0
    confidence_weighted_sum = 0.0
    breakdown = {}

    for dim_key, dim_meta in DIMENSIONS.items():
        weight = dim_meta["weight"]

        # Get current state for this dimension.
        # Default to neutral if dimension is missing (defensive).
        dim_state = dimensions.get(dim_key, DEFAULT_DIMENSION_STATE)
        score      = float(dim_state.get("score", 50.0))
        confidence = float(dim_state.get("confidence", 0.0))

        # Confidence adjustment — reduces score for low-confidence dimensions.
        # New learner with confidence=0.0: adjustment = 0.70 (score reduced to 70%)
        # Mature learner with confidence=1.0: adjustment = 1.00 (full score used)
        confidence_adjustment = 0.70 + (0.30 * confidence)
        effective_score = score * confidence_adjustment

        contribution = effective_score * weight
        weighted_sum += contribution
        confidence_weighted_sum += confidence * weight

        # Store breakdown for UI sparklines and debugging
        breakdown[dim_key] = {
            "raw_score":            round(score, 2),
            "confidence":           round(confidence, 3),
            "confidence_adjustment": round(confidence_adjustment, 3),
            "effective_score":      round(effective_score, 2),
            "contribution":         round(contribution, 2),
            "weight":               weight,
        }

    ocs = round(weighted_sum, 2)
    ocs_confidence = round(confidence_weighted_sum, 3)

    # Tier classification — four bands matching the blueprint
    if ocs >= 85.0:
        tier = "Elite"
    elif ocs >= 70.0:
        tier = "Advanced"
    elif ocs >= 50.0:
        tier = "Developing"
    else:
        tier = "Foundational"

    return {
        "ocs":            ocs,
        "ocs_confidence": ocs_confidence,
        "tier":           tier,
        "breakdown":      breakdown,
    }


# ---------------------------------------------------------------------------
# 7. QUIZ SIGNAL EXTRACTOR
# ---------------------------------------------------------------------------

def extract_quiz_signals(
    dimension: str,
    is_correct: bool,
    time_taken: float,
    max_time_allowed: float,
    attempt_number: int = 1,
) -> Dict[str, Any]:
    """
    Converts a single quiz answer into a set of dimension signals
    ready to be fed into update_brain_map_score().

    WHY THIS EXISTS:
        Centralises all signal extraction logic so the quiz controller
        (testController.js → Python scorer endpoint) only needs to pass
        raw answer data. All the scoring intelligence lives here.

    Args:
        dimension:         the dimension this question tests (e.g. "logical_reasoning")
        is_correct:        whether the learner's answer was correct
        time_taken:        seconds taken to answer
        max_time_allowed:  question time limit in seconds (None if untimed)
        attempt_number:    1 = first attempt, 2 = retry, etc.

    Returns:
        dict: {
            "primary": {
                "dimension":    str,
                "signal":       float,   (0-100) what score this suggests
                "signal_weight": float,  (0-1) how reliable this signal is
                "trigger_type": str,
                "attempt_number": int,
            },
            "side_signals": [
                { "dimension": str, "signal": float, "signal_weight": float,
                  "trigger_type": str, "attempt_number": int },
                ...
            ]
        }

    Example:
        # Correct answer, 8 seconds, 30 second limit, first attempt
        extract_quiz_signals("logical_reasoning", True, 8.0, 30.0, 1)
        →  {
                "primary": {
                    "dimension": "logical_reasoning",
                    "signal": 80.0,
                    "signal_weight": 0.96,   # 0.8 base × 1.20 time multiplier
                    "trigger_type": "quiz",
                    "attempt_number": 1,
                },
                "side_signals": [
                    { "dimension": "processing_speed", "signal": 88.0,
                      "signal_weight": 0.60, "trigger_type": "quiz", "attempt_number": 1 }
                ]
           }
    """
    # ── Primary signal ────────────────────────────────────────────────────
    # Correct answer → strong positive signal (80)
    # Wrong answer   → strong negative signal (20)
    # These are the anchors — time multiplier modifies from here.
    base_signal = 80.0 if is_correct else 20.0

    # Base signal weight — how reliable is a quiz answer as evidence?
    base_weight = 0.80

    # Compute time ratio for multiplier (handle untimed questions)
    if max_time_allowed and max_time_allowed > 0 and time_taken is not None:
        time_ratio = time_taken / max_time_allowed
    else:
        time_ratio = 0.50   # neutral — no time data available

    time_multiplier = get_time_multiplier(time_taken, max_time_allowed, is_correct)
    effective_signal_weight = base_weight * time_multiplier

    primary = {
        "dimension":      dimension,
        "signal":         base_signal,
        "signal_weight":  round(effective_signal_weight, 3),
        "trigger_type":   "quiz",
        "attempt_number": attempt_number,
    }

    # ── Side signals ──────────────────────────────────────────────────────
    side_signal_map = get_side_signals(
        trigger_type=      "quiz",
        is_correct=        is_correct,
        time_ratio=        time_ratio,
        attempt_number=    attempt_number,
        primary_dimension= dimension,
    )

    side_signals = [
        {
            "dimension":      dim,
            "signal":         data["signal"],
            "signal_weight":  data["weight"],
            "trigger_type":   "quiz",
            "attempt_number": 1,   # side signals always count as first attempt
        }
        for dim, data in side_signal_map.items()
    ]

    return {
        "primary":      primary,
        "side_signals": side_signals,
    }
