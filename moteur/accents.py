"""Accents pondérés par signe (annexe technique § C et § I).

    Cᵢ = Σⱼ aⱼ·1(sⱼ = i)     Aᵢ = Cᵢ / Σⱼ aⱼ     qᵢ = wᵢ / 360°     Dᵢ = Cᵢ / wᵢ

Les poids sont une convention éditoriale. L'Ascendant est hors score, aucun signe n'est majoré
pour sa largeur, et la concentration par degré reste un indicateur séparé.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass

from moteur.classification import Zodiac

ACCENTS_RULESET_ID = "b13_weighted_accents_v1"
WEIGHTS = {
    "Sun": 3.0,
    "Moon": 3.0,
    "Mercury": 2.0,
    "Venus": 2.0,
    "Mars": 2.0,
    "Jupiter": 1.0,
    "Saturn": 1.0,
    "Uranus": 0.5,
    "Neptune": 0.5,
    "Pluto": 0.5,
}


@dataclass(frozen=True)
class Accent:
    sign_id: str
    score: float  # C
    share: float  # A
    width_share: float  # q
    concentration_per_deg: float  # D


def weighted_accents(signs: Mapping[str, str], zodiac: Zodiac) -> list[Accent]:
    """Accents de tous les signes du découpage ; `signs` : signe de chacun des dix objets."""
    total = math.fsum(WEIGHTS.values())
    table = []
    for sign in zodiac.signs:
        score = math.fsum(WEIGHTS[body] for body, found in signs.items() if found == sign.sign_id)
        table.append(
            Accent(
                sign.sign_id,
                score,
                score / total,
                sign.width_deg / 360.0,
                score / sign.width_deg,
            )
        )
    return table
