"""Aspects entre objets, et entre un objet et un angle (FR-09).

Référence : annexe technique § C (« Aspects »), D3 (certain, possible ou absent), E (orbes :
convention éditoriale du système ; pas d'aspect entre angles ni aux cuspides, pas d'orbe élargi
pour le Soleil ou la Lune, pas d'aspect fondé sur 360° / 13).

    Δ = |((λ₁ − λ₂ + 180°) mod 360°) − 180°|        aspect d'angle A retenu ⟺ |Δ − A| ≤ O

Les aspects se calculent sur les longitudes, jamais sur les noms des signes.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from itertools import combinations
from typing import Literal

import numpy as np

from moteur.coordinates import Vector, signed_wrap


@dataclass(frozen=True)
class AspectKind:
    name: str
    angle_deg: float
    orb_deg: float


ASPECT_KINDS = (
    AspectKind("conjunction", 0.0, 6.0),
    AspectKind("sextile", 60.0, 4.0),
    AspectKind("square", 90.0, 5.0),
    AspectKind("trine", 120.0, 5.0),
    AspectKind("opposition", 180.0, 6.0),
)
ASPECTS_RULESET_ID = "b13_five_aspects_v1"
ANGLE_ORB_DEG = 3.0  # objet–ASC et objet–MC


@dataclass(frozen=True, repr=False)
class Point:
    """Un objet ou un angle, et ses longitudes aux instants étudiés (un seul si l'heure est connue)."""

    name: str
    is_angle: bool
    longitudes_deg: Vector


@dataclass(frozen=True)
class Aspect:
    first: str
    second: str
    kind: str
    angle_deg: float
    separation_deg: float  # à l'instant de référence
    deviation_deg: float  # écart à l'angle exact, à l'instant de référence
    orb_deg: float
    status: Literal["certain", "possible"]


def separation_deg(first_deg: float, second_deg: float) -> float:
    """Séparation de deux longitudes, dans [0°, 180°]."""
    return abs(signed_wrap(first_deg - second_deg))


def find_aspects(points: Sequence[Point], reference: int) -> list[Aspect]:
    """Aspects retenus : « certain » si l'orbe est tenu à tous les instants, « possible » si à
    certains seulement. `reference` : rang de l'instant dont l'écart est affiché."""
    found = []
    for first, second in combinations(points, 2):
        if first.is_angle and second.is_angle:
            continue
        gap = first.longitudes_deg - second.longitudes_deg
        separations = np.abs((gap + 180.0) % 360.0 - 180.0)
        for kind in ASPECT_KINDS:
            orb = (
                min(kind.orb_deg, ANGLE_ORB_DEG)
                if first.is_angle or second.is_angle
                else kind.orb_deg
            )
            held = np.abs(separations - kind.angle_deg) <= orb
            if not held.any():
                continue
            separation = float(separations[reference])
            found.append(
                Aspect(
                    first=first.name,
                    second=second.name,
                    kind=kind.name,
                    angle_deg=kind.angle_deg,
                    separation_deg=separation,
                    deviation_deg=abs(separation - kind.angle_deg),
                    orb_deg=orb,
                    status="certain" if held.all() else "possible",
                )
            )
    return found
