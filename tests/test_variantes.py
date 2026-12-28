"""FR-19 — variantes relues des textes du portrait (V2, lot 5 ; décision 0022, option C).

Critère du lot 5 : chaque variante est retrouvée mot pour mot dans le PRD ; les mutations et
« Mercure entre en Serpentaire » restent bloquants avec les variantes ; 100 % des phrases sont
reliées ; une même saisie donne toujours le même texte. Le choix d'une forme est tiré de
l'empreinte de la saisie et de la clé du texte.
"""

from __future__ import annotations

import shutil
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

import pytest
import yaml

from moteur import assembly, natal, referentiel
from moteur.aspects import ASPECT_KINDS
from moteur.civil_time import BirthInput
from moteur.coordinates import wrap
from moteur.referentiel import Referentiel, ReferentielError
from moteur.verifier import ASPECTS, POINTS, ROMAN, Passage, verify
from scripts.verifications.contenus import VOCABULAIRE_INTERDIT
from tests.test_assemblage import THEMES, passages
from tests.test_portrait import BOOK, FRENCH, SKY, at, forbidden_by_the_prd, record, scenario, tense
from tests.test_referentiel import FOLDER, cited, reseal

HEADER = ["Clé", "Texte d'origine", "Variante 1", "Variante 2"]
VARIANTS = BOOK.variants
SEEDS = [f"essai-{rank}" for rank in range(12)]
PLACES = {*POINTS, *FRENCH.values(), *ROMAN, "maison", *ASPECTS}
ADDRESS = {"tu", "te", "toi", "ton", "ta", "tes", "vous", "votre", "vos"}
FEW = 10  # passages au moins, pour qu'un essai dise quelque chose


def originals(book: Referentiel = BOOK) -> dict[str, str]:
    """Le texte que le moteur cite aujourd'hui sous chaque clé de l'onglet des variantes."""
    found: dict[str, str] = {}
    for sheet in book.sheets:
        for name in ("operation", "resources", "tensions", "introspection_question"):
            text = sheet.core()[name].text
            assert text is not None
            found[f"sign.{sheet.sign_id}.{name}"] = text
    material = book.interpretation
    for row in material.point_functions.rows:
        found[f"point.{'-'.join(row.points)}.function"] = row.reread
    for relation in material.sign_relations.rows:
        pair = "-".join(relation.signs)
        found[f"sign_relation.{pair}.affinity"] = relation.affinity
        found[f"sign_relation.{pair}.tension"] = relation.tension
    for number, entry in material.house_domains.items():
        assert entry.text is not None
        found[f"house.{number}.domain"] = entry.text
    for kind, entry in material.aspect_meanings.items():
        assert entry.text is not None
        found[f"aspect.{kind}.meaning"] = entry.text
    phrases = assembly.load_phrases()
    found["link.condition"] = phrases.condition
    found["link.function"] = phrases.function
    for group, values in (("texts", phrases.texts), ("kinds", phrases.kinds)):
        found |= {f"link.{group}.{key}": text for key, text in values.items()}
    return found


def words(text: str) -> set[str]:
    return set(text.replace("'", " ").replace("’", " ").replace(",", " ").split())


def seeded(theme: Mapping[str, Any], seed: str) -> dict[str, Any]:
    return {**record(theme), "manifest": {"chart_input_hash": seed}}


def composed(chart: Mapping[str, Any], book: Referentiel = BOOK) -> list[dict[str, Any]]:
    (item,) = assembly.compose(chart, book)["scenarios"]
    assert {code for blocked in item["blocked"] for code in blocked["codes"]} <= {"reserve_absente"}
    return passages(item)


def as_passages(found: list[dict[str, Any]]) -> list[Passage]:
    return [
        Passage(p["passage_id"], p["text"], p["claim_id"], tuple(p["rule_refs"])) for p in found
    ]


# --- Transcription ------------------------------------------------------------------------------


def test_fr_19_each_variant_is_a_row_of_the_prd() -> None:
    expected = [
        [row[0].strip("`"), *row[1:]]
        for number in range(3, 8)
        for header, body in cited(f"{VARIANTS.source} § {number}").tables
        if header == HEADER
        for row in body
    ]
    found = [[key, row.original, *row.variants] for key, row in VARIANTS.texts.items()]
    assert found == expected and len(found) == 116
    summary = cited(f"{VARIANTS.source} § 1").tables[0][1]
    assert ["Version de l'onglet", VARIANTS.version] in summary


def test_fr_19_each_original_is_the_text_the_engine_cites() -> None:
    """Règle 6 : une variante ne survit pas en silence à un original qui a changé."""
    current = originals()
    assert len(set(current.values())) == len(current) == 116
    assert {key: row.original for key, row in VARIANTS.texts.items()} == current


def test_fr_19_variants_follow_the_writing_rules() -> None:
    sheets = {sheet.sign_id: sheet for sheet in BOOK.sheets}
    for key, row in VARIANTS.texts.items():
        forbidden = (
            sheets[key.split(".")[1]].forbidden_inferences if key.startswith("sign.") else None
        )
        for variant in row.variants:
            # Règle 1 : aucun astre, signe, maison, aspect ni chiffre que l'original ne nomme pas.
            assert words(variant) & PLACES <= words(row.original) & PLACES, (key, variant)
            assert not any(char.isdigit() for char in variant), (key, variant)
            assert not words(variant.casefold()) & ADDRESS, (key, variant)  # règle 2
            assert not any(pattern.search(variant) for pattern, _ in VOCABULAIRE_INTERDIT), variant
            for inference in forbidden.strings() if forbidden else ():
                assert inference.strip("« ».") not in variant, (key, variant)
        assert len({row.original, *row.variants}) == 3, key  # règle 5


@pytest.mark.parametrize(
    "change",
    [
        lambda data: data["texts"]["sign.Ari.operation"].update(variants=["Engager", "Se lancer"]),
        lambda data: data["texts"]["sign.Ari.operation"].update(variants=["Se lancer"]),
        lambda data: data["texts"]["sign.Tau.operation"].update(original="Engager"),
        lambda data: data["texts"]["sign.Ari.operation"].update(variants=["Se | lancer", "Oser"]),
        lambda data: data.update(label="reformulation libre"),
        lambda data: data.update(provenance=["C"]),
    ],
    ids=["variante égale", "variante seule", "original en double", "barre", "marque", "clé"],
)
def test_fr_19_loader_refuses_incoherent_variants(tmp_path: Path, change: Any) -> None:
    folder = tmp_path / "referentiel"
    shutil.copytree(FOLDER, folder)
    path = folder / "variantes.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    change(data)
    path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")
    reseal(folder)
    with pytest.raises(ReferentielError):
        referentiel.load(folder)


# --- Choix d'une forme ------------------------------------------------------------------------


def test_fr_19_a_same_input_always_gives_the_same_text() -> None:
    for theme in (scenario(), tense(), scenario(ascendant=None)):
        first, second = (assembly.compose(seeded(theme, "essai"), BOOK) for _ in range(2))
        assert first == second


def test_fr_19_the_form_is_drawn_text_by_text_from_the_input() -> None:
    """Les trois formes servent ; deux textes d'un même portrait ne suivent pas le même rang."""
    ranks: dict[str, set[int]] = {}
    for seed in SEEDS:
        texts = " ".join(p["text"] for p in composed(seeded(scenario(), seed)))
        used = {}
        for key, row in VARIANTS.texts.items():
            forms = (row.original, *row.variants)
            present = [rank for rank, form in enumerate(forms) if form.strip("« ».") in texts]
            if len(present) == 1:
                used[key] = present[0]
                ranks.setdefault(key, set()).add(present[0])
        assert len(set(used.values())) > 1, seed
    assert {0, 1, 2} in [ranks[key] for key in ranks]
    assert all(len(found) > 1 for found in ranks.values())


def test_fr_19_a_reworded_passage_is_marked() -> None:
    plain = BOOK.model_copy(update={"variants": VARIANTS.model_copy(update={"texts": {}})})
    for seed in SEEDS[:4]:
        chart = seeded(scenario(), seed)
        before = {p["passage_id"]: p["text"] for p in composed(chart, plain)}
        after = composed(chart)
        assert len(after) == len(before) > FEW
        assert any(p["reviewed_rewording"] for p in after)
        for passage in after:
            assert passage["reviewed_rewording"] == (
                passage["text"] != before[passage["passage_id"]]
            )


def test_fr_19_the_manifest_names_the_variants() -> None:
    manifest = assembly.compose(seeded(scenario(), "essai"), BOOK)["manifest"]
    phrases = assembly.load_phrases()
    assert manifest["text_generator_version"] == f"{phrases.version}+{VARIANTS.version}"


# --- Le même vérificateur ---------------------------------------------------------------------


def mutations() -> dict[str, tuple[Callable[[], dict[str, Any]], dict[str, Any], str]]:
    """Thème d'avant, thème d'après, et un point dont les passages doivent être bloqués."""
    square = next(kind for kind in ASPECT_KINDS if kind.name == "square")
    edge = square.angle_deg + square.orb_deg
    return {
        "1 · Mercure change de signe": (
            scenario,
            scenario({**SKY, "Mercury": at("Leo", 0.5)}),
            "Mercury",
        ),
        "Mercure entre en Serpentaire": (
            scenario,
            scenario({**SKY, "Mercury": at("Oph", 0.5)}),
            "Mercury",
        ),
        "3 · sans heure": (scenario, scenario(ascendant=None), "ascendant"),
        "4 · Mars hors de l'orbe": (
            lambda: scenario({**SKY, "Mars": wrap(SKY["Sun"] + edge - 0.01)}),
            scenario({**SKY, "Mars": wrap(SKY["Sun"] + edge + 0.01)}),
            "Sun-square-Mars",
        ),
    }


@pytest.mark.parametrize("name", list(mutations()))
def test_fr_19_mutations_still_block_reworded_passages(name: str) -> None:
    before, after, touched = mutations()[name]
    for seed in SEEDS[:4]:
        found = composed(seeded(before(), seed))
        assert any(p["reviewed_rewording"] for p in found)
        hit = {
            p["passage_id"]
            for p in found
            if touched in {q["point"] for q in p["placements"]} or p["aspect_id"] == touched
        }
        report = verify(as_passages(found), record(after), BOOK, assembly.links(BOOK))
        assert hit and hit <= set(report.blocked), (name, seed)


def test_fr_19_mutation_2_a_removed_aspect_blocks_its_reworded_passage() -> None:
    theme = tense()
    for seed in SEEDS[:4]:
        found = composed(seeded(theme, seed))
        aspect_id = next(p["aspect_id"] for p in found if p["aspect_id"])
        without = {**theme, "aspects": [a for a in theme["aspects"] if a["aspect_id"] != aspect_id]}
        report = verify(as_passages(found), record(without), BOOK, assembly.links(BOOK))
        assert {p["passage_id"] for p in found if p["aspect_id"] == aspect_id} <= set(
            report.blocked
        )


def test_fr_19_forbidden_phrases_are_blocked_after_a_variant() -> None:
    for seed in SEEDS[:4]:
        mercury = next(
            p
            for p in composed(seeded(scenario(), seed))
            if p["claim_id"] == "communication.Mercury.Vir"
        )
        base = as_passages([mercury])[0]
        assert verify([base], record(scenario()), BOOK, assembly.links(BOOK)).accepted
        for text in forbidden_by_the_prd():
            tampered = Passage(
                base.passage_id, f"{base.text} {text}", base.claim_id, base.rule_refs
            )
            report = verify([tampered], record(scenario()), BOOK, assembly.links(BOOK))
            assert report.blocked == (base.passage_id,), text


def test_fr_19_a_variant_of_another_text_is_blocked() -> None:
    """Admettre une variante, c'est admettre celle de son propre texte, pas celle d'un autre."""
    mercury = next(
        p
        for p in composed(seeded(scenario(), "essai"))
        if p["claim_id"] == "communication.Mercury.Vir"
    )
    other = VARIANTS.texts["sign.Leo.operation"].variants[0]
    base = as_passages([mercury])[0]
    tampered = Passage(base.passage_id, f"{base.text} « {other} ».", base.claim_id, base.rule_refs)
    report = verify([tampered], record(scenario()), BOOK, assembly.links(BOOK))
    assert report.blocked == (base.passage_id,)


@pytest.mark.donnees
@pytest.mark.parametrize("name", [theme["id"] for theme in THEMES["themes"]])
def test_fr_19_ten_reference_charts_give_the_same_reworded_text_twice(name: str) -> None:
    theme = next(theme for theme in THEMES["themes"] if theme["id"] == name)
    chart = natal.as_record(natal.sun_sign_chart(BirthInput.from_record(theme["birth"])))
    first, second = (assembly.compose(chart, BOOK) for _ in range(2))
    assert first == second
    found = composed(chart)
    assert len(found) > FEW and all(p["rule_refs"] and p["placements"] for p in found)
    assert any(p["reviewed_rewording"] for p in found)
