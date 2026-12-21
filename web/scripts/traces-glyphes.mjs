/**
 * Tracés des glyphes pour les exports (FR-16 : « glyphes convertis en tracés »).
 *
 * Lit les contours dans les polices Noto Sans Symbols déjà installées (@fontsource, licence OFL)
 * et les rend centrés sur leur boîte, pour un cadratin de 1000, axe vertical vers le bas.
 * Usage : `node scripts/traces-glyphes.mjs`, qui écrit src/export/traces.json ; un test
 * contrôle que ce fichier se régénère à l'identique.
 */
import { readFileSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { inflateSync } from 'node:zlib'

/** Les 13 signes dans l'ordre du cercle, les dix objets, puis le nœud et l'apogée lunaires. */
const GLYPHES = [...'♈♉♊♋♌♍♎♏⛎♐♑♒♓☉☽☿♀♂♃♄♅♆♇☊⚸']
const POLICES = [
  'noto-sans-symbols/files/noto-sans-symbols-symbols-400-normal.woff',
  'noto-sans-symbols-2/files/noto-sans-symbols-2-symbols-400-normal.woff',
]

const RACINE = join(dirname(fileURLToPath(import.meta.url)), '..')

function tables(chemin) {
  const woff = readFileSync(join(RACINE, 'node_modules/@fontsource', chemin))
  const lues = {}
  for (let rang = 0; rang < woff.readUInt16BE(12); rang += 1) {
    const entree = 44 + 20 * rang
    const debut = woff.readUInt32BE(entree + 4)
    const comprimee = woff.readUInt32BE(entree + 8)
    const donnees = woff.subarray(debut, debut + comprimee)
    lues[woff.toString('latin1', entree, entree + 4)] =
      comprimee < woff.readUInt32BE(entree + 12) ? inflateSync(donnees) : donnees
  }
  return lues
}

/** Numéro de glyphe d'un caractère, par la sous-table 12 ; 0 s'il manque dans la police. */
function numero({ cmap }, caractere) {
  const code = caractere.codePointAt(0)
  for (let rang = 0; rang < cmap.readUInt16BE(2); rang += 1) {
    const table = cmap.readUInt32BE(8 + 8 * rang)
    if (cmap.readUInt16BE(table) !== 12) continue
    for (let groupe = 0; groupe < cmap.readUInt32BE(table + 12); groupe += 1) {
      const place = table + 16 + 12 * groupe
      const premier = cmap.readUInt32BE(place)
      if (code >= premier && code <= cmap.readUInt32BE(place + 4)) {
        return cmap.readUInt32BE(place + 8) + code - premier
      }
    }
  }
  return 0
}

/** Contours d'un glyphe : listes de points [x, y, surLaCourbe]. */
function contours(police, id) {
  const { glyf, loca, head } = police
  const decalage = (rang) =>
    head.readInt16BE(50) === 0 ? loca.readUInt16BE(2 * rang) * 2 : loca.readUInt32BE(4 * rang)
  if (decalage(id) === decalage(id + 1)) return []
  let place = decalage(id)
  const nombre = glyf.readInt16BE(place)
  place += 10
  if (nombre < 0) {
    const assembles = []
    for (let drapeaux = 0x20; drapeaux & 0x20; ) {
      drapeaux = glyf.readUInt16BE(place)
      const composant = glyf.readUInt16BE(place + 2)
      // Seuls les composants déplacés sans échelle servent ici ; un autre cas arrête le script.
      if (!(drapeaux & 0x2) || drapeaux & 0xc8) throw new Error('glyphe composé non pris en charge')
      const [dx, dy] =
        drapeaux & 0x1
          ? [glyf.readInt16BE(place + 4), glyf.readInt16BE(place + 6)]
          : [glyf.readInt8(place + 4), glyf.readInt8(place + 5)]
      place += drapeaux & 0x1 ? 8 : 6
      for (const contour of contours(police, composant)) {
        assembles.push(contour.map(([x, y, sur]) => [x + dx, y + dy, sur]))
      }
    }
    return assembles
  }
  const fins = Array.from({ length: nombre }, (_, rang) => glyf.readUInt16BE(place + 2 * rang))
  place += 2 * nombre
  place += 2 + glyf.readUInt16BE(place)
  const total = fins[nombre - 1] + 1
  const drapeaux = []
  while (drapeaux.length < total) {
    const drapeau = glyf[place++]
    drapeaux.push(drapeau)
    if (drapeau & 8) for (let fois = glyf[place++]; fois > 0; fois -= 1) drapeaux.push(drapeau)
  }
  const axe = (court, meme) => {
    let valeur = 0
    return drapeaux.map((drapeau) => {
      if (drapeau & court) valeur += drapeau & meme ? glyf[place++] : -glyf[place++]
      else if (!(drapeau & meme)) {
        valeur += glyf.readInt16BE(place)
        place += 2
      }
      return valeur
    })
  }
  const xs = axe(2, 16)
  const ys = axe(4, 32)
  const points = drapeaux.map((drapeau, rang) => [xs[rang], ys[rang], (drapeau & 1) === 1])
  return fins.map((fin, rang) => points.slice(rang === 0 ? 0 : fins[rang - 1] + 1, fin + 1))
}

function trace(police, id) {
  const formes = contours(police, id)
  const tous = formes.flat()
  const milieu = (rang) => {
    const valeurs = tous.map((point) => point[rang])
    return (Math.min(...valeurs) + Math.max(...valeurs)) / 2
  }
  const [cx, cy, echelle] = [milieu(0), milieu(1), 1000 / police.head.readUInt16BE(18)]
  const ecrire = ([x, y]) =>
    `${Math.round((x - cx) * echelle)} ${Math.round((cy - y) * echelle)}`
  const entre = (a, b) => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, true]
  return formes
    .map((points) => {
      // Courbes quadratiques : entre deux points hors courbe, le point milieu est sur la courbe.
      const depart = points.findIndex((point) => point[2])
      const suite =
        depart < 0
          ? [entre(points.at(-1), points[0]), ...points]
          : [...points.slice(depart), ...points.slice(0, depart)]
      let chemin = `M${ecrire(suite[0])}`
      for (let rang = 1; rang < suite.length; rang += 1) {
        const point = suite[rang]
        if (point[2]) {
          chemin += `L${ecrire(point)}`
          continue
        }
        const suivant = suite[(rang + 1) % suite.length]
        chemin += `Q${ecrire(point)} ${ecrire(suivant[2] ? suivant : entre(point, suivant))}`
        if (suivant[2]) rang += 1
      }
      return `${chemin}Z`
    })
    .join('')
}

export function tracesGlyphes() {
  const polices = POLICES.map(tables)
  return Object.fromEntries(
    GLYPHES.map((caractere) => {
      const police = polices.find((candidate) => numero(candidate, caractere) !== 0)
      if (police === undefined) throw new Error(`glyphe absent des polices : ${caractere}`)
      return [caractere, trace(police, numero(police, caractere))]
    }),
  )
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  writeFileSync(
    join(RACINE, 'src/export/traces.json'),
    `${JSON.stringify(tracesGlyphes(), null, 2)}\n`,
  )
}
