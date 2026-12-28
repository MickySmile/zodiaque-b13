"""Vérificateur du portrait (FR-19) : aucun placement, règle ni événement non autorisé.

Référence : annexe technique § G et § I ; onglet Serpentaire § 11 ; onglet Conséquences § 3 et § 9 ;
décision 0018. Il refait lui-même les propositions depuis le thème, puis lit chaque passage.

Il ne cherche pas les mots interdits : il n'admet que les mots autorisés. Un passage ne contient que
les textes transcrits de sa proposition, ses facteurs au complet, et des formules de liaison déclarées. Tout
le reste le bloque, sans qu'il faille l'avoir prévu.
"""

from __future__ import annotations

import re
from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from moteur.portrait import RELATION_CAVEAT, Claim, PlacedPoint, build
from moteur.referentiel import Referentiel


@dataclass(frozen=True)
class Passage:
    """Un passage du portrait, la proposition qu'il porte et les règles dont il se réclame."""

    passage_id: str
    text: str
    claim_id: str
    rule_refs: tuple[str, ...]


@dataclass(frozen=True)
class Links:
    """Formules de liaison admises. Des données relues, jamais ajoutées par le générateur."""

    neutral: Collection[str]
    conditional: Collection[str]  # exigées par une lecture conditionnelle
    function: Collection[
        str
    ] = ()  # étiquette admise devant la fonction d'un astre, et là seulement


@dataclass(frozen=True)
class Finding:
    passage_id: str
    code: str
    detail: str


@dataclass(frozen=True)
class Report:
    accepted: tuple[str, ...]
    findings: tuple[Finding, ...]

    @property
    def blocked(self) -> tuple[str, ...]:
        return tuple(dict.fromkeys(finding.passage_id for finding in self.findings))


POINTS = {
    "Soleil": "Sun",
    "Lune": "Moon",
    "Ascendant": "ascendant",
    "Mercure": "Mercury",
    "Vénus": "Venus",
    "Mars": "Mars",
    "Jupiter": "Jupiter",
    "Saturne": "Saturn",
    "Uranus": "Uranus",
    "Neptune": "Neptune",
    "Pluton": "Pluto",
}
ASPECTS = {
    "conjonction": "conjunction",
    "sextile": "sextile",
    "carré": "square",
    "trigone": "trine",
    "opposition": "opposition",
}
ROMAN = ("I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII")
# Mots-outils qui joignent deux facteurs, sans rien affirmer.
JOINTS = {"et", "le", "la", "l", "avec", "au", "à"}
WORD = re.compile(r"[^\s|.,;:!?()«»'–-]+")
GAP = " | "
# Ponctuation et mots-outils entre deux éléments ; sans fin de phrase, la condition vaut pour tous.
_WORDS = rf"(?i:{'|'.join(sorted(JOINTS))})(?!\w)"
JOIN = rf"(?:[\s.,;:!?()«»'–-]|{_WORDS})*"
SAME_SENTENCE = rf"(?:[\s,:()«»'–-]|{_WORDS})*"


def _plain(text: str) -> str:
    return " ".join(text.replace("’", "'").split())


def _any(phrases: Iterable[str]) -> str:
    """Ces expressions, la plus longue d'abord, sans égard à la casse. Un texte transcrit perd ses
    guillemets et son point final : la ponctuation s'adapte."""
    ordered = sorted((_plain(phrase).strip("« ».") for phrase in phrases), key=len, reverse=True)
    return "(?i:" + ("|".join(map(re.escape, ordered)) or "(?!)") + ")"


def _factor(
    placed: PlacedPoint, claim: Claim, referentiel: Referentiel, links: Links
) -> tuple[str, str]:
    """L'astre avec tout son placement, dans sa casse ; puis sa fonction, juste après lui.

    « Soleil et Mars en Sagittaire » ne dit pas où est le Soleil : l'astre seul n'est pas admis.
    """
    name = next(name for name, point in POINTS.items() if point == placed.point)
    if placed.sign_id is not None:
        name += f" en {referentiel.sheet(placed.sign_id).name}"
    if placed.house is not None:
        name += f" en maison {ROMAN[placed.house - 1]}"
    rows = referentiel.interpretation.point_functions.rows
    own = [
        form
        for r in rows
        if placed.point in r.points and r.reread in claim.function
        for form in referentiel.variants.forms(r.reread)
    ]
    label = rf"(?:{_any(links.function)}[\s:«]*)?" if links.function else ""
    return rf"{re.escape(name)}(?!\w)", rf"[\s:,(«]*{label}{_any(own)}(?!\w)"


def _texts(claim: Claim, referentiel: Referentiel) -> list[str]:
    """Les textes de la proposition hors fonctions, chacun sous ses formes relues (0022)."""
    return [
        form
        for text in claim.texts()
        if text not in claim.function
        for form in referentiel.variants.forms(text)
    ]


def _form(
    claim: Claim, factors: Sequence[tuple[str, str]], kind: str, links: Links, texts: list[str]
) -> str:
    """La seule forme admise : la condition en tête, chaque facteur une fois et dans l'ordre,
    l'aspect entre eux ou après eux, puis les textes et les liaisons.

    Les fonctions sont données pour tous les astres ou pour aucun ; elles sont exigées si un signe
    est incertain, sinon « la Lune et le Soleil en Vierge » placerait la Lune."""

    def sequence(items: Sequence[str]) -> str:
        if not kind:
            return SAME_SENTENCE.join(items)
        first, second = items
        return f"(?:{first}{SAME_SENTENCE}{second}{SAME_SENTENCE}{kind}|{first}{SAME_SENTENCE}{kind}{SAME_SENTENCE}{second})"

    choices = [sequence([name + function for name, function in factors])]
    if all(placed.sign_id is not None for placed in claim.placements):
        choices.append(sequence([name for name, _ in factors]))
    condition = _any(links.conditional) if claim.input_status == "conditional" else ""
    tail = rf"(?:{JOIN}{_any([*texts, *links.neutral])}(?!\w))*"
    return f"{JOIN}{condition}{SAME_SENTENCE}(?:{'|'.join(choices)}){tail}{JOIN}"


def _check(
    passage: Passage, claim: Claim | None, referentiel: Referentiel, links: Links
) -> Iterable[tuple[str, str]]:
    if claim is None:
        yield "proposition_absente", passage.claim_id
        return
    if not claim.rule_refs or set(passage.rule_refs) != set(claim.rule_refs):
        yield "regle_absente", "les règles déclarées ne sont pas celles de la proposition"
    if RELATION_CAVEAT in claim.missing:
        yield "reserve_absente", RELATION_CAVEAT  # condition posée par la décision 0017

    factors = [_factor(placed, claim, referentiel, links) for placed in claim.placements]
    expected = {
        placed.point: f"{name}(?:{function})?"
        for placed, (name, function) in zip(claim.placements, factors, strict=True)
    }
    kind = ""
    if claim.aspect is not None:
        name = next(name for name, value in ASPECTS.items() if value == claim.aspect.kind)
        kind = expected["aspect"] = rf"(?i:(?:en )?{name})(?!\w)"
    if claim.input_status == "conditional":
        expected["condition"] = _any(links.conditional)
    texts = _texts(claim, referentiel)
    # Une seule lecture, de gauche à droite : ce qu'un texte transcrit contient n'est pas relu.
    allowed = "|".join(
        [_any([*texts, *links.neutral]), *(f"(?P<{key}>{item})" for key, item in expected.items())]
    )
    found: set[str] = set()

    def accept(match: re.Match[str]) -> str:
        found.add(match.lastgroup or "")
        return GAP

    text = _plain(passage.text)
    rest = re.sub(rf"(?<!\w)(?:{allowed})(?!\w)", accept, text)
    for key in expected.keys() - found:
        code = "incertitude_tue" if key == "condition" else "facteur_tu"
        yield code, key

    unknown = [word for word in WORD.findall(rest) if word.lower() not in JOINTS]
    places = {*POINTS, *(sheet.name for sheet in referentiel.sheets), *ROMAN, "maison"}
    for code, words in (
        ("placement_absent", [word for word in unknown if word in places]),
        ("aspect_absent", [word for word in unknown if word.lower() in ASPECTS]),
        ("texte_absent", [w for w in unknown if w not in places and w.lower() not in ASPECTS]),
    ):
        if words:
            yield code, " ".join(words)
    if (
        not unknown
        and found >= expected.keys()
        and not re.fullmatch(_form(claim, factors, kind, links, texts), text)
    ):
        yield "forme_absente", "facteurs répétés, ou fonction et condition mal placées"


def verify(
    passages: Sequence[Passage],
    record: Mapping[str, Any],
    referentiel: Referentiel,
    links: Links,
    scenario: int = 0,
) -> Report:
    """Contrôle un portrait contre le thème actuel ; un texte périmé est donc bloqué aussi."""
    portrait = build(record, referentiel)[scenario]
    findings: list[Finding] = []
    seen: set[str] = set()
    for passage in passages:
        found = list(_check(passage, portrait.claim(passage.claim_id), referentiel, links))
        plain = " ".join(WORD.findall(_plain(passage.text).casefold()))
        if plain in seen:
            found.append(("repetition", "passage déjà donné"))
        seen.add(plain)
        findings += [Finding(passage.passage_id, code, detail) for code, detail in found]
    blocked = {finding.passage_id for finding in findings}
    accepted = tuple(p.passage_id for p in passages if p.passage_id not in blocked)
    return Report(accepted, tuple(findings))
