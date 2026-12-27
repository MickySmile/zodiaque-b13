import { useRef } from 'react'
import type { ReactNode } from 'react'
import type { AnglePoint, PortraitPassage, Signs, SunSignResult, WheelData } from '../api/types.ts'
import {
  ANGLES,
  ASTRES,
  FAMILLES,
  MOUVEMENTS,
  corpsDe,
  estAstre,
  nomFamille,
  nomPoint,
  pointDe,
  relation,
} from '../astres.ts'
import { Exports } from '../export/Exports.tsx'
import { degres, enumerer, glypheTexte, pourcentage, majuscule } from '../formats.ts'
import { RoueB13 } from '../roue/RoueB13.tsx'
import type { AnglesRoue, AspectRoue, AstreRoue } from '../roue/RoueB13.tsx'
import type { Affichage } from './affichage.ts'
import { basculer } from './affichage.ts'
import { Comparateur } from './Comparateur.tsx'
import { Detail } from './Detail.tsx'
import { Portrait } from './Portrait.tsx'
import type { EtatPortrait, Facteur } from './Portrait.tsx'
import './explorateur.css'

const CIBLES = {
  center: 'centre',
  system_barycenter: 'barycentre du système',
  osculating_direction: 'direction osculatrice',
} as const

/** FR-20 : à l'écran comme sur l'image exportée. Seuil de l'apogée : décision 0016. */
const RESERVE_POINTS =
  'Nœud et apogée lunaires osculateurs : directions géométriques, hors aspects et accents. Apogée mal conditionné ; son seuil d’indétermination reste à fixer.'

interface Props {
  resultat: SunSignResult
  roue: WheelData
  fiches: Signs | null
  portrait: EtatPortrait
  /** Rappel de la saisie, repris dans les exports. */
  resume: string
  affichage: Affichage
  onAffichage: (affichage: Affichage) => void
  glyphesDisponibles?: boolean
}

/**
 * V1, « Mon thème B13 » : la roue, les tableaux et le détail d'un thème à un seul scénario,
 * reliés par une même sélection (FR-07 à FR-09, FR-11, FR-13, FR-14). Tout vient d'un seul
 * résultat de l'API : l'affichage choisit ce qu'on en montre, il ne recalcule rien.
 */
export function Explorateur({
  resultat,
  roue,
  fiches,
  portrait,
  resume,
  affichage,
  onAffichage,
  glyphesDisponibles = true,
}: Props) {
  const dessin = useRef<HTMLDivElement>(null)
  const carteRoue = useRef<HTMLElement>(null)
  const [scenario] = resultat.scenarios
  const corpsDuTheme = corpsDe(scenario)
  const indisponibles = scenario.optional_points.filter(({ position }) => position === null)
  const avecPoints = corpsDuTheme.length > scenario.bodies.length
  const { decoupage, vue, objetsMasques, famillesMasquees, selection } = affichage
  const temoin = decoupage === 'temoin'
  const incertaine = scenario.uncertainty.time_interval_utc !== null
  const secteurs = temoin ? roue.witness_signs : roue.signs
  const nom = (id: string) => roue.signs.find((signe) => signe.sign_id === id)?.name ?? id
  const changer = (partiel: Partial<Affichage>) => onAffichage({ ...affichage, ...partiel })
  const choisir = (cle: string | null) => changer({ selection: cle })

  /** Le même point, lu par le découpage affiché. */
  const lire = (point: AnglePoint) =>
    temoin
      ? { signes: point.witness.possible_signs, interne: point.witness.degrees_in_sign }
      : { signes: point.possible_signs, interne: point.degrees_in_sign }

  // La roue n'est orientée que sur un Ascendant certain : jamais sur celui d'un instant choisi
  // dans une heure incertaine (décisions 0012 et 0014).
  const { ascendant, descendant, midheaven, imum_coeli } = scenario.angles
  const angles: AnglesRoue | null =
    !incertaine && ascendant && descendant && midheaven && imum_coeli
      ? {
          ascendant: ascendant.longitude_deg,
          descendant: descendant.longitude_deg,
          midheaven: midheaven.longitude_deg,
          imum_coeli: imum_coeli.longitude_deg,
        }
      : null
  const astres: AstreRoue[] = corpsDuTheme
    .filter(({ body }) => !objetsMasques.includes(body))
    .map((corps) => {
      const { signes, interne } = lire(corps)
      const recul = corps.motion === 'retrograde'
      return {
        id: corps.body,
        ...ASTRES[corps.body],
        longitude_deg: corps.longitude_deg,
        valeur:
          interne === null ? undefined : `${Math.floor(interne)}°${recul ? 'R' : ''}`,
        detail: `${
          interne === null
            ? `${enumerer(signes.map(nom))} possibles`
            : `${nom(signes[0])}, ${degres(interne)} après l’entrée dans le signe${
                incertaine ? ' à l’instant de référence' : ''
              }`
        }${recul ? ', rétrograde' : ''}`,
      }
    })
  // L'image exportée part sans l'écran : elle porte elle-même la réserve sur l'heure.
  const possibles = corpsDuTheme
    .filter(({ body }) => !objetsMasques.includes(body))
    .map((corps) => ({ nom: nomPoint(corps.body), signes: lire(corps).signes }))
    .filter(({ signes }) => signes.length > 1)
  const reserveHeure = !incertaine
    ? []
    : [
        'Heure incertaine ou inconnue : chaque objet est dessiné à l’instant de référence. Aspects dessinés : seulement ceux qui sont certains sur tout l’intervalle.',
        possibles.length > 0
          ? `Signes possibles : ${possibles
              .map((point) => `${point.nom}, ${enumerer(point.signes.map(nom))}`)
              .join(' ; ')}.`
          : 'Chaque objet reste dans le même signe pendant tout l’intervalle.',
      ]
  const reserve = [
    ...reserveHeure,
    ...(avecPoints ? [RESERVE_POINTS] : []),
    ...indisponibles.map(
      ({ point }) => `${nomPoint(point)} : éphéméride indisponible, aucune position n’est donnée.`,
    ),
  ]
  const familleVisible = (famille: string) =>
    !famillesMasquees.some((masquee) => masquee === famille) &&
    (vue === 'detaillee' || FAMILLES.some((f) => f.famille === famille && f.simplifiee))
  const surLaRoue = (id: string) => (estAstre(id) ? !objetsMasques.includes(id) : angles !== null)
  const bout = (id: string) => ({
    cle: `${estAstre(id) ? 'astre' : 'angle'}:${id}`,
    longitude_deg: pointDe(scenario, id)!.longitude_deg,
  })
  const cordes: AspectRoue[] = scenario.aspects
    .filter(
      ({ first, second, kind, status }) =>
        status === 'certain' && familleVisible(kind) && surLaRoue(first) && surLaRoue(second),
    )
    .map((aspect) => ({
      id: aspect.aspect_id,
      nom: `${relation(aspect)}, écart ${degres(aspect.deviation_deg)}`,
      famille: aspect.kind,
      extremites: [bout(aspect.first), bout(aspect.second)],
    }))

  /** FR-12 : les facteurs d'une phrase, et si l'affichage courant les dessine. */
  const facteursDe = (passage: PortraitPassage): Facteur[] => {
    const aspect = scenario.aspects.find(({ aspect_id }) => aspect_id === passage.aspect_id)
    return [
      ...passage.placements.flatMap(({ point, sign_id, house }) => [
        { cle: bout(point).cle, texte: nomPoint(point), dessine: surLaRoue(point) },
        ...(sign_id ? [{ cle: `signe:${sign_id}`, texte: nom(sign_id), dessine: !temoin }] : []),
        ...(house
          ? [{ cle: `maison:${house}`, texte: `maison ${house}`, dessine: angles !== null }]
          : []),
      ]),
      ...(aspect
        ? [
            {
              cle: `aspect:${aspect.aspect_id}`,
              texte: `l’aspect ${relation(aspect)}`,
              dessine: cordes.some(({ id }) => id === aspect.aspect_id),
            },
          ]
        : []),
    ]
  }
  const phrase =
    portrait !== null && 'portrait' in portrait
      ? portrait.portrait.scenarios[0].sections
          .flatMap(({ passages }) => passages)
          .find(({ passage_id }) => selection === `passage:${passage_id}`)
      : undefined

  const signeDe = (point: AnglePoint) => {
    const { signes, interne } = lire(point)
    return {
      signe: (
        <>
          {signes.map((id, rang) => {
            const secteur = secteurs.find((item) => item.sign_id === id)
            return (
              <span key={id}>
                {rang > 0 && (rang === signes.length - 1 ? ' ou ' : ', ')}
                <span className="glyphe" aria-hidden="true">
                  {secteur && glyphesDisponibles ? glypheTexte(secteur.glyph) : id}{' '}
                </span>
                {nom(id)}
              </span>
            )
          })}
        </>
      ),
      interne: interne === null ? 'selon l’heure' : degres(interne),
    }
  }
  const longitudeDe = (point: AnglePoint) => (
    <>
      {degres(point.longitude_deg)}
      {point.longitude_interval_deg && (
        <span className="etat-ligne">
          de {degres(point.longitude_interval_deg[0])} à {degres(point.longitude_interval_deg[1])}
        </span>
      )}
    </>
  )
  const ligne = (cle: string, texte: string, etat?: string) => {
    const choisie = selection === cle
    return {
      classe: choisie ? 'ligne-choisie' : undefined,
      entete: (
        <th scope="row">
          <button
            type="button"
            className="lien"
            aria-pressed={choisie}
            onClick={() => choisir(choisie ? null : cle)}
          >
            {texte}
          </button>
          {choisie && <span className="etat-ligne"> sélectionné</span>}
          {etat && <span className="etat-ligne"> {etat}</span>}
        </th>
      ),
    }
  }
  const zone = (titre: string, nomZone: string, tableau: ReactNode, apres?: ReactNode) => (
    <section className="carte" aria-label={titre}>
      <h2>{titre}</h2>
      <div className="defilement" tabIndex={0} role="region" aria-label={nomZone}>
        {tableau}
      </div>
      {apres}
    </section>
  )
  const nomDecoupage = temoin ? 'témoin 12 × 30°' : 'B13'

  const presents = ANGLES.flatMap((angle) => {
    const point = scenario.angles[angle.cle]
    return point ? [{ ...angle, point }] : []
  })
  const classes = [...(scenario.accents ?? [])]
    .filter(({ score }) => score > 0)
    .sort((a, b) => b.score - a.score)
  // Trois premiers accents, avec tous les ex æquo du troisième (annexe § I).
  const seuil = classes[Math.min(2, classes.length - 1)]?.score ?? 0
  const premiers = classes.filter(({ score }) => score >= seuil)
  const colonnes = [
    ...scenario.bodies.map(({ body }) => body),
    ...ANGLES.filter(({ cle }) => (cle === 'ascendant' || cle === 'midheaven') && scenario.angles[cle]).map(
      ({ cle }) => cle,
    ),
  ]

  return (
    <div className="explorateur">
      <div className="carte commandes">
        <div className="precision" role="radiogroup" aria-label="Découpage affiché">
          <span className="precision-titre" aria-hidden="true">
            Découpage affiché
          </span>
          {(
            [
              ['b13', '13 signes · B13'],
              ['temoin', 'Témoin 12 × 30°'],
            ] as const
          ).map(([valeur, libelle]) => (
            <label key={valeur} className="pastille">
              <input
                type="radio"
                name="decoupage"
                checked={decoupage === valeur}
                // Un signe ou une phrase appartient à un découpage : la sélection ne passe pas à l'autre.
                onChange={() =>
                  changer({
                    decoupage: valeur,
                    selection: /^(signe|passage):/.test(selection ?? '') ? null : selection,
                  })
                }
              />
              <span>{libelle}</span>
            </label>
          ))}
        </div>
        <div className="precision" role="radiogroup" aria-label="Vue de la roue">
          <span className="precision-titre" aria-hidden="true">
            Vue de la roue
          </span>
          {(
            [
              ['detaillee', 'Détaillée'],
              ['simplifiee', 'Simplifiée'],
            ] as const
          ).map(([valeur, libelle]) => (
            <label key={valeur} className="pastille">
              <input
                type="radio"
                name="vue"
                checked={vue === valeur}
                onChange={() => changer({ vue: valeur })}
              />
              <span>{libelle}</span>
            </label>
          ))}
        </div>
        <details className="filtres">
          <summary>Filtres de la roue</summary>
          <fieldset>
            <legend>Objets montrés</legend>
            {corpsDuTheme.map(({ body }) => (
              <label key={body} className="case">
                <input
                  type="checkbox"
                  checked={!objetsMasques.includes(body)}
                  onChange={() => changer({ objetsMasques: basculer(objetsMasques, body) })}
                />
                <span>{nomPoint(body)}</span>
              </label>
            ))}
          </fieldset>
          <fieldset>
            <legend>Familles d’aspects montrées</legend>
            {FAMILLES.map(({ famille, nom: libelle, simplifiee }) => (
              <label key={famille} className="case">
                <input
                  type="checkbox"
                  disabled={vue === 'simplifiee' && !simplifiee}
                  checked={familleVisible(famille)}
                  onChange={() => changer({ famillesMasquees: basculer(famillesMasquees, famille) })}
                />
                <span>{libelle}</span>
              </label>
            ))}
          </fieldset>
          <p className="aide">
            Un élément masqué quitte la roue, pas le calcul : ses données et les accents pondérés ne
            changent pas. La vue simplifiée ne montre que carrés, trigones et oppositions.
          </p>
        </details>
      </div>

      <div className="grille-roue">
        <section ref={carteRoue} className="carte carte-roue" aria-label="Roue" tabIndex={-1}>
          <div ref={dessin}>
            <RoueB13
              donnees={roue}
              temoin={temoin}
              detaillee={vue === 'detaillee'}
              astres={astres}
              aspects={cordes}
              angles={angles}
              maisons={angles ? (scenario.houses?.map((maison) => maison.cusp_deg) ?? null) : null}
              selection={selection}
              surlignes={phrase && facteursDe(phrase).map(({ cle }) => cle)}
              onSelection={choisir}
              glyphesDisponibles={glyphesDisponibles}
            />
          </div>
          <ul className="legende-aspects">
            {FAMILLES.filter(({ famille }) => familleVisible(famille)).map(({ famille, nom: libelle }) => (
              <li key={famille}>
                <svg className="roue roue-trait" viewBox="0 0 40 6" aria-hidden="true">
                  <g className={`aspect ${famille}`}>
                    <line className="corde" x1="0" y1="3" x2="40" y2="3" />
                  </g>
                </svg>
                {libelle}
              </li>
            ))}
          </ul>
          <p className="aide">
            Les couleurs distinguent des familles d’aspects, ni « bon » ni « mauvais » ; la longueur
            d’une corde ne mesure aucune force. « R » : rétrograde.
          </p>
          {incertaine && (
            <p className="aide">
              Heure incertaine ou inconnue : les repères sont à l’instant de référence, les angles et
              les maisons ne sont pas dessinés, et seules les cordes des aspects certains sur tout
              l’intervalle le sont.
            </p>
          )}
        </section>
        <div className="colonne-lecture">
          <Detail
            resultat={resultat}
            scenario={scenario}
            roue={roue}
            fiches={fiches}
            affichage={affichage}
            phrase={phrase && facteursDe(phrase)}
            onSelection={choisir}
          />
          <Portrait
            etat={portrait}
            facteursDe={facteursDe}
            selection={selection}
            // Le portrait se lit dans les 13 signes : une phrase choisie y ramène la roue.
            onSelection={(cle) =>
              changer(cle === null ? { selection: null } : { selection: cle, decoupage: 'b13' })
            }
            onVoirRoue={() => {
              carteRoue.current?.scrollIntoView?.()
              carteRoue.current?.focus({ preventScroll: true })
            }}
          />
        </div>
      </div>

      <section className="carte" aria-label="Exporter la roue">
        <Exports
          dessin={dessin}
          nomFichier={temoin ? 'roue-temoin-12x30' : 'roue-b13'}
          titre={[
            ...(resultat.title ? [majuscule(resultat.title)] : []),
            temoin ? 'Témoin 12 × 30°, mêmes positions' : 'Thème B13, 13 signes',
          ].join(' — ')}
          temoin={temoin}
          maisons={angles !== null}
          reserve={reserve}
          naissance={`Naissance : ${resume}`}
          statut={resultat.data_status}
          secteurs={secteurs}
          astres={astres}
          familles={cordes.length > 0 ? FAMILLES.filter(({ famille }) => familleVisible(famille)) : []}
        />
      </section>

      {zone(
        `Positions, découpage ${nomDecoupage}`,
        'Tableau des positions',
        <table aria-label={`Positions, découpage ${nomDecoupage}`}>
          <thead>
            <tr>
              <th scope="col">Objet</th>
              <th scope="col">Longitude B</th>
              <th scope="col">Signe</th>
              <th scope="col">Après l’entrée</th>
              <th scope="col">Maison</th>
              <th scope="col">Mouvement</th>
              <th scope="col">Cible</th>
            </tr>
          </thead>
          <tbody>
            {corpsDuTheme.map((corps) => {
              const { classe, entete } = ligne(
                `astre:${corps.body}`,
                nomPoint(corps.body),
                objetsMasques.includes(corps.body) ? 'masqué sur la roue' : undefined,
              )
              const { signe, interne } = signeDe(corps)
              return (
                <tr key={corps.body} className={classe}>
                  {entete}
                  <td className="valeur">{longitudeDe(corps)}</td>
                  <td>{signe}</td>
                  <td className="valeur">{interne}</td>
                  <td className="valeur">
                    {corps.possible_houses.length > 0 ? enumerer(corps.possible_houses) : 'absente'}
                  </td>
                  <td>{MOUVEMENTS[corps.motion]}</td>
                  <td>{CIBLES[corps.target_kind]}</td>
                </tr>
              )
            })}
            {indisponibles.map(({ point }) => (
              <tr key={point}>
                <th scope="row">{nomPoint(point)}</th>
                <td colSpan={6}>éphéméride indisponible : aucune position n’est donnée</td>
              </tr>
            ))}
          </tbody>
        </table>,
        <>
          <p className="aide">
            Positions astrométriques géocentriques{avecPoints && ' pour les dix objets'}, écliptique moyen
            J2000.
            {incertaine &&
              ' La première longitude et la colonne « Après l’entrée » valent à l’instant de référence ; la seconde ligne donne l’arc parcouru pendant l’intervalle.'}
          </p>
          {avecPoints && (
            <p className="aide">
              {RESERVE_POINTS} Elles sont calculées sur l’orbite que la Lune suit à cet instant : ce
              ne sont pas des objets à observer.
            </p>
          )}
        </>,
      )}

      {presents.length > 0 &&
        zone(
          `Angles, découpage ${nomDecoupage}`,
          'Tableau des angles',
          <table aria-label={`Angles, découpage ${nomDecoupage}`}>
            <thead>
              <tr>
                <th scope="col">Repère</th>
                <th scope="col">Longitude B</th>
                <th scope="col">Signe</th>
                <th scope="col">Après l’entrée</th>
              </tr>
            </thead>
            <tbody>
              {presents.map(({ cle, nom: libelle, point }) => {
                const { classe, entete } = ligne(`angle:${cle}`, libelle)
                const { signe, interne } = signeDe(point)
                return (
                  <tr key={cle} className={classe}>
                    {entete}
                    <td className="valeur">{longitudeDe(point)}</td>
                    <td>{signe}</td>
                    <td className="valeur">{interne}</td>
                  </tr>
                )
              })}
            </tbody>
          </table>,
          <>
            {scenario.houses && (
              <p className="aide">
                Le Milieu du Ciel n’est pas la cuspide de la maison 10 : en maisons égales, les deux
                restent distincts.
              </p>
            )}
            {scenario.angles.discontinuities_utc.length > 0 && (
              <p className="avis">
                Pendant l’intervalle étudié, un angle saute d’un point du cercle à un autre, comme il
                arrive près des cercles polaires. L’arc parcouru n’est donc pas donné.
              </p>
            )}
          </>,
        )}

      {scenario.houses &&
        zone(
          'Maisons',
          'Tableau des maisons',
          <table>
            <caption>Douze maisons égales de 30° depuis l’Ascendant B</caption>
            <thead>
              <tr>
                <th scope="col">Maison</th>
                <th scope="col">Cuspide</th>
                <th scope="col">Signe de la cuspide (B13)</th>
                <th scope="col">Objets</th>
              </tr>
            </thead>
            <tbody>
              {scenario.houses.map((maison) => {
                const { classe, entete } = ligne(`maison:${maison.house}`, `Maison ${maison.house}`)
                const dedans = corpsDuTheme.filter(({ house }) => house === maison.house)
                return (
                  <tr key={maison.house} className={classe}>
                    {entete}
                    <td className="valeur">{degres(maison.cusp_deg)}</td>
                    <td>{nom(maison.sign_id)}</td>
                    <td>{dedans.map(({ body }) => nomPoint(body)).join(', ') || 'aucun'}</td>
                  </tr>
                )
              })}
            </tbody>
          </table>,
        )}

      {zone(
        'Aspects',
        'Tableau des aspects',
        <table aria-label="Aspects retenus">
          <thead>
            <tr>
              <th scope="col">Relation</th>
              <th scope="col">Séparation</th>
              <th scope="col">Écart à l’exact</th>
              <th scope="col">Orbe admis</th>
              <th scope="col">Statut</th>
            </tr>
          </thead>
          <tbody>
            {scenario.aspects.map((aspect) => {
              const { classe, entete } = ligne(`aspect:${aspect.aspect_id}`, relation(aspect))
              return (
                <tr key={aspect.aspect_id} className={classe}>
                  {entete}
                  <td className="valeur">{degres(aspect.separation_deg)}</td>
                  <td className="valeur">{degres(aspect.deviation_deg)}</td>
                  <td className="valeur">{degres(aspect.orb_deg, 0)}</td>
                  <td>{aspect.status}</td>
                </tr>
              )
            })}
          </tbody>
        </table>,
        <>
          <details className="matrice">
            <summary>Matrice des aspects</summary>
            <div className="defilement" tabIndex={0} role="region" aria-label="Matrice défilante">
              <table aria-label="Matrice des aspects">
                <thead>
                  <tr>
                    <td />
                    {colonnes.slice(0, -1).map((colonne) => (
                      <th key={colonne} scope="col">
                        {nomPoint(colonne)}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {colonnes.slice(1).map((rangee, rang) => (
                    <tr key={rangee}>
                      <th scope="row">{nomPoint(rangee)}</th>
                      {colonnes.slice(0, -1).map((colonne, position) => {
                        const trouve =
                          position <= rang
                            ? scenario.aspects.find(
                                ({ first, second }) => first === colonne && second === rangee,
                              )
                            : undefined
                        return (
                          <td key={colonne}>
                            {trouve &&
                              `${nomFamille(trouve.kind)} : écart ${degres(trouve.deviation_deg, 1)}${
                                trouve.status === 'possible' ? ' (possible)' : ''
                              }`}
                          </td>
                        )
                      })}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </details>
          <p className="aide">
            Orbes, par convention : conjonction et opposition 6°, carré et trigone 5°, sextile 4° ; 3°
            entre un objet et un angle. Aucun aspect entre deux angles.
            {incertaine &&
              ' Séparations et écarts valent à l’instant de référence : un aspect « possible » peut y dépasser l’orbe, tenu à un autre instant de l’intervalle.'}
          </p>
        </>,
      )}

      <section className="carte" aria-label="Accents pondérés par signe">
        <h2>Accents pondérés par signe</h2>
        {scenario.accents === null ? (
          <p>
            Accents non calculés : le signe d’au moins un objet reste seulement possible. Un score
            supposerait de choisir à votre place.
          </p>
        ) : (
          <>
            <p>
              Premiers accents, ex æquo compris :{' '}
              {new Intl.ListFormat('fr').format(premiers.map(({ sign_id }) => nom(sign_id)))}.
            </p>
            <div className="defilement" tabIndex={0} role="region" aria-label="Tableau des accents">
              <table aria-label="Accents pondérés">
                <thead>
                  <tr>
                    <th scope="col">Signe (B13)</th>
                    <th scope="col">Score</th>
                    <th scope="col">Part du total</th>
                    <th scope="col">Part du cercle</th>
                    <th scope="col">Score par degré</th>
                  </tr>
                </thead>
                <tbody>
                  {classes.map((accent) => (
                    <tr key={accent.sign_id}>
                      <th scope="row">{nom(accent.sign_id)}</th>
                      <td className="valeur">{accent.score.toLocaleString('fr-FR')}</td>
                      <td className="valeur">{pourcentage(accent.share)}</td>
                      <td className="valeur">{pourcentage(accent.width_share)}</td>
                      <td className="valeur">
                        {accent.concentration_per_deg.toLocaleString('fr-FR', {
                          minimumFractionDigits: 3,
                          maximumFractionDigits: 3,
                        })}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="aide">
              Poids, par convention : Soleil et Lune 3 ; Mercure, Vénus et Mars 2 ; Jupiter et Saturne
              1 ; Uranus, Neptune et Pluton 0,5. Ascendant hors score. Aucun signe n’est majoré pour
              sa largeur ; le score par degré est un indicateur séparé. Règle :{' '}
              <span className="valeur identifiants">
                {String(resultat.manifest.dominance_ruleset_version)}
              </span>
            </p>
          </>
        )}
      </section>

      <Comparateur scenario={scenario} nom={nom} />
    </div>
  )
}
