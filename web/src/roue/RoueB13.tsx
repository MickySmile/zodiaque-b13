import { useId } from 'react'
import type { KeyboardEvent } from 'react'
import type { AspectKind, Sector, WheelData } from '../api/types.ts'
import { ANGLES } from '../astres.ts'
import { degres, glypheTexte } from '../formats.ts'
import {
  ANNEAUX,
  CADRE,
  CADRE_ANGLES,
  CENTRE,
  R,
  coordonnees,
  placerEtiquettes,
  point,
  secteur,
  wrap,
} from './geometrie.ts'
import type { Point } from './geometrie.ts'
import './roue.css'

/** Astre à placer sur la roue. Sa longitude vient de l'API ; elle n'est jamais modifiée ici. */
export interface AstreRoue {
  id: string
  nom: string
  glyphe: string
  longitude_deg: number
  /** Valeur courte à écrire sous le glyphe (degrés révolus après l'entrée, « R » si rétrograde). */
  valeur?: string
  /** Précision ajoutée au nom accessible (« 12,3° après l'entrée dans le signe »). */
  detail?: string
}

/** FR-08 : longitudes B des quatre angles, telles que l'API les rend. */
export interface AnglesRoue {
  ascendant: number
  descendant: number
  midheaven: number
  imum_coeli: number
}

/** FR-09 : une corde entre deux longitudes vraies, jamais entre deux étiquettes. */
export interface AspectRoue {
  id: string
  nom: string
  famille: AspectKind
  /** Clés de sélection des deux points (« astre:Sun », « angle:ascendant ») et leurs longitudes. */
  extremites: readonly [{ cle: string; longitude_deg: number }, { cle: string; longitude_deg: number }]
}

interface Props {
  donnees: WheelData
  /** FR-14 : mêmes points, mêmes maisons ; seuls les secteurs changent. */
  temoin?: boolean
  /** Vue détaillée : graduation au degré et valeurs près des astres (annexe § H). */
  detaillee?: boolean
  aspects?: readonly AspectRoue[]
  astres?: AstreRoue[]
  /** Avec les angles, la roue est orientée sur l'Ascendant ; sans eux, sur 0° (décision 0012). */
  angles?: AnglesRoue | null
  /** Cuspides des 12 maisons, de la maison 1 à la maison 12. */
  maisons?: readonly number[] | null
  /** Clé « signe:… », « astre:… », « angle:… », « maison:… » ou « aspect:… ». */
  selection?: string | null
  /** FR-12 : facteurs d'une phrase du portrait, à surligner ensemble ; mêmes clés. */
  surlignes?: readonly string[]
  /** Sans cette fonction, les éléments sont des images nommées, pas des boutons. */
  onSelection?: (cle: string | null) => void
  /** Faux si la police des glyphes n'a pas pu être chargée : repli sur les identifiants. */
  glyphesDisponibles?: boolean
}

/** Écart minimal entre deux étiquettes d'astres, en degrés, au rayon des étiquettes. */
const ECART_ETIQUETTES = 11

/**
 * Glyphe et code d'un signe, côte à côte le long de l'anneau, texte droit. Tailles en unités du
 * dessin : elles donnent, sur une roue de 700 px, un glyphe d'environ 29 px (annexe § H : 24 à
 * 30 px). Un secteur trop étroit pour les deux ne garde que son glyphe : il n'est jamais élargi.
 */
const LARGEUR_GLYPHE = 36
const LARGEUR_CODE = 30
const ESPACE = 8
const ARC_MIN_GLYPHE_ET_CODE = LARGEUR_GLYPHE + LARGEUR_CODE + 2 * ESPACE + 2
const MILIEU_ANNEAU = (ANNEAUX.signesInterieur + ANNEAUX.signesExterieur) / 2

const GRADUATIONS = Array.from({ length: 360 }, (_, degre) => degre)
/**
 * Longitudes chiffrées sous la graduation, sur l'échelle continue. Le pas de 45° évite qu'on y
 * lise une grille de douze secteurs de 30°.
 */
const PAS_CHIFFRES = 45
const CHIFFRES = GRADUATIONS.filter((degre) => degre % PAS_CHIFFRES === 0)

const MILIEU_MAISONS = (ANNEAUX.maisonsInterieur + ANNEAUX.maisonsExterieur) / 2

interface PlacesDuNom {
  glyphe: Point
  code: Point | null
  seul: Point
}

/**
 * Où écrire le glyphe et le code d'un signe : autour du milieu du secteur, le glyphe du côté
 * par lequel on commence à lire (à gauche, ou au-dessus sur les flancs). Même règle pour les 13.
 */
function placerNom(signe: Sector, origine: number): PlacesDuNom {
  const milieu = signe.start_deg + signe.width_deg / 2
  const seul = point(milieu, MILIEU_ANNEAU, origine)
  const arc = (signe.width_deg * Math.PI * R * MILIEU_ANNEAU) / 180
  if (arc < ARC_MIN_GLYPHE_ET_CODE) return { glyphe: seul, code: null, seul }
  const entreCentres = LARGEUR_GLYPHE / 2 + ESPACE + LARGEUR_CODE / 2
  const total = LARGEUR_GLYPHE + ESPACE + LARGEUR_CODE
  const enDegres = (unites: number) => (unites * 180) / (Math.PI * R * MILIEU_ANNEAU)
  // Le couple est centré sur le milieu du secteur ; ses deux centres sont de part et d'autre.
  const versGlyphe = enDegres(total / 2 - LARGEUR_GLYPHE / 2)
  const versCode = enDegres(entreCentres) - versGlyphe
  const avant = { glyphe: point(milieu - versGlyphe, MILIEU_ANNEAU, origine), code: point(milieu + versCode, MILIEU_ANNEAU, origine) }
  const apres = { glyphe: point(milieu + versGlyphe, MILIEU_ANNEAU, origine), code: point(milieu - versCode, MILIEU_ANNEAU, origine) }
  const horizontal = Math.abs(avant.glyphe.x - avant.code.x) >= Math.abs(avant.glyphe.y - avant.code.y)
  const glypheDabord = horizontal ? avant.glyphe.x < avant.code.x : avant.glyphe.y < avant.code.y
  return { ...(glypheDabord ? avant : apres), seul }
}

/**
 * Roue du modèle B : 13 secteurs proportionnels aux largeurs reçues (FR-10), ou témoin 12 × 30°.
 * Construite à partir des données, jamais une illustration : une étiquette peut bouger, une
 * frontière ou une position jamais. Les 13 signes passent par le même tracé.
 */
export function RoueB13({
  donnees,
  temoin = false,
  detaillee = true,
  aspects = [],
  astres = [],
  angles = null,
  maisons = null,
  selection = null,
  surlignes = [],
  onSelection,
  glyphesDisponibles = true,
}: Props) {
  const titre = useId()
  const secteurs: Sector[] = temoin ? donnees.witness_signs : donnees.signs
  const origine = angles?.ascendant ?? 0
  const p = (longitude: number, fraction: number) => point(longitude, fraction, origine)
  const cadre = angles ? CADRE_ANGLES : CADRE
  const { signesInterieur, signesExterieur, graduationInterieur, repereExact } = ANNEAUX
  const places = placerEtiquettes(
    astres.map((astre) => astre.longitude_deg),
    ECART_ETIQUETTES,
  )

  // Avec une sélection à offrir, un élément est un bouton ; sinon une image nommée : un bouton
  // qui ne fait rien serait un leurre.
  const interactif = (cle: string) => {
    if (onSelection === undefined) return { role: 'img' }
    const agir = () => onSelection(selection === cle ? null : cle)
    return {
      role: 'button',
      tabIndex: 0,
      'aria-pressed': selection === cle,
      onClick: agir,
      onKeyDown: (evenement: KeyboardEvent<SVGGElement>) => {
        if (evenement.key === 'Enter' || evenement.key === ' ') {
          evenement.preventDefault()
          agir()
        }
      },
    }
  }
  /** Même chose pour un repère : sans sélection, il reste atteignable au clavier. */
  const repere = (cle: string) => ({ tabIndex: 0, ...interactif(cle) })
  // Un aspect choisi met en évidence ses deux points ; un point choisi, ses aspects (FR-11).
  const choisi = aspects.find(({ id }) => selection === `aspect:${id}`)
  const lie = (cle: string) =>
    choisi?.extremites.some((bout) => bout.cle === cle) || surlignes.includes(cle) || undefined

  return (
    <figure className="roue">
      <svg
        viewBox={`${cadre.origine} ${cadre.origine} ${cadre.taille} ${cadre.taille}`}
        role="group"
        aria-labelledby={titre}
      >
        <title id={titre}>
          {temoin
            ? 'Roue du témoin 12 × 30° : douze secteurs égaux, dans le même repère'
            : 'Roue du modèle B : 13 secteurs, chacun de la largeur calculée de son signe'}
        </title>

        <circle className="guide" cx={CENTRE} cy={CENTRE} r={repereExact * R} />

        <g className="graduation" aria-hidden="true">
          {GRADUATIONS.filter((degre) => detaillee || degre % 5 === 0).map((degre) => {
            const longueur = degre % 10 === 0 ? 1 : degre % 5 === 0 ? 0.6 : 0.35
            const debut = signesInterieur - longueur * (signesInterieur - graduationInterieur)
            const a = p(degre, debut)
            const b = p(degre, signesInterieur)
            return (
              <line
                key={degre}
                className={degre % 5 === 0 ? 'repere' : 'repere fin'}
                x1={a.x.toFixed(3)}
                y1={a.y.toFixed(3)}
                x2={b.x.toFixed(3)}
                y2={b.y.toFixed(3)}
              />
            )
          })}
          {/* Avec les maisons, leur anneau occupe la place des longitudes chiffrées. */}
          {(maisons ? [] : CHIFFRES).map((degre) => {
            const place = p(degre, ANNEAUX.chiffres)
            return (
              <text key={degre} className="chiffre" x={place.x.toFixed(3)} y={place.y.toFixed(3)}>
                {degre}°
              </text>
            )
          })}
        </g>

        {secteurs.map((signe) => {
          const nom = `${signe.name} : de ${degres(signe.start_deg)} à ${degres(
            signe.end_deg,
          )}, largeur ${degres(signe.width_deg)}`
          return (
            <g
              key={signe.sign_id}
              className="signe"
              data-sign-id={signe.sign_id}
              data-lie={lie(`signe:${signe.sign_id}`)}
              aria-label={nom}
              {...interactif(`signe:${signe.sign_id}`)}
            >
              <title className="nom-complet">{signe.name}</title>
              <path
                className="secteur"
                d={secteur(signe.start_deg, signe.width_deg, signesInterieur, signesExterieur, origine)}
                style={{ fill: `var(--secteur-${signe.sign_id.toLowerCase()})` }}
              />
              <path
                className="focus"
                d={secteur(signe.start_deg, signe.width_deg, signesInterieur, signesExterieur, origine)}
              />
            </g>
          )
        })}

        {/*
          Glyphes et codes : un calque à part, hors des boutons. Le nom accessible d'un secteur
          est son nom complet et ses bornes ; ce calque n'est qu'un repère visuel.
        */}
        <g className="noms" aria-hidden="true">
          {secteurs.map((signe) => {
            const place = placerNom(signe, origine)
            const glyphe = glyphesDisponibles ? glypheTexte(signe.glyph) : signe.sign_id
            return (
              <g
                key={signe.sign_id}
                className="nom"
                data-nom-de={signe.sign_id}
                data-choisi={selection === `signe:${signe.sign_id}` || lie(`signe:${signe.sign_id}`) === true}
              >
                <text className="glyphe" x={place.glyphe.x.toFixed(3)} y={place.glyphe.y.toFixed(3)}>
                  {glyphe}
                </text>
                <text
                  className="abreviation"
                  x={(place.code ?? place.seul).x.toFixed(3)}
                  y={(place.code ?? place.seul).y.toFixed(3)}
                >
                  {place.code === null || !glyphesDisponibles ? '' : signe.sign_id}
                </text>
                {/* Petit écran : le code est masqué, le glyphe revient au milieu du secteur. */}
                <text className="glyphe-seul" x={place.seul.x.toFixed(3)} y={place.seul.y.toFixed(3)}>
                  {glyphe}
                </text>
              </g>
            )
          })}
        </g>

        <g className="frontieres" aria-hidden="true">
          {secteurs.map((signe) => {
            const a = p(signe.start_deg, signesInterieur)
            const b = p(signe.start_deg, signesExterieur)
            return (
              <line
                key={signe.sign_id}
                className="frontiere"
                x1={a.x.toFixed(3)}
                y1={a.y.toFixed(3)}
                x2={b.x.toFixed(3)}
                y2={b.y.toFixed(3)}
              />
            )
          })}
        </g>
        <circle className="bord" cx={CENTRE} cy={CENTRE} r={signesExterieur * R} />
        <circle className="bord" cx={CENTRE} cy={CENTRE} r={signesInterieur * R} />

        {maisons && (
          <g className="maisons">
            {maisons.map((cuspide, rang) => {
              const suivante = maisons[(rang + 1) % maisons.length]
              const a = p(cuspide, ANNEAUX.maisonsInterieur)
              const b = p(cuspide, ANNEAUX.maisonsExterieur)
              const numero = p(cuspide + wrap(suivante - cuspide) / 2, MILIEU_MAISONS)
              return (
                <g
                  key={rang}
                  className="maison"
                  data-maison={rang + 1}
                  data-lie={lie(`maison:${rang + 1}`)}
                  {...repere(`maison:${rang + 1}`)}
                  aria-label={`Maison ${rang + 1} : de ${degres(cuspide)} à ${degres(suivante)}`}
                >
                  <line
                    className="limite-maison"
                    x1={a.x.toFixed(3)}
                    y1={a.y.toFixed(3)}
                    x2={b.x.toFixed(3)}
                    y2={b.y.toFixed(3)}
                  />
                  <circle className="halo" cx={numero.x.toFixed(3)} cy={numero.y.toFixed(3)} r={18} />
                  <text className="numero-maison" x={numero.x.toFixed(3)} y={numero.y.toFixed(3)}>
                    {rang + 1}
                  </text>
                </g>
              )
            })}
          </g>
        )}

        {aspects.length > 0 && (
          <g className="aspects">
            <circle className="disque" cx={CENTRE} cy={CENTRE} r={ANNEAUX.aspects * R} />
            {aspects.map(({ id, nom, famille, extremites }) => {
              const [a, b] = extremites.map((bout) => p(bout.longitude_deg, ANNEAUX.aspects))
              const trait = {
                x1: a.x.toFixed(3),
                y1: a.y.toFixed(3),
                x2: b.x.toFixed(3),
                y2: b.y.toFixed(3),
              }
              return (
                <g
                  key={id}
                  className={`aspect ${famille}`}
                  data-aspect-id={id}
                  data-lie={extremites.some((bout) => bout.cle === selection) || lie(`aspect:${id}`)}
                  aria-label={nom}
                  {...repere(`aspect:${id}`)}
                >
                  {/* Trait large et invisible : la corde se vise sans précision au pixel. */}
                  <line className="prise" {...trait} />
                  <line className="corde" {...trait} />
                </g>
              )
            })}
          </g>
        )}

        {astres.map((astre, rang) => {
          const exact = p(astre.longitude_deg, repereExact)
          const tige = p(astre.longitude_deg, repereExact + 0.03)
          const deplacee = Math.abs(places[rang] - astre.longitude_deg) > 1e-9
          const ancre = p(places[rang], ANNEAUX.etiquettesExterieur)
          const glyphe = p(places[rang], ANNEAUX.etiquettes + 0.03)
          const valeur = p(places[rang], ANNEAUX.etiquettes - 0.05)
          return (
            <g
              key={astre.id}
              className="astre"
              data-astre-id={astre.id}
              data-lie={lie(`astre:${astre.id}`)}
              {...repere(`astre:${astre.id}`)}
              aria-label={`${astre.nom}${detaillee && astre.valeur ? ` ${astre.valeur}` : ''}, longitude ${degres(astre.longitude_deg, 4)}${
                astre.detail ? `, ${astre.detail}` : ''
              }`}
            >
              {deplacee && (
                <line
                  className="rappel"
                  x1={exact.x.toFixed(3)}
                  y1={exact.y.toFixed(3)}
                  x2={ancre.x.toFixed(3)}
                  y2={ancre.y.toFixed(3)}
                />
              )}
              <path className="tige" d={`M ${coordonnees(exact)} L ${coordonnees(tige)}`} />
              <circle
                className="repere-exact"
                cx={exact.x.toFixed(3)}
                cy={exact.y.toFixed(3)}
                r={6}
              />
              {/* Anneau de focus : visible seulement quand le repère a le focus du clavier. */}
              <circle className="halo" cx={glyphe.x.toFixed(3)} cy={glyphe.y.toFixed(3)} r={30} />
              <text className="etiquette-glyphe" x={glyphe.x.toFixed(3)} y={glyphe.y.toFixed(3)}>
                {glyphesDisponibles ? glypheTexte(astre.glyphe) : astre.nom}
              </text>
              {detaillee && astre.valeur !== undefined && (
                <text className="etiquette-valeur" x={valeur.x.toFixed(3)} y={valeur.y.toFixed(3)}>
                  {astre.valeur}
                </text>
              )}
            </g>
          )
        })}

        {angles && (
          <g className="angles">
            {ANGLES.map(({ cle, nom, abrege, trait }) => {
              const longitude = angles[cle]
              const a = p(longitude, signesExterieur)
              const b = p(longitude, ANNEAUX.anglesExterieur)
              const texte = p(longitude, ANNEAUX.nomsAngles)
              return (
                <g
                  key={cle}
                  className={`angle ${trait}`}
                  data-angle={cle}
                  data-lie={lie(`angle:${cle}`)}
                  {...repere(`angle:${cle}`)}
                  aria-label={`${nom}, ${abrege}, longitude ${degres(longitude, 4)}`}
                >
                  <line x1={a.x.toFixed(3)} y1={a.y.toFixed(3)} x2={b.x.toFixed(3)} y2={b.y.toFixed(3)} />
                  <circle className="halo" cx={texte.x.toFixed(3)} cy={texte.y.toFixed(3)} r={26} />
                  <text className="nom-angle" x={texte.x.toFixed(3)} y={texte.y.toFixed(3)}>
                    {abrege}
                  </text>
                </g>
              )
            })}
          </g>
        )}
      </svg>
      <figcaption>
        <span>
          {temoin
            ? 'Témoin 12 × 30° : douze secteurs égaux. Positions, maisons et aspects sont ceux de B13.'
            : 'Treize secteurs, chacun de la largeur calculée de son signe.'}
        </span>{' '}
        {angles ? (
          <>
            <span>
              Ascendant à gauche, longitudes croissantes dans le sens inverse des aiguilles d’une
              montre.
            </span>{' '}
            <span>Douze maisons égales de 30° depuis l’Ascendant B, indépendantes des signes.</span>
          </>
        ) : (
          <>
            <span>
              Longitude 0° à gauche, longitudes croissantes dans le sens inverse des aiguilles
              d’une montre.
            </span>{' '}
            <span>La roue n’est pas orientée sur un Ascendant.</span>
          </>
        )}
      </figcaption>
    </figure>
  )
}
