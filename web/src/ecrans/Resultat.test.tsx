import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { fiches, portraitEssai, roue, signeSolaire } from '../essais/jeux.ts'
import { AFFICHAGE_INITIAL } from './affichage.ts'
import { Resultat } from './Resultat.tsx'

function monter(resultat = signeSolaire([{ signe: 'Leo', fraction: 0.25 }]), onOccurrence = vi.fn()) {
  render(
    <Resultat
      resultat={resultat}
      roue={roue()}
      fiches={fiches()}
      portrait={{ portrait: portraitEssai(resultat) }}
      affichage={AFFICHAGE_INITIAL}
      onAffichage={vi.fn()}
      onEnregistrer={vi.fn()}
      resume="Saisie d’essai"
      onOccurrence={onOccurrence}
      occupe={false}
    />,
  )
  return onOccurrence
}

describe('écran du résultat', () => {
  it('FR-18 : le statut vient du résultat ; un jeu fabriqué s’affiche « démonstrateur synthétique »', () => {
    monter()
    expect(screen.getByText('démonstrateur synthétique')).toBeInTheDocument()
    const niveaux = screen.getAllByRole('listitem').map((niveau) => niveau.textContent)
    expect(niveaux).toContain('01 Mesure / calcul : longitudes des dix objets')
    expect(niveaux).toContain('02 Convention : classement dans l’un des 13 signes')
  })

  it('FR-18 : un résultat « candidate » s’affiche « candidat »', () => {
    monter(signeSolaire([{ signe: 'Leo' }], { statut: 'candidate' }))
    expect(screen.getByText('candidat')).toBeInTheDocument()
  })

  it('FR-02 : un signe certain est nommé, avec sa longitude et sa position dans le signe', () => {
    monter()
    const carte = screen.getByRole('region', { name: 'Signe solaire' })
    expect(within(carte).getByRole('heading', { name: /Lion/ })).toBeInTheDocument()
    expect(within(carte).getByText(/Longitude écliptique du Soleil/)).toBeInTheDocument()
    expect(within(carte).getByText(/position géométrique, pas une intensité/)).toBeInTheDocument()
    expect(within(carte).getByText('25 %', { exact: false })).toBeInTheDocument()
    // Forme imposée : « x° après l'entrée », jamais une notation qui suppose 30° par signe.
    expect(within(carte).getByText(/après\s+l’entrée, sur/)).toHaveTextContent('de largeur')
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent('Votre signe solaire B13')
    expect(screen.getByRole('button', { name: /^Soleil.*, longitude.*après l’entrée dans le signe$/ })).toBeInTheDocument()
  })

  it('FR-03 : deux signes possibles, présentés ensemble, sans probabilité', () => {
    monter(
      signeSolaire([{ signe: 'Oph', fraction: 0.0005, possibles: ['Sco', 'Oph'] }], {
        time_status: 'uncertain',
      }),
    )
    const carte = screen.getByRole('region', { name: 'Signes possibles' })
    expect(within(carte).getByRole('heading', { name: 'Scorpion ou Serpentaire' })).toBeInTheDocument()
    expect(within(carte).getByText(/aucune probabilité n’est calculée/)).toBeInTheDocument()
    expect(within(carte).getByText(/frontière entre Scorpion et Serpentaire/)).toBeInTheDocument()
    // Ni le titre ni la roue ne désignent un signe plutôt que l'autre.
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent(
      'Vos signes solaires possibles (B13)',
    )
    expect(screen.getByRole('button', { name: /^Soleil.*, longitude/ })).toHaveAccessibleName(
      /Scorpion ou Serpentaire possibles$/,
    )
    expect(carte.textContent).not.toMatch(/\d\s?% de chances|probable/)
  })

  it('FR-04 : heure ambiguë — deux scénarios, jusqu’au choix de l’occurrence', async () => {
    const onOccurrence = monter(
      signeSolaire(
        [
          { signe: 'Lib', fold: 0, decalage: 7200 },
          { signe: 'Lib', fold: 1, decalage: 3600, fraction: 0.5004 },
        ],
        { local_time_kind: 'ambiguous' },
      ),
    )
    expect(screen.getByText(/Cette heure a existé deux fois/)).toBeInTheDocument()
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent(
      'Signe solaire B13 : deux occurrences à départager',
    )
    expect(screen.getAllByRole('region', { name: /occurrence/ })).toHaveLength(2)
    expect(screen.getByText(/Les repères montrent le Soleil aux deux instants possibles/)).toBeInTheDocument()
    // Le décalage est une valeur : il sort de l'intitulé en capitales.
    expect(screen.getByText('(UTC+02:00)')).toHaveClass('hors-capitales')
    await userEvent.click(
      screen.getByRole('button', { name: 'Garder la seconde occurrence (UTC+01:00)' }),
    )
    expect(onOccurrence).toHaveBeenCalledWith(1)
  })

  it('FR-05 : heure inconnue — « carte de référence à midi », ni Ascendant ni maisons', () => {
    monter(
      signeSolaire([{ signe: 'Leo' }], {
        title: 'carte de référence à midi',
        time_status: 'unknown',
        local_time_kind: 'unknown',
      }),
    )
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent(/^Carte de référence à midi$/)
    expect(screen.getByText(/Ascendant : absent/)).toHaveTextContent('heure de naissance inconnue')
    expect(screen.getByText(/Maisons : absentes/)).toBeInTheDocument()
  })

  it('FR-08 : heure connue — Ascendant, Milieu du Ciel, maison du Soleil et 12 maisons', () => {
    monter(
      signeSolaire([
        {
          signe: 'Leo',
          ascendant: { signe: 'Vir', fraction: 0.4 },
          milieuDuCiel: { signe: 'Gem', fraction: 0.6 },
        },
      ]),
    )
    const carte = screen.getByRole('region', { name: 'Signe solaire' })
    expect(screen.getByRole('region', { name: 'Ascendant' })).toBeInTheDocument()
    expect(screen.getByRole('region', { name: 'Milieu du Ciel' })).toBeInTheDocument()
    expect(within(carte).getByText('Maison du Soleil')).toBeInTheDocument()
    const tableau = screen.getByRole('table', { name: /maisons égales/i })
    expect(within(tableau).getAllByRole('row')).toHaveLength(13)
    expect(screen.queryByText(/Ascendant : absent/)).toBeNull()
    expect(screen.getByRole('button', { name: /^Ascendant B, ASC, longitude/ })).toBeInTheDocument()
    const niveaux = screen.getAllByRole('listitem').map((niveau) => niveau.textContent)
    expect(niveaux.some((niveau) => /maisons égales/.test(niveau ?? ''))).toBe(true)
  })

  it('FR-08 : lieu où l’Ascendant est indéfini — absent avec son statut, sans maisons', () => {
    monter(signeSolaire([{ signe: 'Leo', statutAngles: 'undefined_at_geographic_pole' }]))
    expect(screen.getByText(/Ascendant : absent/)).toHaveTextContent('pôle géographique')
    expect(screen.getByText(/Maisons : absentes/)).toHaveTextContent('pôle géographique')
    expect(screen.queryByRole('table', { name: /maisons égales/i })).toBeNull()
    expect(screen.queryByRole('button', { name: /^Ascendant B, ASC, longitude/ })).toBeNull()
  })

  it('FR-18 : Ascendant indéfini, Milieu du Ciel calculé — le bandeau cite ce qui est calculé', () => {
    const resultat = signeSolaire([
      {
        signe: 'Leo',
        ascendant: { signe: 'Vir', fraction: 0.4 },
        milieuDuCiel: { signe: 'Gem', fraction: 0.6 },
      },
    ])
    const [scenario] = resultat.scenarios
    scenario.angles = {
      ...scenario.angles,
      ascendant: null,
      descendant: null,
      ascendant_status: 'undefined_horizon_on_ecliptic',
    }
    scenario.houses = null
    scenario.houses_status = 'undefined_horizon_on_ecliptic'
    monter(resultat)
    const niveaux = screen.getAllByRole('listitem').map((niveau) => niveau.textContent)
    expect(niveaux).toContain('01 Mesure / calcul : longitudes des dix objets et Milieu du Ciel')
  })

  it('FR-18 : deux badges du même niveau n’ont pas la même clé', () => {
    const erreurs = vi.spyOn(console, 'error').mockImplementation(() => {})
    monter(
      signeSolaire([
        {
          signe: 'Leo',
          ascendant: { signe: 'Vir', fraction: 0.4 },
          milieuDuCiel: { signe: 'Gem', fraction: 0.6 },
        },
      ]),
    )
    expect(erreurs).not.toHaveBeenCalled()
    erreurs.mockRestore()
  })

  it('décision 0014 : heure incertaine — signes possibles de l’Ascendant, maisons non tracées', () => {
    const resultat = signeSolaire(
      [
        {
          signe: 'Leo',
          ascendant: { signe: 'Vir', fraction: 0.4 },
          milieuDuCiel: { signe: 'Gem', fraction: 0.6 },
        },
      ],
      { time_status: 'uncertain' },
    )
    const [scenario] = resultat.scenarios
    scenario.angles.ascendant = {
      ...scenario.angles.ascendant!,
      sign_id: null,
      degrees_in_sign: null,
      fraction_in_sign: null,
      status: 'possible',
      possible_signs: ['Vir', 'Lib'],
      longitude_interval_deg: [170, 200],
    }
    scenario.uncertainty.time_interval_utc = ['2000-01-01T10:50:00+00:00', '2000-01-01T11:10:00+00:00']
    scenario.houses = null
    scenario.houses_status = 'varies_over_uncertain_interval'
    monter(resultat)
    const carte = screen.getByRole('region', { name: 'Ascendant' })
    expect(within(carte).getByRole('heading', { name: 'Vierge ou Balance' })).toBeInTheDocument()
    expect(carte).toHaveTextContent('à l’instant de référence')
    expect(screen.getByText(/Maisons : non calculées/)).toHaveTextContent('maisons possibles')
  })

  it('PRD § 8 : cartes Soleil, Lune et Ascendant d’un thème complet', () => {
    monter(
      signeSolaire([
        {
          signe: 'Leo',
          ascendant: { signe: 'Vir', fraction: 0.4 },
          milieuDuCiel: { signe: 'Gem', fraction: 0.6 },
        },
      ]),
    )
    for (const name of ['Signe solaire', 'Lune', 'Ascendant']) {
      expect(within(screen.getByRole('region', { name })).getByRole('heading')).toBeInTheDocument()
    }
  })

  it('FR-10 : la roue montre le Soleil à sa longitude, et chaque secteur se choisit', () => {
    monter()
    expect(screen.getByRole('button', { name: /^Soleil.*, longitude/ })).toBeInTheDocument()
    expect(screen.getAllByRole('button', { name: /largeur/ })).toHaveLength(13)
  })

  it('FR-04 : avec deux occurrences, aucun thème complet, et des secteurs sans bouton', () => {
    monter(
      signeSolaire(
        [
          { signe: 'Lib', fold: 0 },
          { signe: 'Lib', fold: 1 },
        ],
        { local_time_kind: 'ambiguous' },
      ),
    )
    expect(screen.queryByRole('table', { name: /Positions/ })).toBeNull()
    expect(screen.getAllByRole('img', { name: /largeur/ })).toHaveLength(13)
    expect(screen.queryAllByRole('button', { name: /largeur/ })).toHaveLength(0)
    expect(screen.getByRole('link', { name: 'tableau des 13 signes' })).toHaveAttribute('href', '#/roue')
  })

  it('aucune description de la personne : le résultat renvoie à la fiche, proposition symbolique', () => {
    monter()
    const phrase = screen.getByText(/Aucune description de votre personnalité/)
    expect(phrase).toHaveTextContent('propositions symboliques')
    expect(screen.getByRole('link', { name: 'fiche Lion' })).toHaveAttribute('href', '#/fiches/Leo')
  })

  it('FR-03 : deux signes possibles, deux fiches proposées, dans l’ordre du temps, sans préférence', () => {
    monter(
      signeSolaire([{ signe: 'Oph', fraction: 0.0005, possibles: ['Sco', 'Oph'] }], {
        time_status: 'uncertain',
      }),
    )
    const fichesProposees = screen.getAllByRole('link', { name: /^fiche / })
    expect(fichesProposees.map((lien) => lien.getAttribute('href'))).toEqual([
      '#/fiches/Sco',
      '#/fiches/Oph',
    ])
  })

  it('réserves : résultat conditionnel et fuseau d’avant 1970', () => {
    monter(
      signeSolaire([{ signe: 'Leo', conditionnel: true }], {
        timezone_caveat: 'zone_history_may_be_merged_before_1970',
      }),
    )
    expect(screen.getByText(/Résultat conditionnel/)).toBeInTheDocument()
    // Décision 0011 : la réserve est aussi à côté du décalage, avec son effet possible.
    expect(screen.getByText(/Décalage à contrôler/)).toHaveTextContent(/l’Ascendant.*maisons/)
    expect(screen.getByText(/Réserve : avant 1970/)).toBeInTheDocument()
  })

  it('le manifeste du calcul est consultable', () => {
    monter()
    const manifeste = screen.getByText('Manifeste du calcul').closest('details')!
    expect(manifeste.textContent).toMatch(/model_b_iau_ecliptic_j2000_v1/)
    expect(manifeste.textContent).toMatch(/chart_input_hash/)
  })
})
