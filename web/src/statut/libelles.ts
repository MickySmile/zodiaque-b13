import type { DataStatus } from '../api/types.ts'

/** Statut lu dans une réponse de l'API, ou état de cette lecture. */
export type StatutAffiche = DataStatus | 'chargement' | 'indisponible'

export const STATUTS: Record<StatutAffiche, { libelle: string; explication: string }> = {
  verified: {
    libelle: 'réel vérifié',
    explication: 'frontières vérifiées par une seconde source indépendante.',
  },
  candidate: {
    libelle: 'candidat',
    explication: 'frontières calculées, pas encore vérifiées par une seconde source indépendante.',
  },
  synthetic: {
    libelle: 'démonstrateur synthétique',
    explication: 'données fabriquées pour la démonstration : elles ne décrivent ni le ciel ni une personne.',
  },
  chargement: { libelle: 'lecture en cours', explication: 'le serveur de calcul est interrogé.' },
  indisponible: {
    libelle: 'indisponible',
    explication: 'le serveur de calcul ne répond pas : aucune donnée n’est affichée.',
  },
}

export function libelleStatut(statut: StatutAffiche): string {
  return STATUTS[statut].libelle
}
