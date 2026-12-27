"""Thème natal B13 d'une naissance, avec son incertitude (« Mon signe » puis « Mon thème B13 »).

Référence : PRD § 6 (FR-03 à FR-05, FR-07 à FR-09, FR-20) ; annexe technique § D3 (propager l'incertitude sur
l'heure), E (« Statut de l'heure et résultat autorisé »), F (enregistrement traçable,
versionnement).

- Heure connue : un instant, un signe.
- Heure incertaine : l'intervalle entier est parcouru, jamais ses seules extrémités ; si le
  Soleil y franchit une frontière, les signes sont rendus comme possibilités, sans probabilité.
- Heure ambiguë : un résultat par occurrence, jusqu'au choix de la personne.
- Heure inconnue : positions sur toute la journée locale, « carte de référence à midi », ni
  Ascendant ni maisons.
- Heure connue (FR-07 à FR-09) : dix objets, Ascendant B, Milieu du Ciel B, 12 maisons égales et
  aspects, pour chaque occurrence ; un angle indéfini reste absent avec son statut.
- Heure incertaine (décision 0014) : signes, maisons et aspects possibles sur l'intervalle. Les
  cuspides, qui tournent avec l'Ascendant, ne sont pas rendues à une seule valeur.
- Points optionnels (FR-20, décision 0016) : absents sauf demande, rendus à part des dix objets.

Lecture retenue pour l'incertitude : l'intervalle est pris en temps absolu, l'instant plus ou
moins la durée, pour chaque occurrence. L'annexe D3 attache la précision à l'heure locale ; les
deux lectures ne diffèrent que si l'intervalle touche un changement d'heure (décision 0014).

Chaque résultat porte son manifeste. Rien n'est journalisé.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from datetime import UTC, date, datetime, time, timedelta
from typing import Literal
from zoneinfo import ZoneInfo

from moteur.accents import ACCENTS_RULESET_ID, Accent, weighted_accents
from moteur.angles import Angles, equal_house_cusps
from moteur.aspects import ASPECTS_RULESET_ID, Aspect
from moteur.civil_time import (
    BirthInput,
    InputError,
    NonexistentLocalTime,
    Scenario,
    load_zone,
    masked,
    resolve,
    resolve_local_time,
    zone_history_caveat,
)
from moteur.classification import (
    Placement,
    Zodiac,
    load_canonical,
)
from moteur.manifest import build_manifest
from moteur.positions import (
    LUNAR_GM_KM3_S2,
    LUNAR_GM_SOURCE,
    LUNAR_POINTS,
    OPTIONAL_POINTS,
    SUN,
    SUN_TARGET_KIND,
    SunEphemeris,
    TimeScale,
    load_ephemeris,
)
from moteur.theme import BodyResult, Theme, Track, Transition, compute
from moteur.witness import WITNESS_MODEL_ID, witness_zodiac

REFERENCE_TITLE = "carte de référence à midi"

Status = Literal["certain", "possible"]
LocalTimeKind = Literal["unique", "ambiguous", "unknown"]


@dataclass(frozen=True, repr=False)
class SunSign:
    """Signe solaire pour un instant de référence et, s'il y a lieu, un intervalle autour."""

    fold: int
    instant_utc: datetime  # instant de référence : l'heure saisie, ou midi si elle est inconnue
    utc_offset_seconds: int  # décalage du fuseau utilisé, à montrer pour contrôle (0011)
    time_scale: TimeScale
    conditional: bool
    longitude_deg: float
    latitude_deg: float  # calculée et conservée, ignorée par le classement
    placement: Placement  # classement à l'instant de référence
    status: Status
    possible_signs: tuple[str, ...]  # dans l'ordre du temps ; un seul si le statut est certain
    interval_utc: tuple[datetime, datetime] | None
    # Longitudes au début et à la fin de l'intervalle. Le Soleil avançant toujours, ce sont ses
    # extrêmes ; un début supérieur à la fin signifie que l'intervalle franchit 0°.
    longitude_interval_deg: tuple[float, float] | None
    transitions: tuple[Transition, ...]
    # FR-08 : angles à l'instant de référence, absents avec statut si indéfinis. Les maisons
    # n'ont de cuspides que si l'heure est connue.
    angles: Angles
    house_cusps: tuple[float, ...] | None
    cusp_signs: tuple[str, ...] | None
    houses_status: str
    sun_house: int | None
    theme: Theme
    accents: tuple[Accent, ...] | None  # absents tant qu'un signe reste seulement possible

    @property
    def bodies(self) -> tuple[BodyResult, ...]:
        return self.theme.bodies

    @property
    def aspects(self) -> tuple[Aspect, ...]:
        return self.theme.aspects

    @property
    def angle_tracks(self) -> dict[str, Track | None]:
        return self.theme.angle_tracks

    def __repr__(self) -> str:
        return masked("SunSign")


@dataclass(frozen=True, repr=False)
class SunSignChart:
    """Résultat complet : un `SunSign` par instant possible, et le manifeste."""

    time_status: str
    local_time_kind: LocalTimeKind
    title: str | None
    scenarios: tuple[SunSign, ...]
    data_status: str
    # Réserve sur l'histoire du fuseau avant 1970 (décision 0011) ; `None` s'il n'y en a pas.
    timezone_caveat: str | None
    manifest: dict[str, object]
    optional_points: tuple[str, ...]  # points demandés (FR-20), calculables ou non

    def __repr__(self) -> str:
        return masked("SunSignChart")


def local_day_bounds(day: date, zone: ZoneInfo) -> tuple[datetime, datetime]:
    """Premier instant UTC de la journée locale, et premier instant de la suivante.

    Cherché par dichotomie sur la date locale, à la seconde : juste même si minuit n'existe pas
    ce jour-là, et quelle que soit la durée de la journée (23, 24 ou 25 heures, ou autre).

    Limites : la date locale est supposée ne jamais reculer ; si un recul d'horloge repassait
    minuit, quelques minutes de la journée pourraient manquer. Une journée qui n'a pas existé
    donne un intervalle vide : l'appelant la refuse avant d'arriver ici.
    """

    def first_instant(target: date) -> datetime:
        middle = datetime.combine(target, time(0), tzinfo=UTC)
        low, high = middle - timedelta(hours=36), middle + timedelta(hours=36)
        while high - low > timedelta(seconds=1):
            half = low + (high - low) / 2
            half = half.replace(microsecond=0)
            if half.astimezone(zone).date() >= target:
                high = half
            else:
                low = half
        return high

    return first_instant(day), first_instant(day + timedelta(days=1))


def _sun_sign(
    chain: SunEphemeris,
    zodiac: Zodiac,
    scenario: Scenario,
    interval: tuple[datetime, datetime] | None,
    birth: BirthInput,
    time_known: bool,
    optional_points: Sequence[str],
) -> SunSign:
    reference = chain.instant(scenario.instant_utc)
    conditional = reference.conditional
    interval_tt: tuple[float, float] | None = None
    if interval is not None:
        start, end = chain.instant(interval[0]), chain.instant(interval[1])
        interval_tt = (start.tt_jd, end.tt_jd)
        conditional = conditional or end.conditional
    found, theme = compute(
        chain,
        zodiac,
        witness_zodiac(),
        reference.tt_jd,
        interval_tt,
        (birth.latitude_deg, birth.longitude_deg) if time_known else None,
        [point for point in LUNAR_POINTS if point.name in optional_points],
    )
    angles = found if found is not None else Angles.absent("undefined_without_birth_time")
    houses_status = angles.ascendant_status
    cusps = None
    if angles.ascendant_deg is not None:
        if interval is None:
            cusps = equal_house_cusps(angles.ascendant_deg)
        else:
            houses_status = "varies_over_uncertain_interval"
    sun = theme.bodies[0]
    signs = {body.name: body.track.possible_signs for body in theme.bodies}
    certain = all(len(names) == 1 for names in signs.values())
    return SunSign(
        fold=scenario.fold,
        instant_utc=scenario.instant_utc,
        utc_offset_seconds=scenario.utc_offset_seconds,
        time_scale=reference.time_scale,
        conditional=conditional,
        longitude_deg=sun.track.placement.longitude_deg,
        latitude_deg=sun.latitude_deg,
        placement=sun.track.placement,
        status="certain" if len(sun.track.possible_signs) == 1 else "possible",
        possible_signs=sun.track.possible_signs,
        interval_utc=interval,
        longitude_interval_deg=sun.track.longitude_interval_deg,
        transitions=sun.track.transitions,
        angles=angles,
        house_cusps=cusps,
        cusp_signs=None if cusps is None else tuple(zodiac.classify(c).sign_id for c in cusps),
        houses_status=houses_status,
        sun_house=sun.house,
        theme=theme,
        accents=tuple(weighted_accents({name: s[0] for name, s in signs.items()}, zodiac))
        if certain
        else None,
    )


def input_hash(birth: BirthInput) -> str:
    """Empreinte de la saisie, pour le manifeste : la même saisie donne la même empreinte."""
    record = {
        "date_local": birth.date_local.isoformat(),
        "time_local": None if birth.time_local is None else birth.time_local.isoformat(),
        "time_status": birth.time_status,
        "time_uncertainty_seconds": birth.time_uncertainty_seconds,
        "timezone": birth.timezone,
        "fold": birth.fold,
        "latitude_deg": birth.latitude_deg,
        "longitude_deg": birth.longitude_deg,
        "altitude_m": birth.altitude_m,
        "calendar": birth.calendar,
    }
    canonical = json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def sun_sign_chart(
    birth: BirthInput,
    *,
    ephemeris: SunEphemeris | None = None,
    zodiac: Zodiac | None = None,
    optional_points: Sequence[str] = (),
) -> SunSignChart:
    """Signe solaire d'une naissance, selon le statut de son heure."""
    if not set(optional_points) <= set(OPTIONAL_POINTS):
        raise InputError("point optionnel inconnu")
    requested = tuple(name for name in OPTIONAL_POINTS if name in optional_points)
    chain = ephemeris if ephemeris is not None else load_ephemeris()
    partition = zodiac if zodiac is not None else load_canonical()
    zone = load_zone(birth.timezone)

    title: str | None = None
    kind: LocalTimeKind
    results: tuple[SunSign, ...]
    if birth.time_status == "unknown":
        # Référence à midi local ; intervalle : toute la journée locale.
        try:
            noon = resolve_local_time(birth.date_local, time(12, 0), zone).scenarios[0]
        except NonexistentLocalTime as error:
            raise InputError(
                "Cette date n'a pas existé dans ce fuseau : la journée a été sautée. "
                "Vérifiez la date de naissance ; aucun thème n'est calculé."
            ) from error
        day = local_day_bounds(birth.date_local, zone)
        results = (_sun_sign(chain, partition, noon, day, birth, False, requested),)
        kind, title = "unknown", REFERENCE_TITLE
    else:
        resolution = resolve(birth)
        margin = timedelta(seconds=birth.time_uncertainty_seconds)
        uncertain = birth.time_uncertainty_seconds != 0.0
        results = tuple(
            _sun_sign(
                chain,
                partition,
                scenario,
                (scenario.instant_utc - margin, scenario.instant_utc + margin)
                if uncertain
                else None,
                birth,
                True,
                requested,
            )
            for scenario in resolution.scenarios
        )
        kind = resolution.kind

    manifest = {
        **build_manifest(chain, partition, input_hash(birth)),
        "aspect_ruleset_version": ASPECTS_RULESET_ID,
        "dominance_ruleset_version": ACCENTS_RULESET_ID,
        "witness_model_id": WITNESS_MODEL_ID,
        "optional_points": list(requested),
    }
    if any(point.name in requested for point in LUNAR_POINTS):
        # « position_type » vaut pour les dix objets ; un point osculateur n'est pas observé.
        manifest["lunar_points_state"] = "geometric_simultaneous"
    if "LunarApogee" in requested:
        manifest |= {
            "lunar_two_body_gm_km3_s2": LUNAR_GM_KM3_S2,
            "lunar_two_body_gm_source": LUNAR_GM_SOURCE,
            # Annexe § E : direction mal conditionnée. Seuil d'indétermination à fixer (0016).
            "lunar_apogee_indeterminacy_threshold": None,
        }
    return SunSignChart(
        time_status=birth.time_status,
        local_time_kind=kind,
        title=title,
        scenarios=results,
        data_status=str(manifest["data_status"]),
        timezone_caveat=zone_history_caveat(birth.date_local),
        manifest=manifest,
        optional_points=requested,
    )


def as_record(chart: SunSignChart) -> dict[str, object]:
    """Enregistrement traçable (annexe F), prêt pour le JSON. Une valeur absente reste `null`."""

    def iso(moment: datetime) -> str:
        return moment.astimezone(UTC).isoformat()

    manifest = chart.manifest
    hashes = manifest["boundary_model_id_and_hash"]
    # Empreinte de la grille des frontières (constellations.npz de Skyfield), annexe B et F.
    boundary_sha256 = hashes.get("boundary_source_sha256") if isinstance(hashes, dict) else None

    def crossing(item: Transition) -> dict[str, object]:
        return {
            "instant_utc": iso(item.instant_utc),
            "from_sign": item.from_sign,
            "to_sign": item.to_sign,
            "boundary_deg": item.boundary_deg,
        }

    def classified(track: Track, witness: Track) -> dict[str, object]:
        """Un point classé. Plusieurs signes possibles : aucun n'est avancé à la place des autres."""
        single, same = len(track.possible_signs) == 1, len(witness.possible_signs) == 1
        return {
            "longitude_deg": track.placement.longitude_deg,
            "sign_id": track.placement.sign_id if single else None,
            "degrees_in_sign": track.placement.degrees_in_sign if single else None,
            "fraction_in_sign": track.placement.fraction_in_sign if single else None,
            "status": "certain" if single else "possible",
            "possible_signs": list(track.possible_signs),
            "longitude_interval_deg": None
            if track.longitude_interval_deg is None
            else list(track.longitude_interval_deg),
            "transitions": [crossing(item) for item in track.transitions],
            "witness": {
                "sign_id": witness.placement.sign_id if same else None,
                "degrees_in_sign": witness.placement.degrees_in_sign if same else None,
                "possible_signs": list(witness.possible_signs),
            },
        }

    def body(result: BodyResult) -> dict[str, object]:
        opposite = result.opposite
        return {
            "body": result.name,
            "body_identifier": result.identifier,
            "target_kind": result.target_kind,
            **classified(result.track, result.witness),
            "latitude_deg": result.latitude_deg,
            "house": result.house,
            "possible_houses": list(result.possible_houses),
            "speed_deg_per_day": result.speed_deg_per_day,
            "motion": result.motion,
            "opposite": {
                "longitude_deg": opposite.placement.longitude_deg,
                "sign_id": opposite.placement.sign_id
                if len(opposite.possible_signs) == 1
                else None,
                "status": "certain" if len(opposite.possible_signs) == 1 else "possible",
                "possible_signs": list(opposite.possible_signs),
            },
        }

    def point_status(name: str, found: bool) -> str:
        if not found:
            return "ephemeris_unavailable"
        # Annexe § E : la direction de l'apogée est mal conditionnée. Tant que son seuil
        # d'indétermination n'est pas fixé (0016), le statut le dit à chaque résultat.
        return "computed_ill_conditioned" if name == "LunarApogee" else "computed"

    scenarios = []
    for result in chart.scenarios:
        single = result.status == "certain"
        optional = {item.name: body(item) for item in result.theme.optional_points}
        scenarios.append(
            {
                "fold": result.fold,
                "instant_utc": iso(result.instant_utc),
                "utc_offset_seconds": result.utc_offset_seconds,
                "time_scale": result.time_scale,
                "conditional": result.conditional,
                "position": {
                    "body": "Sun",
                    "body_identifier": SUN,
                    "target_kind": SUN_TARGET_KIND,
                    "longitude_deg": result.longitude_deg,
                    "latitude_deg": result.latitude_deg,
                    "house": result.sun_house,
                },
                "classification": {
                    # Plusieurs signes possibles : aucun n'est avancé à la place des autres.
                    "sign_id": result.placement.sign_id if single else None,
                    "degrees_in_sign": result.placement.degrees_in_sign if single else None,
                    "fraction_in_sign": result.placement.fraction_in_sign if single else None,
                    "status": result.status,
                    "possible_signs": list(result.possible_signs),
                },
                "uncertainty": {
                    "time_interval_utc": None
                    if result.interval_utc is None
                    else [iso(result.interval_utc[0]), iso(result.interval_utc[1])],
                    "longitude_interval_deg": None
                    if result.longitude_interval_deg is None
                    else list(result.longitude_interval_deg),
                    "input_probability_distribution": None,
                    "transitions": [crossing(item) for item in result.transitions],
                },
                # Le MC reste un angle à part, jamais fusionné avec la cuspide X.
                "angles": {
                    **{
                        name: None
                        if track is None or witness is None
                        else classified(track, witness)
                        for (name, track), witness in zip(
                            result.angle_tracks.items(),
                            result.theme.angle_witness.values(),
                            strict=True,
                        )
                    },
                    "ascendant_status": result.angles.ascendant_status,
                    "midheaven_status": result.angles.midheaven_status,
                    # Sauts de branche dans l'intervalle : signalés, jamais lissés (0014).
                    "discontinuities_utc": [
                        iso(moment) for moment in result.theme.discontinuities_utc
                    ],
                },
                "houses": None
                if result.house_cusps is None
                else [
                    {"house": index + 1, "cusp_deg": cusp, "sign_id": zodiac_sign}
                    for index, (cusp, zodiac_sign) in enumerate(
                        zip(result.house_cusps, result.cusp_signs or (), strict=True)
                    )
                ],
                "houses_status": result.houses_status,
                "bodies": [body(item) for item in result.bodies],
                "optional_points": [
                    {
                        "point": name,
                        "status": point_status(name, name in optional),
                        "position": optional.get(name),
                    }
                    for name in chart.optional_points
                ],
                "aspects": [
                    {
                        "aspect_id": f"{aspect.first}-{aspect.kind}-{aspect.second}",
                        **asdict(aspect),
                    }
                    for aspect in result.aspects
                ],
                "accents": None
                if result.accents is None
                else [asdict(accent) for accent in result.accents],
                "accents_status": "computed"
                if result.accents is not None
                else "undetermined_signs",
                # Aucun texte interprétatif au MVP du signe : le bloc existe, vide.
                "interpretation": {
                    "ruleset_id": None,
                    "epistemic_status": "symbolic_proposal",
                    "text": None,
                },
            }
        )
    return {
        "title": chart.title,
        "time_status": chart.time_status,
        "local_time_kind": chart.local_time_kind,
        "data_status": chart.data_status,
        "model": {
            "id": manifest["model_id"],
            "reference_frame": manifest["reference_frame"],
            "boundary_source_equinox": manifest["boundary_source_equinox"],
            "boundary_sha256": boundary_sha256,
            "interval_policy": manifest["interval_policy"],
            "validation_status": manifest["validation_status"],
        },
        "scenarios": scenarios,
        "timezone_caveat": chart.timezone_caveat,
        "manifest": manifest,
    }
