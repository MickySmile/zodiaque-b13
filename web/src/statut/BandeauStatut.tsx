import { STATUTS } from './libelles.ts'
import type { StatutAffiche } from './libelles.ts'
import './statut.css'

export type { StatutAffiche }

export type Niveau = 'mesure' | 'convention' | 'interpretation'

export interface NiveauAffiche {
  niveau: Niveau
  /** Ce qui, dans la vue, relève de ce niveau. */
  objet: string
}

const NIVEAUX: Record<Niveau, { numero: string; libelle: string }> = {
  mesure: { numero: '01', libelle: 'Mesure / calcul' },
  convention: { numero: '02', libelle: 'Convention' },
  interpretation: { numero: '03', libelle: 'Interprétation' },
}

/**
 * FR-18 : statut des données et niveau de ce que la vue montre (piste Pédagogique).
 * Chaque badge porte un numéro et un libellé ; la couleur ne porte jamais l'information seule.
 */
export function BandeauStatut({
  statut,
  niveaux,
}: {
  statut: StatutAffiche
  niveaux: NiveauAffiche[]
}) {
  const { libelle, explication } = STATUTS[statut]
  return (
    <aside className="bandeau-statut" aria-label="Statut de ce qui est affiché">
      <p className="statut-donnees" data-statut={statut}>
        <span>Statut des données : </span>
        <strong>{libelle}</strong>
        <span className="statut-explication"> — {explication}</span>
      </p>
      {niveaux.length > 0 && (
        <ul className="niveaux">
          {niveaux.map(({ niveau, objet }) => (
            <li key={`${niveau}-${objet}`} className={`badge badge-${NIVEAUX[niveau].numero}`}>
              <span className="badge-numero">{NIVEAUX[niveau].numero}</span>{' '}
              <span className="badge-libelle">{NIVEAUX[niveau].libelle}</span>
              <span className="badge-objet">
                {' : '}
                {objet}
                {niveau === 'interpretation' && ' — proposition symbolique'}
              </span>
            </li>
          ))}
        </ul>
      )}
    </aside>
  )
}
