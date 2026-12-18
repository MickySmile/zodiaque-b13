"""FR-08 — Ascendant B, Milieu du Ciel B et 12 maisons égales (PRD § 6 ; annexe § C, E, J).

FR-08 : étant donné un lieu où l'Ascendant est indéfini, quand le thème est calculé, alors
Ascendant et maisons sont absents avec un statut explicite, sans système de substitution.

Ces tests n'exigent aucune donnée : la rotation ICRS → ITRS y est construite à la main, pour un
angle de rotation de la Terre choisi. Lieux et angles sont des paramètres d'essai, pas des
valeurs astronomiques du produit. L'oracle est la formule sphérique classique de l'Ascendant
et du Milieu du Ciel, écrite indépendamment des vecteurs de l'annexe.
"""

from __future__ import annotations

import math

import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st
from skyfield import framelib

from moteur.angles import (
    TOLERANCE,
    chart_angles,
    equal_house_cusps,
    house_of,
    local_vectors,
)
from moteur.coordinates import EPSILON_0_ARCSEC, frame_matrix, signed_wrap, wrap

EPSILON = math.radians(EPSILON_0_ARCSEC / 3600.0)
K = np.array([0.0, 0.0, 1.0])


def earth_rotation(theta_deg: float) -> np.ndarray:
    """Rotation ICRS → « ITRS » d'essai : biais de repère, puis rotation de θ autour de l'axe."""
    t = math.radians(theta_deg)
    spin = np.array([[math.cos(t), math.sin(t), 0.0], [-math.sin(t), math.cos(t), 0.0], [0, 0, 1]])
    result: np.ndarray = spin @ np.asarray(framelib.ICRS_to_J2000, dtype=np.float64)
    return result


def classical(theta_deg: float, latitude_deg: float, longitude_deg: float) -> tuple[float, float]:
    """Ascendant et Milieu du Ciel par la formule sphérique, avec RAMC = θ + L et ε₀."""
    ramc = math.radians(theta_deg + longitude_deg)
    phi = math.radians(latitude_deg)
    mc = math.atan2(math.sin(ramc), math.cos(ramc) * math.cos(EPSILON))
    asc = math.atan2(
        math.cos(ramc),
        -(math.sin(ramc) * math.cos(EPSILON) + math.tan(phi) * math.sin(EPSILON)),
    )
    return wrap(math.degrees(asc)), wrap(math.degrees(mc))


def direction(longitude_deg: float) -> np.ndarray:
    angle = math.radians(longitude_deg)
    return np.array([math.cos(angle), math.sin(angle), 0.0])


# --- Angles --------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("theta", "latitude", "longitude"),
    [(0.0, 48.8566, 2.3522), (137.5, -33.9, 18.4), (250.0, 0.0, -75.0), (31.0, 60.0, 10.0)],
)
def test_fr_08_ascendant_and_midheaven_match_the_spherical_formulas(
    theta: float, latitude: float, longitude: float
) -> None:
    angles = chart_angles(earth_rotation(theta), latitude, longitude)
    asc, mc = classical(theta, latitude, longitude)
    assert angles.ascendant_status == angles.midheaven_status == "computed"
    assert angles.ascendant_deg is not None and angles.midheaven_deg is not None
    assert abs(signed_wrap(angles.ascendant_deg - asc)) < 1e-9
    assert abs(signed_wrap(angles.midheaven_deg - mc)) < 1e-9


@given(
    theta=st.floats(0.0, 360.0),
    latitude=st.floats(-89.9, 89.9),
    longitude=st.floats(-180.0, 180.0),
)
def test_fr_08_angles_satisfy_their_plane_equations_and_branch(
    theta: float, latitude: float, longitude: float
) -> None:
    """ASC : sur l'horizon, côté est. MC : dans le méridien, côté du méridien supérieur.

    Jusqu'aux cercles polaires et au-delà : un angle indéfini l'est avec son statut."""
    rotation = earth_rotation(theta)
    angles = chart_angles(rotation, latitude, longitude)
    if angles.ascendant_deg is None or angles.midheaven_deg is None:
        assert abs(latitude) > 66.0
        assert angles.ascendant_status.startswith("undefined_")
        return
    up, east, meridian = (
        frame_matrix() @ rotation.T @ v for v in local_vectors(latitude, longitude)
    )
    asc, mc = direction(angles.ascendant_deg), direction(angles.midheaven_deg)
    assert abs(asc @ up) < 1e-12 and asc @ east > 0.0
    assert abs(mc @ east) < 1e-12 and mc @ meridian > 0.0


@pytest.mark.parametrize("latitude", [90.0, -90.0])
def test_fr_08_geographic_pole_gives_no_angle_with_explicit_status(latitude: float) -> None:
    angles = chart_angles(earth_rotation(10.0), latitude, 0.0)
    assert angles.ascendant_deg is None and angles.midheaven_deg is None
    assert angles.ascendant_status == angles.midheaven_status == "undefined_at_geographic_pole"


def test_fr_08_ecliptic_pole_at_zenith_gives_no_ascendant_but_a_midheaven() -> None:
    """Zénith sur le pôle du cercle B : horizon et écliptique confondus, aucun Ascendant."""
    rotation = earth_rotation(0.0)
    zenith = rotation @ frame_matrix().T @ K  # pôle du cercle B, exprimé dans l'ITRS d'essai
    latitude = math.degrees(math.asin(zenith[2]))
    longitude = math.degrees(math.atan2(zenith[1], zenith[0]))
    angles = chart_angles(rotation, latitude, longitude)
    assert angles.ascendant_deg is None
    assert angles.ascendant_status == "undefined_horizon_on_ecliptic"
    assert angles.midheaven_status == "computed" and angles.midheaven_deg is not None


def test_fr_08_ascendant_with_an_undetermined_branch_is_absent() -> None:
    """Pôle du cercle B dans le premier vertical : les deux intersections sont au nord et au sud,
    aucune n'est du côté est."""
    rotation = earth_rotation(40.0)
    pole = rotation @ frame_matrix().T @ K  # pôle du cercle B dans l'ITRS d'essai
    latitude = 75.0
    # Nord local N = (−sin φ cos L, −sin φ sin L, cos φ) ; on cherche L tel que N · pôle = 0.
    rho, alpha = math.hypot(pole[0], pole[1]), math.atan2(pole[1], pole[0])
    ratio = pole[2] / (math.tan(math.radians(latitude)) * rho)
    longitude = math.degrees(alpha + math.acos(ratio))
    angles = chart_angles(rotation, latitude, longitude)
    assert angles.ascendant_deg is None and angles.ascendant_status == "undefined_branch"
    assert angles.midheaven_status == "computed"


def test_fr_08_tolerance_is_declared() -> None:
    assert 0.0 < TOLERANCE <= 1e-9


# --- Maisons égales ------------------------------------------------------------------------


@given(ascendant=st.floats(0.0, 360.0, exclude_max=True))
def test_fr_08_twelve_equal_houses_of_thirty_degrees_from_the_ascendant(ascendant: float) -> None:
    cusps = equal_house_cusps(ascendant)
    assert len(cusps) == 12 and cusps[0] == ascendant
    for index in range(12):
        step = signed_wrap(cusps[(index + 1) % 12] - cusps[index])
        assert abs(step - 30.0) < 1e-9


@given(
    ascendant=st.floats(0.0, 360.0, exclude_max=True),
    longitude=st.floats(-720.0, 720.0),
)
def test_fr_08_houses_cover_the_circle_once(ascendant: float, longitude: float) -> None:
    """Toute longitude tombe dans une maison et une seule : celle dont elle a passé la cuspide."""
    cusps = equal_house_cusps(ascendant)
    house = house_of(longitude, cusps)
    assert 1 <= house <= 12
    # Oracle de l'annexe, loin de toute cuspide : 0 ≤ wrap(λ − c_k) < 30° pour la seule maison k.
    if min(abs(signed_wrap(longitude - cusp)) for cusp in cusps) > 1e-9:
        for index, cusp in enumerate(cusps):
            assert (wrap(longitude - cusp) < 30.0) == (index == house - 1)


@pytest.mark.parametrize("ascendant", [0.0, 17.25, 345.0])
def test_fr_08_body_exactly_on_a_cusp_belongs_to_the_house_that_begins(ascendant: float) -> None:
    cusps = equal_house_cusps(ascendant)
    for index, cusp in enumerate(cusps):
        assert house_of(cusp, cusps) == index + 1
        just_before = math.nextafter(cusp, -math.inf)
        if just_before >= 0.0:  # avant 0° exactement, la longitude repasse par 360°
            assert house_of(just_before, cusps) == (index - 1) % 12 + 1


def test_fr_08_just_below_zero_is_the_last_house() -> None:
    assert house_of(math.nextafter(360.0, 0.0), equal_house_cusps(0.0)) == 12


def test_fr_08_house_crossing_zero() -> None:
    cusps = equal_house_cusps(350.0)
    assert cusps[1] == 20.0
    assert (
        house_of(5.0, cusps) == 1 and house_of(365.0, cusps) == 1 and house_of(-355.0, cusps) == 1
    )
    assert house_of(20.0, cusps) == 2
