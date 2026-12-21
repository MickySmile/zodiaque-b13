"""FR-07, FR-09, FR-13, FR-14 et décision 0014 — le thème complet (PRD § 6 ; annexe § C, D3, E).

FR-07 : chaque objet affiche longitude, signe, position interne, maison, mouvement et cible.
FR-09 : Mercure et Mars séparés de 91,8° : un carré est retenu (écart 1,8°, orbe 5°).
FR-14 : dans le témoin 12 × 30°, seuls signes et degrés internes changent.
Décision 0014 : pour une heure incertaine, l'ensemble des signes, maisons et aspects possibles.

Aucune position du ciel n'est écrite ici : les longitudes sont synthétiques, ou calculées par le
moteur pour des naissances fictives.
"""

from __future__ import annotations

import math
from datetime import UTC, date, datetime, timedelta
from itertools import pairwise

import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st
from skyfield.api import load, load_file

from moteur import accents, aspects, natal, theme
from moteur.angles import Angles, equal_house_cusps, house_of
from moteur.civil_time import BirthInput
from moteur.classification import (
    ClassificationError,
    Zodiac,
    load_canonical,
    opposite_overlaps,
)
from moteur.coordinates import frame_matrix, longitude_latitude_deg, signed_wrap, wrap
from moteur.positions import BODIES, data_directory, load_ephemeris
from moteur.witness import WITNESS_SIGNS, witness_zodiac

angles_deg = st.floats(min_value=0.0, max_value=360.0, exclude_max=True, allow_nan=False)


def fictional_birth(
    status: str = "known", uncertainty: float = 0.0, **changes: object
) -> BirthInput:
    record: dict[str, object] = {
        "date_local": "2026-06-10",
        "time_local": None if status == "unknown" else "09:30:00",
        "time_status": status,
        "time_uncertainty_seconds": uncertainty,
        "timezone": "Europe/Paris",
        "fold": None,
        "latitude_deg": 48.8566,
        "longitude_deg": 2.3522,
        "calendar": "proleptic_gregorian",
        "source": "fictional_demonstration",
    }
    return BirthInput.from_record({**record, **changes})


# --- FR-07 : cibles et mouvement ------------------------------------------------------------


def test_fr_07_ten_bodies_with_their_declared_targets() -> None:
    """Annexe § E : identifiant et type de cible, sans substitution silencieuse."""
    assert [(body.name, body.identifier, body.target_kind) for body in BODIES] == [
        ("Sun", 10, "center"),
        ("Moon", 301, "center"),
        ("Mercury", 1, "system_barycenter"),
        ("Venus", 2, "system_barycenter"),
        ("Mars", 4, "system_barycenter"),
        ("Jupiter", 5, "system_barycenter"),
        ("Saturn", 6, "system_barycenter"),
        ("Uranus", 7, "system_barycenter"),
        ("Neptune", 8, "system_barycenter"),
        ("Pluto", 9, "system_barycenter"),
    ]


class MovingBody:
    """Astre synthétique : longitude donnée par une fonction du temps, en jours."""

    def __init__(self, longitude: object) -> None:
        self.longitude = longitude

    def body_longitudes(self, target: int, instants: list[float]) -> list[float]:
        return [wrap(self.longitude(instant)) for instant in instants]  # type: ignore[operator]


@pytest.mark.parametrize(
    ("longitude", "motion", "speed"),
    [
        (lambda t: 359.99 + 1.0 * t, "direct", 1.0),  # la dérivée franchit 0° sans saut
        (lambda t: 0.01 - 0.5 * t, "retrograde", -0.5),
        (lambda t: 10.0 + 5e-5 * t, "stationary_or_undetermined", 5e-5),
        (lambda t: 10.0 + 3.0 * t * t, "stationary_or_undetermined", 0.0),
    ],
)
def test_fr_07_motion_comes_from_two_centred_steps(
    longitude: object, motion: str, speed: float
) -> None:
    found, status = theme.longitude_speed(MovingBody(longitude), 1, 0.0)  # type: ignore[arg-type]
    assert status == motion
    assert found == pytest.approx(speed, abs=1e-9)


@pytest.mark.donnees
def test_fr_07_record_gives_every_column_of_the_table() -> None:
    record = natal.as_record(natal.sun_sign_chart(fictional_birth()))
    (scenario,) = record["scenarios"]  # type: ignore[misc]
    bodies = scenario["bodies"]
    assert [body["body"] for body in bodies] == [body.name for body in BODIES]
    zodiac = load_canonical()
    for body in bodies:
        placement = zodiac.classify(body["longitude_deg"])
        assert body["sign_id"] == placement.sign_id
        assert body["degrees_in_sign"] == placement.degrees_in_sign
        assert body["status"] == "certain" and body["possible_signs"] == [placement.sign_id]
        assert body["house"] in range(1, 13) and body["possible_houses"] == [body["house"]]
        assert body["motion"] in ("direct", "retrograde", "stationary_or_undetermined")
        assert -90.0 <= body["latitude_deg"] <= 90.0
        opposite = zodiac.classify(body["longitude_deg"] + 180.0)
        assert body["opposite"] == {
            "longitude_deg": opposite.longitude_deg,
            "sign_id": opposite.sign_id,
            "status": "certain",
            "possible_signs": [opposite.sign_id],
        }
    # Le Soleil du tableau est celui du signe solaire : un seul jeu de données.
    assert bodies[0]["longitude_deg"] == scenario["position"]["longitude_deg"]
    assert bodies[0]["house"] == scenario["position"]["house"]
    assert bodies[0]["motion"] == bodies[1]["motion"] == "direct"


@pytest.mark.donnees
def test_fr_07_bodies_agree_with_a_direct_reading_of_the_kernel() -> None:
    """Lecture directe des segments par jplephem, temps de lumière refait ici à la main."""
    chain = load_ephemeris()
    tt_jd = chain.instant(datetime(2026, 6, 10, 7, 30, tzinfo=UTC)).tt_jd
    kernel = load_file(str(data_directory() / "de440s.bsp")).spk
    tdb = float(load.timescale(builtin=True).tt_jd(tt_jd).tdb)

    def barycentric(target: int, jd: float) -> np.ndarray:
        chain_of = {301: (3, 301), 399: (3, 399)}
        parts = chain_of.get(target)
        if parts is None:
            return np.asarray(kernel[0, target].compute(jd)[:3])
        return np.asarray(kernel[0, 3].compute(jd)[:3]) + np.asarray(kernel[parts].compute(jd)[:3])

    earth = barycentric(399, tdb)
    for body in BODIES:
        delay = 0.0
        for _ in range(12):
            vector = barycentric(body.identifier, tdb - delay) - earth
            delay = float(np.linalg.norm(vector)) / 299792.458 / 86400.0
        expected, latitude = longitude_latitude_deg(frame_matrix() @ vector)
        found = chain.body_longitude_latitude(body.identifier, tt_jd)
        assert expected is not None
        assert abs(signed_wrap(found[0] - expected)) < 1e-7, body.name
        assert abs(found[1] - latitude) < 1e-7, body.name


# --- FR-09 : aspects ------------------------------------------------------------------------


def one(first: float, second: float, angle: bool = False) -> list[aspects.Aspect]:
    points = [
        aspects.Point("Mercury", False, np.array([first])),
        aspects.Point("ascendant" if angle else "Mars", angle, np.array([second])),
    ]
    return aspects.find_aspects(points, 0)


def test_fr_09_mercury_and_mars_at_91_8_degrees_form_a_square() -> None:
    (found,) = one(100.0, 191.8)
    assert (found.first, found.second, found.kind) == ("Mercury", "Mars", "square")
    assert found.separation_deg == pytest.approx(91.8)
    assert found.deviation_deg == pytest.approx(1.8)
    assert found.orb_deg == 5.0 and found.status == "certain"


@pytest.mark.parametrize(
    ("kind", "exact", "orb"),
    [
        ("conjunction", 0, 6),
        ("sextile", 60, 4),
        ("square", 90, 5),
        ("trine", 120, 5),
        ("opposition", 180, 6),
    ],
)
def test_fr_09_orbs_are_the_declared_ones(kind: str, exact: int, orb: int) -> None:
    towards = -1 if exact == 180 else 1
    (inside,) = one(0.0, wrap(exact + towards * orb))  # à l'orbe exactement : retenu
    assert inside.kind == kind and inside.orb_deg == orb
    assert one(0.0, wrap(exact + towards * (orb + 0.001))) == []
    # Objet–angle : 3° pour tous les aspects.
    (near,) = one(0.0, wrap(exact + towards * 3), angle=True)
    assert near.kind == kind and near.orb_deg == 3.0
    assert one(0.0, wrap(exact + towards * 3.001), angle=True) == []


@given(angles_deg, angles_deg)
def test_fr_09_separation_is_symmetric_and_within_half_a_turn(first: float, second: float) -> None:
    separation = aspects.separation_deg(first, second)
    assert 0.0 <= separation <= 180.0
    assert separation == pytest.approx(aspects.separation_deg(second, first), abs=1e-12)


def test_fr_09_no_aspect_between_two_angles() -> None:
    points = [
        aspects.Point("ascendant", True, np.array([0.0])),
        aspects.Point("midheaven", True, np.array([270.0])),
    ]
    assert aspects.find_aspects(points, 0) == []


def test_fr_09_aspect_over_an_interval_is_certain_possible_or_absent() -> None:
    """Annexe D3 : certain si le critère tient partout, possible sur une partie seulement."""
    still = aspects.Point("Sun", False, np.zeros(5))
    held = aspects.Point("Moon", False, np.linspace(88.0, 92.0, 5))
    partly = aspects.Point("Mars", False, np.linspace(124.0, 128.0, 5))
    never = aspects.Point("Venus", False, np.linspace(40.0, 44.0, 5))
    found = {a.second: a for a in aspects.find_aspects([still, held, partly, never], 4)}
    assert found["Moon"].status == "certain"
    assert found["Mars"].status == "possible"
    assert "Venus" not in found
    # L'écart rendu est celui de l'instant de référence, même s'il dépasse l'orbe.
    assert found["Mars"].deviation_deg == pytest.approx(8.0)


@pytest.mark.donnees
def test_fr_09_aspects_of_a_chart_come_from_its_longitudes() -> None:
    (result,) = natal.sun_sign_chart(fictional_birth()).scenarios
    points = {body.name: body.track.placement.longitude_deg for body in result.bodies}
    assert result.angles.ascendant_deg is not None and result.angles.midheaven_deg is not None
    points |= {"ascendant": result.angles.ascendant_deg, "midheaven": result.angles.midheaven_deg}
    assert result.aspects
    for aspect in result.aspects:
        separation = aspects.separation_deg(points[aspect.first], points[aspect.second])
        assert aspect.separation_deg == pytest.approx(separation, abs=1e-9)
        assert aspect.deviation_deg <= aspect.orb_deg
        assert aspect.status == "certain"


# --- Accents pondérés -------------------------------------------------------------------------


def test_accents_follow_the_declared_weights() -> None:
    """Annexe § C et § I : C, A, q et D ; aucun signe n'est majoré pour sa largeur."""
    zodiac = load_canonical()
    signs = {body.name: "Leo" for body in BODIES} | {"Mercury": "Sco", "Pluto": "Oph"}
    table = {accent.sign_id: accent for accent in accents.weighted_accents(signs, zodiac)}
    assert list(table) == [sign.sign_id for sign in zodiac.signs]
    total = 3 + 3 + 2 + 2 + 2 + 1 + 1 + 0.5 * 3
    assert table["Sco"].score == 2 and table["Sco"].share == pytest.approx(2 / total)
    assert table["Oph"].score == 0.5
    assert math.fsum(accent.share for accent in table.values()) == pytest.approx(1.0)
    assert math.fsum(accent.width_share for accent in table.values()) == pytest.approx(1.0)
    width = next(sign.width_deg for sign in zodiac.signs if sign.sign_id == "Sco")
    assert table["Sco"].concentration_per_deg == 2 / width


# --- FR-14 : témoin 12 × 30° ------------------------------------------------------------------


def test_fr_14_witness_is_twelve_times_thirty_degrees_in_the_same_frame() -> None:
    witness = witness_zodiac()
    assert [sign.sign_id for sign in witness.signs] == list(WITNESS_SIGNS)
    assert [sign.start_deg for sign in witness.signs] == [30.0 * rank for rank in range(12)]
    assert all(sign.width_deg == 30.0 for sign in witness.signs)
    # Exemples de l'onglet Conséquences § 2 (longitudes fictives, témoin seulement).
    for longitude, sign_id, degrees in ((129, "Leo", 9), (309, "Aqr", 9), (175, "Vir", 25)):
        placement = witness.classify(float(longitude))
        assert (placement.sign_id, placement.degrees_in_sign) == (sign_id, degrees)


@pytest.mark.donnees
def test_fr_14_only_signs_and_inner_degrees_depend_on_the_partition() -> None:
    record = natal.as_record(natal.sun_sign_chart(fictional_birth()))
    (scenario,) = record["scenarios"]  # type: ignore[misc]
    witness = witness_zodiac()
    points = [*scenario["bodies"]]
    points += [scenario["angles"][name] for name in ("ascendant", "midheaven")]
    for point in points:
        placement = witness.classify(point["longitude_deg"])
        assert point["witness"] == {
            "sign_id": placement.sign_id,
            "degrees_in_sign": placement.degrees_in_sign,
            "possible_signs": [placement.sign_id],
        }


def test_fr_14_case_a_signs_change_without_any_placement_in_ophiuchus() -> None:
    """Cas A de l'onglet Conséquences : aucun astre en Serpentaire, et pourtant des signes
    changent. Longitudes fictives, prises au premier quart de dix signes."""
    zodiac, witness = load_canonical(), witness_zodiac()
    others = [sign for sign in zodiac.signs if sign.sign_id != "Oph"][:10]
    longitudes = [wrap(sign.start_deg + sign.width_deg / 4.0) for sign in others]
    b13 = [zodiac.classify(value) for value in longitudes]
    twelve = [witness.classify(value) for value in longitudes]
    assert "Oph" not in {item.sign_id for item in b13}
    assert sum(a.sign_id != b.sign_id for a, b in zip(b13, twelve, strict=True)) >= 5
    # Même longitude des deux côtés : les aspects, calculés sur elle seule, sont les mêmes.
    assert [a.longitude_deg for a in b13] == [b.longitude_deg for b in twelve]


@pytest.mark.parametrize("zodiac", [load_canonical(), witness_zodiac()], ids=["B13", "temoin"])
def test_fr_11_opposite_arcs_cover_the_width_and_are_symmetric(zodiac: Zodiac) -> None:
    """Annexe § C : Σⱼ Lᵢⱼ = wᵢ et Lᵢⱼ = Lⱼᵢ ; l'arc à 180° d'un signe peut couvrir plusieurs signes."""
    table = {sign.sign_id: dict(opposite_overlaps(zodiac, sign.sign_id)) for sign in zodiac.signs}
    for sign in zodiac.signs:
        assert math.fsum(table[sign.sign_id].values()) == pytest.approx(sign.width_deg, abs=1e-9)
        for other, length in table[sign.sign_id].items():
            assert table[other][sign.sign_id] == pytest.approx(length, abs=1e-9)


# --- Décision 0014 : heure incertaine -----------------------------------------------------------

NARROW = Zodiac.from_boundaries(
    [("a", 20.0), ("b", 100.0), ("c", 103.0), ("d", 200.0), ("e", 350.0)], expected_count=None
)


def calendar(instant: float) -> datetime:
    return datetime(2026, 1, 1, tzinfo=UTC) + timedelta(days=instant)


def test_decision_0014_track_lists_every_sign_crossed_with_its_instant() -> None:
    def longitude(instant: float) -> float:
        return wrap(98.0 + 1440.0 * instant)  # un degré par minute

    instants = [minute / 1440.0 for minute in range(11)]
    track = theme.track(longitude, calendar, instants, [longitude(i) for i in instants], NARROW, 5)
    assert track.possible_signs == ("a", "b", "c")
    assert track.placement == NARROW.classify(103.0)
    assert [(t.from_sign, t.to_sign, t.boundary_deg) for t in track.transitions] == [
        ("a", "b", 100.0),
        ("b", "c", 103.0),
    ]
    assert track.transitions[0].tt_jd * 1440.0 == pytest.approx(2.0, abs=1e-3)


def test_decision_0014_track_gives_the_arc_even_across_zero_and_there_and_back() -> None:
    """Règle « signe traversant 0° » : l'arc peut commencer après sa fin."""

    def there_and_back(instant: float) -> float:
        return wrap(4.0 - 10.0 * (1.0 - (instant - 1.0) ** 2))  # 4°, recul jusqu'à 354°, 4°

    zodiac = Zodiac.from_boundaries([("a", 0.0), ("b", 100.0), ("c", 200.0)], expected_count=None)
    instants = [step / 100.0 for step in range(201)]
    values = [there_and_back(i) for i in instants]
    track = theme.track(there_and_back, calendar, instants, values, zodiac, 0)
    assert track.longitude_interval_deg == pytest.approx((354.0, 4.0))
    assert [(t.from_sign, t.to_sign) for t in track.transitions] == [("a", "c"), ("c", "a")]
    assert {t.boundary_deg for t in track.transitions} == {0.0}


def test_fr_03_an_interval_too_long_for_its_step_is_refused() -> None:
    with pytest.raises(ClassificationError, match="trop long"):
        theme.sample_instants((0.0, 3.0), 1.0)


def test_decision_0014_crossing_right_after_a_jump_is_still_a_crossing() -> None:
    def longitude(instant: float) -> float:
        return 50.0 if instant < 1.0 else 198.0 + 4.0 * (instant - 1.0)

    instants = [0.0, 1.0, 2.0]
    values = [longitude(i) for i in instants]
    track = theme.track(longitude, calendar, instants, values, NARROW, 0, discontinuities=(1.0,))
    assert [(t.from_sign, t.to_sign) for t in track.transitions] == [("c", "d")]
    assert track.longitude_interval_deg is None


def test_decision_0014_track_follows_a_retrograde_body_there_and_back() -> None:
    """Un astre qui recule puis repart : l'aller-retour est vu, pas seulement les extrémités."""

    def longitude(instant: float) -> float:
        return 100.0 + (instant - 1.0) ** 2 - 0.25

    instants = [step / 100.0 for step in range(201)]
    track = theme.track(longitude, calendar, instants, [longitude(i) for i in instants], NARROW, 0)
    assert track.possible_signs == ("b", "a")
    assert [(t.from_sign, t.to_sign) for t in track.transitions] == [("b", "a"), ("a", "b")]
    assert [t.tt_jd for t in track.transitions] == pytest.approx([0.5, 1.5], abs=1e-6)


def test_decision_0014_fast_angle_is_refined_and_a_jump_is_reported_not_smoothed() -> None:
    def angles_at(instant: float) -> Angles:
        ascendant = 90.0 + 40.0 * instant if instant < 0.55 else 300.0 + instant
        return Angles(wrap(ascendant), "computed", wrap(10.0 + instant), "computed")

    grid = theme.angle_grid(angles_at, [0.0, 0.5, 1.0])
    values = [angles.ascendant_deg for _, angles in grid.samples]
    steps = [abs(signed_wrap(b - a)) for a, b in pairwise(values)]  # type: ignore[operator]
    assert len(grid.discontinuities) == 1
    assert grid.discontinuities[0] == pytest.approx(0.55, abs=1e-6)
    assert sum(step > theme.MAX_ANGLE_STEP_DEG for step in steps) == 1
    track = theme.track(
        lambda t: angles_at(t).ascendant_deg,
        calendar,
        [instant for instant, _ in grid.samples],
        values,  # type: ignore[arg-type]
        NARROW,
        0,
        grid.discontinuities,
    )
    assert track.possible_signs == ("a", "b", "c", "d")
    # Le saut de « c » à « d » n'est pas présenté comme le franchissement d'une frontière.
    assert [(t.from_sign, t.to_sign) for t in track.transitions] == [("a", "b"), ("b", "c")]


@pytest.mark.donnees
def test_decision_0014_uncertain_time_gives_sets_that_contain_every_known_instant() -> None:
    """Contre-épreuve : chaque thème ponctuel pris dans l'intervalle est dans l'ensemble rendu."""
    (result,) = natal.sun_sign_chart(fictional_birth("uncertain", 3600)).scenarios
    ascendant = result.angle_tracks["ascendant"]
    assert ascendant is not None and len(ascendant.possible_signs) >= 2
    assert result.house_cusps is None
    assert result.houses_status == "varies_over_uncertain_interval"
    kinds = {(a.first, a.second, a.kind): a.status for a in result.aspects}
    seen: dict[tuple[str, str, str], int] = {}
    minutes = range(-60, 61, 5)
    for offset in minutes:
        moment = datetime(2026, 6, 10, 9, 30) + timedelta(minutes=offset)
        (point,) = natal.sun_sign_chart(
            fictional_birth(time_local=moment.time().isoformat())
        ).scenarios
        track = point.angle_tracks["ascendant"]
        assert track is not None and track.placement.sign_id in ascendant.possible_signs
        for body, wide in zip(point.bodies, result.bodies, strict=True):
            assert body.track.placement.sign_id in wide.track.possible_signs
            assert body.house in wide.possible_houses
        for aspect in point.aspects:
            key = (aspect.first, aspect.second, aspect.kind)
            assert key in kinds
            seen[key] = seen.get(key, 0) + 1
    for key, status in kinds.items():
        if status == "certain":
            assert seen[key] == len(minutes)


@pytest.mark.donnees
def test_decision_0014_several_possible_houses_leave_the_house_null() -> None:
    record = natal.as_record(natal.sun_sign_chart(fictional_birth("uncertain", 3600)))
    (scenario,) = record["scenarios"]  # type: ignore[misc]
    several = [body for body in scenario["bodies"] if len(body["possible_houses"]) > 1]
    assert several and all(body["house"] is None for body in several)
    ascendant = scenario["angles"]["ascendant"]
    assert ascendant["status"] == "possible" and ascendant["sign_id"] is None
    assert scenario["houses"] is None
    assert "probabilit" not in str(scenario["angles"])


@pytest.mark.donnees
def test_decision_0014_unknown_time_covers_the_day_for_bodies_and_gives_no_angle() -> None:
    (result,) = natal.sun_sign_chart(fictional_birth("unknown")).scenarios
    assert result.angle_tracks == {
        "ascendant": None,
        "descendant": None,
        "midheaven": None,
        "imum_coeli": None,
    }
    assert all(body.house is None and body.possible_houses == () for body in result.bodies)
    assert not {"ascendant", "midheaven"} & {a.second for a in result.aspects}
    # La Lune parcourt plus de dix degrés dans la journée : l'arc le dit.
    moon = result.bodies[1].track.longitude_interval_deg
    assert moon is not None and 10.0 < wrap(moon[1] - moon[0]) < 17.0


@pytest.mark.donnees
def test_decision_0014_motion_is_undetermined_when_it_changes_within_the_day() -> None:
    """Jour de station : ni « direct » ni « rétrograde » n'est avancé pour la journée."""
    chain = load_ephemeris()
    start = chain.instant(datetime(2026, 1, 1, 11, tzinfo=UTC)).tt_jd
    mercury = 1
    days = range(365)
    signs = [theme.longitude_speed(chain, mercury, start + day)[1] for day in days]
    station = next(day for day in days if signs[day] != signs[0]) - 1
    found = {
        natal.sun_sign_chart(
            fictional_birth(
                "unknown",
                date_local=(date(2026, 1, 1) + timedelta(days=station + shift)).isoformat(),
            )
        )
        .scenarios[0]
        .bodies[2]
        .motion
        for shift in (-1, 0, 1, 2)
    }
    assert "stationary_or_undetermined" in found


@pytest.mark.donnees
def test_decision_0014_ascendant_jumps_beyond_the_polar_circle_are_reported() -> None:
    birth = fictional_birth("uncertain", 12 * 3600, latitude_deg=70.0, longitude_deg=20.0)
    (result,) = natal.sun_sign_chart(birth).scenarios
    track = result.angle_tracks["ascendant"]
    assert track is not None and track.longitude_interval_deg is None
    # Le Milieu du Ciel, lui, tourne sans sauter : son arc reste donné.
    midheaven = result.angle_tracks["midheaven"]
    assert midheaven is not None and midheaven.longitude_interval_deg == (0.0, 360.0)
    assert len(result.theme.discontinuities_utc) == 2  # deux par jour sidéral
    assert len(track.possible_signs) >= 3


@pytest.mark.donnees
@pytest.mark.parametrize(
    ("timezone", "day", "hours"),
    [("Pacific/Kwajalein", "1969-09-30", 47), ("Pacific/Apia", "1892-07-04", 48)],
)
def test_fr_05_a_local_day_lived_twice_is_still_covered(
    timezone: str, day: str, hours: int
) -> None:
    birth = fictional_birth("unknown", timezone=timezone, date_local=day)
    (scenario,) = natal.as_record(natal.sun_sign_chart(birth))["scenarios"]  # type: ignore[misc]
    start, end = map(datetime.fromisoformat, scenario["uncertainty"]["time_interval_utc"])
    assert end - start == timedelta(hours=hours)


@pytest.mark.donnees
def test_manifest_names_the_aspect_accent_and_witness_rules() -> None:
    manifest = natal.sun_sign_chart(fictional_birth()).manifest
    assert manifest["aspect_ruleset_version"] == "b13_five_aspects_v1"
    assert manifest["dominance_ruleset_version"] == natal.ACCENTS_RULESET_ID
    assert manifest["witness_model_id"] == "witness_12x30_ecliptic_j2000_v1"


@pytest.mark.donnees
def test_decision_0014_accents_are_absent_while_a_sign_is_undetermined() -> None:
    """Un accent compté sur un signe seulement possible serait une valeur inventée."""
    found = set()
    for day in range(1, 29):
        birth = fictional_birth("unknown", date_local=f"2026-06-{day:02d}")
        (scenario,) = natal.as_record(natal.sun_sign_chart(birth))["scenarios"]  # type: ignore[misc]
        certain = all(body["status"] == "certain" for body in scenario["bodies"])
        assert (scenario["accents"] is not None) == certain
        assert scenario["accents_status"] == ("computed" if certain else "undetermined_signs")
        found.add(certain)
    assert found == {True, False}


@pytest.mark.donnees
def test_fr_08_houses_of_the_bodies_follow_the_cusps() -> None:
    (result,) = natal.sun_sign_chart(fictional_birth()).scenarios
    assert result.angles.ascendant_deg is not None
    cusps = equal_house_cusps(result.angles.ascendant_deg)
    for body in result.bodies:
        assert body.house == house_of(body.track.placement.longitude_deg, cusps)
