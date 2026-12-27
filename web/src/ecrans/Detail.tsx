import type { AnglePoint, Scenario, Sector, Signs, SunSignResult, WheelData } from '../api/types.ts'
import { ASTRES, MOUVEMENTS, corpsDe, estAstre, nomPoint, pointDe, relation } from '../astres.ts'
import type { CleAngle } from '../astres.ts'
import { degres, degresPresDesBornes, enumerer, instantLisible } from '../formats.ts'
import { wrap } from '../roue/geometrie.ts'
import type { Affichage } from './affichage.ts'
import type { Facteur } from './Portrait.tsx'

interface Props {
  resultat: SunSignResult
  scenario: Scenario
  roue: WheelData
  /** Fiches du référentiel ; `null` tant qu'elles ne sont pas lues. */
  fiches: Signs | null
  affichage: Affichage
  /** Facteurs de la phrase choisie dans le portrait (FR-12). */
  phrase?: Facteur[]
  onSelection: (cle: string | null) => void
}

const ANGLE_OPPOSE: Record<CleAngle, CleAngle> = {
  ascendant: 'descendant',
  descendant: 'ascendant',
  midheaven: 'imum_coeli',
  imum_coeli: 'midheaven',
}

/**
 * FR-11 : tout ce qui se rapporte à l'élément choisi. Trois blocs séparés : les valeurs, la
 * raison du classement avec les identifiants des règles, puis la lecture symbolique.
 */
export function Detail({ resultat, scenario, roue, fiches, affichage, phrase, onSelection }: Props) {
  const { selection, decoupage, objetsMasques } = affichage
  const temoin = decoupage === 'temoin'
  const secteurs: Sector[] = temoin ? roue.witness_signs : roue.signs
  const nom = (id: string) => roue.signs.find((signe) => signe.sign_id === id)?.name ?? id
  const regle = (cle: string) => String(resultat.manifest[cle] ?? 'non renseigné')
  const incertaine = scenario.uncertainty.time_interval_utc !== null
  const [type, id] = selection === null ? ['', ''] : selection.split(':')

  const lien = (cle: string, texte: string) => (
    <button type="button" className="lien" onClick={() => onSelection(cle)}>
      {texte}
    </button>
  )
  const liste = (elements: { cle: string; texte: string }[], vide: string) =>
    elements.length === 0 ? (
      <p>{vide}</p>
    ) : (
      <ul className="liens-lies">
        {elements.map(({ cle, texte }) => (
          <li key={cle}>{lien(cle, texte)}</li>
        ))}
      </ul>
    )
  const regles = (...cles: string[]) => (
    <p className="aide">
      Règles appliquées : <span className="valeur identifiants">{cles.map(regle).join(', ')}</span>
    </p>
  )

  /** Lecture du référentiel : l'opération du signe, transcrite ; jamais complétée ici. */
  const lecture = (signes: readonly string[]) => (
    <div className="bloc-lecture" role="group" aria-label="Lecture symbolique">
      <h4>Lecture symbolique</h4>
      {signes.map((signe) => {
        const operation = fiches?.signs.find((fiche) => fiche.sign_id === signe)?.sheet.operation
        return (
          <p key={signe}>
            {operation?.text && (
              <>
                {nom(signe)} : « {operation.text} »{' '}
              </>
            )}
            <a href={`#/fiches/${signe}`}>Fiche {nom(signe)}</a>
          </p>
        )
      })}
      <p className="aide">
        Référentiel B13 — proposition symbolique, pas une mesure
        {temoin && ' ; le témoin 12 × 30° n’a pas de fiches'}.
      </p>
    </div>
  )

  /** Pourquoi ce signe : la règle de classement avec ses valeurs. */
  const pourquoi = (point: AnglePoint) => {
    const possibles = temoin ? point.witness.possible_signs : point.possible_signs
    const interne = temoin ? point.witness.degrees_in_sign : point.degrees_in_sign
    const secteur = secteurs.find((signe) => signe.sign_id === possibles[0])
    return (
      <>
        <h4>Pourquoi ce signe ?</h4>
        {possibles.length === 1 && interne !== null && secteur ? (
          <p>
            {secteur.name} commence à <span className="valeur">{degres(secteur.start_deg)}</span> et
            mesure <span className="valeur">{degres(secteur.width_deg)}</span>. Ce point est à{' '}
            <span className="valeur">{degres(interne)}</span> après l’entrée
            {incertaine && ' à l’instant de référence, et reste dans ce signe pendant tout l’intervalle étudié'}
            {' '}: il est dans l’intervalle, début inclus, fin exclue.
          </p>
        ) : (
          <p>
            L’heure est incertaine : {enumerer(possibles.map(nom))} sont possibles sur l’intervalle
            étudié. Aucun n’est avancé à la place des autres.
          </p>
        )}
        {!temoin &&
          point.transitions.map((passage) => (
            <p key={passage.instant_utc}>
              Frontière entre {nom(passage.from_sign)} et {nom(passage.to_sign)} franchie le{' '}
              <span className="valeur">{instantLisible(passage.instant_utc)}</span>.
            </p>
          ))}
        {regles(temoin ? 'witness_model_id' : 'model_id')}
      </>
    )
  }

  const aspectsDe = (point: string) =>
    scenario.aspects
      .filter((aspect) => aspect.first === point || aspect.second === point)
      .map((aspect) => ({
        cle: `aspect:${aspect.aspect_id}`,
        texte: `${relation(aspect)}${aspect.status === 'possible' ? ' (possible)' : ''}`,
      }))
  const longitude = (point: AnglePoint) => (
    <div>
      <dt>Longitude{incertaine && ' à l’instant de référence'}</dt>
      <dd className="valeur">
        {degresPresDesBornes(
          point.longitude_deg,
          secteurs.map((signe) => signe.start_deg),
        )}
      </dd>
    </div>
  )

  let contenu
  const point = pointDe(scenario, id)
  const signe = secteurs.find((secteur) => secteur.sign_id === id)
  const aspect = scenario.aspects.find((item) => item.aspect_id === id)
  const maison = scenario.houses?.find((item) => String(item.house) === id)
  if (type === 'astre' && point && estAstre(id)) {
    const corps = corpsDe(scenario).find((item) => item.body === id)!
    const osculateur = corps.target_kind === 'osculating_direction'
    const malConditionne = scenario.optional_points.some(
      (item) => item.point === id && item.status === 'computed_ill_conditioned',
    )
    contenu = (
      <>
        <h3>{ASTRES[id].nom}</h3>
        {objetsMasques.includes(id) && (
          <p className="avis">
            Cet objet est masqué sur la roue. Ses données restent dans le calcul ; le filtre n’a pas
            été modifié.
          </p>
        )}
        {osculateur && (
          <p>
            Direction osculatrice, géométrique : ce n’est pas un objet à observer.
            {malConditionne &&
              ' Elle est mal conditionnée, et son seuil d’indétermination reste à fixer.'}
          </p>
        )}
        <dl className="mesures">
          {longitude(corps)}
          <div>
            <dt>Mouvement</dt>
            <dd>
              {MOUVEMENTS[corps.motion]}
              {corps.speed_deg_per_day !== null && (
                <>
                  {' '}
                  (<span className="valeur">{degres(corps.speed_deg_per_day, 3)}</span> par jour)
                </>
              )}
            </dd>
          </div>
          {corps.possible_houses.length > 0 && (
            <div>
              <dt>{corps.house === null ? 'Maisons possibles' : 'Maison'}</dt>
              <dd className="valeur">{enumerer(corps.possible_houses)}</dd>
            </div>
          )}
          <div>
            <dt>Point exact à 180°</dt>
            <dd>
              <span className="valeur">{degres(corps.opposite.longitude_deg)}</span>, en{' '}
              {enumerer(corps.opposite.possible_signs.map(nom))} (B13)
            </dd>
          </div>
        </dl>
        {pourquoi(corps)}
        <h4>Ses aspects</h4>
        {liste(
          aspectsDe(id),
          osculateur
            ? 'Les points optionnels n’entrent pas dans les aspects.'
            : 'Aucun aspect dans les orbes retenus.',
        )}
        {osculateur ? (
          <p className="aide">
            Aucune lecture symbolique : le référentiel B13 ne définit pas la fonction de ce point.
          </p>
        ) : (
          lecture(corps.possible_signs)
        )}
      </>
    )
  } else if (type === 'angle' && point) {
    const oppose = ANGLE_OPPOSE[id as CleAngle]
    contenu = (
      <>
        <h3>{nomPoint(id)}</h3>
        <dl className="mesures">
          {longitude(point)}
          <div>
            <dt>Angle exactement à 180°</dt>
            <dd>{lien(`angle:${oppose}`, nomPoint(oppose))}</dd>
          </div>
        </dl>
        {pourquoi(point)}
        {regles('natal_model_id')}
        <h4>Ses aspects</h4>
        {liste(
          aspectsDe(id),
          id === 'ascendant' || id === 'midheaven'
            ? 'Aucun aspect dans l’orbe de 3°.'
            : 'Les aspects ne sont calculés que pour l’Ascendant et le Milieu du Ciel.',
        )}
        {lecture(point.possible_signs)}
      </>
    )
  } else if (type === 'signe' && signe) {
    const presents = corpsDe(scenario).filter((corps) =>
      (temoin ? corps.witness.possible_signs : corps.possible_signs).includes(id),
    )
    const b13 = roue.signs.find((item) => item.sign_id === id)
    contenu = (
      <>
        <h3>{signe.name}</h3>
        <dl className="mesures">
          <div>
            <dt>Intervalle{temoin ? ' du témoin 12 × 30°' : ''}</dt>
            <dd className="valeur">
              {degres(signe.start_deg)} → {degres(signe.end_deg)}, largeur {degres(signe.width_deg)}
            </dd>
          </div>
          {!temoin && b13 && (
            <div>
              <dt>Arc à 180°</dt>
              <dd>
                De <span className="valeur">{degres(wrap(b13.start_deg + 180))}</span> à{' '}
                <span className="valeur">{degres(wrap(b13.end_deg + 180))}</span>. Il couvre{' '}
                {new Intl.ListFormat('fr').format(
                  b13.opposite.map((arc) => `${nom(arc.sign_id)} sur ${degres(arc.length_deg)}`),
                )}
                . Une opposition se mesure entre deux points, pas entre deux noms.
              </dd>
            </div>
          )}
        </dl>
        <h4>Objets dans ce signe</h4>
        {liste(
          presents.map((corps) => ({
            cle: `astre:${corps.body}`,
            texte: `${nomPoint(corps.body)}${
              (temoin ? corps.witness.possible_signs : corps.possible_signs).length > 1
                ? ' (possible)'
                : ''
            }`,
          })),
          'Aucun. Un signe absent n’indique pas une incapacité.',
        )}
        {regles(temoin ? 'witness_model_id' : 'model_id')}
        {!temoin && lecture([id])}
      </>
    )
  } else if (type === 'maison' && maison) {
    const face = ((maison.house + 5) % 12) + 1
    const presents = corpsDe(scenario).filter((corps) => corps.house === maison.house)
    contenu = (
      <>
        <h3>Maison {maison.house}</h3>
        <dl className="mesures">
          <div>
            <dt>Étendue</dt>
            <dd className="valeur">
              {degres(maison.cusp_deg)} → {degres(wrap(maison.cusp_deg + 30))}
            </dd>
          </div>
          <div>
            <dt>Signe de la cuspide (B13)</dt>
            <dd>{nom(maison.sign_id)}</dd>
          </div>
          <div>
            <dt>Maison en face</dt>
            <dd>{lien(`maison:${face}`, `Maison ${face}`)}</dd>
          </div>
        </dl>
        <h4>Objets dans cette maison</h4>
        {liste(
          presents.map((corps) => ({ cle: `astre:${corps.body}`, texte: nomPoint(corps.body) })),
          'Aucun.',
        )}
        {regles('natal_model_id')}
      </>
    )
  } else if (type === 'aspect' && aspect) {
    contenu = (
      <>
        <h3>{relation(aspect)}</h3>
        <dl className="mesures">
          <div>
            <dt>Séparation{incertaine && ' à l’instant de référence'}</dt>
            <dd className="valeur">{degres(aspect.separation_deg)}</dd>
          </div>
          <div>
            <dt>
              Écart à l’angle exact de {degres(aspect.angle_deg, 0)}
              {incertaine && ', à l’instant de référence'}
            </dt>
            <dd>
              <span className="valeur">{degres(aspect.deviation_deg)}</span>, orbe admis{' '}
              <span className="valeur">{degres(aspect.orb_deg, 0)}</span>
            </dd>
          </div>
          <div>
            <dt>Statut</dt>
            <dd>
              {aspect.status}
              {aspect.status === 'possible' &&
                ' : l’orbe n’est tenu qu’à certains instants de l’intervalle étudié'}
            </dd>
          </div>
        </dl>
        <h4>Ses deux points</h4>
        {liste(
          [aspect.first, aspect.second].map((bout) => ({
            cle: `${estAstre(bout) ? 'astre' : 'angle'}:${bout}`,
            texte: nomPoint(bout),
          })),
          '',
        )}
        {regles('aspect_ruleset_version')}
      </>
    )
  } else if (phrase) {
    contenu = (
      <>
        <h3>Phrase du portrait</h3>
        <p>
          Ses facteurs : {new Intl.ListFormat('fr').format([...new Set(phrase.map(({ texte }) => texte))])}.
          Les règles qui l’autorisent sont sous la phrase.
        </p>
        <p className="aide">Référentiel B13 — proposition symbolique, pas une mesure.</p>
      </>
    )
  } else {
    contenu = (
      <>
        <h3>Aucune sélection</h3>
        <p>
          Choisissez un objet, un angle, un signe, une maison ou un aspect, sur la roue ou dans un
          tableau : ses valeurs et les règles appliquées s’affichent ici.
        </p>
      </>
    )
  }

  return (
    <section className="carte detail" aria-labelledby="titre-detail" aria-live="polite">
      <h2 id="titre-detail" className="surtitre">
        Détail de la sélection
      </h2>
      {contenu}
      {selection !== null && (
        <button type="button" className="secondaire" onClick={() => onSelection(null)}>
          Effacer la sélection
        </button>
      )}
    </section>
  )
}
