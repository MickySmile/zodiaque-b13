import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { tracesGlyphes } from '../../scripts/traces-glyphes.mjs'
import { FAMILLES } from '../astres.ts'
import { PageRoue } from '../ecrans/PageRoue.tsx'
import { roue } from '../essais/jeux.ts'
import { RoueB13 } from '../roue/RoueB13.tsx'
import { telecharger } from './fichier.ts'
import { HAUTEUR, LARGEUR, composerPdf, composerSvg } from './image.ts'
import type { Planche } from './image.ts'
import traces from './traces.json'

vi.mock('./fichier.ts', () => ({ telecharger: vi.fn() }))
afterEach(() => vi.clearAllMocks())

const ASTRES = [
  { id: 'Sun', nom: 'Soleil', glyphe: '☉', longitude_deg: 12, valeur: '3°' },
  { id: 'Mars', nom: 'Mars', glyphe: '♂', longitude_deg: 101, valeur: '9°R' },
]

function composer(naissance = 'Naissance : saisie d’essai', reste: Partial<Planche> = {}) {
  const { container } = render(
    <RoueB13
      donnees={roue()}
      astres={ASTRES}
      aspects={[
        {
          id: 'Sun-square-Mars',
          nom: 'Soleil carré Mars',
          famille: 'square',
          extremites: [
            { cle: 'astre:Sun', longitude_deg: 12 },
            { cle: 'astre:Mars', longitude_deg: 101 },
          ],
        },
      ]}
      selection="astre:Sun"
      onSelection={() => {}}
    />,
  )
  const source = composerSvg(container.querySelector('svg')!, {
    titre: 'Thème <B13>',
    naissance,
    statut: 'candidat',
    secteurs: roue().signs,
    astres: ASTRES,
    familles: FAMILLES,
    date: '01/01/2000',
    ...reste,
  })
  const lu = new DOMParser().parseFromString(source, 'image/svg+xml')
  return { source, lu }
}

describe('FR-16 : export de la roue', () => {
  it('FR-16 : les tracés des 23 glyphes se régénèrent à l’identique depuis les polices', () => {
    expect(tracesGlyphes()).toEqual(traces)
    expect(Object.keys(traces)).toHaveLength(23)
  })

  it('FR-16 : SVG valide, autonome, au format 2 000 × 2 140', () => {
    const { source, lu } = composer()
    expect(lu.querySelector('parsererror')).toBeNull()
    expect(lu.documentElement.getAttribute('viewBox')).toBe(`0 0 ${LARGEUR} ${HAUTEUR}`)
    // Ni variable CSS, ni règle d'écran, ni adresse extérieure, ni commande.
    expect(source).not.toMatch(/var\(|@media|url\(|href=/)
    expect(lu.querySelector('[role="button"], [tabindex], [aria-pressed]')).toBeNull()
    expect(source).not.toMatch(/:\s*none"|fill:none"/)
    expect(source).toContain('stroke-width: 2px')
  })

  it('FR-16 : glyphes en tracés, jamais en caractères ; légende complète', () => {
    const { lu } = composer()
    const texte = lu.documentElement.textContent!
    expect(texte).not.toMatch(/[♈-♓⛎☉☽☿♀♂♃♄♅♆♇]/u)
    // 13 signes et 2 astres, chacun sur la roue et dans la légende.
    expect(lu.querySelectorAll('path.trace')).toHaveLength(2 * (13 + ASTRES.length))
    for (const attendu of [
      ...roue().signs.map(({ name }) => name),
      ...FAMILLES.map(({ nom }) => nom),
      'Soleil',
      'Thème <B13>',
      'saisie d’essai',
      'Statut des données : candidat',
      'écliptique moyen J2000 fixe',
    ]) {
      expect(texte).toContain(attendu)
    }
  })

  it('FR-16 : l’image du témoin et celle d’une heure incertaine disent leurs propres conventions', () => {
    const b13 = composer().lu.documentElement.textContent!
    expect(b13).toContain('frontières UAI')
    expect(b13).toContain('Image créée le 01/01/2000')
    const temoin = composer(undefined, { temoin: true, reserve: ['Signes possibles : Lune, A ou B.'] })
    expect(temoin.lu.documentElement.textContent).toContain('12 secteurs égaux de 30° depuis 0°')
    expect(temoin.lu.documentElement.textContent).not.toContain('frontières UAI')
    expect(temoin.lu.documentElement.textContent).toContain('Signes possibles : Lune, A ou B.')
  })

  it('FR-16 : PDF — la table des objets pointe sur chaque objet', async () => {
    const octets = new Uint8Array(await composerPdf(new Uint8Array([0xff, 0xd8, 0xff, 0xd9])).arrayBuffer())
    const texte = new TextDecoder('latin1').decode(octets)
    expect(texte.startsWith('%PDF-1.4')).toBe(true)
    const debuts = [...texte.matchAll(/^(\d{10}) 00000 n/gm)].map(([, debut]) => Number(debut))
    expect(debuts).toHaveLength(5)
    debuts.forEach((debut, rang) => expect(texte.slice(debut)).toMatch(new RegExp(`^${rang + 1} 0 obj`)))
    const table = Number(/startxref\n(\d+)/.exec(texte)![1])
    expect(texte.slice(table)).toMatch(/^xref/)
  })

  it('FR-16 : nom de fichier neutre ; sans naissance, le fichier le dit', async () => {
    render(<PageRoue roue={roue()} statut="candidate" />)
    await userEvent.click(screen.getByRole('button', { name: 'Exporter en SVG' }))
    await waitFor(() => expect(telecharger).toHaveBeenCalledOnce())
    const [fichier, nom] = vi.mocked(telecharger).mock.calls[0]
    expect(nom).toBe('roue-13-signes.svg')
    expect(await fichier.text()).toContain('Aucune donnée de naissance')
    expect(screen.getByText('Fichier créé.')).toBeInTheDocument()
  })

  it('FR-16 : un échec est dit, sans fichier', async () => {
    // jsdom ne sait pas peindre une image : le PNG échoue ici, comme dans un navigateur bridé.
    vi.stubGlobal('URL', { createObjectURL: () => 'blob:essai', revokeObjectURL: () => {} })
    render(<PageRoue roue={roue()} statut="candidate" />)
    await userEvent.click(screen.getByRole('button', { name: 'Exporter en PNG' }))
    expect(await screen.findByText(/n’a pas pu être créé/)).toBeInTheDocument()
    expect(telecharger).not.toHaveBeenCalled()
    vi.unstubAllGlobals()
  })
})
