"""Confronte dix thèmes de référence fictifs à une seconde chaîne de calcul (porte G2).

Usage :
    uv run python scripts/comparer_themes.py               rejoue hors ligne les réponses archivées
    uv run python scripts/comparer_themes.py --interroger  interroge JPL Horizons, archive, compare
    uv run python scripts/comparer_themes.py --tableau     ajoute le tableau au format Markdown

Seconde chaîne, écrite ici sans appeler `moteur.positions`, `moteur.theme` ni `moteur.angles` :

1. **Positions** : vecteurs astrométriques géocentriques de Horizons (DE441), demandés à l'instant
   UTC lui-même ; l'échelle de temps est donc contrôlée avec la position.
2. **Rotation terrestre** : temps sidéral local apparent de Horizons, au lieu de la naissance.
3. **Ascendant et Milieu du Ciel** : ce temps sidéral, la précession IAU 2006 (Capitaine et al.
   2003) et les quatre termes principaux de la nutation, sans Skyfield.
4. **Signes, maisons, aspects** : recomptés à partir de ces longitudes, par des règles réécrites.

Ce que ce contrôle n'établit pas : la position des 13 frontières (porte G1). Les deux chaînes lisent
le même `generes/frontieres.csv`.

Aucune donnée personnelle ne part vers Horizons : instants et lieux sont fictifs.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys
import tempfile
import urllib.parse
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

# Décision 0007 : `moteur` n'est pas installé ; un script lancé par son chemin ajoute la racine.
RACINE = Path(__file__).resolve().parents[1]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

import numpy as np
from numpy.typing import NDArray

from moteur import natal
from moteur.civil_time import BirthInput
from scripts.telecharger import ErreurRegistre, ErreurTelechargement, recuperer_https

THEMES = RACINE / "tests" / "fixtures" / "births" / "g2-themes.json"
ARCHIVE = RACINE / "tests" / "fixtures" / "horizons" / "themes-g2.json"
FRONTIERES = RACINE / "generes" / "frontieres.csv"
API = "https://ssd.jpl.nasa.gov/api/horizons.api"

# Tolérances déclarées avant le calcul.
# Positions : même seuil que pour la porte G1 (scripts/comparer_horizons.py).
BODY_TOLERANCE_DEG = 1e-6
# Angles : la nutation réduite à quatre termes vaut 0,5″ près, UT1 quelques centièmes de seconde ;
# loin de l'équateur, l'Ascendant multiplie ces écarts par cinq environ. 0,005° (18″) les couvre.
ANGLE_TOLERANCE_DEG = 0.005

TARGETS = {
    "Sun": ("10", "Sun (10)"),
    "Moon": ("301", "Moon (301)"),
    "Mercury": ("1", "Mercury Barycenter"),
    "Venus": ("2", "Venus Barycenter"),
    "Mars": ("4", "Mars Barycenter"),
    "Jupiter": ("5", "Jupiter Barycenter"),
    "Saturn": ("6", "Saturn Barycenter"),
    "Uranus": ("7", "Uranus Barycenter"),
    "Neptune": ("8", "Neptune Barycenter"),
    "Pluto": ("9", "Pluto Barycenter"),
}
# Règles de l'annexe § E, réécrites : angle exact, orbe entre objets ; 3° avec un angle.
ASPECTS = {
    "conjunction": (0, 6),
    "sextile": (60, 4),
    "square": (90, 5),
    "trine": (120, 5),
    "opposition": (180, 6),
}
ARCSEC = math.pi / 180.0 / 3600.0
OBLIQUITY_J2000 = 84381.406 * ARCSEC
Vector = NDArray[np.float64]


class ComparisonError(Exception):
    """La comparaison ne peut pas être menée : réponse inattendue, archive absente ou périmée."""


@dataclass(frozen=True)
class Row:
    """Un thème : écarts et concordances entre le moteur et la seconde chaîne."""

    theme_id: str
    utc_matches: bool
    worst_body: str
    body_difference_deg: float
    ascendant_difference_deg: float
    midheaven_difference_deg: float
    signs: int  # sur 12 : dix objets, Ascendant, Milieu du Ciel
    houses: int  # sur 10
    aspects_expected: frozenset[str]
    aspects_found: frozenset[str]

    @property
    def agrees(self) -> bool:
        return (
            self.utc_matches
            and self.body_difference_deg <= BODY_TOLERANCE_DEG
            and self.ascendant_difference_deg <= ANGLE_TOLERANCE_DEG
            and self.midheaven_difference_deg <= ANGLE_TOLERANCE_DEG
            and self.signs == 12
            and self.houses == 10
            and self.aspects_expected == self.aspects_found
        )


# --- Seconde chaîne ---------------------------------------------------------------------------


def julian_day(iso: str) -> float:
    """Jour julien d'un instant UTC (2 451 545,0 = 1er janvier 2000 à midi)."""
    seconds = (datetime.fromisoformat(iso) - datetime(2000, 1, 1, 12, tzinfo=UTC)).total_seconds()
    return 2451545.0 + seconds / 86400.0


def rotation_z(angle: float) -> Vector:
    c, s = math.cos(angle), math.sin(angle)
    return np.array([[c, s, 0.0], [-s, c, 0.0], [0.0, 0.0, 1.0]])


def rotation_x(angle: float) -> Vector:
    c, s = math.cos(angle), math.sin(angle)
    return np.array([[1.0, 0.0, 0.0], [0.0, c, s], [0.0, -s, c]])


def rotation_y(angle: float) -> Vector:
    c, s = math.cos(angle), math.sin(angle)
    return np.array([[c, 0.0, -s], [0.0, 1.0, 0.0], [s, 0.0, c]])


def true_equator_from_j2000(jd: float) -> Vector:
    """Précession IAU 2006 (angles équatoriaux), puis nutation réduite à ses quatre grands termes."""
    t = (jd - 2451545.0) / 36525.0
    zeta = (2.650545 + t * (2306.083227 + t * (0.2988499 + t * 0.01801828))) * ARCSEC
    z = (-2.650545 + t * (2306.077181 + t * (1.0927348 + t * 0.01826837))) * ARCSEC
    theta = t * (2004.191903 - t * (0.4294934 + t * 0.04182264)) * ARCSEC
    precession = rotation_z(-z) @ rotation_y(theta) @ rotation_z(-zeta)
    node = math.radians(125.04452 - 1934.136261 * t)
    sun = math.radians(280.4665 + 36000.7698 * t)
    moon = math.radians(218.3165 + 481267.8813 * t)
    d_psi = (
        -17.20 * math.sin(node)
        - 1.32 * math.sin(2 * sun)
        - 0.23 * math.sin(2 * moon)
        + 0.21 * math.sin(2 * node)
    ) * ARCSEC
    d_epsilon = (
        9.20 * math.cos(node)
        + 0.57 * math.cos(2 * sun)
        + 0.10 * math.cos(2 * moon)
        - 0.09 * math.cos(2 * node)
    ) * ARCSEC
    epsilon = (84381.406 - 46.836769 * t) * ARCSEC
    nutation = rotation_x(-epsilon - d_epsilon) @ rotation_z(-d_psi) @ rotation_x(epsilon)
    result: Vector = nutation @ precession
    return result


def angles(jd: float, sidereal_hours: float, latitude_deg: float) -> tuple[float, float]:
    """Ascendant et Milieu du Ciel sur l'écliptique J2000, depuis le temps sidéral local."""
    turn, phi = math.radians(15.0 * sidereal_hours), math.radians(latitude_deg)
    to_ecliptic = rotation_x(OBLIQUITY_J2000) @ true_equator_from_j2000(jd).T
    zenith = to_ecliptic @ np.array(
        [math.cos(phi) * math.cos(turn), math.cos(phi) * math.sin(turn), math.sin(phi)]
    )
    east = to_ecliptic @ np.array([-math.sin(turn), math.cos(turn), 0.0])
    south = to_ecliptic @ np.array([math.cos(turn), math.sin(turn), 0.0])

    def on_circle(normal: Vector, side: Vector) -> float:
        # (cos λ, sin λ, 0) · normale = 0 : deux solutions opposées, on garde celle du bon côté.
        longitude = math.atan2(-normal[0], normal[1])
        if math.cos(longitude) * side[0] + math.sin(longitude) * side[1] < 0.0:
            longitude += math.pi
        return math.degrees(longitude) % 360.0

    return on_circle(zenith, east), on_circle(east, south)


def ecliptic_longitude(icrf: Vector) -> float:
    """Longitude J2000 d'un vecteur ICRF : biais de repère (IERS 2003), puis obliquité."""
    xi, eta, d_alpha = -0.016617 * ARCSEC, -0.0068192 * ARCSEC, -0.0146 * ARCSEC
    bias = rotation_x(-eta) @ rotation_y(xi) @ rotation_z(d_alpha)
    x, y, _ = rotation_x(OBLIQUITY_J2000) @ bias @ icrf
    return math.degrees(math.atan2(y, x)) % 360.0


def difference(first: float, second: float) -> float:
    return abs((first - second + 180.0) % 360.0 - 180.0)


def read_boundaries(path: Path) -> list[tuple[str, float]]:
    with path.open(encoding="utf-8", newline="") as stream:
        return [(row["sign_id"], float(row["start_deg"])) for row in csv.DictReader(stream)]


def sign_of(longitude: float, boundaries: Sequence[tuple[str, float]]) -> str:
    """Dernière frontière dépassée ; avant la première, le signe qui franchit 0°."""
    passed = [sign_id for sign_id, start in boundaries if start <= longitude]
    return passed[-1] if passed else boundaries[-1][0]


def expected_aspects(points: dict[str, float]) -> frozenset[str]:
    names = list(points)
    found = set()
    for rank, first in enumerate(names):
        for second in names[rank + 1 :]:
            corners = [name for name in (first, second) if name in ("ascendant", "midheaven")]
            if len(corners) == 2:
                continue
            separation = difference(points[first], points[second])
            for kind, (exact, orb) in ASPECTS.items():
                if abs(separation - exact) <= (3 if corners else orb):
                    found.add(f"{first}-{kind}-{second}")
    return frozenset(found)


# --- Horizons ---------------------------------------------------------------------------------


def _url(parameters: dict[str, str]) -> str:
    common = {"OBJ_DATA": "NO", "CSV_FORMAT": "YES", "TLIST_TYPE": "JD", "TIME_TYPE": "UT"}
    quoted = {name: f"'{value}'" for name, value in {**common, **parameters}.items()}
    return API + "?" + urllib.parse.urlencode({"format": "text", **quoted})


def queries(themes: Sequence[dict[str, Any]]) -> dict[str, str]:
    """Une requête par objet (les dix instants), une par lieu (le temps sidéral)."""
    instants = " ".join(f"{julian_day(theme['expected_utc']):.9f}" for theme in themes)
    urls = {
        name: _url(
            {
                "COMMAND": command,
                "EPHEM_TYPE": "VECTORS",
                "CENTER": "500@399",
                "REF_PLANE": "FRAME",
                "REF_SYSTEM": "ICRF",
                "VEC_CORR": "LT",
                "VEC_TABLE": "1",
                "OUT_UNITS": "AU-D",
                "VEC_LABELS": "NO",
                "TLIST": instants,
            }
        )
        for name, (command, _) in TARGETS.items()
    }
    for theme in themes:
        birth = theme["birth"]
        urls[theme["id"]] = _url(
            {
                "COMMAND": "10",
                "EPHEM_TYPE": "OBSERVER",
                "CENTER": "coord@399",
                "COORD_TYPE": "GEODETIC",
                "SITE_COORD": f"{birth['longitude_deg']},{birth['latitude_deg']},0",
                "QUANTITIES": "7",
                "ANG_FORMAT": "DEG",  # heures décimales
                "EXTRA_PREC": "YES",
                "TLIST": f"{julian_day(theme['expected_utc']):.9f}",
            }
        )
    return urls


def interrogate(themes: Sequence[dict[str, Any]], archive: Path) -> None:
    """Interroge Horizons, une requête après l'autre, et garde les réponses brutes."""
    responses = {}
    with tempfile.TemporaryDirectory() as folder:
        for key, url in queries(themes).items():
            target = Path(folder) / f"{key}.txt"
            recuperer_https(url, target)
            text = target.read_text(encoding="utf-8")
            responses[key] = {
                "url": url,
                "sha256": hashlib.sha256(text.encode()).hexdigest(),
                "text": text,
            }
    record = {
        "retrieved_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "synthetic": True,
        "responses": responses,
    }
    archive.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _lines(archive: dict[str, Any], key: str, url: str, headers: Sequence[str]) -> list[list[str]]:
    """Lignes de la table d'une réponse, après contrôle de la requête, de l'empreinte, des en-têtes."""
    response = archive["responses"].get(key)
    if response is None or response["url"] != url:
        raise ComparisonError(f"{key} : réponse archivée absente ou périmée, lance --interroger")
    text = response["text"]
    if hashlib.sha256(text.encode()).hexdigest() != response["sha256"]:
        raise ComparisonError(f"{key} : empreinte différente de celle de l'archive")
    for header in headers:
        if header not in text:
            raise ComparisonError(f"{key} : réponse inattendue, « {header} » absent")
    if "$$SOE" not in text or "$$EOE" not in text:
        raise ComparisonError(f"{key} : réponse de Horizons sans table")
    body = text.split("$$SOE", 1)[1].split("$$EOE", 1)[0]
    return [[field.strip() for field in line.split(",")] for line in body.strip().splitlines()]


def read_vectors(archive: dict[str, Any], name: str, url: str) -> dict[str, Vector]:
    """Vecteurs d'un objet, par jour julien : Horizons rend les instants triés, pas dans l'ordre reçu."""
    headers = (
        f"Target body name: {TARGETS[name][1]}",
        "Center body name: Earth (399)",
        "Output type     : LT CORRECTED cartesian states",
        "Reference frame : ICRF",
        "JDUT",
    )
    rows = _lines(archive, name, url, headers)
    return {row[0]: np.array([float(value) for value in row[2:5]]) for row in rows}


def read_sidereal_time(archive: dict[str, Any], theme_id: str, url: str) -> float:
    rows = _lines(archive, theme_id, url, ("L_Ap_Sid_Time", "(user defined site below)"))
    return float(rows[0][3])


# --- Comparaison ------------------------------------------------------------------------------


def compare(themes: Sequence[dict[str, Any]], archive: dict[str, Any]) -> list[Row]:
    boundaries = read_boundaries(FRONTIERES)
    urls = queries(themes)
    vectors = {name: read_vectors(archive, name, urls[name]) for name in TARGETS}
    rows = []
    for theme in themes:
        birth = theme["birth"]
        instant = f"{julian_day(theme['expected_utc']):.9f}"
        points = {name: ecliptic_longitude(vectors[name][instant]) for name in TARGETS}
        ascendant, midheaven = angles(
            julian_day(theme["expected_utc"]),
            read_sidereal_time(archive, theme["id"], urls[theme["id"]]),
            birth["latitude_deg"],
        )
        points |= {"ascendant": ascendant, "midheaven": midheaven}

        record: Any = natal.as_record(natal.sun_sign_chart(BirthInput.from_record(birth)))
        (engine,) = record["scenarios"]
        blocks = {body["body"]: body for body in engine["bodies"]}
        blocks |= {name: engine["angles"][name] for name in ("ascendant", "midheaven")}
        gaps = {name: difference(points[name], blocks[name]["longitude_deg"]) for name in points}
        worst = max(TARGETS, key=lambda name: gaps[name])
        rows.append(
            Row(
                theme_id=theme["id"],
                utc_matches=datetime.fromisoformat(engine["instant_utc"])
                == datetime.fromisoformat(theme["expected_utc"]),
                worst_body=worst,
                body_difference_deg=gaps[worst],
                ascendant_difference_deg=gaps["ascendant"],
                midheaven_difference_deg=gaps["midheaven"],
                signs=sum(
                    sign_of(longitude, boundaries) == blocks[name]["sign_id"]
                    for name, longitude in points.items()
                ),
                houses=sum(
                    int(((points[name] - ascendant) % 360.0) // 30.0) + 1 == blocks[name]["house"]
                    for name in TARGETS
                ),
                aspects_expected=expected_aspects(points),
                aspects_found=frozenset(aspect["aspect_id"] for aspect in engine["aspects"]),
            )
        )
    return rows


def markdown_table(rows: Sequence[Row]) -> str:
    lines = [
        (
            "| Thème | Instant UTC | Écart maximal des objets (°) | Ascendant (°) "
            "| Milieu du Ciel (°) | Signes | Maisons | Aspects | Verdict |"
        ),
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    lines += [
        f"| {row.theme_id} | {'concordant' if row.utc_matches else 'différent'} "
        f"| {row.body_difference_deg:.1e} ({row.worst_body}) | {row.ascendant_difference_deg:.1e} "
        f"| {row.midheaven_difference_deg:.1e} | {row.signs} / 12 | {row.houses} / 10 "
        f"| {len(row.aspects_expected & row.aspects_found)} / "
        f"{len(row.aspects_expected | row.aspects_found)} "
        f"| {'concordant' if row.agrees else 'écart'} |"
        for row in rows
    ]
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None, *, archive: Path = ARCHIVE) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--interroger", action="store_true", help="interroger Horizons et archiver")
    parser.add_argument("--tableau", action="store_true", help="afficher le tableau en Markdown")
    options = parser.parse_args(argv)
    themes = json.loads(THEMES.read_text(encoding="utf-8"))["themes"]
    try:
        if options.interroger:
            interrogate(themes, archive)
        if not archive.is_file():
            raise ComparisonError(f"{archive} absent : lance avec --interroger")
        rows = compare(themes, json.loads(archive.read_text(encoding="utf-8")))
    except (ComparisonError, ErreurTelechargement, ErreurRegistre) as error:
        print(f"  ✘ {error}", file=sys.stderr)
        return 1
    if options.tableau:
        print(markdown_table(rows))
    agreeing = sum(row.agrees for row in rows)
    for row in rows:
        for aspect in sorted(row.aspects_expected ^ row.aspects_found):
            side = "seconde chaîne" if aspect in row.aspects_expected else "moteur"
            print(f"  {row.theme_id} : {aspect} vu par la seule chaîne « {side} »")
    print(
        f"  Thèmes concordants : {agreeing} / {len(rows)} (tolérances : objets "
        f"{BODY_TOLERANCE_DEG}°, angles {ANGLE_TOLERANCE_DEG}°)"
    )
    return 0 if agreeing == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
