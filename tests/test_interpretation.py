"""Matière de la synthèse (V2, lot 2) : transcrite mot pour mot, manques laissés vides (0017).

Le contrôle central est celui des fiches : chaque texte est une cellule entière, une ligne entière ou
une règle numérotée entière de la section du PRD que le bloc cite, sur la ligne de son propre objet,
de sa propre paire de signes ou de sa propre maison.
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path
from typing import Any

import pytest
import yaml

from api.catalogue import SIGN_LABELS
from moteur import referentiel
from moteur.boundaries import EXPECTED_ORDER
from moteur.referentiel import Entry, Interpretation, ReferentielError
from scripts.verifications.contenus import VOCABULAIRE_INTERDIT
from tests.test_referentiel import FOLDER, ROOT, Cited, cited, loaded, normalise, reseal

MATERIAL = loaded().interpretation
LISTING = (ROOT / "docs" / "referentiel" / "champs-manquants.md").read_text(encoding="utf-8")
FRENCH = {
    "Sun": "Soleil",
    "Moon": "Lune",
    "ascendant": "Ascendant",
    "Mercury": "Mercure",
    "Venus": "Vénus",
    "Mars": "Mars",
    "Jupiter": "Jupiter",
    "Saturn": "Saturne",
    "Uranus": "Uranus",
    "Neptune": "Neptune",
    "Pluto": "Pluton",
}


def rows(source: Cited, *header: str) -> list[list[str]]:
    """Lignes du tableau de la section qui porte exactement ces colonnes."""
    (found,) = [body for columns, body in source.tables if columns == list(header)]
    return found


def refused(text: str) -> bool:
    return any(pattern.search(text) for pattern, _ in VOCABULAIRE_INTERDIT)


def test_v2_functions_are_the_rows_of_the_prd() -> None:
    block = MATERIAL.point_functions
    expected = rows(
        cited(block.source), "Facteur", "Ce qu'on relit", "Ce qu'on ne doit pas conclure"
    )
    assert len(block.rows) == len(expected) == 9
    assert block.caveat in cited(block.source).lines and "jamais la personne" in block.caveat
    for row, (factor, reread, conclusion) in zip(block.rows, expected, strict=True):
        assert ", ".join(FRENCH[point] for point in row.points) == factor
        assert row.reread == reread
        # Une case vide n'est admise que si le contrôle de vocabulaire refuse ce texte.
        assert row.not_to_conclude == (None if refused(conclusion) else conclusion), factor


def test_v2_the_twelve_sign_relations_are_the_rows_of_the_prd() -> None:
    block = MATERIAL.sign_relations
    source = cited(block.source)
    expected = rows(source, "Relation", "Affinité ou relais", "Tension à explorer")
    assert len(block.rows) == len(expected) == 12
    for row, (pair, affinity, tension) in zip(block.rows, expected, strict=True):
        assert "–".join(SIGN_LABELS[sign].name for sign in row.signs) == pair
        assert (row.affinity, row.tension) == (affinity, tension)
    assert block.closing in source.lines
    (line,) = [text for text in source.lines if text.startswith(block.introduction)]
    assert block.introduction.endswith(
        f"indépendants de la distance : {', '.join(block.allowed_types)}."
    )
    reserve = line.removeprefix(block.introduction).strip()
    assert reserve and block.caveat == (None if refused(reserve) else reserve)


def test_v2_house_domains_and_aspect_meanings_are_the_rows_of_the_prd() -> None:
    """Lot 5 : les 17 textes de l'onglet « Domaines de maison et sens d'aspect », proposition C."""
    for block, prefix, suffix, header in (
        (
            MATERIAL.house_domains,
            "house",
            "domain",
            ("Clé", "Texte proposé", "Ancrage dans le PRD", "Sujet traditionnel écarté"),
        ),
        (
            MATERIAL.aspect_meanings,
            "aspect",
            "meaning",
            ("Clé", "Angle (annexe § E)", "Texte proposé"),
        ),
    ):
        (source,) = {entry.source for entry in block.values()}
        column = header.index("Texte proposé")
        expected = {row[0].strip("`"): row[column] for row in rows(cited(source), *header)}
        assert {f"{prefix}.{key}.{suffix}": entry.text for key, entry in block.items()} == expected
        assert all(entry.provenance == ("C",) for entry in block.values())


def test_v2_placements_are_the_rows_of_the_prd() -> None:
    transcribed = [item for item in MATERIAL.sign_placements.values() if item.readings]
    (block,) = transcribed
    source = cited(block.source)
    expected = rows(
        source, "Placement", "Ce qu'il explore", "Ressource", "Tension", "Exemple", "Question"
    )
    assert block.readings is not None and len(block.readings) == len(expected) == 11
    for reading, row in zip(block.readings, expected, strict=True):
        assert [
            FRENCH[reading.point],
            reading.explores,
            reading.resource,
            reading.tension,
            reading.example,
            reading.question,
        ] == row
    assert block.cusp_questions is not None
    assert list(block.cusp_questions) == [row[1] for row in rows(source, "Maison", "Question")]
    for text in (block.introduction, block.caveat, block.cusp_caveat):
        assert text in source.lines
    assert f"{block.cusp_introduction} :" in source.lines
    assert block.cases is not None
    assert [list(row) for row in block.cases.rows] == rows(source, *block.cases.columns)


def test_v2_writing_rules_are_the_ten_of_the_prd() -> None:
    entry = MATERIAL.generation_rules
    numbered = [f"{rank}. {text}" for rank, text in enumerate(entry.items or (), start=1)]
    found = [line for line in cited(entry.source).lines if re.match(r"\d+\. ", line)]
    assert numbered == found and len(numbered) == 10
    # Le § 11 est écrit pour le Serpentaire : sa portée suit les règles, et leurs formulations.
    assert entry.caveat in cited(entry.source).lines
    assert MATERIAL.wordings.caveat == entry.caveat


@pytest.mark.parametrize("name", ["grammar", "wordings"])
def test_v2_tables_are_whole(name: str) -> None:
    entry: Entry = getattr(MATERIAL, name)
    assert entry.table is not None
    assert [list(row) for row in entry.table.rows] == rows(
        cited(entry.source), *entry.table.columns
    )


def test_v2_application_order_is_the_line_of_the_prd() -> None:
    entry = MATERIAL.application_order
    steps = " ; ".join(f"{rank}. {text}" for rank, text in enumerate(entry.items or (), start=1))
    assert f"Ordre d'application, par objet : {steps}." in cited(entry.source).lines


def test_v2_missing_boxes_are_listed_never_filled() -> None:
    missing = MATERIAL.missing()
    assert len(missing["sign_placements"]) == 12
    assert missing["house_domains"] == missing["aspect_meanings"] == ()  # onglet 06, lot 5
    assert "**12 séries de lectures par signe**" in LISTING
    withheld = [row for row in MATERIAL.point_functions.rows if row.not_to_conclude is None]
    for row in withheld:
        assert f"{FRENCH[row.points[0]]}, « Ce qu'on ne doit pas conclure »" in LISTING


def test_v2_the_material_reaches_the_screen_only_through_the_verifier() -> None:
    """Lot 4 : l'API et l'interface ne lisent pas cette matière ; elles reçoivent les phrases que
    `assembly` a fait vérifier (0019)."""
    for folder, pattern in (("api", "*.py"), ("web/src", "*.ts*")):
        for path in (ROOT / folder).rglob(pattern):
            text = path.read_text(encoding="utf-8")
            for name in (
                *Interpretation.model_fields.keys() - {"schema_version"},
                ".interpretation",
            ):
                assert name not in text, (path, name)


# --- Le lecteur refuse une matière incohérente ---------------------------------------------------


def altered(tmp_path: Path, change: Any) -> Path:
    folder = tmp_path / "referentiel"
    shutil.copytree(FOLDER, folder)
    path = folder / "interpretation.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    change(data)
    path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")
    reseal(folder)
    return folder


def test_v2_loader_reads_an_untouched_copy(tmp_path: Path) -> None:
    found = referentiel.load(altered(tmp_path, lambda data: None))
    assert list(found.interpretation.sign_placements) == list(EXPECTED_ORDER)


@pytest.mark.parametrize(
    "change",
    [
        lambda data: data["point_functions"]["rows"].pop(),
        lambda data: data["sign_relations"]["rows"].append(data["sign_relations"]["rows"][0]),
        lambda data: data["sign_relations"]["rows"][0].update(signs=["Ari", "Ari"]),
        lambda data: data["sign_placements"].pop("Leo"),
        lambda data: data["sign_placements"]["Leo"].update(caveat="Texte ajouté"),
        lambda data: data["sign_placements"]["Oph"]["readings"].pop(),
        lambda data: data["sign_placements"]["Oph"].update(readings=[]),
        lambda data: data["sign_relations"].update(rows=[]),
        lambda data: data["sign_relations"].pop("caveat"),
        lambda data: data["sign_placements"]["Oph"]["cusp_questions"].pop(),
        lambda data: data["house_domains"].pop("12"),
        lambda data: data["house_domains"]["3"].pop("source"),
        lambda data: data.update(element="feu"),
    ],
    ids=[
        "objet absent",
        "relation en double",
        "relation d'un signe avec lui-même",
        "signe absent",
        "case manquante remplie à moitié",
        "lecture absente",
        "lectures vides",
        "relations vides",
        "réserve oubliée",
        "cuspide absente",
        "maison absente",
        "texte sans source",
        "clé inconnue",
    ],
)
def test_v2_loader_refuses_an_incoherent_material(tmp_path: Path, change: Any) -> None:
    with pytest.raises(ReferentielError):
        referentiel.load(altered(tmp_path, change))


def test_v2_normalised_texts_have_no_markdown_left() -> None:
    text = (FOLDER / "interpretation.yaml").read_text(encoding="utf-8")
    body = "\n".join(line for line in text.splitlines() if not line.startswith("#"))
    assert "**" not in normalise(body) and "*" not in body
