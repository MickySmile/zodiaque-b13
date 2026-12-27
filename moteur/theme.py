"""Les dix objets et les angles d'un thème, à un instant ou sur un intervalle (FR-07, FR-09).

Les points optionnels (FR-20) passent par le même calcul, mais restent à part : ni aspect, ni accent.

Référence : annexe technique § C (« Rétrogradation »), D3 (« Propager l'incertitude sur
l'heure »), E (tableau des objets) ; décision 0014.

Heure connue : un seul instant. Heure incertaine ou inconnue : l'intervalle entier est parcouru
au pas d'une minute, jamais ses seules extrémités, et l'on rend l'ensemble des signes, maisons et
aspects possibles, sans probabilité. Le pas est resserré là où un angle tourne plus vite ; un
saut de l'Ascendant (changement de branche, près des cercles polaires) est signalé, pas lissé.

shortcut: un aller-retour plus court qu'un pas échappe au parcours : pour un astre qui stationne,
moins de 2 × 10⁻⁸° en une minute ; chercher l'extremum si un jour cette précision compte.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime
from itertools import pairwise
from typing import Literal

import numpy as np
from scipy.optimize import brentq

from moteur.angles import Angles, chart_angles, equal_house_cusps, house_of
from moteur.aspects import Aspect, Point, find_aspects
from moteur.civil_time import masked
from moteur.classification import ClassificationError, Placement, Zodiac
from moteur.coordinates import signed_wrap, wrap
from moteur.positions import BODIES, SECONDS_PER_DAY, Body, OutOfEphemerisRange, SunEphemeris

SAMPLING_STEP_SECONDS = 60.0
# Une journée locale peut durer 48 heures (Apia, 4 juillet 1892) : 2 881 instants, et la référence.
MAX_SAMPLES = 2900
CROSSING_TOLERANCE_SECONDS = 0.01
# Plus petit que le plus étroit des signes et que l'orbe objet–angle : aucun n'est enjambé.
MAX_ANGLE_STEP_DEG = 1.0
# En deçà de cette durée, un angle qui bouge encore de plus d'un pas a sauté de branche.
JUMP_SECONDS = 1e-3
MIN_SPEED_DEG_PER_DAY = 1e-4

Motion = Literal["direct", "retrograde", "stationary_or_undetermined"]


@dataclass(frozen=True, repr=False)
class Transition:
    """Franchissement d'une frontière à l'intérieur de l'intervalle, dans un sens ou l'autre."""

    instant_utc: datetime
    tt_jd: float
    from_sign: str
    to_sign: str
    boundary_deg: float

    def __repr__(self) -> str:
        return masked("Transition")


@dataclass(frozen=True, repr=False)
class Track:
    """Classement d'un point : à l'instant de référence, et sur tout l'intervalle étudié."""

    placement: Placement
    possible_signs: tuple[str, ...]  # dans l'ordre du temps ; un seul si le signe est certain
    transitions: tuple[Transition, ...]
    # Arc parcouru, dans le sens des longitudes croissantes ; un début supérieur à la fin
    # signifie qu'il franchit 0° ; (0, 360) : le cercle entier. `None` si l'heure est connue ou si l'angle a sauté.
    longitude_interval_deg: tuple[float, float] | None

    def __repr__(self) -> str:
        return masked("Track")


@dataclass(frozen=True, repr=False)
class BodyResult:
    name: str
    identifier: int | str
    target_kind: str
    latitude_deg: float
    speed_deg_per_day: float | None
    motion: Motion
    house: int | None  # absente si plusieurs maisons sont possibles
    possible_houses: tuple[int, ...]
    track: Track
    opposite: Track
    witness: Track

    def __repr__(self) -> str:
        return masked("BodyResult")


@dataclass(frozen=True, repr=False)
class AngleGrid:
    """Angles aux instants du parcours, resserré là où ils tournent vite."""

    samples: tuple[tuple[float, Angles], ...]
    discontinuities: tuple[float, ...]  # instants TT où un angle saute

    def __repr__(self) -> str:
        return masked("AngleGrid")


@dataclass(frozen=True, repr=False)
class Theme:
    bodies: tuple[BodyResult, ...]
    aspects: tuple[Aspect, ...]
    angle_tracks: dict[str, Track | None]  # ascendant, descendant, midheaven, imum_coeli
    angle_witness: dict[str, Track | None]
    discontinuities_utc: tuple[datetime, ...]
    optional_points: tuple[BodyResult, ...]  # FR-20 : à part des dix objets

    def __repr__(self) -> str:
        return masked("Theme")


def longitude_speed(
    chain: SunEphemeris, target: int | str, tt_jd: float
) -> tuple[float | None, Motion]:
    """Vitesse en longitude (°/jour) et mouvement : dérivée centrée à 1 h et à 30 min."""
    hour = 1.0 / 24.0
    instants = [tt_jd + step * hour for step in (-1.0, -0.5, 0.5, 1.0)]
    try:
        far_before, before, after, far_after = chain.body_longitudes(target, instants)
    except OutOfEphemerisRange:
        return None, "stationary_or_undetermined"  # à moins d'une heure du bord de l'éphéméride
    wide = signed_wrap(far_after - far_before) / (2.0 * hour)
    speed = signed_wrap(after - before) / hour
    if abs(speed) <= max(MIN_SPEED_DEG_PER_DAY, 2.0 * abs(wide - speed)):
        return speed, "stationary_or_undetermined"
    return speed, "direct" if speed > 0.0 else "retrograde"


def track(
    longitude: Callable[[float], float | None],
    utc: Callable[[float], datetime],
    instants: Sequence[float],
    values: Sequence[float],
    zodiac: Zodiac,
    reference: int,
    discontinuities: Sequence[float] = (),
) -> Track:
    """Signes traversés aux instants donnés, dans les deux sens, et instants de franchissement."""
    names = [zodiac.classify(value).sign_id for value in values]
    signs = {sign.sign_id: sign for sign in zodiac.signs}
    transitions = []
    for index, (before, after) in enumerate(pairwise(names)):
        if before == after:
            continue
        low, high = instants[index], instants[index + 1]
        if any(low < jump <= high for jump in discontinuities):
            continue
        # Deux signes voisins partagent une frontière, franchie en avançant ou en reculant.
        forward = signed_wrap(values[index + 1] - values[index]) > 0.0
        boundary = signs[after if forward else before].start_deg
        if boundary != signs[before if forward else after].end_deg:
            raise ClassificationError("deux signes non voisins entre deux instants successifs")

        def gap(instant: float, boundary: float = boundary) -> float:
            value = longitude(instant)
            if value is None:
                raise ClassificationError("angle indéfini pendant un franchissement")
            return signed_wrap(value - boundary)

        if gap(high) == 0.0:
            root = high
        else:
            root = float(brentq(gap, low, high, xtol=CROSSING_TOLERANCE_SECONDS / SECONDS_PER_DAY))
        transitions.append(Transition(utc(root), root, before, after, boundary))
    arc: tuple[float, float] | None = None
    if len(values) > 1 and not discontinuities:
        path = np.unwrap(np.asarray(values), period=360.0)
        low, high = float(path.min()), float(path.max())
        arc = (0.0, 360.0) if high - low >= 360.0 else (wrap(low), wrap(high))
    return Track(
        zodiac.classify(values[reference]), tuple(dict.fromkeys(names)), tuple(transitions), arc
    )


def sample_instants(interval: tuple[float, float] | None, reference: float) -> list[float]:
    """Instants du parcours, au pas d'une minute au plus ; l'instant de référence en fait partie."""
    if interval is None:
        return [reference]
    start, end = interval
    count = max(2, int(np.ceil((end - start) * SECONDS_PER_DAY / SAMPLING_STEP_SECONDS)) + 1)
    if count > MAX_SAMPLES:
        raise ClassificationError(
            "intervalle de temps trop long pour être parcouru au pas d'une minute"
        )
    return sorted({*np.linspace(start, end, count).tolist(), reference})


def angle_grid(angles_at: Callable[[float], Angles], instants: Sequence[float]) -> AngleGrid:
    """Angles aux instants donnés, avec des instants ajoutés tant qu'un pas dépasse 1°."""
    samples = [(instants[0], angles_at(instants[0]))]
    jumps: list[float] = []
    for target in instants[1:]:
        pending = [(target, angles_at(target))]
        while pending:
            low, before = samples[-1]
            high, after = pending[-1]
            if _step(before, after) <= MAX_ANGLE_STEP_DEG:
                samples.append(pending.pop())
            elif (high - low) * SECONDS_PER_DAY <= JUMP_SECONDS:
                jumps.append(high)
                samples.append(pending.pop())
            else:
                middle = (low + high) / 2.0
                pending.append((middle, angles_at(middle)))
    return AngleGrid(tuple(samples), tuple(jumps))


def _step(before: Angles, after: Angles) -> float:
    pairs = (
        (before.ascendant_deg, after.ascendant_deg),
        (before.midheaven_deg, after.midheaven_deg),
    )
    return max(
        (abs(signed_wrap(b - a)) for a, b in pairs if a is not None and b is not None), default=0.0
    )


def compute(
    chain: SunEphemeris,
    zodiac: Zodiac,
    witness: Zodiac,
    reference_tt: float,
    interval_tt: tuple[float, float] | None,
    place: tuple[float, float] | None,
    optional: Sequence[Body] = (),
) -> tuple[Angles | None, Theme]:
    """Objets, angles, maisons et aspects. `place` : latitude et longitude du lieu, ou `None` si
    l'heure est inconnue ; aucun angle ni aucune maison n'est alors calculé."""
    instants = sample_instants(interval_tt, reference_tt)
    grid = AngleGrid((), ())
    if place is not None:
        latitude, longitude = place

        def angles_at(instant: float) -> Angles:
            return chart_angles(chain.icrs_to_itrs(instant), latitude, longitude)

        grid = angle_grid(angles_at, instants)
        instants = [instant for instant, _ in grid.samples]
    reference = instants.index(reference_tt)
    angles = grid.samples[reference][1] if grid.samples else None

    points: list[Point] = []
    tracks: dict[str, Track | None] = {}
    witnesses: dict[str, Track | None] = {}
    ascendants: list[float] | None = None
    getters: tuple[tuple[str, str, Callable[[Angles], float | None]], ...] = (
        ("ascendant", "descendant", lambda found: found.ascendant_deg),
        ("midheaven", "imum_coeli", lambda found: found.midheaven_deg),
    )
    for name, opposite, getter in getters:
        found = [getter(sample) for _, sample in grid.samples]
        values = [value for value in found if value is not None]
        # Un angle indéfini à un seul des instants étudiés est absent : rien ne le remplace.
        if not found or len(values) < len(found):
            tracks |= {name: None, opposite: None}
            witnesses |= {name: None, opposite: None}
            if angles is not None and getter(angles) is not None:
                angles = _without(angles, name)
            continue
        if name == "ascendant":
            ascendants = values
        for label, shift in ((name, 0.0), (opposite, 180.0)):
            shifted = [value + shift for value in values]

            def shifted_angle(
                instant: float,
                getter: Callable[[Angles], float | None] = getter,
                shift: float = shift,
            ) -> float | None:
                value = getter(angles_at(instant))
                return None if value is None else value + shift

            for zodiac_used, store in ((zodiac, tracks), (witness, witnesses)):
                store[label] = track(
                    shifted_angle,
                    chain.utc_datetime,
                    instants,
                    shifted,
                    zodiac_used,
                    reference,
                    # Le Milieu du Ciel ne saute pas : son vecteur directeur a pour module cos ε.
                    grid.discontinuities if name == "ascendant" else (),
                )
        points.append(Point(name, True, np.array(values)))

    cusps = None if ascendants is None else [equal_house_cusps(value) for value in ascendants]
    bodies = []
    body_points = []
    for body in (*BODIES, *optional):
        longitude_ref, latitude_ref = chain.body_longitude_latitude(body.identifier, reference_tt)
        values = (
            [longitude_ref]
            if len(instants) == 1
            else chain.body_longitudes(body.identifier, instants)
        )
        values[reference] = longitude_ref

        def body_at(instant: float, target: int | str = body.identifier) -> float:
            return chain.body_longitude_latitude(target, instant)[0]

        def opposite_at(instant: float, target: int | str = body.identifier) -> float:
            return chain.body_longitude_latitude(target, instant)[0] + 180.0

        houses: tuple[int, ...] = ()
        if cusps is not None:
            houses = tuple(
                dict.fromkeys(house_of(v, c) for v, c in zip(values, cusps, strict=True))
            )
        speed, motion = longitude_speed(chain, body.identifier, reference_tt)
        # D3 : si le mouvement change dans l'intervalle, aucun sens n'est avancé.
        edges = {longitude_speed(chain, body.identifier, t)[1] for t in (instants[0], instants[-1])}
        if edges != {motion} or _turns_back(values):
            motion = "stationary_or_undetermined"
        bodies.append(
            BodyResult(
                name=body.name,
                identifier=body.identifier,
                target_kind=body.target_kind,
                latitude_deg=latitude_ref,
                speed_deg_per_day=speed,
                motion=motion,
                house=houses[0] if len(houses) == 1 else None,
                possible_houses=houses,
                track=track(body_at, chain.utc_datetime, instants, values, zodiac, reference),
                opposite=track(
                    opposite_at,
                    chain.utc_datetime,
                    instants,
                    [value + 180.0 for value in values],
                    zodiac,
                    reference,
                ),
                witness=track(body_at, chain.utc_datetime, instants, values, witness, reference),
            )
        )
        if body in BODIES:
            body_points.append(Point(body.name, False, np.array(values)))

    return angles, Theme(
        bodies=tuple(bodies[: len(BODIES)]),
        optional_points=tuple(bodies[len(BODIES) :]),
        aspects=tuple(find_aspects([*body_points, *points], reference)),
        angle_tracks=tracks,
        angle_witness=witnesses,
        discontinuities_utc=tuple(chain.utc_datetime(jump) for jump in grid.discontinuities),
    )


def _turns_back(values: Sequence[float]) -> bool:
    """Vrai si le point avance et recule dans l'intervalle, au-delà du seuil de vitesse. Le nœud
    osculateur peut avancer quelques heures sans que les bords ni la référence le montrent."""
    if len(values) < 2:
        return False
    # shortcut: seuil d'un pas d'une minute ; un pas plus court peut manquer un retour très lent,
    # jamais en inventer un. Passer aux vitesses si les pas s'allongent.
    steps = np.diff(np.unwrap(np.asarray(values), period=360.0))
    least = MIN_SPEED_DEG_PER_DAY * SAMPLING_STEP_SECONDS / SECONDS_PER_DAY
    return bool(steps.min() < -least and steps.max() > least)


def _without(angles: Angles, name: str) -> Angles:
    status = "undefined_within_uncertain_interval"
    if name == "ascendant":
        return Angles(None, status, angles.midheaven_deg, angles.midheaven_status)
    return Angles(angles.ascendant_deg, angles.ascendant_status, None, status)
