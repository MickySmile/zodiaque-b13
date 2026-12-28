# 0022 · Un modèle de langage pour le portrait (lot 5)

- Date : 27/12/2026
- Statut : **retenue, option C**, par Micky le 27/12/2026 (« Je retiens l'option variantes préparées à l'avance »). Questions 2 et 3 tranchées par Micky le 28/12/2026 ; la question 4 reste ouverte. L'avis du juriste (à nommer, PRD § 4) reste utile pour C, sur les questions qui la concernent.
- Portée : V2, lot 5 (`docs/PLAN.md`) ; répond en partie à la question Q6 du PRD, que seul Micky consigne au PRD.

## Contexte
Le PRD donne un rôle au modèle de langage (annexe § G) : il « reçoit un plan et des propositions autorisées, rédige », puis le vérificateur contrôle qu'il n'a rien ajouté. Il ne décide d'aucune position (PRD § 5). Le lot 5 prévoit une « reformulation des seules propositions autorisées, contrôlée par le même vérificateur ».

Le lot 4 a livré un portrait assemblé sans modèle (décision 0019). Il satisfait déjà FR-19 : le critère porte sur le vérificateur, pas sur l'outil qui rédige (décision 0016, point 2). Le lot 5 n'apporte donc aucune exigence nouvelle : il ne ferait que rendre le texte plus fluide ou plus varié.

Trois obstacles viennent des décisions en place :

1. **Le vérificateur.** `moteur/verifier.py` ne cherche pas les mots interdits ; il n'admet que les mots autorisés : les textes transcrits de la proposition, ses facteurs et les formules de liaison déclarées (décision 0018). Une phrase réécrite librement est donc bloquée en entier, même quand elle est juste. « Le même vérificateur » et « une reformulation libre » s'excluent. Pour admettre une phrase libre, il faudrait un second vérificateur, qui repère les astres, signes, maisons, aspects et événements cités. Ce vérificateur ne bloquerait que ce qu'il sait reconnaître : la garantie serait plus faible que celle choisie en 0018.
2. **Les données personnelles.** L'application n'appelle aucun service tiers (décision 0002, `.claude/rules/api.md`) et une donnée de naissance ne quitte pas la machine (`.claude/rules/donnees-personnelles.md`). Retirer les dates ne suffit pas : les placements, et même le seul choix des textes cités, permettent de retrouver une date approchée (décision 0016, point 2).
3. **La reproductibilité.** Le PRD (§ 7) demande que 100 % des thèmes soient régénérables à l'identique, et qu'un changement de modèle « ne modifie pas en silence le sens des règles » (annexe § F). Un modèle appelé à chaque portrait n'écrit pas deux fois le même texte, sauf réglages et matériel identiques, et l'API sans état ne peut pas garder le premier.

## Options
| | Option | Données de naissance | Vérificateur | Reproductible | Dépendances |
| --- | --- | --- | --- | --- | --- |
| A | **Modèle en ligne**, appelé à chaque portrait | Quittent la machine : consentement, sous-traitant, transferts | Second vérificateur, plus faible | Non | SDK ou client HTTP, clé dans `.env`, réseau à l'exécution |
| B | **Modèle installé sur la machine**, appelé à chaque portrait | Restent sur la machine | Second vérificateur, plus faible | Sur le même matériel, avec un décodage figé | Moteur d'inférence, poids de plusieurs Go à déclarer dans `donnees/sources.toml` |
| C | **Variantes préparées à l'avance**, sans aucune donnée de naissance | Aucune ne sort : le modèle ne voit que les textes du référentiel | Le même : chaque variante relue devient un texte autorisé | Oui | Aucune dans l'application |
| D | **Pas de modèle** : le lot 5 va au backlog | Inchangé | Inchangé | Oui | Aucune |

### Détail de l'option C
- Micky fait reformuler, hors du dépôt et par le moyen qu'il veut, les textes que le portrait cite et les 14 formules de liaison. Il relit chaque variante, puis les ajoute au PRD dans un nouvel onglet, comme pour les fiches développées (décision 0020).
- Le référentiel les transcrit avec leur provenance. Le vérificateur admet une variante comme il admet le texte d'origine. L'assemblage en choisit une par une règle fixe et déterministe, dont la version va au manifeste (`text_generator_version`).
- Le texte varie d'une phrase à l'autre, mais pas d'un portrait à l'autre dans sa construction. Il ne gagne pas de transitions entre les chapitres. Le volume à relire grandit avec le nombre de variantes.

### Textes à couvrir (décompte du 28/12/2026)
Compté sur le référentiel `b13_symbolic_v1-t3`, en textes distincts que le moteur peut citer dans une phrase (`moteur/portrait.py`, `moteur/assembly.py`). Les réserves du PRD sont listées à part du portrait et n'entrent pas dans le texte des phrases : elles n'ont pas de variante à prévoir.

| Source | Textes |
| --- | --- |
| Fiches · opération | 13 |
| Fiches · ressources | 13 |
| Fiches · tensions | 13 |
| Fiches · question d'introspection | 13 |
| Fonctions des astres (Uranus, Neptune et Pluton partagent une ligne, décision 0021) | 9 |
| Relations entre signes · affinités | 12 |
| Relations entre signes · tensions | 12 |
| Domaines de maison | 0 (12 à écrire) |
| Sens d'aspect | 0 (5 à écrire) |
| **Référentiel** | **85**, soit 692 mots |
| Formules de liaison (`moteur/liaisons.toml`) | 14 |
| **Total** | **99** ; 116 quand les 17 textes manquants seront écrits |

Les dix thèmes de référence de G2 en citent 74 sur 85, et aucun texte hors du référentiel. Variantes à relire, en plus des textes d'origine : 198 avec deux par texte (232 plus tard), 297 avec trois (348 plus tard).

### Format proposé de l'onglet des variantes (28/12/2026)
Proposition, à valider par Micky. Elle sert à la transcription : chaque ligne doit se rattacher sans ambiguïté à un seul texte du référentiel.

**Fichier** : `docs/prd/05-variantes.md`, déposé par Micky comme l'onglet 04. Il commence par un commentaire d'en-tête, puis :

- **§ 1 · En bref** : moyen de production (outil, date), relecture (Micky, date), version de l'onglet. La version va au manifeste (`text_generator_version`). Une phrase rappelle que chaque variante est une **proposition symbolique**, qu'elle garde la provenance H, M ou C de son texte d'origine et qu'elle porte la marque « reformulation relue ».
- **§ 2 · Règles d'écriture**, reprises ci-dessous.
- **§ 3 à § 7 · Une table par source**, toutes avec les mêmes quatre colonnes.

| Clé | Texte d'origine | Variante 1 | Variante 2 |
| --- | --- | --- | --- |
| `point.Mercury.function` | La manière d'apprendre, d'expliquer, de comparer | *(à écrire)* | *(à écrire)* |
| `sign_relation.Ari-Tau.affinity` | Commencer puis rendre durable | *(à écrire)* | *(à écrire)* |

**Clés**, les mêmes que les identifiants de règle du moteur (`moteur/portrait.py`) :

| § | Source | Forme de la clé | Lignes |
| --- | --- | --- | --- |
| 3 | Fiches | `sign.<signe>.<rubrique>`, avec la rubrique `operation`, `resources`, `tensions` ou `introspection_question` et le signe `Ari` … `Oph` | 52 |
| 4 | Fonctions des astres | `point.<astre>.function` ; la ligne commune s'écrit `point.Uranus-Neptune-Pluto.function` | 9 |
| 5 | Relations entre signes | `sign_relation.<signe>-<signe>.affinity` ou `.tension`, dans l'ordre du référentiel | 24 |
| 6 | Formules de liaison | `link.condition`, `link.function`, `link.texts.<clé>`, `link.kinds.<clé>`, les clés de `moteur/liaisons.toml` | 14 |
| 7 | Domaines de maison, sens d'aspect | `house.<n>.domain`, `aspect.<aspect>.meaning` : vide tant que les 17 textes ne sont pas écrits | 0 |

**Règles d'écriture**, que les tests de transcription contrôleront :
1. Une variante dit la même chose que son texte d'origine, sans rien ajouter : aucun astre, signe, maison, aspect, événement ni chiffre.
2. Pas d'adresse à la personne (« tu », « vous »), pas d'affirmation sur elle : le registre reste celui d'une proposition.
3. Le vocabulaire du projet s'applique : ni « tropical », ni catégorie héritée active (élément, modalité, maîtrise, signe opposé par le nom), ni phrase à remplacer de l'onglet Conséquences, ni inférence interdite de la fiche du signe concerné. Un accord ne suppose pas le genre de la personne.
4. Une variante de formule de liaison garde la place de l'original dans la phrase : `link.condition` ouvre la phrase et précède une virgule ; `link.function` est une étiquette en minuscule, entre parenthèses, avant « : » ; les `link.texts.*` ouvrent une phrase avant « : », et `link.texts.mode` suit un sujet singulier et précède un texte entre guillemets ; `link.kinds.thread` suit un sujet pluriel, de genre quelconque ; `link.kinds.introspection` suit un sujet singulier ; `link.kinds.tension` et `link.kinds.resource` précèdent une virgule et un texte entre guillemets.
5. Les deux variantes diffèrent entre elles et de l'original. Une case contient un seul texte, sans retour à la ligne ni barre verticale.
6. Le texte d'origine est recopié à l'identique. Si le référentiel change, la ligne est refusée jusqu'à sa mise à jour : une variante ne survit pas en silence à son original.

**Onglet partiel admis.** Un texte sans ligne garde sa seule forme d'origine, et le choix tiré de l'empreinte ne porte que sur les textes qui ont leurs deux variantes. Les variantes peuvent donc arriver par sections.

## Recommandation
**C si Micky veut un texte plus varié, D sinon.** C répond à la lettre du lot 5 (« le même vérificateur ») sans toucher aux décisions 0002 et 0018 ni aux règles sur les données personnelles. Elle s'inscrit aussi dans le régime en place : le texte entre par le PRD, et non par le code.

A est écartée à ce stade : elle contredit trois règles et la reproductibilité, et elle demande un second vérificateur. B pourra être réexaminée une fois l'hébergement décidé (question Q4). Il faudrait alors une décision qui accepte un vérificateur plus faible, avec ses propres tests de mutation.

## Questions à Micky
1. ~~Laquelle des options A, B, C ou D retiens-tu ?~~ **C**, le 27/12/2026.
2. ~~Avec C : combien de variantes par texte, et quelle règle de choix ? Soit toujours la même, soit une variante tirée de l'empreinte de la saisie, ce qui reste reproductible.~~ **Deux variantes par texte, choix tiré de l'empreinte de la saisie** (`chart_input_hash`), le 28/12/2026. Confirmé par Micky (« Oui, en plus ») : deux variantes en plus du texte d'origine, soit trois formes admises par texte et 198 variantes à relire (232 plus tard). Le choix est fait texte par texte, depuis l'empreinte et l'identifiant de la règle, pour que deux textes d'un même portrait ne tombent pas toujours sur le même rang. Une même saisie donne toujours le même texte.
3. ~~Avec C : les variantes portent-elles une provenance à part (« reformulation relue »), en plus de H, M ou C ?~~ **Oui, provenance à part** (« Oui, provenance à part »), le 28/12/2026. Le PRD fixe la provenance à trois valeurs, H, M ou C (§ 5 ; annexe § F) : aucune quatrième lettre n'est ajoutée. Une variante garde la provenance H, M ou C de son texte d'origine et porte en plus une marque distincte, « reformulation relue », dans le référentiel et dans la réponse de l'API.
4. Faut-il consigner au PRD la réponse à Q6 (« pas en V1 ; en V2, sous la forme retenue ici ») ?

## Questions au juriste
Ces questions sont posées, pas tranchées : la présente décision n'affirme rien sur le droit applicable.

- **Toutes options.** Le portrait doit-il signaler qu'un modèle a participé au texte, et sous quelle forme, au titre du règlement européen sur l'IA ? La mention « proposition symbolique » suffit-elle ?
- **A.** Quelle base légale pour envoyer les placements ou la saisie au fournisseur : consentement, autre ? Les placements seuls sont-ils des données personnelles ? Faut-il un contrat de sous-traitance, un encadrement des transferts hors de l'UE, une analyse d'impact ? Comment exclure la conservation et l'entraînement chez le fournisseur ? Une date de naissance révèle l'âge : quelles règles s'appliquent si la personne a moins de 15 ans ?
- **B.** La licence des poids autorise-t-elle l'usage prévu, y compris s'ils sont hébergés pour d'autres (Q4) ?
- **C.** Qui détient les droits sur les variantes produites par un modèle ? Les conditions d'utilisation du fournisseur permettent-elles de les publier dans l'application ?

## Critère de passage du lot 5, selon l'option
L'option C est retenue : son critère est celui du lot 5. Les autres sont gardés pour mémoire.

- **C.** Chaque variante est retrouvée mot pour mot dans le PRD, avec une relecture `gardien-contenus`. Les 5 tests de mutation et le cas « Mercure entre en Serpentaire » restent bloquants. 100 % des phrases sont reliées à une règle et à un placement. Les dix thèmes de référence sont rejoués et identiques d'un passage à l'autre.
- **B.** Le second vérificateur a ses propres tests de mutation, dont une paraphrase qui ajoute un placement, un aspect ou un événement, et une phrase interdite reformulée : tous bloqués. Aucun appel sortant. Le manifeste porte le modèle, l'empreinte des poids et les réglages de décodage.
- **A.** Comme B, avec en plus l'avis favorable du juriste et un consentement recueilli avant tout envoi.
- **D.** Aucun : la ligne du lot 5 passe au backlog.

## Conséquences
- Avec C : aucune dépendance et aucun appel à un modèle, ni dans l'application ni dans le dépôt. Aucun code avant qu'un premier onglet de variantes soit au PRD. Ensuite, comme toujours, les tests d'abord : un test refuse toute variante absente du PRD, et les tests de mutation restent bloquants avec les variantes. Deux points du code devront connaître les variantes : `_functions` (`moteur/assembly.py`) retrouve un astre par le texte d'origine de sa fonction, et le vérificateur n'admet que la formule `condition` d'origine.
- Avec A ou B, l'ajout d'une dépendance demande l'accord de Micky (CLAUDE.md), et `verify` refuse toujours les bibliothèques d'astrologie.
