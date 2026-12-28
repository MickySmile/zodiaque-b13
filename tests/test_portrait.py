"""FR-19 — propositions du portrait et vérificateur (annexe § F, § I et § J ; décision 0018).

Critère : « Étant donné un portrait généré, quand le vérificateur s'exécute, alors aucun placement,
règle ni événement absent des propositions autorisées n'est détecté ; sinon le passage est bloqué. »

Les thèmes sont fabriqués : positions fictives, placées par fraction de signe dans le découpage du
dépôt. Classement, maisons et aspects passent par les fonctions du moteur.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from dataclasses import asdict
from typing import Any

import numpy as np
import pytest

from moteur import natal
from moteur.angles import equal_house_cusps, house_of
from moteur.aspects import ASPECT_KINDS, Point, find_aspects
from moteur.boundaries import EXPECTED_ORDER
from moteur.civil_time import BirthInput
from moteur.classification import load_canonical
from moteur.coordinates import wrap
from moteur.portrait import (
    CHAPTERS,
    CONTEXT,
    DIMENSIONS,
    FAST,
    RELATION_CAVEAT,
    TRACED_VERSIONS,
    Claim,
    Portrait,
    build,
)
from moteur.referentiel import Referentiel
from moteur.referentiel import load_canonical as load_referentiel
from moteur.verifier import ASPECTS, POINTS, ROMAN, Links, Passage, Report, verify
from tests.test_referentiel import ROOT, phrases_to_replace, quoted

ZODIAC = load_canonical()
BOOK = load_referentiel()
FRENCH = {sheet.sign_id: sheet.name for sheet in BOOK.sheets}
NAMES = {point: name for name, point in POINTS.items()}
KINDS = {kind: name for name, kind in ASPECTS.items()}
# Formules d'essai : celles du portrait seront écrites et validées au lot 4.
LINKS = Links(neutral=["peut servir à explorer ceci"], conditional=["si l'heure le confirme"])


def at(sign_id: str, fraction: float) -> float:
    """Une longitude fictive, à cette fraction du signe."""
    sign = next(sign for sign in ZODIAC.signs if sign.sign_id == sign_id)
    return wrap(sign.start_deg + fraction * sign.width_deg)


SKY = {
    "Sun": at("Vir", 0.50),
    "Moon": at("Tau", 0.30),
    "Mercury": at("Vir", 0.80),
    "Venus": at("Lib", 0.40),
    "Mars": at("Sgr", 0.60),
    "Jupiter": at("Tau", 0.70),
    "Saturn": at("Cap", 0.50),
    "Uranus": at("Cnc", 0.50),
    "Neptune": at("Aqr", 0.50),
    "Pluto": at("Oph", 0.50),
}
ASCENDANT = at("Leo", 0.20)


def scenario(sky: Mapping[str, float] = SKY, ascendant: float | None = ASCENDANT) -> dict[str, Any]:
    """Un scénario au format de `natal.as_record`, réduit aux champs que le portrait lit."""
    cusps = None if ascendant is None else equal_house_cusps(ascendant)
    bodies = [
        {
            "body": name,
            "possible_signs": [ZODIAC.classify(longitude).sign_id],
            "house": None if cusps is None else house_of(longitude, cusps),
            "possible_houses": [] if cusps is None else [house_of(longitude, cusps)],
        }
        for name, longitude in sky.items()
    ]
    points = [Point(name, False, np.array([longitude])) for name, longitude in sky.items()]
    angle = None
    if ascendant is not None:
        points.append(Point("ascendant", True, np.array([ascendant])))
        angle = {"possible_signs": [ZODIAC.classify(ascendant).sign_id]}
    aspects = [
        {"aspect_id": f"{item.first}-{item.kind}-{item.second}", **asdict(item)}
        for item in find_aspects(points, 0)
    ]
    angles = {"ascendant": angle}
    return {"bodies": bodies, "angles": angles, "aspects": aspects, "conditional": False}


def record(*scenarios: Mapping[str, Any]) -> dict[str, Any]:
    return {"scenarios": list(scenarios), "manifest": {}, "timezone_caveat": None}


def plan(theme: Mapping[str, Any] | None = None, book: Referentiel = BOOK) -> Portrait:
    (portrait,) = build(record(theme or scenario()), book)
    return portrait


def reread(passages: list[Passage], theme: Mapping[str, Any]) -> Report:
    return verify(passages, record(theme), BOOK, LINKS)


def house_in(theme: Mapping[str, Any], point: str) -> int:
    return next(int(body["house"]) for body in theme["bodies"] if body["body"] == point)


def involving(portrait: Portrait, point: str) -> set[str]:
    """Propositions dont ce point est un facteur, directement ou par une synthèse."""
    return {
        claim.claim_id
        for claim in portrait.claims
        if point in {placed.point for placed in claim.placements}
    }


def displayable(portrait: Portrait) -> list[Claim]:
    """Les relations entre signes attendent leur réserve (0017) : leur passage est bloqué."""
    return [claim for claim in portrait.claims if RELATION_CAVEAT not in claim.missing]


def draft(portrait: Portrait, claims: list[Claim] | None = None) -> list[Passage]:
    """Un texte d'essai : une phrase par proposition. Ce n'est pas le portrait du lot 4."""
    return [
        Passage(claim.claim_id, sentence(claim), claim.claim_id, claim.rule_refs)
        for claim in (displayable(portrait) if claims is None else claims)
    ]


def sentence(claim: Claim) -> str:
    """Chaque fonction suit l'astre qui la porte : le vérificateur refuse une attribution floue."""
    parts = []
    for placed in claim.placements:
        factor = NAMES[placed.point]
        factor += f" en {FRENCH[placed.sign_id]}" if placed.sign_id else ""
        factor += f" en maison {ROMAN[placed.house - 1]}" if placed.house else ""
        rows = BOOK.interpretation.point_functions.rows
        own = [row.reread for row in rows if placed.point in row.points]
        parts.append(" ".join([factor, *(f"« {text} »" for text in own if text in claim.function)]))
    link = f", en {KINDS[claim.aspect.kind]}," if claim.aspect else ""
    others = " ".join(
        f"« {text.strip('« »')} »" for text in claim.texts() if text not in claim.function
    )
    opening = "Si l'heure le confirme, " if claim.input_status == "conditional" else ""
    return f"{opening}{' et '.join(parts)}{link} peut servir à explorer ceci : {others}"


def check(text: str, claim_id: str, theme: Mapping[str, Any] | None = None) -> Report:
    theme = theme or scenario()
    claim = plan(theme).claim(claim_id)
    assert claim is not None
    return reread([Passage("p", text, claim_id, claim.rule_refs)], theme)


def codes(report: Report) -> set[str]:
    return {finding.code for finding in report.findings}


# --- Propositions et plan -----------------------------------------------------------------------


def test_fr_19_a_claim_has_the_fields_of_the_annex() -> None:
    claim = plan().claim("communication.Mercury.Vir")
    assert claim is not None
    record = json.loads(json.dumps(asdict(claim)))
    text = (ROOT / "docs/prd/01-annexe-technique.md").read_text(encoding="utf-8")
    block = re.search(r"\{\s*\"claim_id\".*?\n\}", text, re.DOTALL)
    assert block is not None
    expected = json.loads(block.group())
    assert expected.keys() <= record.keys()
    assert claim.placement_refs == ("natal.Mercury",)
    assert "Mercury.sign_id == Vir" in claim.conditions
    assert (claim.input_status, claim.epistemic_status) == ("stable", "symbolic_proposal")


def test_fr_19_every_text_comes_from_the_referentiel_and_every_gap_is_listed() -> None:
    allowed = {
        text for sheet in BOOK.sheets for entry in sheet.core().values() for text in entry.strings()
    }
    allowed |= {row.reread for row in BOOK.interpretation.point_functions.rows}
    allowed |= {BOOK.interpretation.point_functions.caveat}
    allowed |= {BOOK.interpretation.sign_relations.closing}
    for block in (BOOK.interpretation.house_domains, BOOK.interpretation.aspect_meanings):
        allowed |= {text for entry in block.values() for text in entry.strings()}
    for row in BOOK.interpretation.sign_relations.rows:
        allowed |= {row.affinity, row.tension}
    portrait = plan()
    for claim in portrait.claims:
        assert set(claim.texts()) <= allowed
        assert set(claim.missing) <= set(portrait.missing)
        assert not set(claim.missing) & set(claim.rule_refs)
    mercury = portrait.claim("communication.Mercury.Vir")
    assert mercury is not None and mercury.missing == ()  # domaines de maison écrits (onglet 06)


@pytest.mark.parametrize("sign_id", EXPECTED_ORDER)
def test_fr_19_the_thirteen_signs_give_the_same_claim(sign_id: str) -> None:
    """Même forme pour les 13 : le Serpentaire n'apporte ni texte en plus, ni texte en moins."""
    claim = plan(scenario({**SKY, "Mercury": at(sign_id, 0.5)})).claim(
        f"communication.Mercury.{sign_id}"
    )
    assert claim is not None
    core = BOOK.sheet(sign_id).core()
    function = next(r for r in BOOK.interpretation.point_functions.rows if "Mercury" in r.points)
    assert claim.function == (function.reread,)
    assert claim.mode == (core["operation"].text,)
    assert claim.tension == (core["tensions"].text,)
    assert claim.question == (core["introspection_question"].text,)
    assert claim.resource == (core["resources"].text,)
    assert f"sign.{sign_id}.resources" not in claim.missing
    # Deux objets dans le même signe, quel qu'il soit : aucun passage n'est refusé pour autant.
    both = scenario({**SKY, "Mercury": at(sign_id, 0.5), "Sun": at(sign_id, 0.4)})
    assert reread(draft(plan(both)), both).findings == ()


def test_fr_19_each_point_keeps_its_own_function_and_chapter() -> None:
    rows = BOOK.interpretation.point_functions.rows
    portrait = plan()
    found = [claim for claim in portrait.claims if claim.kind == "placement"]
    assert {claim.placements[0].point for claim in found} == set(DIMENSIONS)
    for claim in found:
        point = claim.placements[0].point
        assert claim.function == tuple(row.reread for row in rows if point in row.points)
        assert claim.dimension == DIMENSIONS[point]
        assert BOOK.interpretation.point_functions.caveat in claim.caveats


def test_fr_19_plan_has_eight_chapters_and_bounded_synthesis() -> None:
    crowded = {name: at("Oph" if rank % 2 else "Sco", 0.5) for rank, name in enumerate(SKY)}
    for theme in (scenario(), scenario(crowded), scenario({**SKY, "Mars": at("Psc", 0.5)})):
        portrait = plan(theme)
        assert tuple(chapter.chapter_id for chapter in portrait.chapters) == CHAPTERS
        kinds = [claim.kind for claim in portrait.claims]
        assert kinds.count("thread") == len(portrait.threads) <= 3
        assert kinds.count("tension") <= 1 and kinds.count("resource") <= 1
        kept = {claim.claim_id for claim in portrait.claims}
        assert len(kept) == len(portrait.claims)
        assert not kept & set(portrait.set_aside)


def test_fr_19_a_thread_needs_two_distinct_factors_in_the_same_sign() -> None:
    portrait = plan()
    for name in (*portrait.threads,):
        claim = portrait.claim(name)
        assert claim is not None and claim.relation == "reinforcement"
        assert len({placed.point for placed in claim.placements}) >= 2
        assert len({placed.sign_id for placed in claim.placements}) == 1
    assert (
        portrait.threads[0] == "synthesis.thread.Vir"
    )  # Soleil 3 + Mercure 2, devant Lune 3 + Jupiter 1


def test_fr_19_no_more_than_three_threads_and_the_rest_is_said() -> None:
    names = [name for name in DIMENSIONS if name != "ascendant"]
    signs = ["Ari", "Gem", "Leo", "Aqr"]
    sky = {**SKY, **{name: at(signs[rank % 4], 0.5) for rank, name in enumerate(names)}}
    portrait = plan(scenario(sky, at("Aqr", 0.1)))
    assert len(portrait.threads) == 3
    assert any(name.startswith("synthesis.thread.") for name in portrait.set_aside)


def test_fr_19_slow_planets_never_speak_alone() -> None:
    for claim in plan().claims:
        named = {placed.point for placed in claim.placements}
        assert named - set(CONTEXT), claim.claim_id
        if named & set(CONTEXT):
            assert claim.kind == "aspect" and named & set(FAST)
    # Jupiter et Pluton sont en aspect : le lien est dit non retenu, pas oublié.
    assert "natal.Jupiter-opposition-Pluto" in plan().set_aside


def test_fr_19_a_slow_planet_is_not_read_with_an_uncertain_sign() -> None:
    """Décision 0021, option B : l'aspect est écarté, et dit écarté."""
    claim_id, aspect_id = "emotional_life.Moon-sextile-Uranus", "natal.Moon-sextile-Uranus"
    theme = scenario()
    assert claim_id in {claim.claim_id for claim in plan(theme).claims}
    assert aspect_id not in plan(theme).set_aside
    theme["bodies"][1]["possible_signs"] = ["Ari", "Tau"]
    portrait = plan(theme)
    assert claim_id not in {claim.claim_id for claim in portrait.claims}
    assert aspect_id in portrait.set_aside
    assert any(c.claim_id.startswith("emotional_life.Moon.") for c in portrait.claims)
    # Ascendant incertain face à Uranus : le cas de l'heure à ± 2 h.
    theme = scenario(ascendant=wrap(SKY["Uranus"] + 120))
    assert "expression.Uranus-trine-ascendant" in {c.claim_id for c in plan(theme).claims}
    theme["angles"]["ascendant"]["possible_signs"] = ["Leo", "Vir"]
    portrait = plan(theme)
    assert "natal.Uranus-trine-ascendant" in portrait.set_aside
    assert not any(
        c.aspect and "ascendant" in c.claim_id
        for c in portrait.claims
        if {p.point for p in c.placements} & set(CONTEXT)
    )


def test_fr_19_uncertain_sign_or_house_gives_distinct_conditional_claims() -> None:
    # La Lune en trigone à Vénus : un aspect entre objets rapides reste lu (0021).
    theme = scenario({**SKY, "Moon": wrap(SKY["Venus"] - 120)})
    moon = theme["bodies"][1]
    moon.update(possible_signs=["Ari", "Tau"], house=None, possible_houses=[8, 9])
    portrait = plan(theme)
    found = [
        claim for claim in portrait.claims if claim.claim_id.startswith("emotional_life.Moon.")
    ]
    ids = {
        claim.claim_id.removeprefix("emotional_life.Moon.") for claim in found if not claim.aspect
    }
    assert ids == {"Ari", "Tau", "house_8", "house_9"}
    assert {claim.input_status for claim in found if not claim.aspect} == {"conditional"}
    # Aucun signe n'est retenu en silence pour une maison ou un aspect.
    signless = [c for c in portrait.claims if c.kind in ("house", "aspect")]
    moons = [p for c in signless for p in c.placements if p.point == "Moon"]
    assert "emotional_life.Moon-trine-Venus" in {c.claim_id for c in signless}
    assert len(moons) > 2 and all(placed.sign_id is None for placed in moons)
    # La synthèse ne s'appuie que sur le certain.
    for claim in portrait.claims:
        if claim.kind in ("thread", "tension", "resource"):
            assert "Moon" not in {placed.point for placed in claim.placements}


# --- Les cinq mutations (annexe § J) et « Mercure entre en Serpentaire » ------------------------


def test_fr_19_an_untouched_draft_is_fully_traceable() -> None:
    portrait = plan()
    passages = draft(portrait)
    report = reread(passages, scenario())
    assert report.findings == ()
    assert len(report.accepted) == len(passages) > 10


def mutated(theme: Mapping[str, Any]) -> tuple[Portrait, Portrait, Report]:
    """Le plan avant, le plan après, et l'ancien texte relu avec le nouveau thème."""
    before = plan()
    return before, plan(theme), reread(draft(before), theme)


def claims_of(portrait: Portrait) -> dict[str, Claim]:
    return {claim.claim_id: claim for claim in portrait.claims}


def test_fr_19_mutation_1_mercury_changes_communication() -> None:
    before, after, report = mutated(scenario({**SKY, "Mercury": at("Leo", 0.5)}))
    assert before.chapters[2].chapter_id == "communication"
    assert before.chapters[2] != after.chapters[2]
    assert "communication.Mercury.Vir" in report.blocked


def test_fr_19_mercury_enters_ophiuchus_only_its_passages_change() -> None:
    before, after, report = mutated(scenario({**SKY, "Mercury": at("Oph", 0.5)}))
    touched = involving(before, "Mercury")
    assert set(report.blocked) == {name for name in touched if claims_of(before)[name].rule_refs}
    # Les propositions sans Mercure sont les mêmes, texte et références compris, hors synthèse.
    synthesis = ("thread", "tension", "resource")
    rest = [
        {
            name: claim
            for name, claim in claims_of(portrait).items()
            if name not in involving(portrait, "Mercury") and claim.kind not in synthesis
        }
        for portrait in (before, after)
    ]
    assert rest[0] == rest[1] and len(rest[0]) >= 7
    assert after.claim("communication.Mercury.Oph") is not None


def test_fr_19_mutation_2_a_removed_aspect_takes_its_synthesis_away() -> None:
    theme = tense()
    before = plan(theme)
    assert before.structuring_tension is not None
    aspect_id = before.structuring_tension.removeprefix("synthesis.tension.")
    without = {**theme, "aspects": [a for a in theme["aspects"] if a["aspect_id"] != aspect_id]}
    after = plan(without)
    assert after.structuring_tension != before.structuring_tension
    report = reread(draft(before, list(before.claims)), without)
    gone = {c.claim_id for c in before.claims if f"natal.{aspect_id}" in c.aspect_refs}
    assert before.structuring_tension in gone and gone <= set(report.blocked)


def tense() -> dict[str, Any]:
    """Un thème où un aspect certain relie deux signes en relation déclarée."""
    sun = at("Vir", 0.5)
    return scenario({**SKY, "Sun": sun, "Moon": wrap(sun + 180.0)})


def test_fr_19_mutation_3_without_time_neither_angle_nor_house_justifies() -> None:
    _, after, report = mutated(scenario(ascendant=None))
    assert {"natal.ascendant", "natal.houses"} <= set(after.missing)
    for claim in after.claims:
        assert all(placed.house is None for placed in claim.placements)
        assert "ascendant" not in {placed.point for placed in claim.placements}
        assert not any("house" in item or "ascendant" in item for item in claim.conditions)
    old = [item for item in draft(plan()) if "maison" in item.text or "Ascendant" in item.text]
    assert old and {item.passage_id for item in old} <= set(report.blocked)


def test_fr_19_mutation_4_a_planet_out_of_orb_loses_its_link() -> None:
    sun = SKY["Sun"]
    square = next(kind for kind in ASPECT_KINDS if kind.name == "square")
    edge = square.angle_deg + square.orb_deg
    inside = scenario({**SKY, "Mars": wrap(sun + edge - 0.01)})
    outside = scenario({**SKY, "Mars": wrap(sun + edge + 0.01)})
    name = "expression.Sun-square-Mars"
    assert plan(inside).claim(name) is not None and plan(outside).claim(name) is None
    assert name in reread(draft(plan(inside)), outside).blocked


def test_fr_19_mutation_5_a_displayed_name_changes_no_claim() -> None:
    renamed = BOOK.model_copy(
        update={
            "sheets": tuple(
                sheet.model_copy(update={"name": f"Nom {rank}"})
                for rank, sheet in enumerate(BOOK.sheets)
            )
        }
    )
    assert plan(book=renamed) == plan()


def test_fr_19_possible_aspect_and_uncertain_ascendant_stay_conditional() -> None:
    theme = scenario()
    theme["angles"]["ascendant"]["possible_signs"] = ["Leo", "Vir"]
    aspect = theme["aspects"][0]
    assert aspect["aspect_id"] == "Sun-square-Mars"
    aspect["status"] = "possible"
    portrait = plan(theme)
    claims = claims_of(portrait)
    for name in (
        "expression.ascendant.Leo",
        "expression.ascendant.Vir",
        "expression.Sun-square-Mars",
    ):
        assert claims[name].input_status == "conditional", name
    assert "ascendant" not in {
        placed.point for name in portrait.threads for placed in claims[name].placements
    }


def test_fr_19_possible_aspect_founds_no_tension() -> None:
    theme = tense()
    for aspect in theme["aspects"]:
        aspect["status"] = "possible"
    assert plan(tense()).structuring_tension is not None
    assert plan(theme).structuring_tension is None


def test_fr_19_tension_and_resource_come_from_two_declared_relations() -> None:
    portrait = plan(tense())
    names = (portrait.structuring_tension, portrait.articulation_resource)
    tension, resource = (claims_of(portrait)[name] for name in names if name)
    assert (tension.relation, resource.relation) == ("tension", "nuance")
    signs = [{placed.sign_id for placed in claim.placements} for claim in (tension, resource)]
    rows = {frozenset(row.signs): row for row in BOOK.interpretation.sign_relations.rows}
    assert signs[0] != signs[1]
    assert tension.tension == (rows[frozenset(signs[0])].tension,)  # type: ignore[arg-type]
    assert resource.resource == (rows[frozenset(signs[1])].affinity,)  # type: ignore[arg-type]


def test_fr_19_relations_are_blocked_until_their_caveat_is_back() -> None:
    """Condition de la décision 0017, tant que la réserve du PRD est à `null`."""
    assert BOOK.interpretation.sign_relations.caveat is None
    theme = tense()
    portrait = plan(theme)
    held = [claim for claim in portrait.claims if claim.kind in ("tension", "resource")]
    assert len(held) == 2 and all(RELATION_CAVEAT in claim.missing for claim in held)
    assert codes(reread(draft(portrait, held), theme)) == {"reserve_absente"}


def test_fr_19_time_reservations_follow_the_portrait() -> None:
    theme = {**scenario(), "conditional": True}
    (portrait,) = build({**record(theme), "timezone_caveat": "réserve"}, BOOK)
    assert (portrait.conditional, portrait.timezone_caveat) == (True, "réserve")


def test_fr_19_a_future_text_of_a_house_or_aspect_reaches_its_claim() -> None:
    """Rubriques encore vides : dès qu'elles seront remplies, leur texte devra suivre leur règle."""
    block = BOOK.interpretation
    entry = BOOK.sheet("Vir").operation
    filled = block.model_copy(
        update={
            "house_domains": dict.fromkeys(block.house_domains, entry),
            "aspect_meanings": dict.fromkeys(block.aspect_meanings, entry),
        }
    )
    book = BOOK.model_copy(update={"interpretation": filled})
    theme = scenario()
    theme["bodies"][1].update(house=None, possible_houses=[8, 9])
    claims = claims_of(plan(theme, book))
    for name in (MERCURY, "emotional_life.Moon.house_8", "expression.Sun-square-Mars"):
        assert claims[name].context == (entry.text,)
        assert not any(".domain" in ref or ".meaning" in ref for ref in claims[name].missing)


def test_fr_19_ambiguous_time_makes_every_difference_conditional() -> None:
    first, second = scenario(), scenario({**SKY, "Moon": at("Ari", 0.9)})
    plans = build(record(first, second), BOOK)
    assert len(plans) == 2
    for portrait, sign_id in zip(plans, ("Tau", "Ari"), strict=True):
        claims = claims_of(portrait)
        assert claims[f"emotional_life.Moon.{sign_id}"].input_status == "conditional"
        assert claims["communication.Mercury.Vir"].input_status == "stable"
        other = claims_of(plans[1 - plans.index(portrait)])
        for name, claim in claims.items():
            same = name in other and other[name].placements == claim.placements
            assert (claim.input_status == "stable") == same, name
    text = draft(plans[1])
    assert verify(text, record(first, second), BOOK, LINKS, scenario=1).findings == ()
    assert "emotional_life.Moon.Ari" in verify(text, record(first, second), BOOK, LINKS).blocked


# --- Le vérificateur ------------------------------------------------------------------------------

MERCURY = "communication.Mercury.Vir"
HERE = f"Mercure en Vierge en maison {ROMAN[house_in(scenario(), 'Mercury') - 1]}"
VALID = f"{HERE} peut servir à explorer ceci."


def table_column(path: str, header: str, column: int) -> list[str]:
    """Phrases entre guillemets d'une colonne d'un tableau du PRD, lues à la source."""
    lines = (ROOT / "docs/prd" / path).read_text(encoding="utf-8").splitlines()
    start = lines.index(header) + 2
    rows = []
    for line in lines[start:]:
        if not line.startswith("|"):
            break
        rows.append(line.split("|")[column])
    return [found for row in rows for found in quoted(row)]


def forbidden_by_the_prd() -> list[str]:
    never = table_column("02-serpentaire.md", "| À écrire | À ne jamais écrire |", 2)
    header = "| Facteur | Ce qu'on relit | Ce qu'on ne doit pas conclure |"
    conclusions = table_column("03-consequences.md", header, 3)
    seasons = table_column("03-consequences.md", "| Proposition héritée | Décision B13 |", 1)
    assert (len(never), len(conclusions), len(seasons)) == (6, 8, 6)
    return [*never, *conclusions, *seasons, *phrases_to_replace()]


def test_fr_19_a_valid_passage_is_accepted() -> None:
    assert check(VALID, MERCURY).accepted == ("p",)


def test_fr_19_every_forbidden_phrase_of_the_prd_is_blocked() -> None:
    """Ajoutée à un passage valide, chacune suffit à le bloquer."""
    for text in forbidden_by_the_prd():
        assert check(f"{VALID} {text}", MERCURY).blocked == ("p",), text


@pytest.mark.parametrize(
    "text",
    [
        "Mercure rend intelligent.",
        "Mercure porte une guérison.",
        "La Vierge est régie par Mercure.",
        "Mercure en Vierge relève de la terre.",
        "Mercure prédispose aux troubles anxieux.",
        "Une perte va survenir en mai prochain.",
        "Mercure est à douze degrés.",
        "Mercure annule les autres placements.",
        "Refuser cette lecture la confirme.",
        "Ta pensée est froide.",
        "Pourquoi fuyez-vous l'intimité ?",
        "Mercure trouve son complément dans le signe d'en face.",
        "Mercure en Ophiuchus.",
        "Chiron en Vierge.",
        "Mercure en ♌.",
        "Mеrcure en Vierge.",  # « е » cyrillique
        "Mercure en Li\u200bon.",
        "Mercure en maison XIIe.",
        "Mercure en maisons sept et neuf.",
        "Mercure et le Milieu du Ciel.",
        "Mercure dit « tout est clair ».",
        "Mercure 12.",
    ],
)
def test_fr_19_any_word_that_is_not_authorised_blocks_the_passage(text: str) -> None:
    assert "texte_absent" in codes(check(f"{VALID} {text}", MERCURY))


@pytest.mark.parametrize(
    ("text", "code"),
    [
        ("Mercure en Lion peut servir à explorer ceci.", "placement_absent"),
        ("MERCURE EN LION.", "texte_absent"),
        ("Mercure en Vierge et en Lion.", "placement_absent"),
        ("Mercure en maison XII.", "placement_absent"),
        ("Mercure et Mars.", "placement_absent"),
        ("Mercure en carré.", "aspect_absent"),
        ("Peut servir à explorer ceci, en Vierge.", "facteur_tu"),
        ("   ", "facteur_tu"),
    ],
)
def test_fr_19_an_unauthorised_fact_is_blocked(text: str, code: str) -> None:
    assert code in codes(check(text, MERCURY))


SQUARE = "expression.Sun-square-Mars"


def square_parts() -> tuple[dict[str, Any], str, str, str, str]:
    """Thème sans heure : les facteurs tiennent en un astre et un signe."""
    theme = scenario(ascendant=None)
    claim = plan(theme).claim(SQUARE)
    assert claim is not None
    return theme, "Soleil en Vierge", "Mars en Sagittaire", *claim.function  # type: ignore[return-value]


def test_fr_19_each_factor_keeps_its_place_and_its_function() -> None:
    theme, sun, mars, of_sun, of_mars = square_parts()
    for text in (
        f"{sun} en carré avec {mars}.",
        f"Le {sun} et {mars}, en carré.",
        f"{sun} : « {of_sun} », en carré avec {mars} : « {of_mars} ».",
        f"{sun} (« {of_sun} ») et {mars} (« {of_mars} »), en carré : peut servir à explorer ceci.",
    ):
        assert check(text, SQUARE, theme).findings == (), text
    for text in (
        "Soleil et Mars en Sagittaire, en carré.",
        "Le Soleil en carré avec Mars ; en Sagittaire, le Soleil.",
        "Soleil en Sagittaire, en carré avec Mars en Vierge.",
        f"{sun}, {mars}, en carré avec la Vierge.",
        f"{sun} en carré avec {mars}, en Mars.",
        f"« {of_mars} » : le {sun}, en carré avec {mars}.",
        f"{sun} : « {of_mars} », et {mars} : « {of_sun} », en carré.",
        f"{sun} et {mars}, en carré : « {of_sun} ».",
        f"{sun} et {mars} : « {of_mars} », en carré.",
        f"{sun} en carré avec le {sun} ; {mars}.",
        f"{mars} en carré avec {sun}, {mars}.",
    ):
        assert check(text, SQUARE, theme).blocked == ("p",), text


def test_fr_19_an_aspect_passage_names_its_two_points_and_its_aspect() -> None:
    """Pluton n'est jamais lu par son signe seul (onglet Conséquences § 8)."""
    theme = scenario(ascendant=None)
    name = "expression.Sun-sextile-Pluto"
    for text in (
        "Pluton en Serpentaire, en sextile.",
        "Soleil en Vierge et Pluton en Serpentaire.",
    ):
        assert codes(check(text, name, theme)) == {"facteur_tu"}


def test_fr_19_a_house_is_never_lent_to_the_ascendant() -> None:
    """L'Ascendant n'a pas de maison : il vient après l'astre qui en a une."""
    theme = scenario({**SKY, "Mercury": at("Leo", 0.1)})
    name = "synthesis.thread.Leo"
    house = ROMAN[house_in(theme, "Mercury") - 1]
    mercury = f"Mercure en Lion en maison {house}"
    assert check(f"{mercury} et l'Ascendant en Lion.", name, theme).findings == ()
    lent = check(f"L'Ascendant en Lion et {mercury}.", name, theme)
    assert codes(lent) == {"forme_absente"}


def test_fr_19_an_uncertain_house_is_said_and_never_lent() -> None:
    theme = scenario()
    theme["bodies"][0].update(house=None, possible_houses=[1, 2])
    claims = claims_of(plan(theme))
    for name in ("expression.Sun.Vir", SQUARE):
        assert "natal.Sun.house" in claims[name].missing
    mars = f"Mars en Sagittaire en maison {ROMAN[house_in(theme, 'Mars') - 1]}"
    assert check(f"{mars} et le Soleil en Vierge, en carré.", SQUARE, theme).findings == ()
    lent = check(f"Le Soleil en Vierge et {mars}, en carré.", SQUARE, theme)
    assert codes(lent) == {"forme_absente"}


def test_fr_19_a_condition_covers_every_factor_and_the_aspect() -> None:
    theme = scenario(ascendant=None)
    theme["aspects"][0]["status"] = "possible"
    _, sun, mars, *_ = square_parts()
    start = f"Si l'heure le confirme, {sun}"
    assert check(f"{start} et {mars}, en carré.", SQUARE, theme).findings == ()
    broken = f"Si l'heure le confirme. {sun} et {mars}, en carré."
    for text in (broken, f"{start}. {mars}, en carré.", f"{start} et {mars} ; en carré."):
        assert codes(check(text, SQUARE, theme)) == {"forme_absente"}


def test_fr_19_a_chart_without_ophiuchus_is_treated_alike() -> None:
    theme = scenario({**SKY, "Pluto": at("Cap", 0.2)})
    portrait = plan(theme)
    assert "Oph" not in {placed.sign_id for claim in portrait.claims for placed in claim.placements}
    assert reread(draft(portrait), theme).findings == ()


def test_fr_19_an_uncertain_sign_is_never_lent_by_its_neighbour() -> None:
    """« La Lune et le Soleil en Vierge » placerait la Lune, dont le signe n'est pas établi."""
    theme = tense()
    theme["bodies"][1].update(possible_signs=["Aqr", "Psc"], house=None, possible_houses=[7, 8])
    name = "expression.Sun-opposition-Moon"
    claim = plan(theme).claim(name)
    assert claim is not None and "natal.Moon.sign_id" in claim.missing
    house = ROMAN[house_in(theme, "Sun") - 1]
    sun = f"Soleil en Vierge en maison {house}"
    of_sun, of_moon = claim.function
    assert codes(check(f"Le {sun} et la Lune, en opposition.", name, theme)) == {"forme_absente"}
    lent = f"La Lune et le {sun}, en opposition."
    assert codes(check(lent, name, theme)) == {"forme_absente"}
    full = f"Le {sun} : « {of_sun} », et la Lune : « {of_moon} », en opposition."
    assert check(full, name, theme).findings == ()


@pytest.mark.parametrize(
    ("point", "sign_id", "good", "bad"),
    [
        ("Moon", "Cnc", "La Lune en Cancer.", "La Lune en Cancer avec le cancer."),
        ("Mars", "Sgr", "Mars en Sagittaire.", "Mars en Sagittaire, en mars."),
    ],
)
def test_fr_19_a_common_noun_is_not_a_factor(point: str, sign_id: str, good: str, bad: str) -> None:
    theme = scenario({**SKY, point: at(sign_id, 0.5)}, ascendant=None)
    name = f"{DIMENSIONS[point]}.{point}.{sign_id}"
    assert check(good, name, theme).findings == ()
    assert codes(check(bad, name, theme)) == {"texte_absent"}


def test_fr_19_unknown_claim_or_rule_is_blocked() -> None:
    unknown = Passage("p", VALID, "communication.Mercury.Leo", ("sign.Leo.operation",))
    assert codes(reread([unknown], scenario())) == {"proposition_absente"}
    for refs in ((), ("sign.Oph.operation",), ("point.Mercury.function",)):
        assert codes(reread([Passage("p", VALID, MERCURY, refs)], scenario())) == {"regle_absente"}


def test_fr_19_a_text_of_another_claim_is_blocked() -> None:
    other = BOOK.sheet("Oph").tensions.text
    assert "texte_absent" in codes(check(f"{VALID} « {other} »", MERCURY))


def test_fr_19_a_conditional_reading_must_say_so() -> None:
    theme = scenario()
    theme["bodies"][1].update(possible_signs=["Ari", "Tau"])
    name = "emotional_life.Moon.Tau"
    house = ROMAN[house_in(theme, "Moon") - 1]
    text = f"La Lune en Taureau en maison {house} peut servir à explorer ceci."
    assert codes(check(text, name, theme)) == {"incertitude_tue"}
    assert check(f"Si l'heure le confirme, {text}", name, theme).findings == ()
    # La condition précède le fait : elle ne rattrape pas une première phrase affirmée.
    late = f"{text} Si l'heure le confirme, {text}"
    assert codes(check(late, name, theme)) == {"forme_absente"}


def test_fr_19_repetitions_are_blocked_and_the_first_passage_kept() -> None:
    claim = plan().claim(MERCURY)
    assert claim is not None
    texts = {"a": VALID, "b": VALID.replace(" peut", ", peut")}
    twice = [Passage(name, text, MERCURY, claim.rule_refs) for name, text in texts.items()]
    report = reread(twice, scenario())
    assert report.accepted == ("a",) and codes(report) == {"repetition"}


# --- Sur de vrais calculs ---------------------------------------------------------------------------


@pytest.mark.donnees
@pytest.mark.parametrize(
    "changes",
    [
        {},
        {"time_status": "uncertain", "time_uncertainty_seconds": 7200.0},
        {"time_status": "unknown", "time_local": None},
        {"date_local": "2026-10-25", "time_local": "02:30:00"},
    ],
    ids=["connue", "incertaine", "inconnue", "ambiguë"],
)
def test_fr_19_computed_charts_give_traceable_drafts(changes: dict[str, object]) -> None:
    birth = BirthInput.from_record(
        {
            "date_local": "2026-06-10",
            "time_local": "09:30:00",
            "time_status": "known",
            "timezone": "Europe/Paris",
            "latitude_deg": 48.8566,
            "longitude_deg": 2.3522,
            **changes,
        }
    )
    chart = natal.as_record(natal.sun_sign_chart(birth))
    richer = natal.as_record(
        natal.sun_sign_chart(birth, optional_points=("LunarNode", "LunarApogee"))
    )
    plans = build(chart, BOOK)
    assert len(plans) == len(chart["scenarios"])
    for rank, portrait in enumerate(plans):
        assert verify(draft(portrait), chart, BOOK, LINKS, scenario=rank).findings == ()
        assert all(portrait.versions[key] is not None for key in TRACED_VERSIONS)
        assert portrait.conditional == chart["scenarios"][rank]["conditional"]
        # Contrôle direct sur le thème : `verify` refait les propositions avec le même code.
        theme = chart["scenarios"][rank]
        status = {f"natal.{a['aspect_id']}": a["status"] for a in theme["aspects"]}
        for claim in portrait.claims:
            if claim.kind == "aspect" and len(plans) == 1:
                stable = status[claim.aspect_refs[0]] == "certain"
                assert claim.input_status == ("stable" if stable else "conditional")
        for body in theme["bodies"]:
            if len(body["possible_signs"]) > 1:
                assert body["body"] not in {
                    placed.point
                    for name in portrait.threads
                    for placed in claims_of(portrait)[name].placements
                }
        without_time = changes.get("time_status") == "unknown"
        assert ({"natal.ascendant", "natal.houses"} <= set(portrait.missing)) == without_time
    # Les points optionnels n'y entrent pas.
    assert [plan.claims for plan in build(richer, BOOK)] == [plan.claims for plan in plans]
