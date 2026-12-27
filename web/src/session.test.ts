import { describe, expect, it } from 'vitest'
import { LIEU_FICTIF, signeSolaire } from './essais/jeux.ts'
import { AFFICHAGE_INITIAL } from './ecrans/affichage.ts'
import type { Affichage } from './ecrans/affichage.ts'
import { FORMULAIRE_VIDE, construire } from './ecrans/formulaire.ts'
import type { Formulaire } from './ecrans/formulaire.ts'
import { ecrireSession, lireSession } from './session.ts'

export const synthetic = true
const FORMULAIRE: Formulaire = {
  ...FORMULAIRE_VIDE,
  annee: '2000',
  mois: '6',
  jour: '1',
  heure: '9',
  minute: '30',
  lieu: LIEU_FICTIF,
  latitude: String(LIEU_FICTIF.latitude_deg),
  longitude: String(LIEU_FICTIF.longitude_deg),
}
const AFFICHAGE: Affichage = {
  decoupage: 'temoin',
  vue: 'simplifiee',
  objetsMasques: ['Neptune'],
  famillesMasquees: ['square'],
  selection: 'aspect:Sun-trine-Mars',
}
const RESULTAT = signeSolaire([{ signe: 'Leo' }])
const texte = (changer: (session: any) => void = () => {}) => {
  const session = JSON.parse(ecrireSession(FORMULAIRE, 1, RESULTAT, AFFICHAGE))
  changer(session)
  return JSON.stringify(session)
}

describe('FR-17 : session JSON', () => {
  it('FR-17 : aller-retour — même saisie, même occurrence, même affichage', () => {
    const lue = lireSession(texte())
    const attendue = construire(FORMULAIRE)
    if ('erreur' in lue || 'manques' in attendue) throw new Error('session refusée')
    expect(lue.saisie).toEqual({ ...attendue.saisie, fold: 1 })
    expect(lue.formulaire).toEqual(FORMULAIRE)
    expect(lue.affichage).toEqual(AFFICHAGE)
    expect(lue.scenarios).toEqual(RESULTAT.scenarios)
  })

  it('FR-20 : les points choisis sont relus ; une session d’avant n’en demande aucun', () => {
    const points = lireSession(
      texte((s) => (s.theme.formulaire.pointsOptionnels = ['Chiron', 'LunarNode'])),
    )
    if ('erreur' in points) throw new Error('session refusée')
    expect(points.saisie.optional_points).toEqual(['Chiron', 'LunarNode'])
    const ancienne = lireSession(texte((s) => delete s.theme.formulaire.pointsOptionnels))
    if ('erreur' in ancienne) throw new Error('session refusée')
    expect(ancienne.formulaire.pointsOptionnels).toEqual([])
    expect(ancienne.saisie.optional_points).toEqual([])
  })

  it.each<[string, string]>([
    ['pas du JSON', 'bonjour'],
    ['autre format', '{"format":"autre","version":1}'],
    ['autre version', texte((s) => (s.version = 2))],
    ['champ manquant', texte((s) => delete s.theme.formulaire.annee)],
    ['mauvais type', texte((s) => (s.theme.formulaire.annee = 2000))],
    ['lieu incomplet', texte((s) => delete s.theme.formulaire.lieu.timezone)],
    ['date absente', texte((s) => (s.theme.formulaire.annee = ''))],
    ['point inconnu', texte((s) => (s.theme.formulaire.pointsOptionnels = ['Lilith']))],
    ['occurrence inconnue', texte((s) => (s.theme.fold = 4))],
    ['objet inconnu', texte((s) => (s.affichage.objetsMasques = ['Chiron']))],
    ['sélection mal formée', texte((s) => (s.affichage.selection = '<b>'))],
    ['affichage absent', texte((s) => delete s.affichage)],
  ])('FR-17 : fichier refusé, sans en citer le contenu — %s', (_, contenu) => {
    const lue = lireSession(contenu)
    expect(lue).toHaveProperty('erreur')
    expect(JSON.stringify(lue)).not.toMatch(/2000|Chiron|Villefictive/)
  })

  it('FR-17 : l’affichage initial est accepté', () => {
    expect(lireSession(ecrireSession(FORMULAIRE, null, RESULTAT, AFFICHAGE_INITIAL))).toHaveProperty('saisie')
  })
})
