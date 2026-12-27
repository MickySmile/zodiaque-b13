"""Propositions du portrait (FR-19) : unités de sens traçables, avant tout paragraphe.

Référence : annexe technique § F (« Proposition interprétative ») et § I (grammaire, hiérarchie,
synthèse) ; décision 0018 (conventions que le PRD laisse ouvertes).

Le module lit un scénario déjà calculé (`natal.as_record`) et le référentiel. Il ne calcule aucune
position et ne rédige rien : chaque texte est celui du référentiel, chaque manque est listé.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass, replace
from functools import cached_property
from typing import Any, Literal

from moteur.accents import ACCENTS_RULESET_ID, WEIGHTS
from moteur.referentiel import Entry, Referentiel, SignRelation

PORTRAIT_RULESET_ID = "b13_portrait_rules_v1"
MAX_THREADS = 3
RELATION_CAVEAT = "sign_relations.caveat"

CHAPTERS = (
    "expression",
    "emotional_life",
    "communication",
    "relationships",
    "action",
    "aspirations",
    "tensions",
    "introspection",
)
# Chapitre de chaque point, dans l'ordre de la hiérarchie éditoriale (annexe § I ; 0018, point 1).
DIMENSIONS = {
    "Sun": "expression",
    "Moon": "emotional_life",
    "ascendant": "expression",
    "Mercury": "communication",
    "Venus": "relationships",
    "Mars": "action",
    "Jupiter": "aspirations",
    "Saturn": "aspirations",
}
CORE = ("Sun", "Moon", "ascendant")
FAST = (*CORE, "Mercury", "Venus", "Mars")
CONTEXT = ("Uranus", "Neptune", "Pluto")
# Versionnement minimal d'un portrait (annexe § F), repris du manifeste du thème.
TRACED_VERSIONS = (
    "calculation_engine_version",
    "ephemeris_id_and_hash",
    "time_data_version",
    "timezone_database_version",
    "boundary_model_id_and_hash",
    "chart_input_hash",
)
_ORDER = {point: rank for rank, point in enumerate((*DIMENSIONS, *CONTEXT))}

Texts = tuple[str, ...]
Kind = Literal["placement", "house", "aspect", "thread", "tension", "resource"]
Relation = Literal["reinforcement", "nuance", "tension", "context"]


@dataclass(frozen=True)
class PlacedPoint:
    """Un point tel que la proposition l'autorise : `None` si le signe ou la maison est incertain."""

    point: str
    sign_id: str | None
    house: int | None


@dataclass(frozen=True)
class AspectFact:
    kind: str
    first: str
    second: str


@dataclass(frozen=True)
class Claim:
    """Une proposition : ses faits, ses règles, leurs textes, et ce qui manque."""

    claim_id: str
    kind: Kind
    dimension: str
    relation: Relation | None
    sources: Texts  # propositions reliées par la synthèse
    placements: tuple[PlacedPoint, ...]
    aspect: AspectFact | None
    function: Texts
    mode: Texts
    resource: Texts
    tension: Texts
    question: Texts
    context: Texts  # domaine de la maison, sens de l'aspect : absents aujourd'hui
    caveats: Texts  # réserves du PRD, à afficher avec ces textes
    conditions: Texts
    placement_refs: Texts
    aspect_refs: Texts
    rule_refs: Texts
    missing: Texts
    provenance: Texts
    input_status: Literal["stable", "conditional"]
    epistemic_status: Literal["symbolic_proposal"] = "symbolic_proposal"

    def texts(self) -> Texts:
        """Tout ce que la proposition permet de citer, mot pour mot."""
        return (
            *self.function,
            *self.mode,
            *self.resource,
            *self.tension,
            *self.question,
            *self.context,
            *self.caveats,
        )


@dataclass(frozen=True)
class Chapter:
    chapter_id: str
    claim_ids: Texts


@dataclass(frozen=True)
class Portrait:
    """Le plan : ce qu'un texte a le droit de dire, et rien de plus."""

    claims: tuple[Claim, ...]
    chapters: tuple[Chapter, ...]
    threads: Texts
    structuring_tension: str | None
    articulation_resource: str | None
    set_aside: Texts  # fils, tensions et ressources possibles, non retenus
    missing: Texts
    conditional: bool  # instant au-delà des tables de temps
    timezone_caveat: str | None  # réserve des fuseaux avant 1970 (0011)
    versions: dict[str, object]

    def claim(self, claim_id: str) -> Claim | None:
        return next((claim for claim in self.claims if claim.claim_id == claim_id), None)

    def as_record(self) -> dict[str, Any]:
        return asdict(self)


class _Draft:
    """Réunit les textes, les références, les provenances et les manques d'une proposition."""

    def __init__(self) -> None:
        self.rules: list[str] = []
        self.missing: list[str] = []
        self.provenance: list[str] = []
        self.caveats: list[str] = []

    def rule(self, ref: str, texts: Texts, provenance: Iterable[str]) -> Texts:
        if texts:
            self.rules.append(ref)
            self.provenance += provenance
        else:
            self.missing.append(ref)
        return texts


@dataclass(frozen=True)
class _Rulebook:
    referentiel: Referentiel

    @cached_property
    def shared(self) -> frozenset[str]:
        """Rubriques transcrites pour les 13 signes : les autres ne servent à aucun (0018, point 9)."""
        absent = {name for sheet in self.referentiel.sheets for name in sheet.missing()}
        return frozenset(self.referentiel.sheets[0].core()) - absent

    @cached_property
    def relations(self) -> dict[frozenset[str], SignRelation]:
        rows = self.referentiel.interpretation.sign_relations.rows
        return {frozenset(row.signs): row for row in rows}

    def function(self, draft: _Draft, point: str) -> Texts:
        block = self.referentiel.interpretation.point_functions
        texts = tuple(row.reread for row in block.rows if point in row.points)
        draft.caveats.append(block.caveat)
        return draft.rule(f"point.{point}.function", texts, block.provenance)

    def sign(self, draft: _Draft, sign_id: str, name: str) -> Texts:
        entry = self.referentiel.sheet(sign_id).core()[name]
        texts = _content(entry) if name in self.shared else ()
        return draft.rule(f"sign.{sign_id}.{name}", texts, entry.provenance or ())

    def entry(self, draft: _Draft, ref: str, entry: Entry) -> Texts:
        return draft.rule(ref, _content(entry), entry.provenance or ())

    def relation(
        self, draft: _Draft, row: SignRelation, name: Literal["affinity", "tension"]
    ) -> Texts:
        block = self.referentiel.interpretation.sign_relations
        if block.caveat is None:  # réserve du PRD à reprendre avant tout affichage (0017)
            draft.missing.append(RELATION_CAVEAT)
        draft.caveats += [text for text in (block.caveat, block.closing) if text is not None]
        text = (row.affinity if name == "affinity" else row.tension,)
        return draft.rule(f"sign_relation.{'-'.join(row.signs)}.{name}", text, block.provenance)


def _content(entry: Entry) -> Texts:
    if entry.table is not None:
        raise ValueError("une rubrique en tableau ne donne pas de proposition")
    return entry.items or ((entry.text,) if entry.text is not None else ())


def _unique(values: Iterable[str]) -> Texts:
    return tuple(dict.fromkeys(values))


def _claim(
    draft: _Draft,
    claim_id: str,
    kind: Kind,
    dimension: str,
    placements: Sequence[PlacedPoint],
    *,
    stable: bool,
    texts: Mapping[str, Texts],
    relation: Relation | None = None,
    aspect: tuple[str, AspectFact] | None = None,
    sources: Iterable[str] = (),
) -> Claim:
    # Sans maison, en dernier : « l'Ascendant et Mercure en maison XII » placerait l'Ascendant.
    placements = sorted(placements, key=lambda placed: placed.house is None)
    conditions = []
    for placed in placements:
        if placed.sign_id is not None:
            conditions.append(f"{placed.point}.sign_id == {placed.sign_id}")
        else:
            draft.missing.append(f"natal.{placed.point}.sign_id")  # signe incertain, jamais tu
        if placed.house is not None:
            conditions.append(f"{placed.point}.house == {placed.house}")
    if aspect is not None:
        conditions.append(f"aspect == {aspect[0]}")
    empty: Texts = ()
    return Claim(
        claim_id=claim_id,
        kind=kind,
        dimension=dimension,
        relation=relation,
        sources=tuple(sources),
        placements=tuple(placements),
        aspect=None if aspect is None else aspect[1],
        function=texts.get("function", empty),
        mode=texts.get("mode", empty),
        resource=texts.get("resource", empty),
        tension=texts.get("tension", empty),
        question=texts.get("question", empty),
        context=texts.get("context", empty),
        caveats=_unique(draft.caveats),
        conditions=tuple(conditions),
        placement_refs=tuple(f"natal.{placed.point}" for placed in placements),
        aspect_refs=() if aspect is None else (f"natal.{aspect[0]}",),
        rule_refs=_unique(draft.rules),
        missing=_unique(draft.missing),
        provenance=tuple(sorted(set(draft.provenance))),
        input_status="stable" if stable else "conditional",
    )


def _points(scenario: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    """Les dix objets, et l'Ascendant s'il est calculé. Ni MC, ni points optionnels."""
    found = {body["body"]: body for body in scenario["bodies"]}
    ascendant = scenario["angles"]["ascendant"]
    if ascendant is not None:
        found["ascendant"] = ascendant
    return found


def _certain(name: str, point: Mapping[str, Any]) -> PlacedPoint:
    signs = point["possible_signs"]
    return PlacedPoint(name, signs[0] if len(signs) == 1 else None, point.get("house"))


def _placement_claims(book: _Rulebook, name: str, point: Mapping[str, Any]) -> list[Claim]:
    """Une proposition par signe possible, puis une par maison possible si elle n'est pas certaine."""
    dimension, claims = DIMENSIONS[name], []
    signs, house = point["possible_signs"], point.get("house")
    for sign_id in signs:
        draft = _Draft()
        texts = {
            "function": book.function(draft, name),
            "mode": book.sign(draft, sign_id, "operation"),
            "resource": book.sign(draft, sign_id, "resources"),
            "tension": book.sign(draft, sign_id, "tensions"),
            "question": book.sign(draft, sign_id, "introspection_question"),
        }
        if house is not None:
            texts["context"] = _house_domain(book, draft, house)
        _uncertain_house(draft, name, point)
        claims.append(
            _claim(
                draft,
                f"{dimension}.{name}.{sign_id}",
                "placement",
                dimension,
                [PlacedPoint(name, sign_id, house)],
                stable=len(signs) == 1,
                texts=texts,
            )
        )
    for possible in point.get("possible_houses", ()) if house is None else ():
        draft = _Draft()
        function = book.function(draft, name)
        domain = _house_domain(book, draft, possible)
        claims.append(
            _claim(
                draft,
                f"{dimension}.{name}.house_{possible}",
                "house",
                dimension,
                [PlacedPoint(name, _certain(name, point).sign_id, possible)],
                stable=False,
                texts={"function": function, "context": domain},
            )
        )
    return claims


def _uncertain_house(draft: _Draft, name: str, point: Mapping[str, Any]) -> None:
    if len(point.get("possible_houses", ())) > 1:
        draft.missing.append(f"natal.{name}.house")


def _house_domain(book: _Rulebook, draft: _Draft, house: int) -> Texts:
    entry = book.referentiel.interpretation.house_domains[str(house)]
    return book.entry(draft, f"house.{house}.domain", entry)


def _aspect_claims(
    book: _Rulebook, scenario: Mapping[str, Any], points: Mapping[str, Mapping[str, Any]]
) -> list[Claim]:
    claims = []
    for aspect in scenario["aspects"]:
        ends = (aspect["first"], aspect["second"])
        if not _significant(ends, points):
            continue
        ends = tuple(sorted(ends, key=_ORDER.__getitem__))
        draft = _Draft()
        function = tuple(text for end in ends for text in book.function(draft, end))
        for end in ends:
            _uncertain_house(draft, end, points[end])
        meaning = book.referentiel.interpretation.aspect_meanings[aspect["kind"]]
        sense = book.entry(draft, f"aspect.{aspect['kind']}.meaning", meaning)
        dimension = DIMENSIONS[ends[0]]
        claims.append(
            _claim(
                draft,
                f"{dimension}.{aspect['aspect_id']}",
                "aspect",
                dimension,
                [_certain(end, points[end]) for end in ends],
                stable=aspect["status"] == "certain",
                texts={"function": _unique(function), "context": sense},
                relation="context",
                aspect=(aspect["aspect_id"], AspectFact(aspect["kind"], *ends)),
            )
        )
    return claims


def _significant(ends: tuple[str, str], points: Mapping[str, Mapping[str, Any]]) -> bool:
    """Deux fonctions définies ; une planète lente seulement avec un objet rapide ou l'Ascendant,
    et jamais si un signe est incertain : sa fonction, commune aux trois, serait prêtée à une (0021)."""
    if not all(end in _ORDER for end in ends):
        return False
    if not any(end in CONTEXT for end in ends):
        return True
    certain = all(len(points[end]["possible_signs"]) == 1 for end in ends)
    return certain and any(end in FAST for end in ends)


def _weight(claims: Iterable[Claim]) -> float:
    """Poids des accents ; l'Ascendant est hors score."""
    return sum(WEIGHTS.get(placed.point, 0.0) for claim in claims for placed in claim.placements)


def _synthesis(
    book: _Rulebook, placed: Sequence[Claim], aspects: Sequence[Claim]
) -> tuple[list[Claim], list[Claim], list[Claim]]:
    """Fils, tensions et ressources possibles, du plus au moins prioritaire. Faits certains seuls."""
    by_sign: dict[str, list[Claim]] = {}
    for claim in placed:
        sign_id = claim.placements[0].sign_id
        if claim.kind == "placement" and claim.input_status == "stable" and sign_id is not None:
            by_sign.setdefault(sign_id, []).append(claim)
    by_point = {claim.placements[0].point: claim for group in by_sign.values() for claim in group}

    def ranked(found: list[tuple[float, Claim]]) -> list[Claim]:
        # Tri stable : à égalité, l'ordre des entrées (objets, ou tableau des relations).
        return [claim for _, claim in sorted(found, key=lambda item: -item[0])]

    threads, tensions, resources = [], [], []
    for sign_id, group in by_sign.items():
        if len(group) < 2:
            continue
        draft = _Draft()
        mode = book.sign(draft, sign_id, "operation")
        claim = _claim(
            draft,
            f"synthesis.thread.{sign_id}",
            "thread",
            "synthesis",
            [item.placements[0] for item in group],
            stable=True,
            texts={"mode": mode},
            relation="reinforcement",
            sources=[item.claim_id for item in group],
        )
        threads.append((_weight(group), claim))
    for item in aspects:
        ends = [by_point.get(end.point) for end in item.placements]
        pair = frozenset(end.sign_id for end in item.placements if end.sign_id is not None)
        row = book.relations.get(pair)
        if item.input_status != "stable" or row is None or item.aspect is None:
            continue
        sources = [end for end in ends if end is not None]
        if len(sources) != 2:
            continue
        draft = _Draft()
        tension = book.relation(draft, row, "tension")
        aspect_id = item.aspect_refs[0].removeprefix("natal.")
        claim = _claim(
            draft,
            f"synthesis.tension.{aspect_id}",
            "tension",
            "tensions",
            item.placements,
            stable=True,
            texts={"tension": tension},
            relation="tension",
            aspect=(aspect_id, item.aspect),
            sources=[*(end.claim_id for end in sources), item.claim_id],
        )
        tensions.append((_weight(sources), claim))
    for pair, row in book.relations.items():
        if not pair <= by_sign.keys():
            continue
        group = [claim for sign_id in row.signs for claim in by_sign[sign_id]]
        draft = _Draft()
        affinity = book.relation(draft, row, "affinity")
        claim = _claim(
            draft,
            f"synthesis.resource.{'-'.join(row.signs)}",
            "resource",
            "tensions",
            [item.placements[0] for item in group],
            stable=True,
            texts={"resource": affinity},
            relation="nuance",
            sources=[item.claim_id for item in group],
        )
        resources.append((_weight(group), claim))
    return ranked(threads), ranked(tensions), ranked(resources)


def build(record: Mapping[str, Any], referentiel: Referentiel) -> tuple[Portrait, ...]:
    """Un plan par scénario de `natal.as_record`. Heure ambiguë : deux plans, où tout ce qui
    diffère d'une occurrence à l'autre est conditionnel."""
    manifest = record["manifest"]
    versions = {key: manifest.get(key) for key in TRACED_VERSIONS}
    caveat = record["timezone_caveat"]
    plans = [_plan(item, referentiel, versions, caveat) for item in record["scenarios"]]
    shared = set.intersection(*(set(plan.claims) for plan in plans))
    return tuple(
        replace(
            plan,
            claims=tuple(
                claim if claim in shared else replace(claim, input_status="conditional")
                for claim in plan.claims
            ),
        )
        for plan in plans
    )


def _plan(
    scenario: Mapping[str, Any],
    referentiel: Referentiel,
    versions: Mapping[str, object],
    timezone_caveat: str | None,
) -> Portrait:
    book = _Rulebook(referentiel)
    points = _points(scenario)
    placed = [
        claim
        for name in DIMENSIONS
        if name in points
        for claim in _placement_claims(book, name, points[name])
    ]
    aspects = _aspect_claims(book, scenario, points)
    threads, tensions, resources = _synthesis(book, placed, aspects)
    kept_tension = tensions[:1]
    signs = {end.sign_id for claim in kept_tension for end in claim.placements}
    # Une autre relation que celle de la tension : elle ne se donne pas deux fois.
    kept_resource = [c for c in resources if {p.sign_id for p in c.placements} != signs][:1]
    kept = [*threads[:MAX_THREADS], *kept_tension, *kept_resource]
    # Heure inconnue ou lieu où l'angle est indéfini : l'absence est dite, jamais comblée.
    absent = {"natal.ascendant"} - {f"natal.{name}" for name in points}
    if not any(body["possible_houses"] for body in scenario["bodies"]):
        absent.add("natal.houses")
    claims = (*placed, *aspects, *kept)

    def members(chapter: str) -> Texts:
        if chapter == "introspection":  # les questions du noyau
            core = [c for c in placed if c.kind == "placement" and c.placements[0].point in CORE]
            return tuple(claim.claim_id for claim in core)
        return tuple(claim.claim_id for claim in claims if claim.dimension == chapter)

    return Portrait(
        claims=claims,
        chapters=tuple(Chapter(chapter, members(chapter)) for chapter in CHAPTERS),
        threads=tuple(claim.claim_id for claim in threads[:MAX_THREADS]),
        structuring_tension=kept_tension[0].claim_id if kept_tension else None,
        articulation_resource=kept_resource[0].claim_id if kept_resource else None,
        set_aside=tuple(
            claim.claim_id for claim in (*threads, *tensions, *resources) if claim not in kept
        )
        + tuple(
            f"natal.{aspect['aspect_id']}"
            for aspect in scenario["aspects"]
            if not _significant((aspect["first"], aspect["second"]), points)
        ),
        missing=tuple(sorted({ref for claim in claims for ref in claim.missing} | absent)),
        conditional=scenario["conditional"],
        timezone_caveat=timezone_caveat,
        versions={
            **versions,
            "synthesis_ruleset_version": PORTRAIT_RULESET_ID,
            "symbolic_ruleset_version": referentiel.version,
            "symbolic_ruleset_sha256": referentiel.sha256,
            "dominance_ruleset_version": ACCENTS_RULESET_ID,
            "text_generator_version": None,  # aucun texte rédigé au lot 3
        },
    )
