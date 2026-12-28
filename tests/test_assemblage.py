"""FR-12 et FR-19 — texte du portrait, assemblé sans modèle de langage (V2, lot 4 ; décision 0019).

FR-19 : « aucun placement, règle ni événement absent des propositions autorisées n'est détecté ;
sinon le passage est bloqué ». FR-12 : chaque phrase porte les facteurs à surligner sur la roue.

Thèmes fabriqués de `test_portrait` ; les tests marqués `donnees` reprennent les dix thèmes fictifs
de la porte G2.
"""

from __future__ import annotations

import importlib.util
import json
from collections.abc import Mapping
from typing import Any

import pytest

from moteur import assembly, natal
from moteur.boundaries import EXPECTED_ORDER
from moteur.civil_time import BirthInput
from moteur.portrait import CHAPTERS, CORE
from moteur.verifier import Passage, verify
from tests.test_portrait import BOOK, FRENCH, NAMES, SKY, at, plan, record, scenario, tense
from tests.test_referentiel import ROOT

THEMES = json.loads((ROOT / "tests/fixtures/births/g2-themes.json").read_text(encoding="utf-8"))


def written(theme: Mapping[str, Any] | None = None) -> dict[str, Any]:
    (item,) = assembly.compose(record(theme or scenario()), BOOK)["scenarios"]
    return dict(item)


def passages(item: Mapping[str, Any]) -> list[dict[str, Any]]:
    return [passage for section in item["sections"] for passage in section["passages"]]


def uncertain() -> dict[str, Any]:
    theme = scenario()
    theme["bodies"][1].update(possible_signs=["Ari", "Tau"], house=None, possible_houses=[8, 9])
    theme["angles"]["ascendant"]["possible_signs"] = ["Leo", "Vir"]
    theme["aspects"][0]["status"] = "possible"
    return theme


CASES = {
    "connue": scenario,
    "tension": tense,
    "sans heure": lambda: scenario(ascendant=None),
    "incertaine": uncertain,
}


@pytest.mark.parametrize("case", CASES)
def test_fr_19_every_claim_gets_a_passage_and_only_relations_are_held(case: str) -> None:
    """Rien n'est tu : chaque proposition a son passage, accepté ou bloqué. Seules les relations
    entre signes sont bloquées, tant que la réserve du PRD manque (0017)."""
    theme = CASES[case]()
    item = written(theme)
    claims = {claim.claim_id: claim for claim in plan(theme).claims}
    held = {name for name, claim in claims.items() if claim.kind in ("tension", "resource")}
    assert {passage["claim_id"] for passage in passages(item)} == claims.keys() - held
    assert {blocked["claim_id"] for blocked in item["blocked"]} == held
    assert all(blocked["codes"] == ["reserve_absente"] for blocked in item["blocked"])


@pytest.mark.parametrize("case", CASES)
def test_fr_12_every_passage_names_its_rules_and_the_factors_to_highlight(case: str) -> None:
    theme = CASES[case]()
    claims = {claim.claim_id: claim for claim in plan(theme).claims}
    found = passages(written(theme))
    assert len({passage["passage_id"] for passage in found}) == len(found) > 10
    known = {aspect["aspect_id"] for aspect in theme["aspects"]}
    for passage in found:
        claim = claims[passage["claim_id"]]
        assert passage["rule_refs"] == list(claim.rule_refs) != []
        assert (
            [point["point"] for point in passage["placements"]]
            == [placed.point for placed in claim.placements]
            != []
        )
        assert (passage["aspect_id"] in known) == (claim.aspect is not None)
        for point in passage["placements"]:
            assert NAMES[point["point"]] in passage["text"]


def test_fr_19_sections_are_the_threads_then_the_eight_chapters() -> None:
    item = written()
    assert [section["section_id"] for section in item["sections"]] == ["threads", *CHAPTERS]
    by_id = {section["section_id"]: section["passages"] for section in item["sections"]}
    # Les questions du noyau sont au chapitre « introspection », pas deux fois dans le texte.
    core = [passage["placements"][0]["point"] for passage in by_id["introspection"]]
    assert set(core) == set(CORE)
    for passage in by_id["introspection"]:
        assert passage["text"].endswith("? »")
    for passage in by_id["expression"]:
        assert "?" not in passage["text"]


def test_fr_19_an_uncertain_reading_opens_with_its_condition() -> None:
    item = written(uncertain())
    condition = assembly.load_phrases().condition
    states = {passage["input_status"] for passage in passages(item)}
    assert states == {"stable", "conditional"}
    for passage in passages(item):
        opened = any(passage["text"].startswith(form) for form in BOOK.variants.forms(condition))
        assert opened == (passage["input_status"] == "conditional"), passage["text"]


def test_fr_19_a_function_is_labelled_and_never_seems_to_define_a_house() -> None:
    label = f"({assembly.load_phrases().function} : "
    for case in CASES.values():
        for passage in passages(written(case())):
            assert passage["text"].count("(") == passage["text"].count(label), passage["text"]


def test_fr_19_a_function_shared_by_three_planets_is_not_lent_to_one() -> None:
    """Le PRD écrit une seule fonction pour Uranus, Neptune et Pluton (Conséquences § 8)."""
    (row,) = (r for r in BOOK.interpretation.point_functions.rows if len(r.points) > 1)
    assert set(row.points) == {"Uranus", "Neptune", "Pluto"} and row.reread is not None
    shared = row.reread[1:].rstrip(".")
    # Garde de l'assemblage ; que le portrait n'en lise plus au signe incertain se teste à part
    # (test_portrait, 0021).
    for case in CASES.values():
        found = [
            p
            for p in passages(written(case()))
            if {q["point"] for q in p["placements"]} & {*row.points}
        ]
        assert found and all(shared not in passage["text"] for passage in found)


def test_fr_19_the_label_is_admitted_only_before_the_function_of_its_point() -> None:
    theme, name = scenario(ascendant=None), "communication.Mercury.Vir"
    claim = plan(theme).claim(name)
    assert claim is not None
    links = assembly.links(BOOK)
    of_mercury, label = claim.function[0], assembly.load_phrases().function
    for text, accepted in (
        (f"Mercure en Vierge ({label} : {of_mercury})", True),
        (f"Mercure en Vierge ({label})", False),
        (f"{label} : Mercure en Vierge", False),
        (f"Mercure en Vierge ({label} : une guérison)", False),
        (f"Mercure en Vierge ({label} : {label} : {of_mercury})", False),
    ):
        report = verify([Passage("p", text, name, claim.rule_refs)], record(theme), BOOK, links)
        assert bool(report.accepted) == accepted, text


def test_fr_19_the_thirteen_signs_get_the_same_sentence() -> None:
    """Un seul gabarit : retirés les textes du signe, il ne reste aucune différence."""
    shapes = set()
    for sign_id in EXPECTED_ORDER:
        item = written(scenario({**SKY, "Mercury": at(sign_id, 0.5)}, ascendant=None))
        text = next(
            passage["text"]
            for passage in passages(item)
            if passage["claim_id"] == f"communication.Mercury.{sign_id}"
        )
        core = BOOK.sheet(sign_id).core()
        for value in (
            FRENCH[sign_id],
            *(
                core[name].text
                for name in ("operation", "resources", "tensions", "introspection_question")
            ),
        ):
            assert value is not None
            (form,) = [f for f in BOOK.variants.forms(value) if f.strip("« ».") in text]
            text = text.replace(form.strip("« »."), "…")
        shapes.add(text)
    assert len(shapes) == 1


def test_fr_19_a_blocked_passage_never_leaves_the_engine(monkeypatch: pytest.MonkeyPatch) -> None:
    """Un texte que rien n'autorise est bloqué : ni lui ni aucun de ses mots ne sort."""
    real = assembly._text

    def tampered(*args: Any, **kwargs: Any) -> str:
        return f"{real(*args, **kwargs)} Une perte va survenir."

    monkeypatch.setattr(assembly, "_text", tampered)
    item = written()
    assert passages(item) == [] and len(item["blocked"]) > 10
    assert "survenir" not in json.dumps(item, ensure_ascii=False)


def test_fr_19_two_occurrences_give_two_portraits() -> None:
    first, second = scenario(), scenario({**SKY, "Moon": at("Ari", 0.9)})
    items = assembly.compose(record(first, second), BOOK)["scenarios"]
    assert len(items) == 2
    for item, sign_id in zip(items, ("Tau", "Ari"), strict=True):
        moon = next(p for p in passages(item) if p["claim_id"] == f"emotional_life.Moon.{sign_id}")
        assert moon["input_status"] == "conditional"


def test_fr_19_what_is_missing_and_what_holds_the_reading_is_said() -> None:
    item = written(scenario(ascendant=None))
    assert {"natal.ascendant", "natal.houses"} <= set(item["missing"])
    assert not [ref for ref in item["missing"] if ref.startswith(("house.", "aspect."))]
    assert BOOK.interpretation.point_functions.caveat in item["caveats"]


def test_fr_19_link_phrases_claim_nothing() -> None:
    """Le vérificateur tient les liaisons pour sûres (0018) : elles se contrôlent ici."""
    path = ROOT / "scripts/verifications/contenus.py"
    spec = importlib.util.spec_from_file_location("contenus", path)
    assert spec is not None and spec.loader is not None
    contents = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(contents)
    phrases = assembly.load_phrases()
    texts = [phrases.condition, phrases.function, *phrases.neutral()]
    assert len(texts) == len(set(texts))
    named = {*NAMES.values(), *FRENCH.values()}
    for text in texts:
        words = set(text.replace("'", " ").split())
        assert not words & {"vous", "votre", "vos", "êtes", "serez", "toujours", "jamais"}, text
        assert not words & named, text
        assert not any(char.isdigit() for char in text), text
        assert not any(pattern.search(text) for pattern, _ in contents.VOCABULAIRE_INTERDIT), text


def test_fr_19_the_manifest_names_the_generator_and_the_rules() -> None:
    manifest = assembly.compose(record(scenario()), BOOK)["manifest"]
    generator = f"{assembly.load_phrases().version}+{BOOK.variants.version}"
    assert manifest["text_generator_version"] == generator
    assert manifest["symbolic_ruleset_version"] == BOOK.version
    assert manifest["synthesis_ruleset_version"] == "b13_portrait_rules_v1"


def test_fr_19_a_text_added_later_reaches_the_portrait() -> None:
    """Ressources, maisons et aspects : dès que leurs textes existent, le portrait les donne."""
    entry = BOOK.sheet("Vir").operation
    block = BOOK.interpretation.model_copy(
        update={
            "house_domains": dict.fromkeys(BOOK.interpretation.house_domains, entry),
            "aspect_meanings": dict.fromkeys(BOOK.interpretation.aspect_meanings, entry),
        }
    )
    resource = "Texte d'essai"
    filled = {
        "resources": entry.model_copy(update={"text": resource}),
        "archetype": entry,
        "forbidden_inferences": BOOK.sheet("Oph").forbidden_inferences,
    }
    sheets = tuple(sheet.model_copy(update=filled) for sheet in BOOK.sheets)
    # Sans variantes : le texte ajouté doit paraître tel quel.
    plain = BOOK.variants.model_copy(update={"texts": {}})
    book = BOOK.model_copy(update={"interpretation": block, "sheets": sheets, "variants": plain})
    (item,) = assembly.compose(record(scenario()), book)["scenarios"]
    assert {code for blocked in item["blocked"] for code in blocked["codes"]} <= {"reserve_absente"}
    mercury = next(p for p in passages(item) if p["claim_id"] == "communication.Mercury.Vir")
    assert resource in mercury["text"]
    assert mercury["text"].count(f"« {entry.text} »") == 2  # mode du signe, domaine de la maison
    assert "aspect.square.meaning" not in item["missing"]


@pytest.mark.donnees
@pytest.mark.parametrize("name", [theme["id"] for theme in THEMES["themes"]])
def test_fr_19_ten_reference_charts_are_fully_traceable(name: str) -> None:
    assert THEMES["synthetic"] is True
    theme = next(theme for theme in THEMES["themes"] if theme["id"] == name)
    chart = natal.as_record(natal.sun_sign_chart(BirthInput.from_record(theme["birth"])))
    (item,) = assembly.compose(chart, BOOK)["scenarios"]
    assert len(passages(item)) > 10
    assert {code for blocked in item["blocked"] for code in blocked["codes"]} <= {"reserve_absente"}
    # Contrôle direct sur le thème : `verify` refait les propositions avec le même code.
    sky = {
        body["body"]: (body["sign_id"], body["house"]) for body in chart["scenarios"][0]["bodies"]
    }
    sky["ascendant"] = (chart["scenarios"][0]["angles"]["ascendant"]["sign_id"], None)
    aspects = {aspect["aspect_id"] for aspect in chart["scenarios"][0]["aspects"]}
    for passage in passages(item):
        assert passage["rule_refs"] and passage["placements"]
        for placed in passage["placements"]:
            assert sky[placed["point"]] == (placed["sign_id"], placed["house"])
        assert passage["aspect_id"] is None or passage["aspect_id"] in aspects
