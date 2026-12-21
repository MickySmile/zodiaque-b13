import type { Sector } from '../api/types.ts'
import type { AstreRoue } from '../roue/RoueB13.tsx'
import cssRoue from '../roue/roue.css?raw'
import cssJetons from '../styles/jetons.css?raw'
import traces from './traces.json'

/** Format des exports (annexe § H) : 2 000 × 2 140, la roue puis ce qu'il faut pour la lire. */
export const LARGEUR = 2000
export const HAUTEUR = 2140
const ROUE = { x: 260, y: 236, taille: 1480 }

export interface Planche {
  titre: string
  /** Rappel de la saisie, ou absence déclarée de donnée de naissance. */
  naissance: string
  statut: string
  secteurs: readonly Sector[]
  astres: readonly AstreRoue[]
  familles: readonly { famille: string; nom: string }[]
  /** Jour de création de l'image, en toutes lettres : l'export est daté (PRD § 4). */
  date: string
  /** Secteurs du témoin 12 × 30° : la convention écrite n'est pas celle des 13 signes. */
  temoin?: boolean
  maisons?: boolean
  /** Lignes à lire avec le dessin quand l'heure est incertaine. */
  reserve?: readonly string[]
}

const TRACES: Record<string, string> = traces
/** Tailles de roue.css : les textes deviennent des tracés de même corps. */
const CORPS = { glyphe: 36, 'etiquette-glyphe': 34 } as const

/** Jetons du thème clair : un export se lit sur du blanc, quel que soit le thème à l'écran. */
function jetonsClairs(): Map<string, string> {
  const racine = cssJetons.slice(cssJetons.indexOf(':root {'), cssJetons.indexOf(':root[data-theme'))
  return new Map(
    [...racine.matchAll(/(--[\w-]+):\s*([^;]+);/g)].map(([, nom, valeur]) => [nom, valeur.trim()]),
  )
}

function echapper(texte: string): string {
  return texte.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;')
}

function trace(caractere: string, x: number, y: number, corps: number): string {
  return `<path class="trace" d="${TRACES[caractere]}" transform="translate(${x} ${y}) scale(${corps / 1000})"/>`
}

/** Le dessin à l'écran, sans ses commandes : ni sélection, ni focus, ni zone de clic. */
function dessinNu(svg: SVGSVGElement): string {
  const copie = svg.cloneNode(true) as SVGSVGElement
  copie.querySelectorAll('.glyphe-seul, .focus, .halo, .prise').forEach((element) => element.remove())
  for (const element of copie.querySelectorAll('*')) {
    for (const nom of ['role', 'tabindex', 'aria-pressed', 'aria-label', 'data-lie', 'data-choisi']) {
      element.removeAttribute(nom)
    }
  }
  for (const [classe, corps] of Object.entries(CORPS)) {
    copie.querySelectorAll(`text.${classe}`).forEach((texte) => {
      const caractere = [...(texte.textContent ?? '')][0]
      if (!(caractere in TRACES)) return
      const chemin = document.createElementNS('http://www.w3.org/2000/svg', 'path')
      chemin.setAttribute('class', 'trace')
      chemin.setAttribute('d', TRACES[caractere])
      chemin.setAttribute(
        'transform',
        `translate(${texte.getAttribute('x')} ${texte.getAttribute('y')}) scale(${corps / 1000})`,
      )
      texte.replaceWith(chemin)
    })
  }
  const serialiseur = new XMLSerializer()
  return [...copie.children].map((enfant) => serialiseur.serializeToString(enfant)).join('')
}

/** Légende : chaque entrée à sa place dans une grille de `colonnes`, à partir de `y`. */
function grille(entrees: string[], y: number, colonnes: number, pas = 44): string {
  return entrees
    .map((contenu, rang) => {
      const x = 140 + (rang % colonnes) * (1760 / colonnes)
      return `<g transform="translate(${x.toFixed(1)} ${y + Math.floor(rang / colonnes) * pas})">${contenu}</g>`
    })
    .join('')
}

/** SVG autonome : styles inclus, glyphes en tracés, aucune ressource extérieure. */
export function composerSvg(svg: SVGSVGElement, planche: Planche): string {
  const { titre, naissance, statut, secteurs, astres, familles, date } = planche
  const jetons = jetonsClairs()
  const [origineX, origineY, taille] = svg.getAttribute('viewBox')!.split(' ').map(Number)
  const echelle = ROUE.taille / taille
  const styles = cssRoue
    .replace(/\/\*[\s\S]*?\*\//g, '')
    .replace(/@media[^{]*\{(?:[^{}]*\{[^{}]*\})*[^{}]*\}/g, '')
  const legende = [
    grille(
      secteurs.map(
        ({ sign_id, glyph, name }) =>
          `<rect y="-15" width="30" height="30" style="fill:var(--secteur-${sign_id.toLowerCase()})"/>${trace(
            glyph,
            56,
            0,
            30,
          )}<text x="84">${echapper(name)}</text>`,
      ),
      1748,
      5,
    ),
    grille(
      astres.map(({ glyphe, nom }) => `${trace(glyphe, 15, 0, 30)}<text x="44">${echapper(nom)}</text>`),
      1890,
      // Avec les points optionnels, douze entrées tiennent sur les deux mêmes rangées.
      astres.length > 10 ? 6 : 5,
    ),
    grille(
      familles.map(
        ({ famille, nom }) =>
          `<g class="aspect ${famille}"><line class="corde" x1="0" y1="0" x2="60" y2="0"/></g><text x="76">${echapper(nom)}</text>`,
      ),
      1986,
      5,
    ),
  ].join('')
  const lignes = [
    ['titre', 70, titre],
    ['', 118, naissance],
    ['', 154, `Statut des données : ${statut}. Image créée le ${date}. Les noms de signes et de maisons sont des conventions.`],
    ...(planche.reserve ?? []).map((texte, rang) => ['petit', 188 + 26 * rang, texte] as const),
    ['petit', 2028, `Conventions : écliptique moyen J2000 fixe, ${
      planche.temoin
        ? '12 secteurs égaux de 30° depuis 0°'
        : 'frontières UAI (réalisation Skyfield / Roman 1987, VI/42)'
    }, dix objets en positions astrométriques géocentriques,`],
    ['petit', 2055, `classement par la longitude seule, début inclus, fin exclue.${
      planche.maisons ? ' Douze maisons égales de 30° depuis l’Ascendant.' : ''
    }`],
    ['petit', 2082, familles.length > 0
      ? 'Orbes : conjonction et opposition 6°, carré et trigone 5°, sextile 4° ; 3° avec un angle. Les couleurs distinguent des familles, pas une valeur.'
      : ''],
    ['petit', 2109, 'Le calcul classe des positions ; toute lecture symbolique est une proposition.'],
  ] as const
  const document_ = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${LARGEUR} ${HAUTEUR}" width="${LARGEUR}" height="${HAUTEUR}" role="img" aria-label="${echapper(titre)}">
<style>${styles}
.roue { font-family: var(--police-texte); }
.planche text { fill: var(--texte); font-family: var(--police-texte); font-size: 26px; dominant-baseline: central; }
.planche .titre { font-size: 48px; font-weight: 700; }
.planche .petit { fill: var(--texte-secondaire); font-size: 22px; }
.trace { fill: var(--texte); }</style>
<rect width="${LARGEUR}" height="${HAUTEUR}" style="fill:var(--surface)"/>
<g class="roue" transform="translate(${ROUE.x} ${ROUE.y}) scale(${echelle.toFixed(5)}) translate(${-origineX} ${-origineY})">${dessinNu(svg)}</g>
<g class="planche">${lignes
    .map(([classe, y, texte]) => `<text class="${classe}" x="140" y="${y}">${echapper(texte)}</text>`)
    .join('')}<g class="roue">${legende}</g></g>
</svg>`
  // Les visionneuses hors navigateur ne lisent pas les variables CSS : chacune est remplacée.
  return document_.replace(/var\((--[\w-]+)\)/g, (_, nom: string) =>
    (jetons.get(nom) ?? 'none').replace(/"/g, "'"),
  )
}

/** Dessine le SVG dans une image matricielle. */
export async function peindre(svg: string, type: 'image/png' | 'image/jpeg'): Promise<Blob> {
  const adresse = URL.createObjectURL(new Blob([svg], { type: 'image/svg+xml' }))
  try {
    const image = new Image()
    image.src = adresse
    await image.decode()
    const toile = document.createElement('canvas')
    toile.width = LARGEUR
    toile.height = HAUTEUR
    const contexte = toile.getContext('2d')
    if (contexte === null) throw new Error('dessin matriciel indisponible')
    contexte.drawImage(image, 0, 0, LARGEUR, HAUTEUR)
    return await new Promise((resoudre, rejeter) =>
      toile.toBlob(
        (blob) => (blob ? resoudre(blob) : rejeter(new Error('image non produite'))),
        type,
        0.92,
      ),
    )
  } finally {
    URL.revokeObjectURL(adresse)
  }
}

/**
 * PDF d'une page A4 qui contient l'image, écrit à la main pour ne pas ajouter de dépendance.
 * shortcut: le texte n'y est pas sélectionnable, passer à une bibliothèque PDF si on le demande.
 */
export function composerPdf(jpeg: Uint8Array<ArrayBuffer>): Blob {
  const [page, marge] = [{ l: 595.28, h: 841.89 }, 20]
  const largeur = page.l - 2 * marge
  const hauteur = (largeur * HAUTEUR) / LARGEUR
  const contenu = `q ${largeur.toFixed(2)} 0 0 ${hauteur.toFixed(2)} ${marge} ${(
    (page.h - hauteur) /
    2
  ).toFixed(2)} cm /I Do Q`
  const encodeur = new TextEncoder()
  const morceaux: Uint8Array<ArrayBuffer>[] = []
  let taille = 0
  const ecrire = (morceau: string | Uint8Array<ArrayBuffer>) => {
    const octets = typeof morceau === 'string' ? encodeur.encode(morceau) : morceau
    morceaux.push(octets)
    taille += octets.length
  }
  const debuts: number[] = []
  const objet = (corps: () => void) => {
    debuts.push(taille)
    ecrire(`${debuts.length} 0 obj\n`)
    corps()
    ecrire('\nendobj\n')
  }
  ecrire('%PDF-1.4\n')
  objet(() => ecrire('<< /Type /Catalog /Pages 2 0 R /Lang (fr) >>'))
  objet(() => ecrire('<< /Type /Pages /Kids [3 0 R] /Count 1 >>'))
  objet(() =>
    ecrire(
      `<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ${page.l} ${page.h}] /Contents 4 0 R /Resources << /XObject << /I 5 0 R >> >> >>`,
    ),
  )
  objet(() => ecrire(`<< /Length ${contenu.length} >>\nstream\n${contenu}\nendstream`))
  objet(() => {
    ecrire(
      `<< /Type /XObject /Subtype /Image /Width ${LARGEUR} /Height ${HAUTEUR} /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length ${jpeg.length} >>\nstream\n`,
    )
    ecrire(jpeg)
    ecrire('\nendstream')
  })
  const table = taille
  ecrire(
    `xref\n0 ${debuts.length + 1}\n0000000000 65535 f \n${debuts
      .map((debut) => `${String(debut).padStart(10, '0')} 00000 n \n`)
      .join('')}trailer\n<< /Size ${debuts.length + 1} /Root 1 0 R >>\nstartxref\n${table}\n%%EOF\n`,
  )
  return new Blob(morceaux, { type: 'application/pdf' })
}
