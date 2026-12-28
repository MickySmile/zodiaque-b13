"""Texte du portrait (FR-19, FR-12) : un assemblage, sans modèle de langage (décision 0019).

Chaque proposition de `portrait` donne une phrase ou deux : ses facteurs, ses textes transcrits,
et les formules de `liaisons.toml` entre eux. Le vérificateur relit tout ; un passage qu'il refuse
est rendu sans son texte, avec la raison.

Lot 5 (décision 0022, option C) : chaque texte, formule de liaison comprise, prend l'une de ses
formes relues (`referentiel/variantes.yaml`), tirée de l'empreinte de la saisie et de sa clé.
"""

from __future__ import annotations

import hashlib
import tomllib
from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict, dataclass
from functools import cache
from pathlib import Path
from typing import Any

from moteur.portrait import CORE, Claim, PlacedPoint, Portrait, build
from moteur.referentiel import Referentiel, Variants
from moteur.verifier import ASPECTS, POINTS, ROMAN, Links, Passage, verify

PHRASES_FILE = Path(__file__).with_name("liaisons.toml")
TEXTS = ("mode", "house", "aspect", "resource", "tension", "question")
KINDS = ("thread", "aspect", "house", "tension", "resource", "introspection")
THREADS = "threads"
INTROSPECTION = "introspection"

_NAMES = {point: name for name, point in POINTS.items()}
_ASPECT_NAMES = {kind: name for name, kind in ASPECTS.items()}
_ARTICLES = {"Sun": "le ", "Moon": "la ", "ascendant": "l'"}

Choose = Callable[[str], str]


def _same(text: str) -> str:
    return text


@dataclass(frozen=True)
class Phrases:
    """Formules de liaison : des données relues, versionnées, qui n'affirment rien."""

    version: str
    condition: str
    function: str
    texts: Mapping[str, str]
    kinds: Mapping[str, str]

    def neutral(self) -> tuple[str, ...]:
        return (*self.texts.values(), *self.kinds.values())

    def chosen(self, choose: Choose) -> Phrases:
        return Phrases(
            version=self.version,
            condition=choose(self.condition),
            function=choose(self.function),
            texts={key: choose(text) for key, text in self.texts.items()},
            kinds={key: choose(text) for key, text in self.kinds.items()},
        )


@cache
def load_phrases() -> Phrases:
    phrases = Phrases(**tomllib.loads(PHRASES_FILE.read_text(encoding="utf-8")))
    if tuple(phrases.texts) != TEXTS or tuple(phrases.kinds) != KINDS:
        raise ValueError("liaisons.toml : une formule attendue manque, ou une autre est en trop")
    return phrases


def links(referentiel: Referentiel) -> Links:
    """Les formules admises par le vérificateur : chacune sous toutes ses formes relues."""
    phrases, forms = load_phrases(), referentiel.variants.forms
    return Links(
        neutral=tuple(form for text in phrases.neutral() for form in forms(text)),
        conditional=forms(phrases.condition),
        function=forms(phrases.function),
    )


def _chooser(seed: str, variants: Variants) -> Choose:
    """Une forme par texte, tirée de l'empreinte de la saisie et de la clé du texte : une même
    saisie donne toujours le même texte, et deux textes ne suivent pas toujours le même rang."""

    def choose(text: str) -> str:
        found = variants.find(text)
        if found is None:
            return text
        key, forms = found
        digest = hashlib.sha256(f"{seed}|{key}".encode()).digest()
        return forms[int.from_bytes(digest[:8], "big") % len(forms)]

    return choose


def _upper(text: str) -> str:
    return text[:1].upper() + text[1:]


def _lower(text: str) -> str:
    return text[:1].lower() + text[1:]


def _bare(text: str) -> str:
    """Un texte transcrit sans ses guillemets ni son point : la phrase lui donne les siens."""
    return text.strip("« ».")


def _factor(
    placed: PlacedPoint, functions: Mapping[str, str], referentiel: Referentiel, label: str
) -> str:
    text = _ARTICLES.get(placed.point, "") + _NAMES[placed.point]
    if placed.sign_id is not None:
        text += f" en {referentiel.sheet(placed.sign_id).name}"
    if placed.house is not None:
        text += f" en maison {ROMAN[placed.house - 1]}"
    if placed.point in functions:
        text += f" ({label} : {_lower(_bare(functions[placed.point]))})"
    return text


def _functions(claim: Claim, referentiel: Referentiel) -> dict[str, str]:
    """Fonction de chaque astre. Le PRD en écrit une seule pour Uranus, Neptune et Pluton : un
    aspect ne la prête pas à l'un des trois. Le portrait n'en lit aucun si un signe est incertain,
    là où le vérificateur exigerait les fonctions (0021)."""
    points = {placed.point for placed in claim.placements}
    rows = [
        row
        for row in referentiel.interpretation.point_functions.rows
        if points & set(row.points) and row.reread in claim.function
    ]
    if claim.aspect is not None and any(len(row.points) > 1 for row in rows):
        return {}
    return {point: row.reread for row in rows for point in row.points if row.reread}


def _factors(claim: Claim, referentiel: Referentiel, label: str, choose: Choose) -> str:
    functions = {point: choose(text) for point, text in _functions(claim, referentiel).items()}
    items = [_factor(placed, functions, referentiel, label) for placed in claim.placements]
    if claim.aspect is not None:
        return f" en {_ASPECT_NAMES[claim.aspect.kind]} avec ".join(items)
    return " et ".join([", ".join(items[:-1]), items[-1]] if len(items) > 1 else items)


def _quoted(texts: Sequence[str]) -> str:
    return " ; ".join(f"« {_bare(text)} »" for text in texts)


def _text(
    claim: Claim, referentiel: Referentiel, phrases: Phrases, chapter: str, choose: Choose
) -> str:
    """Les facteurs, puis chaque texte de la proposition derrière sa formule."""
    opening = _factors(claim, referentiel, phrases.function, choose)
    if claim.input_status == "conditional":
        opening = f"{phrases.condition}, {opening}"
    context = "aspect" if claim.kind == "aspect" else "house"
    values = {
        "mode": claim.mode,
        context: claim.context,
        "resource": claim.resource,
        "tension": claim.tension,
        "question": claim.question,
    }
    given = {name: tuple(map(choose, texts)) for name, texts in values.items() if texts}
    if claim.kind == "placement":
        if chapter == INTROSPECTION:
            question = _quoted(given.pop("question"))
            return f"{_upper(opening)} {phrases.kinds[INTROSPECTION]} : {question}"
        if claim.placements[0].point in CORE:
            given.pop("question")  # donnée au chapitre « introspection »
        lead = f" {phrases.texts['mode']} {_quoted(given.pop('mode'))}"
    elif claim.kind == "thread":
        lead = f" {phrases.kinds['thread']} : {_quoted(given.pop('mode'))}"
    elif claim.kind in ("tension", "resource"):
        lead = f" : {phrases.kinds[claim.kind]}, {_quoted(given.pop(claim.kind))}"
    else:
        lead = f" : {phrases.kinds[claim.kind]}"
    rest = [f"{_upper(phrases.texts[name])} : {_quoted(texts)}" for name, texts in given.items()]
    return ". ".join([_upper(opening) + lead, *rest]) + ("" if "question" in given else ".")


def _sections(portrait: Portrait) -> list[tuple[str, tuple[str, ...]]]:
    """Les fils d'abord, hors chapitre (0018, point 1), puis les huit chapitres."""
    return [
        (THREADS, portrait.threads),
        *((chapter.chapter_id, chapter.claim_ids) for chapter in portrait.chapters),
    ]


def _scenario(
    record: Mapping[str, Any], portrait: Portrait, rank: int, referentiel: Referentiel
) -> dict[str, Any]:
    original = load_phrases()
    choose = _chooser(str(record["manifest"].get("chart_input_hash") or ""), referentiel.variants)
    phrases = original.chosen(choose)
    claims = {claim.claim_id: claim for claim in portrait.claims}
    drafts = {
        section_id: [
            Passage(
                f"{section_id}.{claim_id}",
                _text(claims[claim_id], referentiel, phrases, section_id, choose),
                claim_id,
                claims[claim_id].rule_refs,
            )
            for claim_id in claim_ids
        ]
        for section_id, claim_ids in _sections(portrait)
    }
    report = verify(
        [passage for group in drafts.values() for passage in group],
        record,
        referentiel,
        links(referentiel),
        scenario=rank,
    )
    accepted = set(report.accepted)
    kept = [
        claims[p.claim_id] for group in drafts.values() for p in group if p.passage_id in accepted
    ]
    return {
        "fold": record["scenarios"][rank].get("fold", rank),
        "sections": [
            {
                "section_id": section_id,
                "passages": [
                    _passage(
                        passage,
                        claims[passage.claim_id],
                        passage.text
                        != _text(
                            claims[passage.claim_id], referentiel, original, section_id, _same
                        ),
                    )
                    for passage in group
                    if passage.passage_id in accepted
                ],
            }
            for section_id, group in drafts.items()
        ],
        "blocked": [
            {
                "passage_id": passage.passage_id,
                "section_id": section_id,
                "claim_id": passage.claim_id,
                "codes": sorted(
                    {f.code for f in report.findings if f.passage_id == passage.passage_id}
                ),
            }
            for section_id, group in drafts.items()
            for passage in group
            if passage.passage_id not in accepted
        ],
        "missing": list(portrait.missing),
        "caveats": list(dict.fromkeys(caveat for claim in kept for caveat in claim.caveats)),
        "conditional": portrait.conditional,
    }


def _passage(passage: Passage, claim: Claim, reworded: bool) -> dict[str, Any]:
    """FR-12 : la phrase, avec les facteurs à surligner et les règles qui l'autorisent.
    `reviewed_rewording` : la phrase cite au moins une variante relue (décision 0022)."""
    aspect = claim.aspect_refs[0].removeprefix("natal.") if claim.aspect_refs else None
    return {
        "passage_id": passage.passage_id,
        "claim_id": claim.claim_id,
        "text": passage.text,
        "placements": [asdict(placed) for placed in claim.placements],
        "aspect_id": aspect,
        "rule_refs": list(claim.rule_refs),
        "provenance": list(claim.provenance),
        "input_status": claim.input_status,
        "epistemic_status": claim.epistemic_status,
        "reviewed_rewording": reworded,
    }


def compose(record: Mapping[str, Any], referentiel: Referentiel) -> dict[str, Any]:
    """Le portrait d'un thème (`natal.as_record`), un texte par scénario, vérifié."""
    portraits = build(record, referentiel)
    generator = f"{load_phrases().version}+{referentiel.variants.version}"
    versions = {**portraits[0].versions, "text_generator_version": generator}
    return {
        "scenarios": [
            _scenario(record, portrait, rank, referentiel)
            for rank, portrait in enumerate(portraits)
        ],
        "timezone_caveat": record["timezone_caveat"],
        "manifest": {**record["manifest"], **versions},
    }
