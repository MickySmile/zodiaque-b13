import type { BirthRequest, SunSignResult } from './api/types.ts'
import { ASTRES, FAMILLES, POINTS_OPTIONNELS } from './astres.ts'
import { AFFICHAGE_INITIAL } from './ecrans/affichage.ts'
import type { Affichage } from './ecrans/affichage.ts'
import { FORMULAIRE_VIDE, PRECISIONS, construire } from './ecrans/formulaire.ts'
import type { Formulaire } from './ecrans/formulaire.ts'

const FORMAT = 'zodiaque-b13/session'
const VERSION = 1

/** FR-17 : tout ce qu'il faut pour rouvrir le même thème et le même affichage. */
export function ecrireSession(
  formulaire: Formulaire,
  fold: number | null,
  resultat: SunSignResult,
  affichage: Affichage,
): string {
  const theme = { formulaire, fold, resultat }
  return `${JSON.stringify({ format: FORMAT, version: VERSION, theme, affichage }, null, 2)}\n`
}

export interface SessionLue {
  formulaire: Formulaire
  saisie: BirthRequest
  affichage: Affichage
  /** Scénarios enregistrés : comparés au nouveau calcul, jamais affichés à sa place. */
  scenarios: unknown
}

type Objet = Record<string, unknown>
const estObjet = (valeur: unknown): valeur is Objet =>
  typeof valeur === 'object' && valeur !== null && !Array.isArray(valeur)

/** Même forme que le modèle : mêmes clés, mêmes types simples. */
function memeForme(valeur: unknown, modele: object, libres: readonly string[] = []): valeur is Objet {
  return (
    estObjet(valeur) &&
    Object.entries(modele).every(
      ([cle, exemple]) => libres.includes(cle) || typeof valeur[cle] === typeof exemple,
    )
  )
}

const LIEU = {
  geoname_id: 0,
  name: '',
  country_code: '',
  latitude_deg: 0,
  longitude_deg: 0,
  timezone: '',
}

const parmi = (liste: unknown, permis: readonly string[]) =>
  Array.isArray(liste) && liste.every((element) => permis.includes(element))

function lireFormulaire(valeur: unknown): Formulaire | null {
  if (!memeForme(valeur, FORMULAIRE_VIDE, ['lieu', 'fuseauDeduit', 'pointsOptionnels'])) return null
  // Une session enregistrée avant FR-20 n'a pas ce champ : aucun point n'était demandé.
  const { lieu, fuseauDeduit, precision, pointsOptionnels = [] } = valeur
  if (lieu !== null && !memeForme(lieu, LIEU)) return null
  if (fuseauDeduit !== null && typeof fuseauDeduit !== 'string') return null
  if (!PRECISIONS.some(({ secondes }) => secondes === precision)) return null
  if (!parmi(pointsOptionnels, POINTS_OPTIONNELS.map(({ cle }) => cle))) return null
  return { ...valeur, pointsOptionnels } as unknown as Formulaire
}

function lireAffichage(valeur: unknown): Affichage | null {
  if (!memeForme(valeur, AFFICHAGE_INITIAL, ['selection'])) return null
  const { decoupage, vue, objetsMasques, famillesMasquees, selection } = valeur
  if (!parmi([decoupage], ['b13', 'temoin']) || !parmi([vue], ['detaillee', 'simplifiee'])) return null
  if (!parmi(objetsMasques, Object.keys(ASTRES))) return null
  if (!parmi(famillesMasquees, FAMILLES.map(({ famille }) => famille))) return null
  const cle = /^((signe|astre|angle|maison|aspect):[\w-]+|passage:[\w.-]+)$/
  if (selection !== null && !(typeof selection === 'string' && cle.test(selection))) return null
  return valeur as unknown as Affichage
}

/** Lit un fichier de session, ou dit pourquoi il est refusé. Le contenu refusé n'est pas cité. */
export function lireSession(texte: string): SessionLue | { erreur: string } {
  const refus = { erreur: 'Ce fichier n’est pas une session Zodiaque B13 lisible.' }
  let lu: unknown
  try {
    lu = JSON.parse(texte)
  } catch {
    return refus
  }
  if (!estObjet(lu) || lu.format !== FORMAT || !estObjet(lu.theme)) return refus
  if (lu.version !== VERSION) {
    return { erreur: 'Cette session vient d’une autre version de l’application.' }
  }
  const formulaire = lireFormulaire(lu.theme.formulaire)
  const affichage = lireAffichage(lu.affichage)
  const { fold, resultat } = lu.theme
  if (formulaire === null || affichage === null || !(fold === null || fold === 0 || fold === 1)) {
    return refus
  }
  const construit = construire(formulaire)
  if ('manques' in construit) return refus
  return {
    formulaire,
    saisie: { ...construit.saisie, fold },
    affichage,
    scenarios: estObjet(resultat) ? resultat.scenarios : null,
  }
}
