import { useState } from 'react'
import type { RefObject } from 'react'
import { aujourdhui } from '../formats.ts'
import { libelleStatut } from '../statut/libelles.ts'
import type { StatutAffiche } from '../statut/libelles.ts'
import { telecharger } from './fichier.ts'
import { composerPdf, composerSvg, peindre } from './image.ts'
import type { Planche } from './image.ts'

interface Props extends Omit<Planche, 'statut' | 'date'> {
  /** Élément qui contient la roue affichée : l'export part du dessin, filtres compris. */
  dessin: RefObject<HTMLElement | null>
  /** Nom neutre, sans donnée de naissance. */
  nomFichier: string
  statut: StatutAffiche
}

/** FR-16 : image de la roue affichée, en SVG, PNG ou PDF, fabriquée dans le navigateur. */
export function Exports({ dessin, nomFichier, statut, ...planche }: Props) {
  const [etat, setEtat] = useState<'repos' | 'en-cours' | 'fait' | 'erreur'>('repos')

  async function exporter(format: 'svg' | 'png' | 'pdf') {
    setEtat('en-cours')
    try {
      const svg = composerSvg(dessin.current!.querySelector('svg')!, {
        ...planche,
        statut: libelleStatut(statut),
        date: aujourdhui(),
      })
      const fichier =
        format === 'svg'
          ? new Blob([svg], { type: 'image/svg+xml' })
          : format === 'png'
            ? await peindre(svg, 'image/png')
            : composerPdf(
                new Uint8Array(await (await peindre(svg, 'image/jpeg')).arrayBuffer()),
              )
      telecharger(fichier, `${nomFichier}.${format}`)
      setEtat('fait')
    } catch {
      setEtat('erreur')
    }
  }

  return (
    <div className="exports">
      <div className="rangee-boutons" role="group" aria-label="Exporter la roue affichée">
        {(['svg', 'png', 'pdf'] as const).map((format) => (
          <button
            key={format}
            type="button"
            className="secondaire"
            disabled={etat === 'en-cours'}
            onClick={() => void exporter(format)}
          >
            Exporter en {format.toUpperCase()}
          </button>
        ))}
      </div>
      <p className="aide">
        L’image reprend la roue telle qu’elle est affichée, avec cette mention : « {planche.naissance} ».
      </p>
      <p aria-live="polite" className="aide">
        {etat === 'fait' && 'Fichier créé.'}
        {etat === 'erreur' &&
          'Le fichier n’a pas pu être créé dans ce navigateur. Essayez l’export SVG.'}
      </p>
    </div>
  )
}
