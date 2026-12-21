"""FR-20 : nœud et apogée osculateurs, le moteur contre JPL Horizons (scripts/comparer_points.py).

La réponse de Horizons est archivée : la comparaison se rejoue hors ligne.
"""

from __future__ import annotations

import copy
import json
import math
from typing import Any

import pytest

from scripts import comparer_points as points
from scripts import comparer_themes as g2

THEMES: list[dict[str, Any]] = json.loads(g2.THEMES.read_text(encoding="utf-8"))["themes"]
ARCHIVE: dict[str, Any] = json.loads(points.ARCHIVE.read_text(encoding="utf-8"))


@pytest.mark.donnees
def test_fr_20_node_and_apogee_agree_with_horizons() -> None:
    gaps = points.compare(THEMES, ARCHIVE)
    assert len(gaps) == 10
    for theme_id, gap in gaps.items():
        assert set(gap) == {"LunarNode", "LunarApogee"}
        assert max(gap.values()) <= points.TOLERANCE_DEG, theme_id


@pytest.mark.donnees
def test_fr_20_an_altered_archive_is_refused() -> None:
    altered = copy.deepcopy(ARCHIVE)
    response = altered["responses"][points.KEY]
    response["text"] += " "
    with pytest.raises(g2.ComparisonError, match="empreinte"):
        points.compare(THEMES, altered)


def test_fr_20_node_and_apogee_from_known_elements() -> None:
    """Orbite inclinée, nœud pris dans l'équateur ICRF au point vernal : nœud B à 0° ou 180°."""
    # Inclinaison plus grande que l'obliquité : l'orbite monte aussi sur l'écliptique en 0°.
    node, apogee = points.node_and_apogee(math.radians(40.0), 0.0, 0.0)
    assert g2.difference(node, 0.0) < 1e-3  # au biais de repère près
    assert g2.difference(apogee, 180.0) < 1e-3
