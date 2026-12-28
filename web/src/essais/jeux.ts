/**
 * Jeux d'essai des tests de l'interface.
 *
 * Les 13 frontières sont lues dans `generes/frontieres.csv`, le fichier que le moteur produit :
 * aucune largeur n'est écrite ici. Les positions et les instants sont fabriqués par calcul à
 * partir de ces frontières et portent le statut « synthetic », affiché « démonstrateur
 * synthétique » : ils ne décrivent ni le ciel ni une personne.
 */
import csv from '../../../generes/frontieres.csv?raw'
import type { Api } from '../api/client.ts'
import type {
  AnglePoint,
  Aspect,
  AspectKind,
  Body,
  Calendar,
  DataStatus,
  OptionalPointName,
  Place,
  PortraitResult,
  Scenario,
  Sector,
  SheetEntry,
  SignSheet,
  Signs,
  SunSignResult,
  WheelData,
  WheelSign,
} from '../api/types.ts'

export const synthetic = true

const NOMS: Record<string, [name: string, glyph: string]> = {
  Ari: ['Bélier', '\u2648'],
  Tau: ['Taureau', '\u2649'],
  Gem: ['Gémeaux', '\u264a'],
  Cnc: ['Cancer', '\u264b'],
  Leo: ['Lion', '\u264c'],
  Vir: ['Vierge', '\u264d'],
  Lib: ['Balance', '\u264e'],
  Sco: ['Scorpion', '\u264f'],
  Oph: ['Serpentaire', '\u26ce'],
  Sgr: ['Sagittaire', '\u2650'],
  Cap: ['Capricorne', '\u2651'],
  Aqr: ['Verseau', '\u2652'],
  Psc: ['Poissons', '\u2653'],
}

export function wrap(angle: number): number {
  return ((angle % 360) + 360) % 360
}

/** Témoin 12 × 30° : tous les signes sauf celui que B13 ajoute, à pas égal depuis 0°. */
export function temoin(): Sector[] {
  return Object.entries(NOMS)
    .filter(([sign_id]) => sign_id !== 'Oph')
    .map(([sign_id, [name, glyph]], rang) => ({
      sign_id,
      name,
      glyph,
      start_deg: 30 * rang,
      end_deg: (30 * (rang + 1)) % 360,
      width_deg: 30,
    }))
}

/** Arc à 180° d'un secteur, mesuré ici par dénombrement fin : indépendant du moteur. */
function opposes(signe: Sector, tous: Sector[]): WheelSign['opposite'] {
  const pas = signe.width_deg / 2000
  const longueurs = new Map<string, number>()
  for (let rang = 0; rang < 2000; rang += 1) {
    const longitude = signe.start_deg + 180 + (rang + 0.5) * pas
    const vu = tous.find((autre) => wrap(longitude - autre.start_deg) < autre.width_deg)!
    longueurs.set(vu.sign_id, (longueurs.get(vu.sign_id) ?? 0) + pas)
  }
  return [...longueurs].map(([sign_id, length_deg]) => ({ sign_id, length_deg }))
}

/** Les 13 signes du fichier généré, sans arrondi. */
export function signesGeneres(): Sector[] {
  const [, ...lignes] = csv.trim().split('\n')
  return lignes.map((ligne) => {
    const [sign_id, start, end, width] = ligne.trim().split(',')
    const [name, glyph] = NOMS[sign_id]
    return {
      sign_id,
      name,
      glyph,
      start_deg: Number(start),
      end_deg: Number(end),
      width_deg: Number(width),
    }
  })
}

const MANIFESTE = {
  calculation_engine_version: '0.0.0-essai',
  model_id: 'model_b_iau_ecliptic_j2000_v1',
  ephemeris_id_and_hash: { id: 'essai', sha256: 'empreinte-d-essai' },
  timezone_database_version: 'essai',
  chart_input_hash: 'empreinte-de-saisie-d-essai',
  natal_model_id: 'natal_b_j2000_equal12_v1',
  aspect_ruleset_version: 'b13_five_aspects_v1',
  dominance_ruleset_version: 'b13_weighted_accents_v1',
  witness_model_id: 'witness_12x30_ecliptic_j2000_v1',
}

export function roue(statut: DataStatus = 'candidate'): WheelData {
  return {
    status: statut,
    data_status: statut,
    reference_frame_id: 'repère d’essai',
    boundary_model_id: MANIFESTE.model_id,
    boundary_validation_status: statut === 'verified' ? 'validated' : 'not_validated',
    interval_policy: 'start_included_end_excluded',
    orientation: { anchor: 'zero_longitude_left', direction: 'counterclockwise' },
    signs: signesGeneres().map((signe, _, tous) => ({ ...signe, opposite: opposes(signe, tous) })),
    witness_signs: temoin(),
    houses: null,
    houses_status: 'not_computed_in_this_version',
    angles: null,
    angles_status: 'not_computed_in_this_version',
    bodies: [],
    aspects: null,
    aspects_status: 'not_computed_in_this_version',
    manifest: { ...MANIFESTE, data_status: statut },
  }
}

/** Longitude fabriquée : une fraction de la largeur d'un signe, depuis son début. */
export function longitudeDans(signId: string, fraction: number): number {
  const signe = signesGeneres().find((s) => s.sign_id === signId)!
  return wrap(signe.start_deg + fraction * signe.width_deg)
}

interface ScenarioEssai {
  signe: string
  fraction?: number
  /** Signes possibles, dans l'ordre du temps : le statut devient « possible ». */
  possibles?: [string, string]
  fold?: number
  decalage?: number
  conditionnel?: boolean
  /** Ascendant et MC fabriqués dans un signe : angles et maisons sont alors « calculés ». */
  ascendant?: { signe: string; fraction: number }
  milieuDuCiel?: { signe: string; fraction: number }
  /** FR-20 : points demandés ; Chiron reste sans éphéméride. */
  points?: OptionalPointName[]
  /** Statut des angles absents ; par défaut, celui de l'heure. */
  statutAngles?: string
}

function lire(longitude: number, secteurs: Sector[]) {
  const signe = secteurs.find((s) => wrap(longitude - s.start_deg) < s.width_deg)!
  return { signe, degres: wrap(longitude - signe.start_deg) }
}

/** Classe une longitude dans les deux découpages, début inclus, fin exclue. */
function classer(longitude: number): AnglePoint & { sign_id: string } {
  const point = wrap(longitude)
  const { signe, degres } = lire(point, signesGeneres())
  const { signe: autre, degres: interne } = lire(point, temoin())
  return {
    longitude_deg: point,
    sign_id: signe.sign_id,
    degrees_in_sign: degres,
    fraction_in_sign: degres / signe.width_deg,
    status: 'certain',
    possible_signs: [signe.sign_id],
    longitude_interval_deg: null,
    transitions: [],
    witness: {
      sign_id: autre.sign_id,
      degrees_in_sign: interne,
      possible_signs: [autre.sign_id],
    },
  }
}

const OBJETS = [
  'Sun',
  'Moon',
  'Mercury',
  'Venus',
  'Mars',
  'Jupiter',
  'Saturn',
  'Uranus',
  'Neptune',
  'Pluto',
]
const ASPECTS: [AspectKind, number, number][] = [
  ['conjunction', 0, 6],
  ['sextile', 60, 4],
  ['square', 90, 5],
  ['trine', 120, 5],
  ['opposition', 180, 6],
]

/** Dix objets fabriqués, écartés de 30,5° en 30,5° depuis le Soleil d'essai ; Mercure recule. */
function objets(soleil: number, ascendant: number | null): Body[] {
  return OBJETS.map((body, rang) => objet(body, rang, soleil, ascendant))
}

function objet(body: string, rang: number, soleil: number, ascendant: number | null): Body {
  const point = classer(soleil + 30.5 * rang)
  const maison =
    ascendant === null ? null : Math.floor(wrap(point.longitude_deg - ascendant) / 30) + 1
  const oppose = classer(point.longitude_deg + 180)
  return {
    ...point,
    body,
    body_identifier: rang,
    target_kind: rang < 2 ? 'center' : 'system_barycenter',
    latitude_deg: 0,
    house: maison,
    possible_houses: maison === null ? [] : [maison],
    speed_deg_per_day: body === 'Mercury' ? -0.5 : 1,
    motion: body === 'Mercury' ? 'retrograde' : 'direct',
    opposite: {
      longitude_deg: oppose.longitude_deg,
      sign_id: oppose.sign_id,
      status: 'certain',
      possible_signs: oppose.possible_signs,
    },
  }
}

function aspectsDe(corps: Body[]): Aspect[] {
  return corps.flatMap((premier, rang) =>
    corps.slice(rang + 1).flatMap((second) => {
      const ecart = wrap(premier.longitude_deg - second.longitude_deg)
      const separation = Math.min(ecart, 360 - ecart)
      return ASPECTS.filter(([, angle, orbe]) => Math.abs(separation - angle) <= orbe).map(
        ([kind, angle, orbe]): Aspect => ({
          aspect_id: `${premier.body}-${kind}-${second.body}`,
          first: premier.body,
          second: second.body,
          kind,
          angle_deg: angle,
          separation_deg: separation,
          deviation_deg: Math.abs(separation - angle),
          orb_deg: orbe,
          status: 'certain',
        }),
      )
    }),
  )
}

const POIDS = [3, 3, 2, 2, 2, 1, 1, 0.5, 0.5, 0.5]

function anglesEtMaisons(essai: ScenarioEssai, longitudeSoleil: number, statutParDefaut: string) {
  if (essai.ascendant === undefined || essai.milieuDuCiel === undefined) {
    const statut = essai.statutAngles ?? statutParDefaut
    return {
      angles: {
        ascendant: null,
        descendant: null,
        midheaven: null,
        imum_coeli: null,
        ascendant_status: statut,
        midheaven_status: statut,
        discontinuities_utc: [],
      },
      houses: null,
      houses_status: statut,
      maison: null,
    }
  }
  const asc = longitudeDans(essai.ascendant.signe, essai.ascendant.fraction)
  const mc = longitudeDans(essai.milieuDuCiel.signe, essai.milieuDuCiel.fraction)
  const cuspides = Array.from({ length: 12 }, (_, rang) => wrap(asc + 30 * rang))
  return {
    angles: {
      ascendant: classer(asc),
      descendant: classer(asc + 180),
      midheaven: classer(mc),
      imum_coeli: classer(mc + 180),
      ascendant_status: 'computed',
      midheaven_status: 'computed',
      discontinuities_utc: [],
    },
    houses: cuspides.map((cusp_deg, rang) => ({
      house: rang + 1,
      cusp_deg,
      sign_id: classer(cusp_deg).sign_id,
    })),
    houses_status: 'computed',
    maison: Math.floor(wrap(longitudeSoleil - asc) / 30) + 1,
  }
}

function scenario(essai: ScenarioEssai, statutParDefaut: string): Scenario {
  const fraction = essai.fraction ?? 0.5
  const signe = signesGeneres().find((s) => s.sign_id === essai.signe)!
  const longitude = longitudeDans(essai.signe, fraction)
  const certain = essai.possibles === undefined
  const { angles, houses, houses_status, maison } = anglesEtMaisons(essai, longitude, statutParDefaut)
  const bodies = objets(longitude, angles.ascendant?.longitude_deg ?? null)
  const transitions = certain
    ? []
    : [
        {
          instant_utc: '2000-01-01T11:02:03+00:00',
          from_sign: essai.possibles![0],
          to_sign: essai.possibles![1],
          boundary_deg: signesGeneres().find((s) => s.sign_id === essai.possibles![1])!.start_deg,
        },
      ]
  if (!certain) {
    bodies[0] = {
      ...bodies[0],
      sign_id: null,
      degrees_in_sign: null,
      fraction_in_sign: null,
      status: 'possible',
      possible_signs: essai.possibles!,
      transitions,
    }
  }
  return {
    fold: essai.fold ?? 0,
    instant_utc: '2000-01-01T11:00:00+00:00',
    utc_offset_seconds: essai.decalage ?? 3600,
    time_scale: 'utc',
    conditional: essai.conditionnel ?? false,
    position: {
      body: 'Sun',
      body_identifier: 10,
      target_kind: 'center',
      longitude_deg: longitude,
      latitude_deg: 0,
      house: maison,
    },
    classification: {
      sign_id: certain ? essai.signe : null,
      degrees_in_sign: certain ? fraction * signe.width_deg : null,
      fraction_in_sign: certain ? fraction : null,
      status: certain ? 'certain' : 'possible',
      possible_signs: essai.possibles ?? [essai.signe],
    },
    uncertainty: {
      time_interval_utc: certain ? null : ['2000-01-01T10:50:00+00:00', '2000-01-01T11:10:00+00:00'],
      longitude_interval_deg: certain ? null : [wrap(longitude - 0.01), wrap(longitude + 0.01)],
      input_probability_distribution: null,
      transitions,
    },
    angles,
    houses,
    houses_status,
    bodies,
    optional_points: (essai.points ?? []).map((point, rang) => ({
      point,
      status:
        point === 'Chiron'
          ? 'ephemeris_unavailable'
          : point === 'LunarApogee'
            ? 'computed_ill_conditioned'
            : 'computed',
      position:
        point === 'Chiron'
          ? null
          : {
              ...objet(point, 10 + rang, longitude, angles.ascendant?.longitude_deg ?? null),
              body_identifier: `essai-${point}`,
              target_kind: 'osculating_direction',
            },
    })),
    aspects: aspectsDe(bodies),
    accents: certain
      ? signesGeneres().map(({ sign_id, width_deg }) => {
          const score = bodies.reduce(
            (total, corps, rang) => total + (corps.sign_id === sign_id ? POIDS[rang] : 0),
            0,
          )
          return {
            sign_id,
            score,
            share: score / 15.5,
            width_share: width_deg / 360,
            concentration_per_deg: score / width_deg,
          }
        })
      : null,
    accents_status: certain ? 'computed' : 'undetermined_signs',
    interpretation: { ruleset_id: null, epistemic_status: 'symbolic_proposal', text: null },
  }
}

export function signeSolaire(
  scenarios: ScenarioEssai[],
  options: Partial<
    Pick<SunSignResult, 'title' | 'time_status' | 'local_time_kind' | 'timezone_caveat'>
  > & { statut?: DataStatus } = {},
): SunSignResult {
  const statut = options.statut ?? 'synthetic'
  const inconnue = options.time_status === 'unknown'
  return {
    title: options.title ?? null,
    time_status: options.time_status ?? 'known',
    local_time_kind: options.local_time_kind ?? 'unique',
    data_status: statut,
    model: {
      id: MANIFESTE.model_id,
      reference_frame: 'repère d’essai',
      boundary_source_equinox: 'B1875',
      boundary_sha256: null,
      interval_policy: 'start_included_end_excluded',
      validation_status: 'not_validated',
    },
    scenarios: scenarios.map((essai) =>
      scenario(
        essai,
        inconnue ? 'undefined_without_birth_time' : 'varies_over_uncertain_interval',
      ),
    ),
    timezone_caveat: options.timezone_caveat ?? null,
    manifest: { ...MANIFESTE, data_status: statut },
  }
}

/**
 * Portrait d'essai : des phrases de remplissage, reliées aux facteurs du premier scénario. Le
 * Soleil avec sa maison, le premier aspect, et une relation bloquée comme la rend l'API.
 */
export function portraitEssai(resultat: SunSignResult = signeSolaire([{ signe: 'Leo' }])): PortraitResult {
  const [theme] = resultat.scenarios
  const facteur = (point: string) => {
    const corps = theme.bodies.find(({ body }) => body === point)
    const { sign_id } = corps ?? theme.angles.ascendant!
    return { point, sign_id, house: corps?.house ?? null }
  }
  const phrase = (section: string, nom: string, points: string[], aspect_id: string | null) => ({
    passage_id: `${section}.${nom}`,
    claim_id: nom,
    text: `Phrase d’essai ${nom}.`,
    placements: points.map(facteur),
    aspect_id,
    rule_refs: ['sign.Leo.operation', 'point.Sun.function'],
    provenance: ['C' as const],
    input_status: 'stable' as const,
    epistemic_status: 'symbolic_proposal' as const,
    reviewed_rewording: false,
  })
  const [aspect] = theme.aspects
  return {
    data_status: resultat.data_status,
    scenarios: [
      {
        fold: theme.fold,
        sections: [
          { section_id: 'threads', passages: [] },
          {
            section_id: 'expression',
            passages: [
              phrase('expression', 'expression.Sun.Leo', ['Sun'], null),
              phrase(
                'expression',
                `expression.${aspect.aspect_id}`,
                [aspect.first, aspect.second],
                aspect.aspect_id,
              ),
            ],
          },
          { section_id: 'tensions', passages: [] },
        ],
        blocked: [
          {
            passage_id: 'tensions.synthesis.resource.Leo-Vir',
            section_id: 'tensions',
            claim_id: 'synthesis.resource.Leo-Vir',
            codes: ['reserve_absente'],
          },
        ],
        missing: ['aspect.square.meaning', 'house.3.domain', 'natal.ascendant', 'natal.Moon.sign_id'],
        caveats: ['Réserve d’essai.'],
        conditional: false,
      },
    ],
    timezone_caveat: null,
    manifest: { ...resultat.manifest, text_generator_version: 'assembleur-d-essai' },
  }
}

/** Calendrier d'essai : 13 entrées espacées de 28 jours, sans rapport avec le ciel. */
export function calendrier(annee = 2000, statut: DataStatus = 'synthetic'): Calendar {
  const depart = Date.UTC(annee, 0, 10, 2, 3, 4)
  return {
    year: annee,
    timezone: 'Europe/Paris',
    entries: signesGeneres().map((signe, rang) => {
      const utc = new Date(depart + rang * 28 * 86_400_000).toISOString().slice(0, 19)
      const local = new Date(depart + rang * 28 * 86_400_000 + 3_600_000).toISOString().slice(0, 19)
      return {
        sign_id: signe.sign_id,
        boundary_deg: signe.start_deg,
        tt_jd: 0,
        instant_utc: `${utc}+00:00`,
        instant_local: `${local}+01:00`,
        time_scale: 'utc',
        conditional: rang === 12,
        residual_deg: 0,
      }
    }),
    // Mention du PRD, telle que l'API la rend (apostrophes droites comprises).
    notice: "indicatif : près d'une frontière, l'heure de naissance compte",
    time_notice: 'Mention d’essai sur les échelles de temps.',
    data_status: statut,
    timezone_caveat: null,
    manifest: { ...MANIFESTE, data_status: statut, chart_input_hash: null },
  }
}

const MANQUANTE: SheetEntry = {
  status: 'missing',
  text: null,
  items: null,
  table: null,
  caveat: null,
  closing: null,
  source: null,
  provenance: null,
}

function rubrique(texte: string, provenance: SheetEntry['provenance'] = ['C']): SheetEntry {
  return { ...MANQUANTE, status: 'transcribed', text: texte, source: 'source d’essai § 1', provenance }
}

/**
 * Fiches d'essai : des textes de remplissage, sans rapport avec le référentiel. Une fiche sur
 * deux a des rubriques manquantes, pour éprouver leur affichage ; celle d'« Oph » est complète.
 */
export function fiches(statut: DataStatus = 'candidate'): Signs {
  const signes: SignSheet[] = signesGeneres().map((signe, rang) => {
    const complete = signe.sign_id === 'Oph' || rang % 2 === 0
    const manquantes = complete ? [] : ['archetype', 'resources', 'forbidden_inferences']
    return {
      sign_id: signe.sign_id,
      name: signe.name,
      glyph: signe.glyph,
      sheet_status: 'transcribed',
      missing: manquantes,
      epistemic_status: 'symbolic_proposal',
      sheet: {
        schema_version: 1,
        sign_id: signe.sign_id,
        name: signe.name,
        operation: rubrique(`Opération d’essai de ${signe.sign_id}`),
        archetype: complete ? rubrique(`Archétype d’essai de ${signe.sign_id}`) : MANQUANTE,
        resources: complete ? rubrique(`Ressources d’essai de ${signe.sign_id}`) : MANQUANTE,
        tensions: rubrique(`Tensions d’essai de ${signe.sign_id}`),
        introspection_question: rubrique(`« Question d’essai de ${signe.sign_id} ? »`),
        forbidden_inferences: complete
          ? { ...rubrique(''), text: null, items: ['inférence d’essai une', 'inférence d’essai deux'] }
          : MANQUANTE,
        additional_sections: [
          { ...rubrique(`Texte complémentaire de ${signe.sign_id}`), label: 'Rubrique en texte' },
          {
            ...rubrique('', ['H', 'M']),
            text: null,
            items: ['élément de liste un', 'élément de liste deux'],
            label: 'Rubrique en liste',
          },
          {
            ...rubrique(`Texte sous réserve de ${signe.sign_id}`),
            caveat: 'réserve d’essai, à lire avant le texte',
            closing: 'Phrase de clôture d’essai.',
            label: 'Rubrique avec réserve',
          },
          {
            ...rubrique(''),
            text: null,
            table: { columns: ['Colonne A', 'Colonne B'], rows: [['cellule 1', 'cellule 2']] },
            label: 'Rubrique en tableau',
          },
        ],
        historical_correspondences: {
          active: false,
          element: rang % 2 === 0 ? 'Catégorie d’essai' : null,
          modality: rang % 2 === 0 ? 'groupe d’essai' : null,
          domicile: rang % 2 === 0 ? 'Astre d’essai' : null,
          source: 'source d’essai § 3',
          provenance: ['H'],
        },
      },
    }
  })
  return {
    data_status: statut,
    ruleset_version: 'référentiel-d-essai',
    ruleset_sha256: 'empreinte-d-essai',
    signs: signes,
    rules: {
      schema_version: 1,
      common_rules: { ...rubrique(''), text: null, items: ['Règle commune d’essai.'] },
      general_policy: rubrique('Politique générale d’essai.'),
      inherited_categories_decision: rubrique('Décision d’essai sur les catégories héritées'),
      historical_heritage: rubrique('Statut d’essai de l’héritage'),
    },
    manifest: { ...MANIFESTE, data_status: statut, symbolic_ruleset_version: 'référentiel-d-essai' },
  }
}

export const LIEU_FICTIF: Place = {
  geoname_id: 1,
  name: 'Villefictive',
  admin1_name: 'Région d’essai',
  country_code: 'ZZ',
  latitude_deg: 10.5,
  longitude_deg: 20.25,
  timezone: 'Europe/Paris',
  population: 50_000,
}

/** Client d'essai : chaque appel rend un jeu fabriqué ; rien ne part sur le réseau. */
export function clientEssai(remplacements: Partial<Api> = {}): Api {
  return {
    boundaries: async () => roue(),
    signs: async () => fiches(),
    sunSign: async () => signeSolaire([{ signe: 'Leo' }]),
    portrait: async () => portraitEssai(),
    calendar: async (annee) => calendrier(annee),
    searchPlaces: async () => ({
      places: [LIEU_FICTIF],
      attribution: 'Lieux : GeoNames (geonames.org), licence CC BY 4.0',
      data_status: 'candidate',
      manifest: {},
    }),
    timezoneAt: async () => ({
      timezone: 'Europe/Paris',
      status: 'found',
      needs_confirmation: true,
      data_status: 'candidate',
      manifest: {},
    }),
    ...remplacements,
  }
}
