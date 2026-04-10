"""
brain_map/archetypes/base.py
============================
Defines the abstract interface that every ArchetypePack must implement.

WHY AN ABSTRACT BASE?
---------------------
We support multiple org types (general, medical, legal, corporate, etc.).
Each org type needs its own archetype names, descriptions, and pedagogical
strategies — but the CLASSIFIER logic and the DIMENSION WEIGHTS never change.

By enforcing a common interface here:
  - The classifier (classifier.py) can call any pack without knowing which org
    it is. It just calls pack.get_archetypes() and works the same way.
  - Adding a new org type = create one new file in packs/ + one line in registry.py.
    Nothing else changes.

HOW IT FITS IN THE SYSTEM:
---------------------------
  api.py
    └── classify_archetype(brain_map, org_type="general")
          └── registry.get_pack(org_type)        → returns a pack instance
          └── classifier.classify(brain_map, pack) → returns archetype result dict

WHAT THIS FILE CONTAINS:
-------------------------
  1. ArchetypeSignature  — a dataclass describing one archetype's dimension pattern
  2. ArchetypePack       — abstract base class every pack must subclass
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Dict, Any


# ---------------------------------------------------------------------------
# ArchetypeSignature
# ---------------------------------------------------------------------------

@dataclass
class ArchetypeSignature:
    """
    Describes the cognitive dimension pattern for one archetype.

    FIELDS:
        name          — display name shown to the user (e.g. "The Analyst")
        description   — one-paragraph description of this cognitive type
        high_dims     — list of dimension keys that should be ABOVE average
                        for this archetype to match
        low_dims      — list of dimension keys that should be BELOW average
                        (can be empty — not all archetypes have a defining low dim)
        weights       — per-dimension importance weights used in match scoring.
                        Keys are dimension names (same as high_dims + low_dims).
                        Values are floats. If a dim is not in here, weight = 1.0.
        strategy      — pedagogical strategy string injected into the LLM prompt.
                        Tells the LLM HOW to teach this learner type.
        min_score_gate — the primary high dim must exceed this value for a match.
                         Default 65. Prevents matching archetypes when dimensions
                         are all near the average (uninformative profile).

    WHY weights per archetype?
        The Analyst's Logic score matters more than the Analyst's Resilience score
        for confirming the archetype. Weights capture this importance difference
        WITHOUT changing the global OCS dimension weights (those are fixed).
    """

    name: str
    description: str
    high_dims: List[str]                    # dims that must be above average
    low_dims: List[str]                     # dims that must be below average
    weights: Dict[str, float] = field(default_factory=dict)  # dim → importance
    strategy: str = ""                      # injected into LLM prompt
    min_score_gate: float = 65.0            # primary high dim floor


# ---------------------------------------------------------------------------
# ArchetypePack  (abstract base)
# ---------------------------------------------------------------------------

class ArchetypePack(ABC):
    """
    Abstract base class for all org-type archetype packs.

    Every subclass (GeneralPack, MedicalPack, LegalPack, ...) must:
      1. Set pack_id       — unique string key used in registry ("general", "medical")
      2. Set display_name  — human-readable org type name ("General / Consumer")
      3. Implement get_archetypes() — returns the dict of ArchetypeSignature objects

    WHAT DOES NOT CHANGE BETWEEN PACKS:
      - Dimension keys and their global OCS weights (defined in dimensions.py)
      - The matching formula (defined in classifier.py)
      - The minimum match_score threshold (10.0 — defined in classifier.py)

    WHAT CHANGES PER PACK:
      - Archetype names and descriptions (domain-specific language)
      - The high_dims / low_dims patterns (what "strong" means in this context)
      - Pedagogical strategies (how the LLM should teach for this org)
      - The min_score_gate per archetype (some orgs may require stronger signals)
    """

    # Subclasses must set these as class-level attributes
    pack_id: str = ""           # e.g. "general", "medical"
    display_name: str = ""      # e.g. "General / Consumer"

    @abstractmethod
    def get_archetypes(self) -> Dict[str, ArchetypeSignature]:
        """
        Returns a dict mapping archetype_key → ArchetypeSignature.

        The archetype_key is a short snake_case identifier used internally
        (e.g. "analyst", "narrator"). The ArchetypeSignature.name field
        holds the display name shown to the user (e.g. "The Analyst").

        Every pack MUST include a "balanced" key as a fallback archetype.
        The balanced archetype has no high/low dims and is returned when
        no other archetype exceeds the match_score threshold.

        Example structure:
            {
                "analyst":    ArchetypeSignature(name="The Analyst", ...),
                "narrator":   ArchetypeSignature(name="The Narrator", ...),
                ...
                "balanced":   ArchetypeSignature(name="The Balanced Learner", ...)
            }
        """
        pass

    def get_archetype_strategy(self, archetype_key: str) -> str:
        """
        Convenience method — returns just the strategy string for a given key.

        Used by build_enhanced_prompt() in general_utils.py to inject the
        correct teaching instructions into the LLM system prompt.

        Falls back to the balanced strategy if the key is not found.
        """
        archetypes = self.get_archetypes()

        if archetype_key in archetypes:
            return archetypes[archetype_key].strategy

        # Fallback: use balanced strategy rather than crashing
        return archetypes.get("balanced", ArchetypeSignature(
            name="Balanced",
            description="",
            high_dims=[],
            low_dims=[],
            strategy="Adapt your teaching style to what the learner seems to respond to."
        )).strategy

    def get_archetype_names(self) -> Dict[str, str]:
        """
        Returns a dict of archetype_key → display name.
        Useful for API responses and frontend dropdowns.
        """
        return {key: sig.name for key, sig in self.get_archetypes().items()}

    def validate(self) -> None:
        """
        Sanity-checks the pack at import time.

        Raises ValueError if:
          - pack_id is empty
          - display_name is empty
          - "balanced" key is missing from get_archetypes()
          - any ArchetypeSignature has empty high_dims AND it's not "balanced"
          - any weight value is not a positive float

        Called by registry.py when the pack is registered so errors surface
        at startup, not at request time.
        """
        if not self.pack_id:
            raise ValueError(f"{self.__class__.__name__}: pack_id must not be empty")

        if not self.display_name:
            raise ValueError(f"{self.__class__.__name__}: display_name must not be empty")

        archetypes = self.get_archetypes()

        if "balanced" not in archetypes:
            raise ValueError(
                f"Pack '{self.pack_id}': must include a 'balanced' fallback archetype"
            )

        for key, sig in archetypes.items():
            if key != "balanced" and not sig.high_dims:
                raise ValueError(
                    f"Pack '{self.pack_id}', archetype '{key}': "
                    f"high_dims cannot be empty (every archetype needs at least one defining high dimension)"
                )

            for dim_key, w in sig.weights.items():
                if not isinstance(w, (int, float)) or w <= 0:
                    raise ValueError(
                        f"Pack '{self.pack_id}', archetype '{key}': "
                        f"weight for '{dim_key}' must be a positive number, got {w!r}"
                    )

    def to_dict(self) -> Dict[str, Any]:
        """
        Serialises the entire pack to a plain dict.
        Used by the /archetypes info endpoint so the frontend can display
        pack metadata without importing Python classes.
        """
        archetypes = self.get_archetypes()
        return {
            "pack_id": self.pack_id,
            "display_name": self.display_name,
            "archetypes": {
                key: {
                    "name": sig.name,
                    "description": sig.description,
                    "high_dims": sig.high_dims,
                    "low_dims": sig.low_dims,
                    "strategy": sig.strategy,
                    "min_score_gate": sig.min_score_gate,
                }
                for key, sig in archetypes.items()
            }
        }
