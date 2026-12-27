import { useEffect, useRef, useState } from 'react'
import { ApiError, api } from './api/client.ts'
import type { Api } from './api/client.ts'
import type { BirthRequest, Signs, SunSignResult, WheelData } from './api/types.ts'
import { Calendrier } from './ecrans/Calendrier.tsx'
import { Fiches } from './ecrans/Fiches.tsx'
import { PageRoue } from './ecrans/PageRoue.tsx'
import { Resultat } from './ecrans/Resultat.tsx'
import { Saisie } from './ecrans/Saisie.tsx'
import { AFFICHAGE_INITIAL } from './ecrans/affichage.ts'
import type { Affichage } from './ecrans/affichage.ts'
import { FORMULAIRE_VIDE, resumer } from './ecrans/formulaire.ts'
import type { Formulaire } from './ecrans/formulaire.ts'
import type { EtatPortrait } from './ecrans/Portrait.tsx'
import { telecharger } from './export/fichier.ts'
import { useGlyphesDisponibles } from './glyphes.ts'
import { ecrireSession, lireSession } from './session.ts'
import { BandeauStatut } from './statut/BandeauStatut.tsx'
import type { StatutAffiche } from './statut/BandeauStatut.tsx'

type Route = 'saisie' | 'resultat' | 'calendrier' | 'roue' | 'fiches'

const ROUTES: Record<string, Route> = {
  '': 'saisie',
  '#/': 'saisie',
  '#/resultat': 'resultat',
  '#/calendrier': 'calendrier',
  '#/roue': 'roue',
  '#/fiches': 'fiches',
}

/** Adresse d'une fiche : #/fiches/<identifiant du signe>. Le signe n'est pas une saisie. */
const FICHE = /^#\/fiches\/([A-Za-z]{1,8})$/

const NAVIGATION: { route: Route; hash: string; libelle: string }[] = [
  { route: 'saisie', hash: '#/', libelle: 'Mon signe' },
  { route: 'calendrier', hash: '#/calendrier', libelle: 'Calendrier' },
  { route: 'roue', hash: '#/roue', libelle: 'Roue' },
  { route: 'fiches', hash: '#/fiches', libelle: 'Fiches' },
]

/** Année proposée à l'ouverture du calendrier : celle de l'horloge du navigateur. */
const ANNEE_COURANTE = new Date().getFullYear()

function viserLeTitre() {
  document.querySelector<HTMLElement>('main h1')?.focus({ preventScroll: true })
}

function lire(hash: string): { route: Route; signe: string | null } {
  const fiche = FICHE.exec(hash)
  if (fiche !== null) return { route: 'fiches', signe: fiche[1] }
  return { route: ROUTES[hash] ?? 'saisie', signe: null }
}

/** Session en mémoire : rien n'est écrit dans l'adresse ni dans le stockage du navigateur. */
interface Session {
  formulaire: Formulaire
  saisie: BirthRequest
  resultat: SunSignResult
  affichage: Affichage
  /** Session rouverte dont le nouveau calcul diffère de celui du fichier. */
  differe?: boolean
}

/**
 * Coquille de l'application : navigation, thème, et le découpage lu une fois dans l'API, qui
 * alimente toutes les vues. Chaque vue affiche le statut de ce qu'elle montre (FR-18).
 */
export default function App({ client = api }: { client?: Api }) {
  const [adresse, setAdresse] = useState(() => window.location.hash)
  const { route, signe } = lire(adresse)
  const [sombre, setSombre] = useState(false)
  const [roue, setRoue] = useState<WheelData | null>(null)
  const [statut, setStatut] = useState<StatutAffiche>('chargement')
  const [session, setSession] = useState<Session | null>(null)
  const [fiches, setFiches] = useState<Signs | null>(null)
  const [lu, setLu] = useState<{ saisie: BirthRequest; etat: EtatPortrait } | null>(null)
  const [occupe, setOccupe] = useState(false)
  const [erreur, setErreur] = useState<string | null>(null)
  const glyphes = useGlyphesDisponibles()

  useEffect(() => {
    const suivre = () => setAdresse(window.location.hash)
    window.addEventListener('hashchange', suivre)
    return () => window.removeEventListener('hashchange', suivre)
  }, [])

  useEffect(() => {
    document.documentElement.dataset.theme = sombre ? 'sombre' : 'clair'
  }, [sombre])

  useEffect(() => {
    let actif = true
    client.boundaries().then(
      (donnees) => {
        if (!actif) return
        setRoue(donnees)
        setStatut(donnees.data_status)
      },
      () => actif && setStatut('indisponible'),
    )
    return () => {
      actif = false
    }
  }, [client])

  // Les fiches servent au panneau de détail : lues au premier résultat. Sans elles, le panneau
  // garde ses liens vers les fiches.
  const avecResultat = session !== null
  useEffect(() => {
    if (!avecResultat) return
    let actif = true
    client.signs().then(
      (lues) => actif && setFiches(lues),
      () => {},
    )
    return () => {
      actif = false
    }
  }, [client, avecResultat])

  // Portrait d'un thème à un seul scénario (FR-12). Sa panne n'empêche pas de lire le thème ; la
  // saisie dont il vient est gardée avec lui, pour ne jamais le montrer sous un autre thème.
  const aLire = session?.resultat.scenarios.length === 1 ? session.saisie : null
  useEffect(() => {
    if (aLire === null) return
    let actif = true
    client.portrait(aLire).then(
      (portrait) => actif && setLu({ saisie: aLire, etat: { portrait } }),
      (cause) => {
        const erreur = cause instanceof ApiError ? cause.message : 'Erreur interne.'
        if (actif) setLu({ saisie: aLire, etat: { erreur } })
      },
    )
    return () => {
      actif = false
    }
  }, [client, aLire])

  // À chaque changement de vue, on revient en haut et le titre reçoit le focus : les lecteurs
  // d'écran l'annoncent. Pas au premier affichage : le focus reste en haut du document.
  const premierAffichage = useRef(true)
  useEffect(() => {
    if (premierAffichage.current) {
      premierAffichage.current = false
      return
    }
    window.scrollTo?.(0, 0)
    viserLeTitre()
  }, [route])

  function aller(hash: string) {
    window.location.hash = hash
    setAdresse(hash)
  }

  async function choisirOccurrence(fold: number) {
    if (session === null) return
    setOccupe(true)
    setErreur(null)
    const saisie = { ...session.saisie, fold }
    try {
      const resultat = await client.sunSign(saisie)
      setSession({ ...session, saisie, resultat, differe: false })
      // Le bouton qui vient de servir disparaît avec le second scénario : le focus revient au
      // titre plutôt que de se perdre.
      requestAnimationFrame(viserLeTitre)
    } catch (cause) {
      setErreur(
        cause instanceof ApiError ? cause.message : 'Erreur interne : aucun résultat n’est affiché.',
      )
    } finally {
      setOccupe(false)
    }
  }

  /** FR-17 : relit un fichier, recalcule, et rouvre le même affichage. Rend l'erreur à montrer. */
  async function ouvrirSession(texte: string): Promise<string | null> {
    const lue = lireSession(texte)
    if ('erreur' in lue) return lue.erreur
    try {
      const resultat = await client.sunSign(lue.saisie)
      const { formulaire, saisie, affichage, scenarios } = lue
      // Une session d'avant FR-20 n'a pas de liste de points : une liste vide n'est pas un écart.
      const texteDe = (liste: unknown) =>
        JSON.stringify(liste)?.replaceAll('"optional_points":[],', '')
      const differe = texteDe(scenarios) !== texteDe(resultat.scenarios)
      setSession({ formulaire, saisie, resultat, affichage, differe })
      setErreur(null)
      aller('#/resultat')
      return null
    } catch (cause) {
      return cause instanceof ApiError ? cause.message : 'Erreur interne : session non rouverte.'
    }
  }

  let vue
  if (route === 'calendrier') {
    vue = (
      <Calendrier
        client={client}
        roue={roue}
        statut={statut}
        anneeInitiale={ANNEE_COURANTE}
        glyphesDisponibles={glyphes}
      />
    )
  } else if (route === 'fiches') {
    vue = (
      <Fiches
        client={client}
        roue={roue}
        statut={statut}
        signe={signe}
        onSigne={(signId) => aller(`#/fiches/${signId}`)}
        glyphesDisponibles={glyphes}
      />
    )
  } else if (route === 'roue') {
    vue = <PageRoue roue={roue} statut={statut} glyphesDisponibles={glyphes} />
  } else if (route === 'resultat' && session !== null) {
    vue = (
      <>
        {erreur && (
          <div className="alerte" role="alert">
            <p className="alerte-titre">Calcul impossible</p>
            <p>{erreur}</p>
          </div>
        )}
        {session.differe && (
          <p className="avis" role="status">
            Ce thème a été recalculé, et le résultat diffère de celui du fichier : les données ou les
            règles ont pu changer, ou le fichier a été modifié. Le nouveau calcul est affiché.
          </p>
        )}
        <Resultat
          resultat={session.resultat}
          roue={roue}
          fiches={fiches}
          portrait={lu !== null && lu.saisie === session.saisie ? lu.etat : null}
          affichage={session.affichage}
          onAffichage={(affichage) => setSession({ ...session, affichage })}
          onEnregistrer={() => {
            const { formulaire, saisie, resultat, affichage } = session
            telecharger(
              new Blob([ecrireSession(formulaire, saisie.fold, resultat, affichage)], {
                type: 'application/json',
              }),
              'session-b13.json',
            )
          }}
          resume={resumer(session.formulaire, session.saisie)}
          onOccurrence={(fold) => void choisirOccurrence(fold)}
          occupe={occupe}
          glyphesDisponibles={glyphes}
        />
      </>
    )
  } else if (route === 'resultat') {
    vue = (
      <div className="ecran">
        <h1 tabIndex={-1}>Aucun résultat à afficher</h1>
        <BandeauStatut statut={statut} niveaux={[]} />
        <p>
          Aucune saisie n’est conservée : rien n’est enregistré, ni ici ni sur le serveur,
          sauf le fichier que vous choisissez de garder.{' '}
          <a href="#/">Saisir une naissance</a>
        </p>
      </div>
    )
  } else {
    vue = (
      <Saisie
        client={client}
        statut={statut}
        initial={session?.formulaire ?? FORMULAIRE_VIDE}
        onSession={ouvrirSession}
        onResultat={(formulaire, saisie, resultat) => {
          setSession({ formulaire, saisie, resultat, affichage: AFFICHAGE_INITIAL })
          setErreur(null)
          aller('#/resultat')
        }}
      />
    )
  }

  const courante: Route = route === 'resultat' ? 'saisie' : route
  return (
    <>
      <a
        className="evitement"
        href="#contenu"
        onClick={(evenement) => {
          // L'adresse sert de route (#/…) : ce lien ne la change pas, il déplace le focus.
          evenement.preventDefault()
          document.getElementById('contenu')?.focus()
        }}
      >
        Aller au contenu
      </a>
      <header className="entete">
        <p className="marque">Zodiaque B13</p>
        <nav aria-label="Vues">
          <ul>
            {NAVIGATION.map(({ route: cible, hash, libelle }) => (
              <li key={hash}>
                <a
                  href={hash}
                  aria-current={courante === cible ? 'page' : undefined}
                  onClick={(evenement) => {
                    evenement.preventDefault()
                    aller(hash)
                  }}
                >
                  {libelle}
                </a>
              </li>
            ))}
          </ul>
        </nav>
        <button
          type="button"
          className="secondaire bascule-theme"
          aria-pressed={sombre}
          onClick={() => setSombre((avant) => !avant)}
        >
          Mode sombre
        </button>
      </header>
      <main id="contenu" tabIndex={-1}>
        {vue}
      </main>
      <footer className="pied">
        <p>
          Calcul astronomique et conventions déclarées : le calcul classe des positions, il ne
          décrit pas une personne. Aucune donnée de naissance n’est conservée, sauf le
          fichier que vous choisissez d’enregistrer.
        </p>
      </footer>
    </>
  )
}
