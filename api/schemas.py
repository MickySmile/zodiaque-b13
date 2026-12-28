"""Contrats de l'API : un modèle Pydantic par entrée et par sortie (annexe technique § F).

Champs en anglais, noms de l'annexe. Une valeur absente reste `null`, accompagnée d'un statut.
Les réponses refusent tout champ non déclaré : si le moteur change de forme, l'écart se voit.
"""

from __future__ import annotations

from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from moteur import referentiel

Manifest = dict[str, Any]
DataStatus = Literal["verified", "candidate", "synthetic"]
FiniteFloat = Annotated[float, Field(allow_inf_nan=False)]
ShortText = Annotated[str, Field(max_length=64)]


class Request(BaseModel):
    """Entrée : types stricts, aucun champ inconnu. Le moteur contrôle ensuite les valeurs."""

    model_config = ConfigDict(extra="forbid", strict=True)


class Response(BaseModel):
    model_config = ConfigDict(extra="forbid")


# --- Erreurs ------------------------------------------------------------------------------------


class ErrorDetail(Response):
    code: str
    message: str  # en français, destiné à la personne ; ne reprend aucune saisie
    fields: list[str] | None = None  # noms des champs refusés, jamais leurs valeurs


class ErrorResponse(Response):
    error: ErrorDetail


# --- Santé --------------------------------------------------------------------------------------


class HealthResponse(Response):
    """Réponse de la route de santé."""

    status: Literal["ok"]


# --- Frontières : données de la roue ----------------------------------------------------------


class WitnessSign(Response):
    """Un secteur du témoin 12 × 30° (FR-14)."""

    sign_id: str
    name: str
    glyph: str
    start_deg: float
    end_deg: float
    width_deg: float


class OppositeOverlap(Response):
    sign_id: str
    length_deg: float


class WheelSign(WitnessSign):
    # Signes couverts par l'arc situé à 180° ; un seul nom ne suffirait pas toujours (FR-11).
    opposite: list[OppositeOverlap]


class Orientation(Response):
    anchor: Literal["zero_longitude_left"]
    direction: Literal["counterclockwise"]


class WheelResponse(Response):
    status: DataStatus
    data_status: DataStatus
    reference_frame_id: str
    boundary_model_id: str
    boundary_validation_status: str
    interval_policy: str
    orientation: Orientation
    signs: list[WheelSign]
    witness_signs: Annotated[list[WitnessSign], Field(min_length=12, max_length=12)]
    houses: None
    houses_status: str
    angles: None
    angles_status: str
    bodies: list[Any]
    aspects: None
    aspects_status: str
    manifest: Manifest


# --- Fiches -------------------------------------------------------------------------------------


class SheetOfSign(Response):
    """Fiche d'un signe : la transcription du référentiel, telle que le moteur la lit."""

    sign_id: str
    name: str
    glyph: str
    sheet: referentiel.SignSheet
    sheet_status: Literal["transcribed"]
    missing: list[str]  # rubriques communes que le PRD ne remplit pas pour ce signe
    epistemic_status: Literal["symbolic_proposal"]


class SignsResponse(Response):
    data_status: DataStatus
    ruleset_version: str
    ruleset_sha256: str
    signs: list[SheetOfSign]
    rules: referentiel.CommonRules
    manifest: Manifest


# --- Signe solaire ------------------------------------------------------------------------------


class BirthRequest(Request):
    """Saisie de naissance (annexe F). Donnée personnelle : jamais conservée ni journalisée."""

    date_local: ShortText
    time_local: ShortText | None = None
    time_status: Literal["known", "uncertain", "unknown"]
    time_uncertainty_seconds: FiniteFloat = 0.0
    timezone: ShortText
    fold: int | None = None
    latitude_deg: FiniteFloat
    longitude_deg: FiniteFloat
    altitude_m: FiniteFloat | None = None
    calendar: ShortText = "proleptic_gregorian"
    source: ShortText | None = None


OptionalPointName = Literal["Chiron", "LunarNode", "LunarApogee"]


class ChartRequest(BirthRequest):
    """Saisie de naissance, et points à ajouter au thème (FR-20) : aucun par défaut."""

    optional_points: Annotated[list[OptionalPointName], Field(max_length=3)] = []


class ModelBlock(Response):
    id: str
    reference_frame: str
    boundary_source_equinox: str
    boundary_sha256: str | None
    interval_policy: str
    validation_status: str


class PositionBlock(Response):
    body: str
    body_identifier: int
    target_kind: str
    longitude_deg: float
    latitude_deg: float
    house: Annotated[int, Field(ge=1, le=12)] | None


class ClassificationBlock(Response):
    sign_id: str | None
    degrees_in_sign: float | None
    fraction_in_sign: float | None
    status: Literal["certain", "possible"]
    possible_signs: list[str]


class TransitionBlock(Response):
    instant_utc: str
    from_sign: str
    to_sign: str
    boundary_deg: float


class UncertaintyBlock(Response):
    time_interval_utc: list[str] | None
    longitude_interval_deg: list[float] | None
    input_probability_distribution: None
    transitions: list[TransitionBlock]


class WitnessPoint(Response):
    """Le même point, lu par le témoin 12 × 30°."""

    sign_id: str | None
    degrees_in_sign: float | None
    possible_signs: list[str]


class AnglePoint(ClassificationBlock):
    longitude_deg: float
    # Arc parcouru si l'heure est incertaine ; `null` si elle est connue ou si l'angle a sauté.
    # Début supérieur à la fin : l'arc franchit 0° ; (0, 360) : le cercle entier.
    longitude_interval_deg: list[float] | None
    transitions: list[TransitionBlock]
    witness: WitnessPoint


class OppositePoint(Response):
    longitude_deg: float
    sign_id: str | None
    status: Literal["certain", "possible"]
    possible_signs: list[str]


HouseNumber = Annotated[int, Field(ge=1, le=12)]


class BodyBlock(AnglePoint):
    """FR-07 : un objet, sa cible exacte, son mouvement et son point opposé."""

    body: str
    body_identifier: int | str  # numéro DE440s, ou nom du point lunaire (annexe § E)
    target_kind: Literal["center", "system_barycenter", "osculating_direction"]
    latitude_deg: float
    house: HouseNumber | None
    possible_houses: list[HouseNumber]
    speed_deg_per_day: float | None
    motion: Literal["direct", "retrograde", "stationary_or_undetermined"]
    opposite: OppositePoint


class OptionalPointBlock(Response):
    """FR-20 : un point demandé. Sans éphéméride, aucune position approchée."""

    point: OptionalPointName
    status: Literal["computed", "computed_ill_conditioned", "ephemeris_unavailable"]
    position: BodyBlock | None


class AspectBlock(Response):
    """FR-09 : séparation et écart à l'instant de référence, orbe appliqué."""

    aspect_id: str
    first: str
    second: str
    kind: Literal["conjunction", "sextile", "square", "trine", "opposition"]
    angle_deg: float
    separation_deg: float
    deviation_deg: float
    orb_deg: float
    status: Literal["certain", "possible"]


class AccentBlock(Response):
    sign_id: str
    score: float
    share: float
    width_share: float
    concentration_per_deg: float


class AnglesBlock(Response):
    """FR-08 : un angle indéfini reste `null`, son statut dit pourquoi."""

    ascendant: AnglePoint | None
    descendant: AnglePoint | None
    midheaven: AnglePoint | None
    imum_coeli: AnglePoint | None
    ascendant_status: str
    midheaven_status: str
    discontinuities_utc: list[str]


class HouseBlock(Response):
    house: Annotated[int, Field(ge=1, le=12)]
    cusp_deg: float
    sign_id: str


class InterpretationBlock(Response):
    ruleset_id: None
    epistemic_status: Literal["symbolic_proposal"]
    text: None


class ScenarioBlock(Response):
    fold: int
    instant_utc: str
    utc_offset_seconds: int
    time_scale: str
    conditional: bool
    position: PositionBlock
    classification: ClassificationBlock
    uncertainty: UncertaintyBlock
    angles: AnglesBlock
    houses: Annotated[list[HouseBlock], Field(min_length=12, max_length=12)] | None
    houses_status: str
    bodies: Annotated[list[BodyBlock], Field(min_length=10, max_length=10)]
    optional_points: list[OptionalPointBlock]
    aspects: list[AspectBlock]
    accents: list[AccentBlock] | None
    accents_status: Literal["computed", "undetermined_signs"]
    interpretation: InterpretationBlock


class SunSignResponse(Response):
    title: str | None
    time_status: Literal["known", "uncertain", "unknown"]
    local_time_kind: Literal["unique", "ambiguous", "unknown"]
    data_status: DataStatus
    model: ModelBlock
    scenarios: list[ScenarioBlock]
    timezone_caveat: str | None
    manifest: Manifest


# --- Portrait -----------------------------------------------------------------------------------


class FactorBlock(Response):
    """FR-12 : un point du thème qui fonde la phrase, à surligner sur la roue."""

    point: str
    sign_id: str | None  # `null` : signe non établi à cette heure
    house: HouseNumber | None


class PassageBlock(Response):
    """Une phrase acceptée par le vérificateur, avec les règles et les facteurs qui l'autorisent."""

    passage_id: str
    claim_id: str
    text: str
    placements: Annotated[list[FactorBlock], Field(min_length=1)]
    aspect_id: str | None
    rule_refs: Annotated[list[str], Field(min_length=1)]
    provenance: list[Literal["H", "M", "C"]]
    input_status: Literal["stable", "conditional"]
    epistemic_status: Literal["symbolic_proposal"]
    # Marque « reformulation relue » : la phrase cite une variante relue (décision 0022).
    reviewed_rewording: bool


class SectionBlock(Response):
    section_id: Literal[
        "threads",
        "expression",
        "emotional_life",
        "communication",
        "relationships",
        "action",
        "aspirations",
        "tensions",
        "introspection",
    ]
    passages: list[PassageBlock]


class BlockedPassage(Response):
    """FR-19 : un passage refusé. Son texte n'est jamais rendu, seulement la raison."""

    passage_id: str
    section_id: str
    claim_id: str
    codes: Annotated[list[str], Field(min_length=1)]


class PortraitScenario(Response):
    fold: int
    sections: list[SectionBlock]
    blocked: list[BlockedPassage]
    missing: list[str]  # données et textes du référentiel qui manquent à ce portrait
    caveats: list[str]
    conditional: bool


class PortraitResponse(Response):
    data_status: DataStatus
    scenarios: list[PortraitScenario]
    timezone_caveat: str | None
    manifest: Manifest


# --- Calendrier ---------------------------------------------------------------------------------


class CalendarEntry(Response):
    sign_id: str
    boundary_deg: float
    tt_jd: float
    instant_utc: str
    instant_local: str
    time_scale: str
    conditional: bool
    residual_deg: float


class CalendarResponse(Response):
    year: int
    timezone: str
    entries: list[CalendarEntry]
    notice: str
    time_notice: str
    data_status: DataStatus
    timezone_caveat: str | None
    manifest: Manifest


# --- Lieux --------------------------------------------------------------------------------------


class PlaceSearchRequest(Request):
    """Recherche d'un lieu de naissance : donnée personnelle, transmise dans le corps."""

    query: Annotated[str, Field(max_length=100)]
    limit: Annotated[int, Field(ge=1, le=20)] = 8


class PlaceBlock(Response):
    geoname_id: int
    name: str
    admin1_name: str | None
    country_code: str
    latitude_deg: float
    longitude_deg: float
    timezone: str
    population: int


class PlaceSearchResponse(Response):
    places: list[PlaceBlock]
    attribution: str
    data_status: DataStatus
    manifest: Manifest


class TimezoneRequest(Request):
    latitude_deg: FiniteFloat
    longitude_deg: FiniteFloat


class TimezoneResponse(Response):
    timezone: str | None
    status: Literal["found", "no_civil_timezone", "unknown_to_timezone_database"]
    needs_confirmation: Literal[True]
    data_status: DataStatus
    manifest: Manifest
