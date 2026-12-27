import type { AspectKind } from '../api/types.ts'

/**
 * Sélection : une seule clé pour toutes les vues (FR-11). « signe:Leo », « astre:Sun »,
 * « angle:ascendant », « maison:3 », « aspect:Sun-square-Mars » ou, pour une phrase du portrait
 * (FR-12), « passage:expression.expression.Sun.Leo ».
 */
export type Selection = string | null

/** État d'affichage : il ne change jamais le thème, seulement ce qu'on en montre (FR-13, FR-17). */
export interface Affichage {
  decoupage: 'b13' | 'temoin'
  vue: 'detaillee' | 'simplifiee'
  objetsMasques: string[]
  famillesMasquees: AspectKind[]
  selection: Selection
}

export const AFFICHAGE_INITIAL: Affichage = {
  decoupage: 'b13',
  vue: 'detaillee',
  objetsMasques: [],
  famillesMasquees: [],
  selection: null,
}

export function basculer<T>(liste: readonly T[], valeur: T): T[] {
  return liste.includes(valeur) ? liste.filter((item) => item !== valeur) : [...liste, valeur]
}
