"""Porte G2 : dix thèmes fictifs, le moteur contre une seconde chaîne (scripts/comparer_themes.py).

Les réponses de Horizons sont archivées : la comparaison se rejoue hors ligne.
"""

from __future__ import annotations

import copy
import json
from typing import Any

import pytest

from scripts import comparer_themes as g2

THEMES: list[dict[str, Any]] = json.loads(g2.THEMES.read_text(encoding="utf-8"))["themes"]
ARCHIVE: dict[str, Any] = json.loads(g2.ARCHIVE.read_text(encoding="utf-8"))


@pytest.mark.donnees
def test_g2_ten_reference_themes_agree() -> None:
    rows = g2.compare(THEMES, ARCHIVE)
    assert len(rows) == 10
    assert [row.theme_id for row in rows if not row.agrees] == []


def test_g2_archived_instants_cover_every_theme() -> None:
    """Horizons trie les instants : chaque thème se retrouve par son jour julien, pas par son rang."""
    urls = g2.queries(THEMES)
    instants = {f"{g2.julian_day(theme['expected_utc']):.9f}" for theme in THEMES}
    for name in g2.TARGETS:
        assert set(g2.read_vectors(ARCHIVE, name, urls[name])) == instants


def test_g2_altered_or_stale_archive_is_refused() -> None:
    url = g2.queries(THEMES)["Moon"]
    altered = copy.deepcopy(ARCHIVE)
    altered["responses"]["Moon"]["text"] += " "
    with pytest.raises(g2.ComparisonError, match="empreinte"):
        g2.read_vectors(altered, "Moon", url)
    with pytest.raises(g2.ComparisonError, match="périmée"):
        g2.read_vectors(ARCHIVE, "Moon", url + "&autre=1")


def test_g2_expected_aspects_apply_the_narrow_orb_to_angles_only() -> None:
    points = {"Sun": 10.0, "Moon": 14.0, "ascendant": 194.0, "midheaven": 284.0}
    assert g2.expected_aspects(points) == {
        "Sun-conjunction-Moon",  # 4° : dans l'orbe de 6° entre objets
        "Moon-opposition-ascendant",  # exact ; Sun-opposition-ascendant, à 4°, dépasse 3°
        "Moon-square-midheaven",
    }
