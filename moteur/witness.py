"""Témoin 12 × 30° : second découpage du même cercle, pour le comparateur (FR-14)."""

from __future__ import annotations

from functools import cache

from moteur.classification import Zodiac

# Témoin de comparaison (FR-14) : 12 × 30° depuis 0°, dans le même repère que les 13 signes. Ce
# n'est pas un thème de date : seul le découpage diffère, toutes les autres conventions sont
# celles du modèle B.
WITNESS_MODEL_ID = "witness_12x30_ecliptic_j2000_v1"
WITNESS_SIGNS = (
    "Ari",
    "Tau",
    "Gem",
    "Cnc",
    "Leo",
    "Vir",
    "Lib",
    "Sco",
    "Sgr",
    "Cap",
    "Aqr",
    "Psc",
)


@cache
def witness_zodiac() -> Zodiac:
    """Découpage témoin 12 × 30°, lu par le même code que les 13 signes."""
    return Zodiac.from_boundaries(
        [(sign_id, 30.0 * rank) for rank, sign_id in enumerate(WITNESS_SIGNS)],
        expected_count=len(WITNESS_SIGNS),
    )
