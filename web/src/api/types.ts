/**
 * Contrats de l'API (annexe technique § F), tels que `api/schemas.py` les déclare.
 * Une valeur absente est `null`, accompagnée d'un statut : l'interface ne la remplace jamais.
 */

export type DataStatus = 'verified' | 'candidate' | 'synthetic'
export type Manifest = Record<string, unknown>

/** Secteur d'un découpage ; le témoin 12 × 30° n'a que cela (FR-14). */
export interface Sector {
  sign_id: string
  name: string
  glyph: string
  start_deg: number
  end_deg: number
  width_deg: number
}

export interface WheelSign extends Sector {
  /** Signes couverts par l'arc situé à 180°, avec les longueurs (FR-11). */
  opposite: { sign_id: string; length_deg: number }[]
}

export interface WheelData {
  status: DataStatus
  data_status: DataStatus
  reference_frame_id: string
  boundary_model_id: string
  boundary_validation_status: string
  interval_policy: string
  orientation: { anchor: 'zero_longitude_left'; direction: 'counterclockwise' }
  signs: WheelSign[]
  witness_signs: Sector[]
  houses: null
  houses_status: string
  angles: null
  angles_status: string
  bodies: unknown[]
  aspects: null
  aspects_status: string
  manifest: Manifest
}

export type TimeStatus = 'known' | 'uncertain' | 'unknown'

/** Saisie de naissance. Donnée personnelle : gardée en mémoire, jamais enregistrée. */
export interface BirthRequest {
  date_local: string
  time_local: string | null
  time_status: TimeStatus
  time_uncertainty_seconds: number
  timezone: string
  fold: number | null
  latitude_deg: number
  longitude_deg: number
  altitude_m: number | null
  calendar: 'proleptic_gregorian'
  source: string | null
  optional_points: OptionalPointName[]
}

/** FR-20 : points ajoutés au thème sur demande. */
export type OptionalPointName = 'Chiron' | 'LunarNode' | 'LunarApogee'

export interface Transition {
  instant_utc: string
  from_sign: string
  to_sign: string
  boundary_deg: number
}

/** Point classé. Plusieurs signes possibles : `sign_id` est nul, aucun n'est avancé (0014). */
export interface AnglePoint {
  longitude_deg: number
  sign_id: string | null
  degrees_in_sign: number | null
  fraction_in_sign: number | null
  status: 'certain' | 'possible'
  possible_signs: string[]
  /** Arc parcouru si l'heure est incertaine ; nul si elle est connue ou si l'angle a sauté. */
  longitude_interval_deg: [number, number] | null
  transitions: Transition[]
  witness: { sign_id: string | null; degrees_in_sign: number | null; possible_signs: string[] }
}

export type Motion = 'direct' | 'retrograde' | 'stationary_or_undetermined'

/** FR-07 : un des dix objets, ou un point lunaire osculateur (FR-20). */
export interface Body extends AnglePoint {
  body: string
  body_identifier: number | string
  target_kind: 'center' | 'system_barycenter' | 'osculating_direction'
  latitude_deg: number
  house: number | null
  possible_houses: number[]
  speed_deg_per_day: number | null
  motion: Motion
  opposite: {
    longitude_deg: number
    sign_id: string | null
    status: 'certain' | 'possible'
    possible_signs: string[]
  }
}

/** FR-20 : sans éphéméride, aucune position approchée. */
export interface OptionalPoint {
  point: OptionalPointName
  status: 'computed' | 'computed_ill_conditioned' | 'ephemeris_unavailable'
  position: Body | null
}

export type AspectKind = 'conjunction' | 'sextile' | 'square' | 'trine' | 'opposition'

/** FR-09 : séparation et écart à l'instant de référence, orbe appliqué. */
export interface Aspect {
  aspect_id: string
  first: string
  second: string
  kind: AspectKind
  angle_deg: number
  separation_deg: number
  deviation_deg: number
  orb_deg: number
  status: 'certain' | 'possible'
}

export interface Accent {
  sign_id: string
  score: number
  share: number
  width_share: number
  concentration_per_deg: number
}

export interface House {
  house: number
  cusp_deg: number
  sign_id: string
}

export interface Scenario {
  fold: number
  instant_utc: string
  utc_offset_seconds: number
  time_scale: string
  conditional: boolean
  position: {
    body: string
    body_identifier: number
    target_kind: string
    longitude_deg: number
    latitude_deg: number
    house: number | null
  }
  classification: {
    sign_id: string | null
    degrees_in_sign: number | null
    fraction_in_sign: number | null
    status: 'certain' | 'possible'
    possible_signs: string[]
  }
  uncertainty: {
    time_interval_utc: [string, string] | null
    longitude_interval_deg: [number, number] | null
    input_probability_distribution: null
    transitions: Transition[]
  }
  /** Un angle absent reste `null` ; son statut dit pourquoi. */
  angles: {
    ascendant: AnglePoint | null
    descendant: AnglePoint | null
    midheaven: AnglePoint | null
    imum_coeli: AnglePoint | null
    ascendant_status: string
    midheaven_status: string
    discontinuities_utc: string[]
  }
  houses: House[] | null
  houses_status: string
  bodies: Body[]
  optional_points: OptionalPoint[]
  aspects: Aspect[]
  accents: Accent[] | null
  accents_status: 'computed' | 'undetermined_signs'
  interpretation: { ruleset_id: null; epistemic_status: 'symbolic_proposal'; text: null }
}

export interface SunSignResult {
  title: string | null
  time_status: TimeStatus
  local_time_kind: 'unique' | 'ambiguous' | 'unknown'
  data_status: DataStatus
  model: {
    id: string
    reference_frame: string
    boundary_source_equinox: string
    boundary_sha256: string | null
    interval_policy: string
    validation_status: string
  }
  scenarios: Scenario[]
  timezone_caveat: string | null
  manifest: Manifest
}

/** FR-12 : une phrase vérifiée du portrait, avec ses règles et les facteurs à surligner. */
export interface PortraitPassage {
  passage_id: string
  claim_id: string
  text: string
  placements: { point: string; sign_id: string | null; house: number | null }[]
  aspect_id: string | null
  rule_refs: string[]
  provenance: Provenance[]
  input_status: 'stable' | 'conditional'
  epistemic_status: 'symbolic_proposal'
  /** Marque « reformulation relue » : la phrase cite une variante relue (décision 0022). */
  reviewed_rewording: boolean
}

export type PortraitSectionId =
  | 'threads'
  | 'expression'
  | 'emotional_life'
  | 'communication'
  | 'relationships'
  | 'action'
  | 'aspirations'
  | 'tensions'
  | 'introspection'

export interface PortraitScenario {
  fold: number
  sections: { section_id: PortraitSectionId; passages: PortraitPassage[] }[]
  /** FR-19 : passages refusés par le vérificateur ; leur texte n'est jamais rendu. */
  blocked: { passage_id: string; section_id: string; claim_id: string; codes: string[] }[]
  missing: string[]
  caveats: string[]
  conditional: boolean
}

export interface PortraitResult {
  data_status: DataStatus
  scenarios: PortraitScenario[]
  timezone_caveat: string | null
  manifest: Manifest
}

export interface CalendarEntry {
  sign_id: string
  boundary_deg: number
  tt_jd: number
  instant_utc: string
  instant_local: string
  time_scale: string
  conditional: boolean
  residual_deg: number
}

export interface Calendar {
  year: number
  timezone: string
  entries: CalendarEntry[]
  notice: string
  time_notice: string
  data_status: DataStatus
  timezone_caveat: string | null
  manifest: Manifest
}

export interface Place {
  geoname_id: number
  name: string
  admin1_name: string | null
  country_code: string
  latitude_deg: number
  longitude_deg: number
  timezone: string
  population: number
}

export interface PlaceSearch {
  places: Place[]
  attribution: string
  data_status: DataStatus
  manifest: Manifest
}

export interface TimezoneLookup {
  timezone: string | null
  status: 'found' | 'no_civil_timezone' | 'unknown_to_timezone_database'
  needs_confirmation: true
  data_status: DataStatus
  manifest: Manifest
}

export type Provenance = 'H' | 'M' | 'C'

/** Rubrique d'une fiche : un texte transcrit du PRD, ou `missing` si le PRD ne dit rien. */
export interface SheetEntry {
  status: 'transcribed' | 'missing'
  text: string | null
  items: string[] | null
  table: { columns: string[]; rows: string[][] } | null
  /** Réserve que le PRD place à côté du titre de la rubrique, et phrase qui la clôt. */
  caveat: string | null
  closing: string | null
  source: string | null
  provenance: Provenance[] | null
}

export interface SheetSection extends SheetEntry {
  label: string
}

export interface Sheet {
  schema_version: 1
  sign_id: string
  name: string
  operation: SheetEntry
  archetype: SheetEntry
  resources: SheetEntry
  tensions: SheetEntry
  introspection_question: SheetEntry
  forbidden_inferences: SheetEntry
  additional_sections: SheetSection[]
  /** Catégories héritées : consultables, inactives. L'interface ne s'en sert pour rien. */
  historical_correspondences: {
    active: false
    element: string | null
    modality: string | null
    domicile: string | null
    source: string
    provenance: Provenance[]
  }
}

export interface SignSheet {
  sign_id: string
  name: string
  glyph: string
  sheet: Sheet
  sheet_status: 'transcribed'
  missing: string[]
  epistemic_status: 'symbolic_proposal'
}

export interface Signs {
  data_status: DataStatus
  ruleset_version: string
  ruleset_sha256: string
  signs: SignSheet[]
  rules: {
    schema_version: 1
    common_rules: SheetEntry
    general_policy: SheetEntry
    inherited_categories_decision: SheetEntry
    historical_heritage: SheetEntry
  }
  manifest: Manifest
}

export interface ApiErrorBody {
  error: { code: string; message: string; fields?: string[] }
}
