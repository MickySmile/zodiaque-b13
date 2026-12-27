# 0018 · Propositions du portrait et vérificateur

- **Statut** : acceptée par Micky le 21/12/2026 (les 11 conventions)
- **Date** : 21/12/2026
- **Portée** : V2, lot 3 (`docs/PLAN.md`), FR-19

## Contexte
L'annexe technique (§ F, § I) donne le format d'une proposition, les quatre relations, les limites (3 fils, 1 tension, 1 ressource) et les 8 chapitres. Elle ne dit pas quel objet va dans quel chapitre, ni comment reconnaître un « même thème » ou une tension. Le code doit pourtant choisir.

## Ce qui vient du PRD
- Les champs d'une proposition et l'ordre d'application (annexe § F et § I).
- Les niveaux et les poids des objets, les limites de la synthèse, les 8 chapitres (annexe § I).
- « Uranus, Neptune et Pluton restent de portée collective tant que maison, aspects et liens aux objets rapides ne les situent pas » (onglet Serpentaire § 7).
- Un renforcement exige le « même thème, avec des facteurs distincts, et si leur relation est définie » (annexe § I).
- « Garder les tensions soutenues par les aspects » (onglet Conséquences § 8).
- Une heure ou un signe incertain donne des lectures conditionnelles distinctes (onglet Serpentaire § 11, règle 9).

## Conventions acceptées

| # | Question | Choix du code |
| --- | --- | --- |
| 1 | Chapitre de chaque objet | Soleil et Ascendant : expression ; Lune : vie émotionnelle ; Mercure : communication ; Vénus : relations ; Mars : manière d'agir ; Jupiter et Saturne : aspirations. Un aspect va au chapitre de son premier objet ; la tension et la ressource vont ensemble au chapitre « tensions » ; l'introspection reprend le Soleil, la Lune et l'Ascendant ; les fils restent hors chapitre. Le PRD associe le Soleil aux « motivations » (Conséquences § 8) : « expression » est notre choix |
| 2 | Uranus, Neptune, Pluton | Aucune proposition seuls, ni par leur maison ; ils apparaissent seulement par un aspect avec un objet rapide (Soleil, Lune, Mercure, Vénus, Mars) ou avec l'Ascendant. Ils ne comptent ni pour un fil, ni pour une tension, ni pour une ressource |
| 3 | Aspects significatifs | Tous, sauf ceux d'une planète lente sans objet rapide ni Ascendant, et ceux du Milieu du Ciel, dont le PRD ne définit pas la fonction. Les aspects écartés restent listés |
| 4 | Fil majeur (renforcement) | Notre lecture de « même thème » : un même signe porté par au moins deux facteurs certains parmi les objets du point 1 ; classés par poids. Le texte ne doit pas présenter le premier fil comme un signe « dominant », ce que l'annexe § I exclut |
| 5 | Tension structurante | Un aspect certain entre deux objets dont les signes ont une relation déclarée ; le texte est la « tension à explorer » de cette relation. La nature de l'aspect ne compte pas : un trigone peut fonder la tension, et un carré entre deux signes sans relation n'en fonde aucune |
| 6 | Ressource d'articulation (nuance) | L'« affinité ou relais » d'une autre relation déclarée entre deux signes occupés |
| 7 | Aspect sans autre appui (contexte) | Il relie deux fonctions, sans dire en quoi : le sens des cinq aspects manque |
| 8 | Égalités | Départage par l'ordre des objets ; pour les ressources, par l'ordre du tableau des relations ; ce qui n'est pas retenu reste listé (`set_aside`) |
| 9 | Rubrique inégale | Une rubrique de fiche sert seulement si les 13 signes l'ont. Les ressources, écrites pour le seul Serpentaire, ne servent donc pas encore |
| 10 | Points optionnels | Aucune proposition : leur fonction n'est pas définie (0016) |
| 11 | Heure ambiguë | Deux plans, un par occurrence ; tout ce qui diffère de l'un à l'autre est conditionnel |

Une asymétrie vient du PRD : son tableau des relations nomme le Serpentaire plus souvent que les autres signes. Le code ne la corrige pas et ne l'accentue pas.

## Le vérificateur
**Principe : il n'admet que les mots autorisés.** Une première version cherchait les mots interdits ; les relectures y ont trouvé des dizaines de phrases interdites qui passaient (« une guérison », « régie par Mercure », « une perte va survenir »). Elle est abandonnée.

Il refait lui-même les propositions à partir du thème actuel, donc un texte périmé est bloqué aussi. Chaque passage cite une seule proposition et ne peut contenir que :

- les textes transcrits de cette proposition, mot pour mot, à la casse, aux guillemets et au point final près ;
- ses facteurs : chaque astre avec son placement complet (« Soleil en Vierge en maison II ») et, juste après lui seulement, sa fonction ; puis l'aspect. Un astre (sauf signe incertain, voir plus bas), un signe ou une maison isolés sont refusés, car « Soleil et Mars en Sagittaire » laisserait croire que les deux y sont ;
- des formules de liaison déclarées et relues, et quelques mots-outils (« et », « le », « avec »…).

Tout autre mot bloque le passage : événement, date, nombre, catégorie héritée, terme médical, affirmation sur la personne. Un passage est bloqué aussi s'il :

- ne déclare pas exactement les règles de sa proposition, ou donne à un astre la fonction d'un autre ;
- tait un astre ou l'aspect de sa proposition : une planète lente n'est donc jamais lue par son signe seul ;
- présente une lecture conditionnelle sans formule conditionnelle ;
- porte une relation entre signes dont la réserve manque (condition de 0017) ;
- répète un passage déjà donné, à la casse et à la ponctuation près.

La forme du passage est fixe elle aussi : la condition en tête s'il en faut une, chaque facteur une seule fois et dans l'ordre, l'aspect entre eux ou après eux, puis les textes. La condition, les facteurs et l'aspect tiennent dans une même phrase. Un astre sans maison vient après ceux qui en ont une, pour ne pas sembler la partager. Les fonctions sont données pour tous les astres ou pour aucun. Elles sont exigées quand un signe est incertain : l'astre est alors nommé sans signe, et « la Lune et le Soleil en Vierge » est refusé.

**Limites, à traiter au lot 4.**

- Les formules de liaison sont tenues pour sûres : elles s'écrivent dans un fichier de données et se relisent comme un texte d'écran. Une formule fautive passerait partout.
- La forme fixe donne un texte uniforme : c'est le prix d'un contrôle sans ambiguïté.
- Le plan dit qu'un angle, une maison ou un signe manque, pas pourquoi : l'écran lira la cause dans le thème.
- Il ne juge ni l'ordre, ni le style, ni la complétude. Les règles 1, 4 et 5 de l'onglet Serpentaire § 11 (ordre, choix de la tension, exemple concret) relèvent de l'assemblage.
- Les réserves transcrites accompagnent les propositions qui citent une fonction ou une relation (`caveats`), et le plan porte celles de l'heure (instant au-delà des tables, fuseau avant 1970) : l'écran devra les afficher ; le vérificateur ne contrôle pas leur présence dans le texte.
- Un modèle de langage (lot 5) ne pourra pas reformuler librement : toute reformulation serait bloquée. Ce lot demandera une autre solution, à décider alors.

## Conséquences
- Rien n'est servi ni affiché : l'API et l'interface ne changent pas.
- Les relations entre signes portent la mention `sign_relations.caveat` parmi leurs manques, et leur passage est bloqué tant que la réserve du PRD n'est pas reprise (0017). Un portrait n'aura donc ni tension ni ressource avant cela.
- **Complété par la décision 0019 (lot 4)** : le portrait est servi et affiché ; le vérificateur admet l'étiquette « fonction examinée » devant la fonction d'un astre.
- **27/12/2026** : les 13 signes ont désormais leurs ressources (PRD 0.5) ; la règle 9 les laisse donc entrer au portrait, sans changement de code.
