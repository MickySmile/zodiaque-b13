"""Confronte le nœud et l'apogée lunaires osculateurs à JPL Horizons (FR-20, décision 0016).

Usage :
    uv run python scripts/comparer_points.py               rejoue hors ligne la réponse archivée
    uv run python scripts/comparer_points.py --interroger  interroge JPL Horizons, archive, compare

Seconde chaîne : les éléments osculateurs que Horizons calcule lui-même (inclinaison, nœud,
argument du périgée ; DE441, centre de la Terre), demandés dans le plan équatorial ICRF. Le plan de
l'orbite et la direction du périgée en sont tirés, puis ramenés à l'écliptique J2000 par la rotation
de `scripts/comparer_themes.py`, sans passer par `moteur`.

Horizons n'accepte ici que des instants TDB : ils viennent de l'échelle de temps du moteur (TT, à
moins de 2 ms du TDB). La conversion depuis l'UTC est contrôlée à part, par la porte G2.

Aucune donnée personnelle ne part vers Horizons : ce sont les dix instants fictifs de la porte G2.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import tempfile
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

# Décision 0007 : `moteur` n'est pas installé ; un script lancé par son chemin ajoute la racine.
RACINE = Path(__file__).resolve().parents[1]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

import numpy as np

from moteur import natal
from moteur.civil_time import BirthInput
from moteur.positions import load_ephemeris
from scripts import comparer_themes as g2
from scripts.telecharger import ErreurRegistre, ErreurTelechargement, recuperer_https

ARCHIVE = RACINE / "tests" / "fixtures" / "horizons" / "points-lunaires.json"
KEY = "elements"
# Déclarée avant le calcul : un mètre d'écart entre DE440s et DE441 suffit à déplacer l'apogée
# de quelques millionièmes de degré, l'excentricité étant faible.
TOLERANCE_DEG = 1e-5


def instant(theme: dict[str, Any]) -> str:
    """Jour julien de l'instant du thème, échelle des éphémérides."""
    return f"{load_ephemeris().instant(datetime.fromisoformat(theme['expected_utc'])).tt_jd:.9f}"


def query(themes: Sequence[dict[str, Any]]) -> str:
    return g2._url(
        {
            "COMMAND": "301",
            "EPHEM_TYPE": "ELEMENTS",
            "CENTER": "500@399",
            "REF_PLANE": "FRAME",
            "REF_SYSTEM": "ICRF",
            "OUT_UNITS": "KM-S",
            "ELM_LABELS": "NO",
            "TIME_TYPE": "TDB",
            "TLIST": " ".join(instant(theme) for theme in themes),
        }
    )


def interrogate(themes: Sequence[dict[str, Any]], archive: Path) -> None:
    url = query(themes)
    with tempfile.TemporaryDirectory() as folder:
        target = Path(folder) / "elements.txt"
        recuperer_https(url, target)
        text = target.read_text(encoding="utf-8")
    response = {"url": url, "sha256": hashlib.sha256(text.encode()).hexdigest(), "text": text}
    record = {
        "retrieved_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "synthetic": True,
        "responses": {KEY: response},
    }
    archive.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def node_and_apogee(inclination: float, node: float, perigee: float) -> tuple[float, float]:
    """Longitudes B du nœud et de l'apogée, depuis des éléments rapportés à l'équateur ICRF."""
    # Du plan de l'orbite (axe x vers le périgée, axe z normal) vers l'ICRF.
    to_icrf = g2.rotation_z(-node) @ g2.rotation_x(-inclination) @ g2.rotation_z(-perigee)
    normal = to_icrf @ np.array([0.0, 0.0, 1.0])
    apogee = to_icrf @ np.array([-1.0, 0.0, 0.0])
    # Le nœud est à 90° en avant de la projection de la normale sur le cercle.
    return (g2.ecliptic_longitude(normal) + 90.0) % 360.0, g2.ecliptic_longitude(apogee)


def compare(
    themes: Sequence[dict[str, Any]], archive: dict[str, Any]
) -> dict[str, dict[str, float]]:
    """Écart en degrés, par thème, puis par point."""
    headers = (
        "Target body name: Moon (301)",
        "Center body name: Earth (399)",
        "Reference frame : ICRF",
        "JDTDB",
        "GEOMETRIC osculating elements",
    )
    rows = {row[0]: row for row in g2._lines(archive, KEY, query(themes), headers)}
    gaps: dict[str, dict[str, float]] = {}
    for theme in themes:
        row = rows[instant(theme)]
        # Colonnes de Horizons : date, calendrier, EC, QR, IN, OM, W…
        expected = node_and_apogee(*(math.radians(float(value)) for value in row[4:7]))
        birth = BirthInput.from_record(theme["birth"])
        names = ("LunarNode", "LunarApogee")
        record: Any = natal.as_record(natal.sun_sign_chart(birth, optional_points=names))
        (scenario,) = record["scenarios"]
        gaps[theme["id"]] = {
            point["point"]: g2.difference(point["position"]["longitude_deg"], longitude)
            for point, longitude in zip(scenario["optional_points"], expected, strict=True)
        }
    return gaps


def main(argv: Sequence[str] | None = None, *, archive: Path = ARCHIVE) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--interroger", action="store_true", help="interroger Horizons et archiver")
    options = parser.parse_args(argv)
    themes = json.loads(g2.THEMES.read_text(encoding="utf-8"))["themes"]
    try:
        if options.interroger:
            interrogate(themes, archive)
        if not archive.is_file():
            raise g2.ComparisonError(f"{archive} absent : lance avec --interroger")
        gaps = compare(themes, json.loads(archive.read_text(encoding="utf-8")))
    except (g2.ComparisonError, ErreurTelechargement, ErreurRegistre) as error:
        print(f"  ✘ {error}", file=sys.stderr)
        return 1
    worst = {name: max(gap[name] for gap in gaps.values()) for name in ("LunarNode", "LunarApogee")}
    for name, value in worst.items():
        print(f"  {name} : écart maximal {value:.1e}° sur {len(gaps)} instants")
    print(f"  Tolérance : {TOLERANCE_DEG}°")
    return 0 if max(worst.values()) <= TOLERANCE_DEG else 1


if __name__ == "__main__":
    sys.exit(main())
