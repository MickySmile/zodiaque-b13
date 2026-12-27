import { useId } from 'react'
import type { PortraitPassage, PortraitResult, PortraitSectionId } from '../api/types.ts'
import { ANGLES, nomPoint } from '../astres.ts'

/** Le portrait lu dans l'API, la raison de son absence, ou `null` tant qu'il n'est pas lu. */
export type EtatPortrait = { portrait: PortraitResult } | { erreur: string } | null

/** FR-12 : un facteur d'une phrase. La clé est celle de la sélection sur la roue. */
export interface Facteur {
  cle: string
  texte: string
  /** Faux si l'affichage courant ne dessine pas ce facteur (filtre, heure incertaine). */
  dessine: boolean
}

interface Props {
  etat: EtatPortrait
  facteursDe: (passage: PortraitPassage) => Facteur[]
  selection: string | null
  onSelection: (cle: string | null) => void
  onVoirRoue: () => void
}

const TITRES: Record<PortraitSectionId, string> = {
  threads: 'Fils du thème',
  expression: 'Expression',
  emotional_life: 'Vie émotionnelle',
  communication: 'Communication',
  relationships: 'Relations',
  action: 'Manière d’agir',
  aspirations: 'Aspirations',
  tensions: 'Tensions',
  introspection: 'Introspection',
}

const BLOCAGES: Record<string, string> = {
  reserve_absente:
    'la réserve sur les relations entre signes n’est pas encore dans le référentiel',
}

const MANQUES: [RegExp, string][] = [
  [/^aspect\..+\.meaning$/, 'le sens des aspects'],
  [/^house\..+\.domain$/, 'le domaine des maisons'],
  [/^sign\..+\.resources$/, 'les ressources, pas encore écrites pour les 13 signes'],
  [/\.caveat$/, 'la réserve sur les relations entre signes'],
]

/** Un guillemet ou une ponctuation double ne passe jamais seul à la ligne ; le texte ne change pas. */
const insecables = (texte: string) =>
  texte.replace(/« /g, '«\u00a0').replace(/ (?=[»:;?!])/g, '\u00a0')

const liste = (textes: string[]) => new Intl.ListFormat('fr').format([...new Set(textes)])

/** « natal.Moon.sign_id » : une donnée que l'heure ne permet pas d'établir. */
function donnee(reference: string): string {
  const [, point, champ] = reference.split('.')
  if (point === 'houses') return 'les maisons'
  if (champ === 'sign_id') return `le signe (${nomPoint(point)})`
  if (champ === 'house') return `la maison (${nomPoint(point)})`
  return ANGLES.find(({ cle }) => cle === point)?.nom ?? point
}

/**
 * FR-12 et FR-19 : le portrait, chapitre par chapitre. Chaque phrase est un bouton qui surligne
 * ses facteurs sur la roue ; les phrases que le vérificateur a refusées sont comptées, jamais
 * montrées.
 */
export function Portrait({ etat, facteursDe, selection, onSelection, onVoirRoue }: Props) {
  const titre = useId()
  let contenu
  if (etat === null) {
    contenu = <p>Portrait en cours d’assemblage.</p>
  } else if ('erreur' in etat) {
    contenu = <p className="avis">Portrait indisponible. {etat.erreur}</p>
  } else {
    const { manifest, scenarios } = etat.portrait
    const [scenario] = scenarios
    const manquants = scenario.missing.filter((reference) => !reference.startsWith('natal.'))
    const nonEtablis = scenario.missing.filter((reference) => reference.startsWith('natal.'))
    const phrase = (passage: PortraitPassage) => {
      const cle = `passage:${passage.passage_id}`
      const choisie = selection === cle
      const facteurs = choisie ? facteursDe(passage) : []
      const absents = facteurs.filter(({ dessine }) => !dessine)
      return (
        <li key={cle}>
          <button
            type="button"
            className="phrase"
            aria-pressed={choisie}
            onClick={() => onSelection(choisie ? null : cle)}
          >
            {insecables(passage.text)}
          </button>
          {choisie && (
            <div className="phrase-sources">
              <p>
                Surligné sur la roue :{' '}
                {liste(facteurs.filter(({ dessine }) => dessine).map(({ texte }) => texte)) || 'rien'}.
                {absents.length > 0 &&
                  ` Non dessiné dans cet affichage : ${liste(absents.map(({ texte }) => texte))}.`}
              </p>
              <p>
                Règles : <span className="valeur identifiants">{passage.rule_refs.join(', ')}</span>
              </p>
              <button type="button" className="lien" onClick={onVoirRoue}>
                Voir la roue
              </button>
            </div>
          )}
        </li>
      )
    }
    contenu = (
      <>
        <p>
          Choisissez une phrase : ses facteurs sont surlignés sur la roue. Ce portrait est partiel
          tant que des textes manquent au référentiel.
        </p>
        {scenario.sections.map(({ section_id, passages }) => {
          const refus = scenario.blocked.filter((passage) => passage.section_id === section_id)
          const raisons = refus.flatMap(({ codes }) =>
            codes.map((code) => BLOCAGES[code] ?? 'le texte ne passe pas le contrôle'),
          )
          return (
            <section key={section_id} aria-label={TITRES[section_id]}>
              <h3>{TITRES[section_id]}</h3>
              {passages.length > 0 && <ul className="phrases">{passages.map(phrase)}</ul>}
              {refus.length > 0 && (
                <p>
                  {refus.length > 1
                    ? `${refus.length} phrases bloquées par le contrôle, non affichées`
                    : 'Une phrase bloquée par le contrôle, non affichée'}{' '}
                  : {liste(raisons)}.
                </p>
              )}
              {passages.length + refus.length === 0 && <p>Aucune phrase pour ce thème.</p>}
            </section>
          )
        })}
        {scenario.caveats.length > 0 && (
          <p className="aide">
            Réserve du référentiel, écrite pour comparer deux découpages et valable ici :{' '}
            {scenario.caveats.map((texte) => `« ${texte} »`).join(' ')}
          </p>
        )}
        {manquants.length > 0 && (
          <p className="aide">
            Absent ou incomplet à ce jour dans le référentiel :{' '}
            {liste(manquants.map((r) => MANQUES.find(([motif]) => motif.test(r))?.[1] ?? r))}.
          </p>
        )}
        {nonEtablis.length > 0 && (
          <p className="aide">Non établi avec cette saisie : {liste(nonEtablis.map(donnee))}.</p>
        )}
        <p className="aide">
          Texte assemblé sans modèle de langage :{' '}
          <span className="valeur identifiants">
            {String(manifest.text_generator_version)}, {String(manifest.symbolic_ruleset_version)}
          </span>
        </p>
      </>
    )
  }
  return (
    <section className="carte portrait" aria-labelledby={titre}>
      <h2 id={titre}>Portrait B13</h2>
      <p className="aide">
        Référentiel B13 — proposition symbolique, pas une mesure ni une description de votre
        personnalité.
      </p>
      {contenu}
    </section>
  )
}
