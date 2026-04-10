"""
brain_map/archetypes/registry.py
==================================
Maps org_type strings to their ArchetypePack instances.

HOW TO ADD A NEW ORG TYPE:
    1. Create brain_map/archetypes/packs/medical.py (subclass ArchetypePack)
    2. Import it here and add one line to REGISTRY.
    3. Nothing else changes — the classifier, API, and prompt builder all
       call registry.get_pack(org_type) and work automatically.

VALIDATION:
    All packs are validated at import time via pack.validate().
    If a pack is misconfigured (missing "balanced", empty high_dims, etc.),
    the error surfaces at startup — not at request time.
"""

from brain_map.archetypes.base import ArchetypePack
from brain_map.archetypes.packs.general import GeneralPack

# ---------------------------------------------------------------------------
# REGISTRY — org_type string → pack instance
# ---------------------------------------------------------------------------

_PACKS: dict[str, ArchetypePack] = {}


def _register(pack: ArchetypePack) -> None:
    """Validates and registers a pack. Called at module import."""
    pack.validate()
    _PACKS[pack.pack_id] = pack


# Register all packs here. Add one line per new org type.
_register(GeneralPack())
# _register(MedicalPack())   ← future
# _register(LegalPack())     ← future
# _register(CorporatePack()) ← future


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def get_pack(org_type: str) -> ArchetypePack:
    """
    Returns the ArchetypePack for the given org_type.

    Falls back to "general" if the org_type is not registered.
    Never raises — unknown org types silently use the general pack.

    Args:
        org_type: e.g. "general", "medical", "legal"

    Returns:
        ArchetypePack instance (already validated at import time)
    """
    return _PACKS.get(org_type, _PACKS["general"])


def list_packs() -> dict[str, str]:
    """
    Returns a dict of registered pack_id → display_name.
    Used by the /archetypes API endpoint for frontend dropdowns.
    """
    return {pack_id: pack.display_name for pack_id, pack in _PACKS.items()}
