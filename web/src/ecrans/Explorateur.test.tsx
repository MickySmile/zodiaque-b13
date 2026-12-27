import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { useState } from 'react'
import { describe, expect, it } from 'vitest'
import type { SunSignResult } from '../api/types.ts'
import { degres } from '../formats.ts'
import { fiches, portraitEssai, roue, signeSolaire, signesGeneres } from '../essais/jeux.ts'
import { AFFICHAGE_INITIAL } from './affichage.ts'
import { Explorateur } from './Explorateur.tsx'
import type { EtatPortrait } from './Portrait.tsx'

const COMPLET = () =>
  signeSolaire([
    {
      signe: 'Leo',
      fraction: 0.5,
      ascendant: { signe: 'Vir', fraction: 0.4 },
      milieuDuCiel: { signe: 'Gem', fraction: 0.6 },
    },
  ])

function Montage({
  resultat,
  portrait = { portrait: portraitEssai(resultat) },
}: {
  resultat: SunSignResult
  portrait?: EtatPortrait
}) {
  const [affichage, setAffichage] = useState(AFFICHAGE_INITIAL)
  return (
    <Explorateur
      resultat={resultat}
      roue={roue()}
      fiches={fiches()}
      portrait={portrait}
      resume="Saisie d’essai"
      affichage={affichage}
      onAffichage={setAffichage}
    />
  )
}

function monter(resultat = COMPLET()) {
  const { container } = render(<Montage resultat={resultat} />)
  return { container, scenario: resultat.scenarios[0], utilisateur: userEvent.setup() }
}

const tableau = (nom: RegExp) => screen.getByRole('table', { name: nom })
const detail = () => screen.getByRole('region', { name: 'Détail de la sélection' })
const choisirTemoin = (utilisateur: ReturnType<typeof userEvent.setup>) =>
  utilisateur.click(screen.getByRole('radio', { name: 'Témoin 12 × 30°' }))

describe('explorateur — tableaux', () => {
  it('FR-07 : dix objets avec longitude, signe, position interne, maison, mouvement et cible', () => {
    const { scenario } = monter()
    const lignes = within(tableau(/Positions/)).getAllByRole('row').slice(1)
    expect(lignes).toHaveLength(10)
    scenario.bodies.forEach((corps, rang) => {
      expect(lignes[rang]).toHaveTextContent(degres(corps.longitude_deg))
      expect(lignes[rang]).toHaveTextContent(degres(corps.degrees_in_sign!))
      expect(within(lignes[rang]).getAllByRole('cell')[3]).toHaveTextContent(String(corps.house))
    })
    expect(lignes[2]).toHaveTextContent('Mercure')
    expect(lignes[2]).toHaveTextContent('rétrograde')
    expect(lignes[1]).toHaveTextContent('centre')
    expect(lignes[5]).toHaveTextContent('barycentre du système')
  })

  it('FR-09 : chaque aspect donne séparation, écart à l’exact, orbe et statut', () => {
    const { scenario } = monter()
    const lignes = within(tableau(/Aspects retenus/)).getAllByRole('row').slice(1)
    expect(lignes).toHaveLength(scenario.aspects.length)
    expect(scenario.aspects.length).toBeGreaterThan(3)
    scenario.aspects.forEach((aspect, rang) => {
      expect(lignes[rang]).toHaveTextContent(degres(aspect.separation_deg))
      expect(lignes[rang]).toHaveTextContent(degres(aspect.deviation_deg))
      expect(lignes[rang]).toHaveTextContent(aspect.status)
    })
    // Équivalent en matrice : autant de cases remplies que d'aspects.
    expect(within(tableau(/Matrice/)).getAllByText(/ : écart/)).toHaveLength(scenario.aspects.length)
  })

  it('accents : trois premiers, ex æquo compris, jamais un signe « dominant »', () => {
    const { container } = monter()
    const section = screen.getByRole('region', { name: 'Accents pondérés par signe' })
    expect(section).toHaveTextContent(/Ascendant hors score/)
    expect(container.textContent).not.toMatch(/dominant/i)
    const parts = within(within(section).getByRole('table')).getAllByRole('row').slice(1)
    expect(parts.length).toBeGreaterThanOrEqual(3)
  })
})

describe('explorateur — sélection synchronisée', () => {
  it('FR-11 : Mercure choisi au tableau — son point, sa ligne et son panneau, avec les règles', async () => {
    const { container, utilisateur, scenario } = monter()
    await utilisateur.click(within(tableau(/Positions/)).getByRole('button', { name: 'Mercure' }))
    expect(container.querySelector('[data-astre-id="Mercury"]')).toHaveAttribute('aria-pressed', 'true')
    expect(within(tableau(/Positions/)).getByRole('row', { name: /Mercure/ })).toHaveClass('ligne-choisie')
    const panneau = detail()
    expect(within(panneau).getByRole('heading', { name: /Mercure/ })).toBeInTheDocument()
    expect(panneau).toHaveTextContent('model_b_iau_ecliptic_j2000_v1')
    expect(within(panneau).getByText('Pourquoi ce signe ?')).toBeInTheDocument()
    expect(panneau).toHaveTextContent(degres(scenario.bodies[2].opposite.longitude_deg))
  })

  it('FR-11 : le même panneau s’ouvre depuis la roue, pour un astre, un signe, une maison, un aspect', async () => {
    const { container, utilisateur } = monter()
    for (const [selecteur, titre] of [
      ['[data-astre-id="Venus"]', /Vénus/],
      ['[data-sign-id="Oph"]', /Serpentaire/],
      ['[data-maison="4"]', /Maison 4/],
      ['[data-angle="midheaven"]', /Milieu du Ciel B/],
      ['[data-aspect-id]', /Soleil|Lune|Mercure|Vénus/],
    ] as const) {
      await utilisateur.click(container.querySelector(selecteur)!)
      expect(within(detail()).getByRole('heading', { level: 3, name: titre })).toBeInTheDocument()
    }
  })

  it('FR-11 : pour un signe, l’arc à 180° et tous les signes qu’il couvre', async () => {
    const { container, utilisateur } = monter()
    const large = roue().signs.find((signe) => signe.opposite.length > 1)!
    await utilisateur.click(container.querySelector(`[data-sign-id="${large.sign_id}"]`)!)
    const panneau = detail()
    expect(panneau).toHaveTextContent('Arc à 180°')
    for (const { sign_id, length_deg } of large.opposite) {
      const nom = signesGeneres().find((signe) => signe.sign_id === sign_id)!.name
      expect(panneau).toHaveTextContent(`${nom} sur ${degres(length_deg)}`)
    }
  })

  it('FR-11 : un aspect choisi met en évidence ses deux points', async () => {
    const { container, utilisateur, scenario } = monter()
    const [aspect] = scenario.aspects
    await utilisateur.click(container.querySelector(`[data-aspect-id="${aspect.aspect_id}"]`)!)
    for (const bout of [aspect.first, aspect.second]) {
      expect(container.querySelector(`[data-astre-id="${bout}"]`)).toHaveAttribute('data-lie', 'true')
    }
    expect(detail()).toHaveTextContent('b13_five_aspects_v1')
  })

  it('FR-18 : la lecture symbolique est à part, et marquée « proposition symbolique »', async () => {
    const { container, utilisateur } = monter()
    await utilisateur.click(container.querySelector('[data-astre-id="Sun"]')!)
    const lecture = within(detail()).getByRole('group', { name: 'Lecture symbolique' })
    expect(lecture).toHaveTextContent('Opération d’essai de Leo')
    expect(lecture).toHaveTextContent('proposition symbolique')
  })
})

describe('explorateur — filtres', () => {
  it('FR-13 : Neptune masqué — son point disparaît, ses données et les accents restent', async () => {
    const { container, utilisateur } = monter()
    const accents = screen.getByRole('region', { name: 'Accents pondérés par signe' }).textContent
    await utilisateur.click(screen.getByText('Filtres de la roue'))
    await utilisateur.click(screen.getByRole('checkbox', { name: 'Neptune' }))
    expect(container.querySelector('[data-astre-id="Neptune"]')).toBeNull()
    expect(container.querySelector('[data-aspect-id*="Neptune"]')).toBeNull()
    const ligne = within(tableau(/Positions/)).getByRole('row', { name: /Neptune/ })
    expect(ligne).toHaveTextContent('masqué sur la roue')
    expect(ligne).toHaveTextContent(/\d+,\d+°/)
    expect(screen.getByRole('region', { name: 'Accents pondérés par signe' }).textContent).toBe(accents)
    // Masqué puis choisi : le panneau le dit, le filtre ne bouge pas.
    await utilisateur.click(within(ligne).getByRole('button', { name: 'Neptune' }))
    expect(detail()).toHaveTextContent(/masqué sur la roue/)
    expect(container.querySelector('[data-astre-id="Neptune"]')).toBeNull()
  })

  it('FR-13 : une famille d’aspects masquée quitte la roue, pas le tableau', async () => {
    const { container, utilisateur, scenario } = monter()
    const [{ kind }] = scenario.aspects
    const noms = { conjunction: 'conjonction', sextile: 'sextile', square: 'carré', trine: 'trigone', opposition: 'opposition' }
    expect(container.querySelectorAll(`.aspect.${kind}`).length).toBeGreaterThan(0)
    await utilisateur.click(screen.getByText('Filtres de la roue'))
    await utilisateur.click(screen.getByRole('checkbox', { name: noms[kind] }))
    expect(container.querySelectorAll(`.aspect.${kind}`)).toHaveLength(0)
    expect(within(tableau(/Aspects retenus/)).getAllByRole('row')).toHaveLength(scenario.aspects.length + 1)
  })

  it('vue simplifiée : ni sextile, ni conjonction, ni graduation au degré sur la roue', async () => {
    const { container, utilisateur } = monter()
    await utilisateur.click(screen.getByRole('radio', { name: 'Simplifiée' }))
    expect(container.querySelectorAll('.aspect.sextile, .aspect.conjunction')).toHaveLength(0)
    expect(container.querySelectorAll('.graduation line')).toHaveLength(72)
  })
})

describe('explorateur — comparateur', () => {
  it('FR-14 : la bascule ne change que les signes et les degrés internes', async () => {
    const { container, utilisateur, scenario } = monter()
    const geometrie = () => ({
      points: [...container.querySelectorAll('.repere-exact')].map((p) => `${p.getAttribute('cx')} ${p.getAttribute('cy')}`),
      maisons: [...container.querySelectorAll('.limite-maison')].map((l) => `${l.getAttribute('x1')} ${l.getAttribute('y1')}`),
      cordes: [...container.querySelectorAll('.corde')].map((l) => `${l.getAttribute('x1')} ${l.getAttribute('y2')}`),
      aspects: tableau(/Aspects retenus/).textContent,
    })
    const avant = geometrie()
    expect(container.querySelectorAll('[data-sign-id]')).toHaveLength(13)
    await choisirTemoin(utilisateur)
    expect(container.querySelectorAll('[data-sign-id]')).toHaveLength(12)
    expect(geometrie()).toEqual(avant)
    const lignes = within(tableau(/Positions/)).getAllByRole('row').slice(1)
    scenario.bodies.forEach((corps, rang) => {
      expect(lignes[rang]).toHaveTextContent(degres(corps.witness.degrees_in_sign!))
    })
    expect(container.textContent).not.toMatch(/tropical/i)
  })

  it('FR-14 : continuités d’abord, puis chaque différence avec sa cause', () => {
    const { scenario } = monter()
    const section = screen.getByRole('region', { name: 'Comparateur : témoin 12 × 30° et B13' })
    const texte = section.textContent!
    expect(texte.indexOf('Ce qui reste')).toBeLessThan(texte.indexOf('Ce qui change'))
    const lignes = within(within(section).getByRole('table')).getAllByRole('row').slice(1)
    expect(lignes).toHaveLength(12) // dix objets, Ascendant et Milieu du Ciel
    for (const ligne of lignes) expect(within(ligne).getByText('D')).toBeInTheDocument()
    const conserve = scenario.bodies.filter((corps) => corps.sign_id === corps.witness.sign_id)
    const points = [scenario.angles.ascendant!, scenario.angles.midheaven!]
    const total = conserve.length + points.filter((p) => p.sign_id === p.witness.sign_id).length
    expect(within(section).queryAllByText(/ce passage change peu/)).toHaveLength(total)
    for (const cause of ['découpage', 'symbolique', 'synthèse', 'conventions de calcul']) {
      expect(section).toHaveTextContent(cause)
    }
  })
})

describe('explorateur — heure incertaine (décision 0014)', () => {
  function incertain() {
    const resultat = COMPLET()
    const [scenario] = resultat.scenarios
    resultat.time_status = 'uncertain'
    scenario.uncertainty.time_interval_utc = ['2000-01-01T10:00:00+00:00', '2000-01-01T12:00:00+00:00']
    scenario.angles.ascendant = {
      ...scenario.angles.ascendant!,
      sign_id: null,
      degrees_in_sign: null,
      fraction_in_sign: null,
      status: 'possible',
      possible_signs: ['Vir', 'Lib'],
      longitude_interval_deg: [170, 200],
    }
    scenario.houses = null
    scenario.houses_status = 'varies_over_uncertain_interval'
    scenario.bodies[1] = { ...scenario.bodies[1], house: null, possible_houses: [3, 4] }
    scenario.aspects[0] = { ...scenario.aspects[0], status: 'possible' }
    return resultat
  }

  it('signes et maisons possibles affichés ensemble ; la roue n’est pas orientée', () => {
    const resultat = incertain()
    const { container } = monter(resultat)
    expect(within(tableau(/Angles/)).getByRole('row', { name: /Ascendant/ })).toHaveTextContent(/Vierge ou .*Balance/)
    expect(within(tableau(/Positions/)).getByRole('row', { name: /Lune/ })).toHaveTextContent('3 ou 4')
    expect(container.querySelector('[data-angle]')).toBeNull()
    expect(container.querySelector('[data-maison]')).toBeNull()
    // Un aspect seulement possible est au tableau, pas sur la roue.
    const [aspect] = resultat.scenarios[0].aspects
    expect(container.querySelector(`[data-aspect-id="${aspect.aspect_id}"]`)).toBeNull()
    expect(within(tableau(/Aspects retenus/)).getAllByText('possible')).toHaveLength(1)
    expect(container.textContent).not.toMatch(/probable|% de chances/)
  })

  it('accents absents tant qu’un signe reste seulement possible', () => {
    const resultat = incertain()
    resultat.scenarios[0].accents = null
    resultat.scenarios[0].accents_status = 'undetermined_signs'
    monter(resultat)
    expect(screen.getByRole('region', { name: 'Accents pondérés par signe' })).toHaveTextContent(/non calculés/)
  })
})

describe('explorateur — points optionnels', () => {
  const AVEC_POINTS = () =>
    signeSolaire([
      {
        signe: 'Leo',
        fraction: 0.5,
        ascendant: { signe: 'Vir', fraction: 0.4 },
        milieuDuCiel: { signe: 'Gem', fraction: 0.6 },
        points: ['Chiron', 'LunarNode', 'LunarApogee'],
      },
    ])

  it('FR-20 : Chiron sans éphéméride porte son statut, sans valeur, et n’est pas dessiné', () => {
    const { container } = monter(AVEC_POINTS())
    const lignes = within(tableau(/Positions/)).getAllByRole('row').slice(1)
    expect(lignes).toHaveLength(13)
    expect(lignes[12]).toHaveTextContent(/^Chironéphéméride indisponible/)
    expect(lignes[12]).not.toHaveTextContent('°')
    expect(container.querySelector('[data-astre-id="Chiron"]')).toBeNull()
  })

  it('FR-20 : nœud et apogée sont dessinés, filtrables et détaillés, avec leur réserve', async () => {
    const { container, utilisateur } = monter(AVEC_POINTS())
    expect(container.querySelectorAll('[data-astre-id]')).toHaveLength(12)
    const lignes = within(tableau(/Positions/)).getAllByRole('row').slice(1)
    expect(lignes[10]).toHaveTextContent('direction osculatrice')
    expect(screen.getByText(/seuil d’indétermination reste à fixer/)).toBeVisible()
    await utilisateur.click(within(lignes[10]).getByRole('button', { name: 'Nœud lunaire' }))
    expect(within(detail()).getByRole('heading', { name: 'Nœud lunaire' })).toBeVisible()
    expect(detail()).toHaveTextContent('Les points optionnels n’entrent pas dans les aspects.')
    expect(detail()).toHaveTextContent('Direction osculatrice')
    expect(detail()).not.toHaveTextContent('mal conditionnée')
    // Le référentiel ne donne aucune fonction à ces points : pas de lecture par le signe.
    expect(within(detail()).queryByRole('group', { name: 'Lecture symbolique' })).toBeNull()
    await utilisateur.click(
      within(tableau(/Positions/)).getByRole('button', { name: 'Apogée lunaire' }),
    )
    expect(detail()).toHaveTextContent('mal conditionnée')
    expect(screen.getByText(/^Positions astrométriques géocentriques/)).toHaveTextContent(
      'pour les dix objets',
    )
    await utilisateur.click(screen.getByText('Filtres de la roue'))
    await utilisateur.click(screen.getByRole('checkbox', { name: 'Apogée lunaire' }))
    expect(container.querySelector('[data-astre-id="LunarApogee"]')).toBeNull()
  })

  it('FR-20 : aspects et accents sont les mêmes avec ou sans points', () => {
    const lire = (resultat: SunSignResult) => {
      const { container, unmount } = render(<Montage resultat={resultat} />)
      const textes = [/Aspects retenus/, /Matrice/, /Accents pondérés/].map(
        (nom) => tableau(nom).textContent,
      )
      const cordes = container.querySelectorAll('.corde').length
      unmount()
      return { textes, cordes }
    }
    expect(lire(AVEC_POINTS())).toEqual(lire(COMPLET()))
  })

  it('FR-20 : sans point demandé, rien n’en parle', () => {
    monter()
    expect(screen.queryByText(/osculat|Chiron|éphéméride indisponible/)).toBeNull()
  })
})

describe('explorateur — portrait', () => {
  const portrait = () => screen.getByRole('region', { name: 'Portrait B13' })
  const phrase = (texte: RegExp) => within(portrait()).getByRole('button', { name: texte })
  const lies = (container: HTMLElement) =>
    [...container.querySelectorAll('.roue [data-lie]')].map((element) =>
      ['data-astre-id', 'data-sign-id', 'data-maison', 'data-angle', 'data-aspect-id']
        .map((nom) => element.getAttribute(nom))
        .find((valeur) => valeur !== null),
    )

  it('FR-12 : une phrase choisie surligne ses facteurs sur la roue, et eux seuls', async () => {
    const { container, utilisateur, scenario } = monter()
    const soleil = scenario.bodies[0]
    await utilisateur.click(phrase(/expression\.Sun\.Leo/))
    expect(phrase(/expression\.Sun\.Leo/)).toHaveAttribute('aria-pressed', 'true')
    expect(lies(container).sort()).toEqual(['Sun', soleil.sign_id, String(soleil.house)].sort())
    // Dit en toutes lettres, avec les règles, pour qui ne voit pas la roue.
    expect(portrait()).toHaveTextContent(`Surligné sur la roue : Soleil, Lion et maison ${soleil.house}.`)
    expect(portrait()).toHaveTextContent('sign.Leo.operation, point.Sun.function')
    expect(within(detail()).getByRole('heading', { name: 'Phrase du portrait' })).toBeInTheDocument()
    await utilisateur.click(phrase(/expression\.Sun\.Leo/))
    expect(lies(container)).toEqual([])
  })

  it('FR-12 : au clavier, une phrase d’aspect surligne ses deux points et sa corde', async () => {
    const { container, utilisateur, scenario } = monter()
    const [aspect] = scenario.aspects
    phrase(new RegExp(aspect.aspect_id)).focus()
    await utilisateur.keyboard('{Enter}')
    expect(lies(container)).toEqual(
      expect.arrayContaining([aspect.first, aspect.second, aspect.aspect_id]),
    )
  })

  it('FR-12 : un facteur masqué est dit « non dessiné », et le filtre ne change pas', async () => {
    const { container, utilisateur } = monter()
    await utilisateur.click(screen.getByText('Filtres de la roue'))
    await utilisateur.click(screen.getByRole('checkbox', { name: 'Soleil' }))
    await utilisateur.click(phrase(/expression\.Sun\.Leo/))
    expect(portrait()).toHaveTextContent('Non dessiné dans cet affichage : Soleil.')
    expect(container.querySelector('[data-astre-id="Sun"]')).toBeNull()
  })

  it('FR-12 : sans heure, ni maison ni angle surligné', async () => {
    const { container, utilisateur } = monter(
      signeSolaire([{ signe: 'Leo' }], { time_status: 'unknown', local_time_kind: 'unknown' }),
    )
    await utilisateur.click(phrase(/expression\.Sun\.Leo/))
    expect(lies(container).sort()).toEqual(['Leo', 'Sun'])
  })

  it('FR-12, FR-14 : une phrase ramène la roue aux 13 signes ; le témoin efface la phrase', async () => {
    const { container, utilisateur } = monter()
    await choisirTemoin(utilisateur)
    await utilisateur.click(phrase(/expression\.Sun\.Leo/))
    expect(container.querySelectorAll('.roue [data-sign-id]')).toHaveLength(13)
    await choisirTemoin(utilisateur)
    expect(lies(container)).toEqual([])
    expect(phrase(/expression\.Sun\.Leo/)).toHaveAttribute('aria-pressed', 'false')
  })

  it('FR-19 : une phrase bloquée est comptée avec sa raison ; ce qui manque est dit', () => {
    monter()
    const tensions = within(portrait()).getByRole('region', { name: 'Tensions' })
    expect(tensions).toHaveTextContent(/Une phrase bloquée par le contrôle, non affichée : la réserve/)
    expect(within(tensions).queryByRole('button')).toBeNull()
    expect(portrait()).toHaveTextContent(
      'Absent ou incomplet à ce jour dans le référentiel : le sens des aspects et le domaine des maisons.',
    )
    expect(portrait()).toHaveTextContent('Non établi avec cette saisie : Ascendant B et le signe (Lune).')
    expect(portrait()).toHaveTextContent('assembleur-d-essai')
  })

  it('FR-18 : le portrait porte « proposition symbolique », même en attente ou en panne', () => {
    for (const etat of [null, { erreur: 'Panne d’essai.' }]) {
      const { unmount } = render(<Montage resultat={COMPLET()} portrait={etat} />)
      expect(portrait()).toHaveTextContent('proposition symbolique')
      expect(within(portrait()).queryByRole('button')).toBeNull()
      expect(tableau(/Positions/)).toBeInTheDocument()
      unmount()
    }
  })
})
