"""FR-20 — Chiron, nœud et apogée lunaires osculateurs (PRD § 6 ; annexe § E ; décision 0016).

FR-20 : « Étant donné Chiron activé sans éphéméride, quand le thème est calculé, alors son statut
est « éphéméride indisponible », sans valeur approchée. » Désactivés par défaut (annexe § E).

Naissances fictives. Aucune position du ciel n'est écrite ici.
"""

from __future__ import annotations

import math
from datetime import UTC, datetime
from itertools import pairwise
from typing import Any

import numpy as np
import pytest
from fastapi.testclient import TestClient
from scipy.optimize import brentq
from skyfield.api import load, load_file

from api.main import app
from moteur import natal
from moteur.civil_time import BirthInput, InputError
from moteur.coordinates import frame_matrix, longitude_latitude_deg, signed_wrap
from moteur.positions import (
    LUNAR_APOGEE,
    LUNAR_NODE,
    OPTIONAL_POINTS,
    data_directory,
    load_ephemeris,
    osculating_direction,
)
from moteur.theme import _turns_back, longitude_speed

BIRTH: dict[str, object] = {
    "date_local": "2026-06-10",
    "time_local": "09:30:00",
    "time_status": "known",
    "time_uncertainty_seconds": 0.0,
    "timezone": "Europe/Paris",
    "latitude_deg": 48.8566,
    "longitude_deg": 2.3522,
}
client = TestClient(app, raise_server_exceptions=False)


def record(points: tuple[str, ...] = (), **changes: object) -> Any:
    birth = BirthInput.from_record({**BIRTH, **changes})
    return natal.as_record(natal.sun_sign_chart(birth, optional_points=points))


def points_of(chart: Any) -> dict[str, Any]:
    (scenario,) = chart["scenarios"]
    return {item["point"]: item for item in scenario["optional_points"]}


# --- Directions osculatrices : géométrie, sans éphéméride --------------------------------------


@pytest.mark.parametrize("node_deg", [0.0, 77.0, 180.0, 300.0])
def test_fr_20_node_and_apogee_of_a_synthetic_orbit(node_deg: float) -> None:
    """Orbite képlérienne fabriquée : nœud, inclinaison et périgée connus d'avance."""
    gm, semi_latus, eccentricity = 400_000.0, 380_000.0, 0.05
    inclination, perigee, anomaly = math.radians(5.0), math.radians(40.0), math.radians(110.0)
    node = math.radians(node_deg)

    def turn(vector: list[float]) -> Any:
        c, s = math.cos(perigee), math.sin(perigee)
        in_plane = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
        c, s = math.cos(inclination), math.sin(inclination)
        tilt = np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
        c, s = math.cos(node), math.sin(node)
        return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]) @ tilt @ in_plane @ np.array(vector)

    radius = semi_latus / (1.0 + eccentricity * math.cos(anomaly))
    speed = math.sqrt(gm / semi_latus)
    position = turn([radius * math.cos(anomaly), radius * math.sin(anomaly), 0.0])
    velocity = turn([-speed * math.sin(anomaly), speed * (eccentricity + math.cos(anomaly)), 0.0])

    x, y, z = osculating_direction(LUNAR_NODE, position, velocity, gm)
    assert z == 0.0
    assert abs(signed_wrap(math.degrees(math.atan2(y, x)) - node_deg)) < 1e-9

    found = osculating_direction(LUNAR_APOGEE, position, velocity, gm)
    expected = turn([-1.0, 0.0, 0.0])
    assert found / np.linalg.norm(found) == pytest.approx(expected, abs=1e-12)


# --- Thème --------------------------------------------------------------------------------------


@pytest.mark.donnees
def test_fr_20_points_are_off_by_default() -> None:
    assert points_of(record()) == {}


@pytest.mark.donnees
def test_fr_20_chiron_without_ephemeris_says_so_and_gives_no_value() -> None:
    chart = record(("Chiron",))
    assert points_of(chart) == {
        "Chiron": {"point": "Chiron", "status": "ephemeris_unavailable", "position": None}
    }


@pytest.mark.donnees
@pytest.mark.parametrize(
    "changes",
    [
        {},
        {"time_status": "uncertain", "time_uncertainty_seconds": 1800.0},
        {"time_status": "unknown", "time_local": None},
    ],
    ids=["connue", "incertaine", "inconnue"],
)
def test_fr_20_an_active_point_changes_nothing_else(changes: dict[str, object]) -> None:
    """Ni les dix objets, ni les angles, ni les aspects, ni les accents, ni l'empreinte de saisie."""
    before, after = record(**changes), record(OPTIONAL_POINTS, **changes)
    (without,), (with_points,) = before["scenarios"], after["scenarios"]
    assert {**with_points, "optional_points": []} == without
    assert before["manifest"]["chart_input_hash"] == after["manifest"]["chart_input_hash"]


@pytest.mark.donnees
def test_fr_20_node_and_apogee_are_named_by_their_definition() -> None:
    found = points_of(record(("LunarApogee", "LunarNode")))
    assert list(found) == ["LunarNode", "LunarApogee"]  # ordre fixe, quel que soit celui reçu
    node, apogee = (found[name]["position"] for name in found)
    assert node["body_identifier"] == "lunar_ascending_node_osculating_relative_to_B"
    assert apogee["body_identifier"] == "lunar_apogee_osculating_two_body"
    assert {node["target_kind"], apogee["target_kind"]} == {"osculating_direction"}
    assert node["latitude_deg"] == 0.0
    assert abs(apogee["latitude_deg"]) < 6.0
    assert node["sign_id"] and node["house"] and node["witness"]["sign_id"]


@pytest.mark.donnees
def test_fr_20_moon_crosses_the_circle_at_its_node() -> None:
    """Contrôle physique : quand la latitude de la Lune s'annule en montant, elle est à son nœud.

    Lune géométrique, comme le nœud, lue directement dans l'éphéméride. (La Lune astrométrique du
    thème en est à une vingtaine de secondes d'arc : la Terre avance pendant le trajet de la lumière.)
    """
    kernel = load_file(str(data_directory() / "de440s.bsp"))
    timescale = load.timescale(builtin=True)

    def moon(day: float) -> tuple[float, float]:
        vector = (kernel["moon"] - kernel["earth"]).at(timescale.tt_jd(day)).xyz.au
        longitude, latitude = longitude_latitude_deg(frame_matrix() @ vector)
        assert longitude is not None
        return longitude, latitude

    days = [2451545.0 + step / 4.0 for step in range(120)]
    low, high = next((a, b) for a, b in pairwise(days) if moon(a)[1] < 0.0 <= moon(b)[1])
    crossing = float(brentq(lambda day: moon(day)[1], low, high, xtol=1e-9))
    node = load_ephemeris().body_longitude_latitude(LUNAR_NODE, crossing)[0]
    assert abs(signed_wrap(moon(crossing)[0] - node)) < 0.001 / 3600.0


@pytest.mark.donnees
def test_fr_20_unknown_time_gives_the_arc_and_no_house() -> None:
    chart = record(("LunarApogee",), time_status="unknown", time_local=None)
    apogee = points_of(chart)["LunarApogee"]["position"]
    assert apogee["house"] is None and apogee["possible_houses"] == []
    assert apogee["longitude_interval_deg"] is not None


@pytest.mark.donnees
def test_fr_20_a_node_that_moves_forward_for_a_few_hours_is_not_called_retrograde() -> None:
    """14 juillet 2005 à Bogota : ni midi ni les bords de la journée ne montrent cette avance."""
    chart = record(
        ("LunarNode",),
        date_local="2005-07-14",
        timezone="America/Bogota",
        time_status="unknown",
        time_local=None,
    )
    node = points_of(chart)["LunarNode"]["position"]
    assert node["speed_deg_per_day"] < 0.0
    assert node["motion"] == "stationary_or_undetermined"
    ephemeris = load_ephemeris()
    for day in (14, 15):  # minuit à Bogota : 5 h UTC
        edge = ephemeris.instant(datetime(2005, 7, day, 5, tzinfo=UTC)).tt_jd
        assert longitude_speed(ephemeris, LUNAR_NODE, edge)[1] == "retrograde"


@pytest.mark.donnees
def test_fr_20_the_turn_back_check_leaves_steady_bodies_alone() -> None:
    chart = record(OPTIONAL_POINTS, time_status="unknown", time_local=None)
    motions = {b["body"]: b["motion"] for b in chart["scenarios"][0]["bodies"]}
    assert (motions["Sun"], motions["Moon"]) == ("direct", "direct")


@pytest.mark.parametrize(
    ("values", "expected"),
    [
        ([10.0], False),
        ([10.0, 10.1, 10.2], False),
        ([359.9, 0.0, 0.1], False),
        ([0.1, 359.9, 359.8], False),
        ([10.0, 10.1, 10.0], True),
        ([359.9, 0.1, 359.9], True),
        ([10.0, 10.1, 10.1 - 1e-8, 10.2], False),  # bruit sous le seuil
    ],
)
def test_fr_20_turning_back_is_told_from_noise_and_from_crossing_zero(
    values: list[float], expected: bool
) -> None:
    assert _turns_back(values) is expected


def test_fr_20_an_unknown_osculating_point_is_refused() -> None:
    vector = np.array([[1.0], [0.0], [0.0]])
    with pytest.raises(ValueError, match="point osculateur inconnu"):
        osculating_direction("Lilith", vector, vector, 1.0)


@pytest.mark.donnees
def test_fr_20_the_lunar_state_is_declared_only_for_lunar_points() -> None:
    assert "lunar_points_state" in record(("LunarNode",))["manifest"]
    assert "lunar_points_state" not in record(("Chiron",))["manifest"]


@pytest.mark.donnees
def test_fr_20_the_apogee_carries_its_indeterminacy_in_its_status() -> None:
    found = points_of(record(("LunarNode", "LunarApogee")))
    assert found["LunarNode"]["status"] == "computed"
    assert found["LunarApogee"]["status"] == "computed_ill_conditioned"


@pytest.mark.donnees
def test_fr_20_manifest_names_points_constant_and_open_threshold() -> None:
    assert record()["manifest"]["optional_points"] == []
    assert "lunar_two_body_gm_km3_s2" not in record()["manifest"]
    manifest = record(("LunarApogee",))["manifest"]
    assert manifest["optional_points"] == ["LunarApogee"]
    assert manifest["lunar_points_state"] == "geometric_simultaneous"
    assert manifest["lunar_two_body_gm_km3_s2"] > 0.0
    assert manifest["lunar_two_body_gm_source"] == "JPL gm_Horizons.pck, via Skyfield"
    # Annexe § E : direction mal conditionnée. Seuil à fixer avec l'expert : absent, pas inventé.
    assert manifest["lunar_apogee_indeterminacy_threshold"] is None


def test_fr_20_unknown_point_is_refused_by_the_engine() -> None:
    with pytest.raises(InputError):
        record(("Lilith",))


# --- API ------------------------------------------------------------------------------------------


@pytest.mark.donnees
def test_fr_20_api_serves_the_requested_points() -> None:
    response = client.post(
        "/api/sun-sign", json={**BIRTH, "optional_points": ["Chiron", "LunarNode"]}
    )
    assert response.status_code == 200
    body = response.json()
    assert [item["status"] for item in points_of(body).values()] == [
        "ephemeris_unavailable",
        "computed",
    ]
    assert body["manifest"]["optional_points"] == ["Chiron", "LunarNode"]
    assert body["data_status"] == "candidate"


def test_fr_20_api_refuses_an_unknown_point_without_repeating_it() -> None:
    response = client.post("/api/sun-sign", json={**BIRTH, "optional_points": ["Lilith"]})
    assert response.status_code == 422
    assert "Lilith" not in response.text
    assert response.json()["error"]["fields"] == ["optional_points"]
