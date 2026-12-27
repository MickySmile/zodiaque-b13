import type { AnglePoint, Scenario } from '../api/types.ts'
import { nomPoint } from '../astres.ts'
import { degres, enumerer } from '../formats.ts'

const CAUSES = [
  ['D', 'découpage', 'l’intervalle change ; c’est la seule cause des différences de ce tableau'],
  ['S', 'symbolique', 'la définition du signe ; elle s’ajoute dès qu’on lit une fiche B13 ou le portrait'],
  ['Y', 'synthèse', 'l’articulation des facteurs ; le portrait n’est assemblé que dans les 13 signes, il n’est pas comparé ici'],
  ['C', 'conventions de calcul', 'aucune ici : même repère, mêmes positions, mêmes angles'],
] as const

/** FR-14 : relevé des différences entre les deux découpages, continuités d'abord (piste Suisse). */
export function Comparateur({ scenario, nom }: { scenario: Scenario; nom: (id: string) => string }) {
  const { ascendant, midheaven } = scenario.angles
  const points: { id: string; point: AnglePoint }[] = [
    ...scenario.bodies.map((corps) => ({ id: corps.body, point: corps })),
    ...(ascendant ? [{ id: 'ascendant', point: ascendant }] : []),
    ...(midheaven ? [{ id: 'midheaven', point: midheaven }] : []),
  ]
  const memes = ({ point }: { point: AnglePoint }) =>
    point.possible_signs.join() === point.witness.possible_signs.join()
  const conserves = points.filter(memes)
  const lire = (signes: string[], interne: number | null) => (
    <>
      {enumerer(signes.map(nom))}
      {interne !== null && (
        <>
          , <span className="valeur">{degres(interne)}</span>
        </>
      )}
    </>
  )
  return (
    <section className="comparateur" aria-labelledby="titre-comparateur">
      <h2 id="titre-comparateur">Comparateur : témoin 12 × 30° et B13</h2>
      <p>« Nous comparons deux référentiels symboliques, pas votre ancienne et votre nouvelle personnalité. »</p>
      <h3>Ce qui reste</h3>
      <ul>
        <li>Les longitudes des dix objets{ascendant && midheaven && ', de l’Ascendant et du Milieu du Ciel'}.</li>
        {scenario.houses && <li>Les douze maisons et la maison de chaque objet.</li>}
        <li>Les aspects : ils se calculent sur les longitudes, pas sur les noms des signes.</li>
        {conserves.length > 0 && (
          <li>
            Le nom du signe, pour{' '}
            {new Intl.ListFormat('fr').format(conserves.map(({ id }) => nomPoint(id)))}.
          </li>
        )}
      </ul>
      <h3 id="titre-differences">Ce qui change</h3>
      <div className="defilement" tabIndex={0} role="region" aria-label="Tableau des différences">
        <table aria-labelledby="titre-differences">
          <thead>
            <tr>
              <th scope="col">Point</th>
              <th scope="col">Témoin 12 × 30°</th>
              <th scope="col">B13</th>
              <th scope="col">Différence</th>
              <th scope="col">Cause</th>
            </tr>
          </thead>
          <tbody>
            {points.map((ligne) => {
              const { id, point } = ligne
              const meme = memes(ligne)
              return (
                <tr key={id} className={meme ? undefined : 'signe-change'}>
                  <th scope="row">{nomPoint(id)}</th>
                  <td>{lire(point.witness.possible_signs, point.witness.degrees_in_sign)}</td>
                  <td>{lire(point.possible_signs, point.degrees_in_sign)}</td>
                  <td>
                    {meme
                      ? 'position interne seulement : ce passage change peu'
                      : 'signe et position interne'}
                  </td>
                  <td>
                    <abbr className="cause" title="découpage">
                      D
                    </abbr>
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
      <dl className="causes">
        {CAUSES.map(([lettre, libelle, explication]) => (
          <div key={lettre}>
            <dt>
              {lettre} — {libelle}
            </dt>
            <dd>{explication}.</dd>
          </div>
        ))}
      </dl>
      <p>
        « Votre ancienne lecture mettait l’accent sur certains motifs. Notre référentiel en propose
        d’autres à partir des mêmes données ; il ne découvre pas que vous êtes soudain devenu
        quelqu’un d’autre. »
      </p>
      {scenario.uncertainty.time_interval_utc !== null && (
        <p className="note">Heure incertaine : les degrés du tableau valent à l’instant de référence.</p>
      )}
      <p className="note">
        Le témoin est un cercle de 12 × 30° dans le même repère fixe J2000. Ce n’est pas un thème
        calculé dans le repère de la date de naissance.
      </p>
    </section>
  )
}
