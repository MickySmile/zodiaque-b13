/** Noms et glyphes des dix objets, des points optionnels, des quatre angles et des cinq aspects. */
import type { AspectKind, Body, Motion, OptionalPointName, Scenario } from './api/types.ts'

export const ASTRES: Record<string, { nom: string; glyphe: string }> = {
  Sun: { nom: 'Soleil', glyphe: '\u2609' },
  Moon: { nom: 'Lune', glyphe: '\u263d' },
  Mercury: { nom: 'Mercure', glyphe: '\u263f' },
  Venus: { nom: 'Vénus', glyphe: '\u2640' },
  Mars: { nom: 'Mars', glyphe: '\u2642' },
  Jupiter: { nom: 'Jupiter', glyphe: '\u2643' },
  Saturn: { nom: 'Saturne', glyphe: '\u2644' },
  Uranus: { nom: 'Uranus', glyphe: '\u2645' },
  Neptune: { nom: 'Neptune', glyphe: '\u2646' },
  Pluto: { nom: 'Pluton', glyphe: '\u2647' },
  LunarNode: { nom: 'Nœud lunaire', glyphe: '\u260a' },
  LunarApogee: { nom: 'Apogée lunaire', glyphe: '\u26b8' },
}

/** FR-20 : points à activer, dans l'ordre du formulaire. */
export const POINTS_OPTIONNELS: { cle: OptionalPointName; nom: string }[] = [
  { cle: 'Chiron', nom: 'Chiron' },
  { cle: 'LunarNode', nom: 'Nœud lunaire ascendant, osculateur' },
  { cle: 'LunarApogee', nom: 'Apogée lunaire osculateur' },
]

/** Tout ce qui a une position à dessiner : les dix objets, puis les points calculés (FR-20). */
export function corpsDe(scenario: Scenario): Body[] {
  return [
    ...scenario.bodies,
    ...scenario.optional_points.flatMap(({ position }) => (position ? [position] : [])),
  ]
}

export type CleAngle = 'ascendant' | 'descendant' | 'midheaven' | 'imum_coeli'

export const ANGLES: { cle: CleAngle; nom: string; abrege: string; trait: 'plein' | 'tirets' }[] = [
  { cle: 'ascendant', nom: 'Ascendant B', abrege: 'ASC', trait: 'plein' },
  { cle: 'descendant', nom: 'Descendant B', abrege: 'DSC', trait: 'plein' },
  { cle: 'midheaven', nom: 'Milieu du Ciel B', abrege: 'MC', trait: 'tirets' },
  { cle: 'imum_coeli', nom: 'Fond du Ciel B', abrege: 'IC', trait: 'tirets' },
]

/** Du plus serré au plus large ; la vue simplifiée ne garde que les trois derniers (annexe § H). */
export const FAMILLES: { famille: AspectKind; nom: string; simplifiee: boolean }[] = [
  { famille: 'conjunction', nom: 'conjonction', simplifiee: false },
  { famille: 'sextile', nom: 'sextile', simplifiee: false },
  { famille: 'square', nom: 'carré', simplifiee: true },
  { famille: 'trine', nom: 'trigone', simplifiee: true },
  { famille: 'opposition', nom: 'opposition', simplifiee: true },
]

export const MOUVEMENTS: Record<Motion, string> = {
  direct: 'direct',
  retrograde: 'rétrograde',
  stationary_or_undetermined: 'stationnaire ou indéterminé',
}

export function nomPoint(id: string): string {
  return ASTRES[id]?.nom ?? ANGLES.find(({ cle }) => cle === id)?.nom ?? id
}

export function nomFamille(famille: AspectKind): string {
  return FAMILLES.find((item) => item.famille === famille)!.nom
}

export function estAstre(id: string): boolean {
  return id in ASTRES
}

/** Point classé d'un thème : objet ou angle. */
export function pointDe(scenario: Scenario, id: string) {
  return estAstre(id)
    ? corpsDe(scenario).find(({ body }) => body === id)
    : (scenario.angles[id as CleAngle] ?? undefined)
}

/** « Soleil carré Mars » : le nom d'un aspect, le même dans la roue, le tableau et le panneau. */
export function relation(aspect: { first: string; second: string; kind: AspectKind }): string {
  return `${nomPoint(aspect.first)} ${nomFamille(aspect.kind)} ${nomPoint(aspect.second)}`
}
