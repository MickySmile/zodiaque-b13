# 0016 · Préalables de la V2 « Mon portrait »

- Date : 21/12/2026
- Statut : **en partie tranchée**. Micky a demandé les lots 1 et 2 le 21/12/2026 : les points 1, 4 et 5 suivent la proposition. Le point 6 est réglé pour la constante, pas pour le seuil. Le point 2 est tranché par la demande du lot 4 : assemblage sans modèle de langage (décision 0019). Point 3 : les 12 fiches développées sont rédigées et leurs archétypes validés par Micky ; elles sont au PRD (0.5, `docs/prd/04-fiches-developpees.md`) et au référentiel depuis le 27/12/2026. Il manque encore 12 domaines de maison et 5 sens d'aspect. Le point 7 reste ouvert.

## Contexte
La V2 réunit FR-12 (phrase reliée à la roue), FR-19 (portrait vérifié) et FR-20 (Chiron, nœud, apogée), jusqu'à la porte G3 : portrait 100 % traçable, 5 tests de mutation sur 5. Le découpage en lots est dans `docs/PLAN.md`. Sept points ne se déduisent pas du PRD.

## À trancher

| # | Question | Proposition |
| --- | --- | --- |
| 1 | **Démarrer avant G1 et G2 ?** Le PRD (§ 8) et la décision 0004 l'interdisent ; Micky a déjà fait une exception pour la V1 (16/11/2026) | Oui, aux mêmes conditions : tout reste « candidat » |
| 2 | **Qui rédige le portrait ?** (Q6 du PRD, sans réponse, échéance passée le 11/12/2026) | D'abord un assemblage sans modèle de langage ; le modèle ensuite, en option |
| 3 | **Qui écrit les textes manquants ?** | Le rédacteur du référentiel (à nommer) : 29 textes au minimum, liste plus bas |
| 4 | **Utiliser les 11 lectures « placement en Serpentaire » ?** Le PRD n'en donne sous cette forme pour aucun autre signe | Les transcrire, mais ne pas les utiliser dans le portrait tant que les 12 autres signes n'ont pas les leurs |
| 5 | **Chiron** : quelle éphéméride ? | Afficher « éphéméride indisponible », ce que demande le critère de FR-20 ; chercher un fichier plus tard |
| 6 | **Apogée lunaire** : quelle constante, quel seuil d'indétermination ? | Constante GM Terre + Lune livrée avec Skyfield, écrite au manifeste (voir plus bas) ; **seuil à fixer avec l'expert** |
| 7 | **Comparaison tropicale** : en V2 ou au backlog ? Le PRD (§ 8) dit les deux | Backlog ; corriger alors la décision 0004, qui la place en V2 |

## Précisions

### 2 · Modèle de langage
Le critère de FR-19 porte sur le vérificateur, pas sur l'outil qui rédige. Un assemblage de textes transcrits le satisfait, et le vérificateur servira de toute façon.

Appeler un modèle en ligne contredirait trois règles en place : l'application n'appelle aucun service tiers (décision 0002, `.claude/rules/api.md`), une donnée de naissance ne quitte pas la machine, et aucun tiers ne reçoit de donnée (`.claude/rules/donnees-personnelles.md`). Ne transmettre que les placements ne suffit pas : dix signes et leurs maisons permettent de retrouver une date approchée. Il faudrait donc une nouvelle décision, un consentement explicite et l'avis du juriste. Un modèle installé sur la machine lèverait le problème de confidentialité, pas celui de la qualité, à mesurer.

Même sans modèle, il faut des phrases de liaison (« peut servir à explorer… », « cette question se situe dans… »). Le PRD en donne des exemples (onglet Serpentaire § 11) ; les autres seraient soumises à Micky, jamais ajoutées en silence.

### 3 · Textes manquants
La grammaire de l'annexe (§ I) demande, pour chaque objet : fonction, mode du signe, maison, aspects, puis une ressource, une tension et une question.

| Élément | Dans le PRD | Manque |
| --- | --- | --- |
| Fonction des 10 objets et de l'Ascendant | Oui, onglet Conséquences § 8, « Ce qu'on relit » | — |
| Opération, tension et question des 13 signes | Oui, déjà transcrites | — |
| Relations entre signes | Oui, 12 relations, onglet Conséquences § 7 | — |
| Ressource du signe | Serpentaire seulement | **12 textes** |
| Domaine des 12 maisons | Quelques mots pour VII et IX, dans des exemples ; les 12 questions de l'onglet Serpentaire § 7 ne valent que pour une cuspide dans ce signe | **12 textes** |
| Sens des 5 aspects | « Relation entre deux fonctions », sans distinguer les cinq | **5 textes** |

S'y ajoutent, sans bloquer le portrait, les 12 archétypes et les 12 listes d'inférences interdites déjà signalés dans `docs/referentiel/champs-manquants.md`. En attendant ces listes, le vérificateur applique aux 13 signes la politique générale et les inférences interdites communes. Un texte absent s'affiche « non rédigé à ce jour » : rien n'est écrit à sa place.

### 4 · Lectures en Serpentaire
Les utiliser donnerait au Serpentaire un portrait plus riche que celui des autres signes, contre la règle « treize signes, un seul traitement » et la règle de génération n° 8 (« aucun bonus de valeur au Serpentaire »).

### 5 · Chiron
Chiron n'est pas dans DE440s. D'après une annonce du JPL de 2015, Horizons fournit les petits corps en SPK de type 21 ; la version de Skyfield installée ne lit que les types 2 et 3 (vérifié dans son code). Il faudrait une dépendance de plus : `spktype21`, dont la version publiée date de 2018. La période couverte pour Chiron n'est pas vérifiée ⚠️.

### 6 · Nœud et apogée
Un essai jetable, hors dépôt, montre que DE440s suffit pour les deux. Sur 400 jours à partir de J2000 :

- **nœud osculateur** : entre −0,22 et +0,03 degré par jour ; il lui arrive donc d'avancer ;
- **apogée osculateur** : entre −3,5 et +6,2 degrés par jour. Avec une heure inconnue, plusieurs degrés d'incertitude sont courants ; le parcours d'intervalle de la V1 s'applique (le mouvement est précisé plus bas).

Ces chiffres sont des ordres de grandeur, issus de l'essai. Le calcul livré, lui, est comparé à JPL Horizons sur 10 instants fictifs (`scripts/comparer_points.py`) : écart maximal de 4,5 × 10⁻⁹ degré pour le nœud et de 3,9 × 10⁻⁷ degré pour l'apogée. Cette comparaison contrôle les formules, pas l'éphéméride : Horizons s'appuie lui aussi sur une éphéméride du JPL.

**Retenu pour le lot 1**

- **Constante GM** : somme Terre + Lune lue dans `skyfield.data.gravitational_parameters`, sans fichier de plus à télécharger. Sa valeur et sa source sont au manifeste ; sa version est figée par `uv.lock`. Seul l'apogée en dépend.
- **État utilisé** : Lune et Terre au même instant, sans temps de lumière. Ce n'est pas la position astrométrique des dix objets ; le manifeste le dit (`lunar_points_state`), et `target_kind` prend la valeur `osculating_direction`.
- **Apogée** : tant que le seuil d'indétermination manque, son statut est `computed_ill_conditioned` à chaque résultat, avec la réserve à l'écran et sur l'image exportée. Le manifeste laisse le seuil vide.
- **Mouvement** : si un point avance puis recule dans l'intervalle, le mouvement est « stationnaire ou indéterminé », même quand les bords et l'instant de référence disent « rétrograde ».

Le PRD ne donne ni poids, ni orbe, ni sens symbolique à ces trois points. Retenu : ils ont une position, un signe et une maison, mais ne comptent ni dans les accents, ni dans les aspects, ni dans le portrait.

## Sources externes
- Passage d'Horizons au type 21 : <https://naif.jpl.nasa.gov/pipermail/spice_announce/2015-August/000111.html>
- `spktype21` : <https://pypi.org/project/spktype21/>
