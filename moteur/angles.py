"""Ascendant B, Milieu du Ciel B et maisons égales (FR-08).

Référence : annexe technique § C (« Repère local, Ascendant B et Milieu du Ciel B », « Maisons
égales »), E (`natal_b_j2000_equal12_v1`), J (« Angles contrôlés par leurs équations de plan et
leur branche » ; « Douze maisons couvrant le cercle une seule fois »).

Les angles sont des intersections du cercle B (normale k_B) avec l'horizon et le méridien du
lieu, exprimés dans le même repère que les signes : X_B = R · Tᵀ · X_ITRS. Un angle indéfini
reste `None` avec son statut : aucun système de substitution.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from moteur.coordinates import Matrix, Vector, frame_matrix, wrap

TOLERANCE = 1e-12
"""Seuil déclaré : une norme ou un produit scalaire de vecteurs unitaires en deçà est tenu pour nul."""

NATAL_MODEL_ID = "natal_b_j2000_equal12_v1"
"""Version de référence du thème natal (annexe § E)."""

HOUSE_COUNT = 12
HOUSE_WIDTH_DEG = 30.0
K_B = np.array([0.0, 0.0, 1.0])


@dataclass(frozen=True)
class Angles:
    """Longitudes B de l'Ascendant et du Milieu du Ciel, chacune avec son statut."""

    ascendant_deg: float | None
    ascendant_status: str
    midheaven_deg: float | None
    midheaven_status: str

    @classmethod
    def absent(cls, status: str) -> Angles:
        return cls(None, status, None, status)


def local_vectors(latitude_deg: float, longitude_deg: float) -> tuple[Vector, Vector, Vector]:
    """U (verticale géodésique), E (est) et M (méridien) du lieu, dans l'ITRS."""
    phi, lam = math.radians(latitude_deg), math.radians(longitude_deg)
    up = np.array([math.cos(phi) * math.cos(lam), math.cos(phi) * math.sin(lam), math.sin(phi)])
    east = np.array([-math.sin(lam), math.cos(lam), 0.0])
    meridian = np.array([math.cos(lam), math.sin(lam), 0.0])
    return up, east, meridian


def _intersection(normal: Vector, side: Vector, degenerate: str) -> tuple[float | None, str]:
    """Direction du cercle B perpendiculaire à `normal`, du côté de `side`, en longitude."""
    direction = np.cross(K_B, normal)
    norm = float(np.linalg.norm(direction))
    if norm <= TOLERANCE:
        return None, degenerate
    direction = direction / norm
    branch = float(direction @ side)
    if abs(branch) <= TOLERANCE:
        return None, "undefined_branch"
    if branch < 0.0:
        direction = -direction
    return wrap(math.degrees(math.atan2(direction[1], direction[0]))), "computed"


def chart_angles(icrs_to_itrs: Matrix, latitude_deg: float, longitude_deg: float) -> Angles:
    """Ascendant B et Milieu du Ciel B pour la rotation terrestre T de l'instant (ICRS → ITRS)."""
    if abs(latitude_deg) == 90.0:
        return Angles.absent("undefined_at_geographic_pole")
    to_b = frame_matrix() @ np.asarray(icrs_to_itrs, dtype=np.float64).T
    up, east, meridian = (to_b @ vector for vector in local_vectors(latitude_deg, longitude_deg))
    ascendant, ascendant_status = _intersection(up, east, "undefined_horizon_on_ecliptic")
    midheaven, midheaven_status = _intersection(east, meridian, "undefined_meridian_on_ecliptic")
    return Angles(ascendant, ascendant_status, midheaven, midheaven_status)


def equal_house_cusps(ascendant_deg: float) -> tuple[float, ...]:
    """Cuspides c_k = λ_ASC + 30° (k − 1), k = 1 … 12, ramenées dans [0°, 360°[."""
    return tuple(wrap(ascendant_deg + HOUSE_WIDTH_DEG * k) for k in range(HOUSE_COUNT))


def offset_from_cusp(longitude_deg: float, cusp_deg: float) -> float:
    """Arc parcouru depuis la cuspide, dans [0°, 360°].

    Pas `wrap(λ − c)` : un écart négatif minuscule y deviendrait 0, et un astre juste avant une
    cuspide passerait dans la maison suivante. Ici il donne 360°, le plus grand écart possible.
    """
    offset = wrap(longitude_deg) - cusp_deg
    return offset + 360.0 if offset < 0.0 else offset


def house_of(longitude_deg: float, cusps: tuple[float, ...]) -> int:
    """Maison (1 à 12) d'une longitude : celle dont elle a passé la cuspide le plus récemment.

    Sur une cuspide, l'écart à elle est nul, le plus petit des douze : la maison qui commence.
    """
    return 1 + min(range(len(cusps)), key=lambda k: offset_from_cusp(longitude_deg, cusps[k]))
